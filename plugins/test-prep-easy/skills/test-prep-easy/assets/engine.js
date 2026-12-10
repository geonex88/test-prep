/* test-prep quiz engine: grading, answer text and scoring.
   Shared by the local quiz page (quiz.html) and any other front end.
   Pure functions only: no DOM, no network. Tested by tests/engine.test.mjs. */
"use strict";
const L = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
function seeded(str){ let h1=1779033703^str.length; for(let i=0;i<str.length;i++){h1=Math.imul(h1^str.charCodeAt(i),3432918353);h1=h1<<13|h1>>>19;}
  return ()=>{h1=Math.imul(h1^h1>>>16,2246822507);h1=Math.imul(h1^h1>>>13,3266489909);return((h1^=h1>>>16)>>>0)/4294967296;}; }
function shuffled(n, key){ const r=seeded(key); const a=[...Array(n).keys()];
  for(let i=n-1;i>0;i--){const j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]];}
  if(n>1 && a.every((v,i)=>v===i)) [a[0],a[1]]=[a[1],a[0]]; return a; }
const norm = s => String(s??"").toLowerCase().normalize("NFKD").replace(/[̀-ͯ]/g,"")
  .replace(/[“”"'’‘`]/g,"").replace(/\s+/g," ").trim().replace(/^[\s.,;:!?]+|[\s.,;:!?]+$/g,"");
const isBlank = v => v==null || v==="" || (Array.isArray(v) && (v.length===0 || v.every(x=>x==null||x==="")));
const sameSet = (a,b) => { const x=[...(a||[])].sort((p,q)=>p-q), y=[...(b||[])].sort((p,q)=>p-q); return x.length===y.length && x.every((v,i)=>v===y[i]); };
function parseNum(r){
  const s = String(r??"").replace(/,/g,"").trim();
  const f = s.match(/^(-?\d+)\s*\/\s*(\d+)/); if (f && +f[2]) return +f[1]/+f[2];
  const m = s.match(/-?\d*\.?\d+(e-?\d+)?/i); return m ? parseFloat(m[0]) : null;
}
const pct = x => Math.round(x*1000)/10;
function letterGrade(p){ return p>=90?"A":p>=80?"B":p>=70?"C":p>=60?"D":"F"; }
function fmtTime(s){ s=Math.max(0,Math.round(s)); const m=Math.floor(s/60), r=s%60; return m+":"+String(r).padStart(2,"0"); }
function sourcesOf(q){ return q.sources || (q.source ? [q.source] : []); }
const PART = { a:"part_a", b:"part_b" };
function finalItems(r){
  const items = (r.results && r.results.items) || [];
  const g = (r.grading && r.grading.questions) || {};
  return items.map(it => {
    const rev = it.needs_review ? g[it.id] : null;
    const score = it.needs_review ? (rev ? Number(rev.score)||0 : null) : (Number(it.score)||0);
    return {...it, score, feedback: rev && rev.feedback};
  });
}
function isComplete(r){ return !!r.results && finalItems(r).every(i => i.score!==null); }
function totals(r){
  const qs = Object.fromEntries(r.quiz.questions.map(q=>[q.id,q]));
  let earned=0, possible=0;
  for (const it of finalItems(r)){ const p = Number((qs[it.id]||{}).points||1); possible+=p; earned+=(it.score||0)*p; }
  return { earned, possible, percent: possible ? pct(earned/possible) : 0 };
}

/* ---------- grading in the page ---------- */
function grade(q, r){
  if (q.type!=="ordering" && isBlank(r)) return {score:0};
  const frac = arr => arr.filter(Boolean).length / arr.length;
  switch(q.type){
    case "mc": case "true_false": return {score: r===q.answer ? 1 : 0};
    case "multi_select": return {score: sameSet(r, q.answer) ? 1 : 0};
    case "fill_blank": {
      const ok = q.answers.map((acc,i)=>acc.some(a=>norm(a)===norm((r||[])[i])));
      if (ok.every(Boolean)) return {score:1};
      if (q.strict) return {score: frac(ok)};
      return {score:null, needs_review:true};          // Claude checks spelling slips and synonyms
    }
    case "inline_choice": return {score: frac(q.blanks.map((b,i)=>(r||[])[i]===b.answer))};
    case "matching": return {score: frac(q.answer.map((a,i)=>(r||[])[i]===a))};
    case "label_diagram": return {score: frac(q.answer.map((a,i)=>(r||[])[i]===a))};
    case "classify": return {score: frac(q.items.map((it,i)=>(r||[])[i]===it.category))};
    case "ordering": { const order = r || shuffled(q.items.length, q.id); return {score: frac(order.map((v,i)=>v===i))}; }
    case "numeric": { const x=parseNum(r); return {score: x!==null && Math.abs(x-q.answer) <= (q.tolerance||0)+1e-9 ? 1 : 0}; }
    case "short_answer": return {score:null, needs_review:true};
    case "two_part": {
      const a=(r||{}).a, b=(r||{}).b, ba=q.part_b.answer;
      const aOk = a===q.part_a.answer, bOk = Array.isArray(ba) ? sameSet(b, ba) : b===ba;
      return {score: aOk && bOk ? 1 : 0, parts:{a:aOk, b:bOk}};
    }
  }
  return {score:0};
}

/* ---------- answer text (for review, print, export) ---------- */
function choiceText(ch, i){ return i==null || ch[i]==null ? "—" : L[i]+". "+ch[i]; }
function answerText(q){
  switch(q.type){
    case "mc": return choiceText(q.choices, q.answer);
    case "multi_select": return q.answer.map(i=>choiceText(q.choices,i));
    case "true_false": return q.answer ? "True" : "False";
    case "fill_blank": return q.answers.map(a=>a[0]).join("  ·  ");
    case "inline_choice": return q.blanks.map(b=>b.options[b.answer]).join("  ·  ");
    case "matching": return q.left.map((l,i)=>l+"  →  "+q.right[q.answer[i]]);
    case "label_diagram": return q.answer.map((a,i)=>(i+1)+"  →  "+q.labels[a]);
    case "classify": return q.categories.map((c,ci)=>c+": "+q.items.filter(it=>it.category===ci).map(it=>it.text).join(", "));
    case "ordering": return q.items.map((t,i)=>(i+1)+". "+t);
    case "numeric": return q.answer+(q.unit?" "+q.unit:"")+(q.tolerance?" (± "+q.tolerance+")":"");
    case "short_answer": return q.model_answer;
    case "two_part": { const b=q.part_b.answer;
      return ["Part A: "+choiceText(q.part_a.choices,q.part_a.answer),
              "Part B: "+(Array.isArray(b)? b.map(i=>choiceText(q.part_b.choices,i)).join("; ") : choiceText(q.part_b.choices,b))]; }
  }
  return "";
}
function responseText(q, r){
  if (q.type!=="ordering" && isBlank(r)) return "(no answer)";
  switch(q.type){
    case "mc": return choiceText(q.choices, r);
    case "multi_select": return r.map(i=>choiceText(q.choices,i));
    case "true_false": return r ? "True" : "False";
    case "fill_blank": return r.map(x=>x||"(blank)").join("  ·  ");
    case "inline_choice": return q.blanks.map((b,i)=>r[i]==null?"(blank)":b.options[r[i]]).join("  ·  ");
    case "matching": return q.left.map((l,i)=>l+"  →  "+(r[i]==null?"(blank)":q.right[r[i]]));
    case "label_diagram": return q.markers.map((m,i)=>(i+1)+"  →  "+(r[i]==null?"(blank)":q.labels[r[i]]));
    case "classify": return q.items.map((it,i)=>it.text+"  →  "+(r[i]==null?"(blank)":q.categories[r[i]]));
    case "ordering": return (r||shuffled(q.items.length,q.id)).map((v,i)=>(i+1)+". "+q.items[v]);
    case "numeric": return String(r)+(q.unit && !/[a-z]/i.test(String(r)) ? " "+q.unit : "");
    case "short_answer": return r;
    case "two_part": { const b=(r||{}).b;
      return ["Part A: "+choiceText(q.part_a.choices,(r||{}).a),
              "Part B: "+(Array.isArray(b)? (b.length? b.map(i=>choiceText(q.part_b.choices,i)).join("; "):"—") : choiceText(q.part_b.choices,b))]; }
  }
  return String(r);
}
function asText(v){ return Array.isArray(v) ? v.join("\n") : String(v??""); }
function typeLabel(q){ return ({mc:"Multiple choice",multi_select:"Select all that apply",true_false:"True or false",
  fill_blank:"Fill in the blank",inline_choice:"Choose the word",matching:"Matching",ordering:"Put in order",
  classify:"Sort into groups",label_diagram:"Label the diagram",numeric:"Number answer",short_answer:"Short answer",two_part:"Two-part"})[q.type]||q.type; }

function verdictOf(score){ return score>=0.999 ? "good" : score>0 ? "part" : "bad"; }
function whyMissed(q, it){
  const out=[]; const r=it.response;
  if (it.feedback) out.push(it.feedback);
  if (q.type==="mc" && q.rationales && r!=null && r!==q.answer && q.rationales[r]) out.push("Why "+L[r]+" is not right: "+q.rationales[r]);
  if (q.type==="multi_select" && q.rationales && Array.isArray(r)){
    for (const i of r) if (!q.answer.includes(i) && q.rationales[i]) out.push("Why "+L[i]+" doesn't belong: "+q.rationales[i]);
    const missed=q.answer.filter(i=>!r.includes(i)); if (missed.length) out.push("You missed: "+missed.map(i=>L[i]).join(", ")+".");
  }
  if (q.type==="two_part" && it.parts){
    if (!it.parts.a){ const ra=q.part_a.rationales; out.push("Part A was not right."+(ra && r && r.a!=null && ra[r.a] ? " "+ra[r.a] : "")); }
    if (!it.parts.b) out.push("Part B was not right. On this kind of question, both parts have to be right to earn the point.");
  }
  if (q.type==="true_false" && q.correction && r!=null && r!==q.answer) out.push(q.correction);
  if (q.type==="numeric" && parseNum(r)===null && !isBlank(r)) out.push("Your answer couldn't be read as a number.");
  return out;
}
/* Confidence: "sure" | "unsure" | "guess" (optional, per question).
   knew = right and sure; lucky = right but guessing/unsure; confident_miss = wrong but sure
   (a misconception, the most important miss to fix); gap = wrong and knew it was shaky. */
function confidenceBucket(score, conf){
  if (!conf || score==null) return null;
  const right = score >= 0.999;
  if (right) return conf==="sure" ? "knew" : "lucky";
  return conf==="sure" ? "confident_miss" : "gap";
}
const BUCKET_LABEL = { knew:"Knew it", lucky:"Got lucky", confident_miss:"Sure, but wrong", gap:"Knew it was shaky" };
function isWeak(it){ return it.score < 0.999 || it.confidence === "guess"; }
function suggestCount(r){
  const items=finalItems(r); const missed=items.filter(isWeak).length; const right=items.length-missed;
  return Math.max(5, Math.min(200, missed*2 + Math.ceil(right*0.25)));
}
function csvCell(v){ v=asText(v); return /[",\n]/.test(v) ? '"'+v.replace(/"/g,'""')+'"' : v; }

/* ---------- mastery and spaced review ----------
   Each concept climbs a box (1-5) for every *day* it's answered right without guessing,
   and drops to box 0 (due right away) on a miss. Box n comes back for review BOX_DAYS[n]
   days after the last attempt. Topic level: box 1 = 40%, each box after +15%, so right on
   three different days (box 3) reads 70% = "Ready". Mirrored in scripts/progress.py; tests/mastery_vectors.json keeps them equal. */
const BOX_DAYS = [0, 1, 2, 4, 7, 14];
const DAY = 86400000;
function boxLevel(b){ return b <= 0 ? 0 : 40 + 15 * (b - 1); }
function roundTime(r){ return Date.parse((r.results && (r.results.submitted_at || r.results.received_at)) || 0) || 0; }
function conceptAttempts(roundList){
  const out = {};
  for (const r of roundList){
    if (!r || !r.quiz || !isComplete(r)) continue;
    const t = roundTime(r);
    const qs = Object.fromEntries(r.quiz.questions.map(q=>[q.id,q]));
    for (const it of finalItems(r)){
      const q = qs[it.id]; if (!q || !q.concept) continue;
      const c = out[q.concept] || (out[q.concept] = { concept:q.concept, topic:q.topic||"", attempts:[] });
      c.attempts.push({ t, ok: it.score >= 0.999 && it.confidence !== "guess" });
    }
  }
  return out;
}
function mastery(roundList, now){
  now = now == null ? Date.now() : now;
  const concepts = Object.values(conceptAttempts(roundList)).map(c => {
    c.attempts.sort((a,b)=>a.t-b.t);
    let box = 0, last = 0, promoDay = null;
    for (const a of c.attempts){
      const day = Math.floor(a.t / DAY);
      if (!a.ok) box = 0;
      else if (day !== promoDay){ box = Math.min(5, box + 1); promoDay = day; }
      last = a.t;
    }
    const due = last + BOX_DAYS[box] * DAY;
    return { concept:c.concept, topic:c.topic, box, last, due, isDue: due <= now, attempts:c.attempts.length };
  });
  const byTopic = {};
  for (const c of concepts) (byTopic[c.topic] = byTopic[c.topic] || []).push(c);
  const topics = Object.entries(byTopic).map(([topic, cs]) => {
    const level = Math.round(cs.reduce((s,c)=>s+boxLevel(c.box),0) / cs.length);
    return { topic, level, label: level>=70 ? "Ready" : level>=40 ? "Getting there" : "Needs work", concepts: cs.length };
  }).sort((a,b)=>a.level-b.level);
  return { concepts, topics, due: concepts.filter(c=>c.isDue).sort((a,b)=>a.box-b.box || a.due-b.due) };
}

const TP = { L, seeded, shuffled, norm, isBlank, sameSet, parseNum, pct, letterGrade, fmtTime, sourcesOf,
  finalItems, isComplete, totals, grade, choiceText, answerText, responseText, asText, typeLabel,
  verdictOf, whyMissed, suggestCount, csvCell, confidenceBucket, BUCKET_LABEL, isWeak, BOX_DAYS, mastery };
if (typeof window !== "undefined") window.TP = TP;
if (typeof module !== "undefined" && module.exports) module.exports = TP;
