#!/usr/bin/env python3
"""Draw the numbered markers of a label_diagram question on its image, so you
can look at the result and confirm every number sits on the right part.

    python3 diagram_preview.py <session>/round-1/quiz.draft.json r1-q07

Writes <session>/media/preview-<id>.svg (image + numbered pins + the intended
label beside each) and, when a converter is available, preview-<id>.png
next to it. Open or read the PNG; if there is no PNG, open the SVG in a browser.
Standard library only.
"""
from __future__ import annotations
import base64
import json
import mimetypes
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape


def image_size(data: bytes):
    """Width and height of a PNG, JPEG, GIF or SVG, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", data[6:10])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    text = data[:4000].decode("utf-8", "ignore")
    if "<svg" in text:
        import re
        vb = re.search(r'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', text)
        if vb:
            return float(vb.group(1)), float(vb.group(2))
    return None


def to_png(svg: Path, width: int, height: int) -> Path | None:
    png = svg.with_suffix(".png")
    tries = []
    if shutil.which("rsvg-convert"):
        tries.append(["rsvg-convert", "-o", str(png), str(svg)])
    for chrome in ("google-chrome", "chromium", "chromium-browser",
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if shutil.which(chrome) or Path(chrome).exists():
            tries.append([chrome, "--headless", "--disable-gpu", f"--screenshot={png}",
                          f"--window-size={width},{height}", svg.resolve().as_uri()])
            break
    if shutil.which("qlmanage"):
        tries.append(["qlmanage", "-t", "-s", "1200", "-o", str(svg.parent), str(svg)])
    for cmd in tries:
        try:
            subprocess.run(cmd, capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired):
            continue
        ql = svg.parent / (svg.name + ".png")  # qlmanage naming
        if ql.exists():
            ql.replace(png)
        if png.exists() and png.stat().st_size > 0:
            return png
    return None


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    quiz_path, qid = Path(sys.argv[1]), sys.argv[2]
    session = quiz_path.resolve().parent.parent
    quiz = json.loads(quiz_path.read_text(encoding="utf-8"))
    q = next((x for x in quiz.get("questions", []) if x.get("id") == qid), None)
    if not q or q.get("type") != "label_diagram":
        print(f"ERROR: no label_diagram question with id {qid}")
        return 1
    img_path = session / q["image"]["src"]
    data = img_path.read_bytes()
    size = image_size(data)
    if not size:
        print(f"ERROR: can't read the size of {img_path}")
        return 1
    w, h = size
    scale = max(1.0, 900 / w)          # draw small images bigger so labels are readable
    W, H = round(w * scale), round(h * scale)
    r = max(10, min(w, h) * 0.03)
    mime = mimetypes.guess_type(img_path.name)[0] or "image/png"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
             f'width="{W}" height="{H}" viewBox="0 0 {w} {h}">',
             f'<image width="{w}" height="{h}" xlink:href="data:{mime};base64,{base64.b64encode(data).decode()}"/>']
    for i, m in enumerate(q["markers"]):
        x, y = m["x"] / 100 * w, m["y"] / 100 * h
        left = m["x"] > 60                # put the label on the side with more room
        tx, anchor = (x - r * 1.4, "end") if left else (x + r * 1.4, "start")
        label = q["labels"][q["answer"][i]] if i < len(q.get("answer", [])) else "?"
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#1f5fbf" stroke="#fff" stroke-width="{r/4:.1f}"/>'
                     f'<text x="{x:.1f}" y="{y + r*0.38:.1f}" font-size="{r*1.1:.1f}" font-family="sans-serif" '
                     f'font-weight="bold" fill="#fff" text-anchor="middle">{i + 1}</text>'
                     f'<text x="{tx:.1f}" y="{y + r*0.38:.1f}" font-size="{r*1.0:.1f}" font-family="sans-serif" text-anchor="{anchor}" '
                     f'font-weight="bold" fill="#c00" stroke="#fff" stroke-width="{r/6:.1f}" paint-order="stroke">'
                     f'{escape(label)}</text>')
    parts.append("</svg>")
    out = session / "media" / f"preview-{qid}.svg"
    out.write_text("".join(parts), encoding="utf-8")
    png = to_png(out, W, H)
    print(png or out)
    print("Look at it: each number should sit on the part named beside it. Adjust x/y (percent) and rerun.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
