#!/usr/bin/env python3
"""Local helper server for a test-prep session. Python 3.8+, standard library only.

It serves the quiz page (assets/quiz.html) and lets the page and Claude
hand files to each other through the session folder:

    <session>/session.json            written by Claude: title, course, level, state...
    <session>/round-N/quiz.json       written by Claude: the questions
    <session>/round-N/results.json    written by the page when the student submits
    <session>/round-N/grading.json    written by Claude: scores for written answers
    <session>/next-request.json       written by the page: "make me another round"

Usage:
    python3 server.py --session DIR --background --open   # start (or reuse) and open the browser
    python3 server.py --session DIR --stop                # stop it

It listens on 127.0.0.1 only, so nothing is reachable from other machines.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS = SKILL_DIR / "assets"
APP_HTML = ASSETS / "quiz.html"
MAX_BODY = 5 * 1024 * 1024
STATIC_TYPES = {
    ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
    ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".svg": "image/svg+xml", ".webp": "image/webp",
}


def safe_file(root, rel):
    """Resolve rel inside root; refuse anything that escapes it or isn't a known type."""
    try:
        root = Path(root).resolve()
        f = (root / urllib.parse.unquote(rel)).resolve()
    except (OSError, ValueError):
        return None
    if root not in f.parents or not f.is_file() or f.suffix.lower() not in STATIC_TYPES:
        return None
    return f


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def write_json_atomic(path, data):
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def round_dirs(session):
    out = []
    for d in Path(session).iterdir():
        m = re.fullmatch(r"round-(\d+)", d.name)
        if d.is_dir() and m:
            out.append((int(m.group(1)), d))
    return sorted(out)


def session_state(session):
    rounds = []
    for n, d in round_dirs(session):
        quiz = read_json(d / "quiz.json")
        if quiz is None:  # missing or half-written
            continue
        rounds.append({
            "round": n,
            "quiz": quiz,
            "results": read_json(d / "results.json"),
            "grading": read_json(d / "grading.json"),
        })
    return {
        "session": read_json(Path(session) / "session.json") or {},
        "rounds": rounds,
        "next_request": read_json(Path(session) / "next-request.json"),
    }


def make_handler(session):
    session = Path(session).resolve()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # keep the log quiet
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            elif isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                return None
            try:
                return json.loads(self.rfile.read(n).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                return self._send(200, APP_HTML.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/ping":
                return self._send(200, {"ok": True, "session": str(session)})
            if path == "/api/state":
                return self._send(200, session_state(session))
            if path == "/api/progress":  # every round of every session of this course, for mastery
                import progress  # lazy: progress imports this module
                course = (read_json(session / "session.json") or {}).get("course")
                rounds = progress.course_rounds(session.parent, course) if course else session_state(session)["rounds"]
                return self._send(200, {"course": course, "rounds": rounds})
            # static files: the page's own assets, and media saved in the session (diagrams)
            for prefix, root in (("/assets/", ASSETS), ("/media/", session / "media")):
                if path.startswith(prefix):
                    f = safe_file(root, path[len(prefix):])
                    if f:
                        return self._send(200, f.read_bytes(), STATIC_TYPES[f.suffix.lower()])
                    break
            if path in ("/engine.js",):  # page loads engine.js relative to itself
                return self._send(200, (ASSETS / "engine.js").read_bytes(), STATIC_TYPES[".js"])
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            path = self.path.split("?", 1)[0]
            data = self._body()
            if not isinstance(data, dict):
                return self._send(400, {"error": "expected a JSON object"})
            if path == "/api/results":
                try:
                    n = int(data.get("round"))
                except (TypeError, ValueError):
                    return self._send(400, {"error": "missing round"})
                rdir = session / f"round-{n}"
                if not (rdir / "quiz.json").exists():
                    return self._send(404, {"error": f"round {n} does not exist"})
                if (rdir / "results.json").exists():
                    return self._send(409, {"error": "this round was already submitted"})
                data["received_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                write_json_atomic(rdir / "results.json", data)
                return self._send(200, {"ok": True})
            if path == "/api/next":
                try:
                    after = int(data.get("after_round"))
                    count = max(1, min(200, int(data.get("count"))))
                except (TypeError, ValueError):
                    return self._send(400, {"error": "need after_round and count"})
                req = {"after_round": after, "count": count,
                       "requested_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
                if data.get("mode") == "review":
                    concepts = [str(c)[:200] for c in (data.get("concepts") or []) if c][:50]
                    if not concepts:
                        return self._send(400, {"error": "review needs concepts"})
                    req.update(mode="review", concepts=concepts)
                write_json_atomic(session / "next-request.json", req)
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "not found"})

    return Handler


def ping(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=1.5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def running_server(session):
    info = read_json(Path(session) / ".server.json")
    if not info:
        return None
    p = ping(info.get("port"))
    if p and Path(p.get("session", "")).resolve() == Path(session).resolve():
        return info
    return None


def serve(session, port):
    handler = make_handler(session)
    httpd = None
    for candidate in [port] + list(range(8765, 8800)):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", candidate), handler)
            break
        except OSError:
            continue
    if httpd is None:
        sys.exit("No free port between 8765 and 8799.")
    actual = httpd.server_address[1]
    info = {"port": actual, "pid": os.getpid(), "url": f"http://127.0.0.1:{actual}/"}
    write_json_atomic(Path(session) / ".server.json", info)
    print(info["url"], flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def start_background(session, port):
    log = open(Path(session) / ".server.log", "a")
    kwargs = {"stdout": log, "stderr": log, "stdin": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    try:
        (Path(session) / ".server.json").unlink()
    except FileNotFoundError:
        pass
    subprocess.Popen([sys.executable, str(Path(__file__).resolve()),
                      "--session", str(session), "--port", str(port)], **kwargs)
    for _ in range(50):
        time.sleep(0.2)
        info = running_server(session)
        if info:
            return info
    sys.exit("The server did not start. See .server.log in the session folder.")


def stop(session):
    info = read_json(Path(session) / ".server.json")
    if not info or not running_server(session):
        print("No server running for this session.")
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(info["pid"]), "/F"], capture_output=True)
        else:
            os.kill(int(info["pid"]), 15)
        print("Stopped.")
    except (OSError, ValueError) as e:
        print(f"Could not stop pid {info.get('pid')}: {e}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", required=True, help="session folder")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--background", action="store_true", help="start detached (or reuse a running one) and return")
    ap.add_argument("--open", action="store_true", help="open the quiz in the default browser")
    ap.add_argument("--stop", action="store_true", help="stop this session's server")
    a = ap.parse_args()

    session = Path(a.session).expanduser().resolve()
    if a.stop:
        return stop(session)
    session.mkdir(parents=True, exist_ok=True)

    if a.background:
        info = running_server(session) or start_background(session, a.port)
        print(info["url"])
        if a.open:
            webbrowser.open(info["url"])
        return
    if a.open:
        # open shortly after the server binds
        import threading
        threading.Timer(0.8, lambda: webbrowser.open(
            (read_json(session / ".server.json") or {}).get("url", f"http://127.0.0.1:{a.port}/"))).start()
    serve(session, a.port)


if __name__ == "__main__":
    main()
