// frontend/src/main.jsx
import React, { useEffect, useRef, useState, useMemo } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Link, useNavigate } from "react-router-dom";
import { FaDumbbell, FaRunning } from "react-icons/fa";
import { GiLotus, GiMuscleUp } from "react-icons/gi";
import ShowcaseDashboard from "./components/ShowcaseDashboard";
import "./styles.css";

/* ------------------------------------------------
   UI Styles (enhanced) – light, readable, minimal
-------------------------------------------------*/
function injectCSS(css) {
  const style = document.createElement("style");
  style.setAttribute("data-ui-bump", "true");
  style.textContent = css;
  document.head.appendChild(style);
}

injectCSS(`
  :root{
    --bg:#f7f9fc; --panel:#fff; --panel-2:#f5f7fb; --text:#0f172a; --muted:#64748b;
    --brand:#2563eb; --brand-2:#3b82f6; --ring:72 85% 60%;
    --ok:#16a34a; --warn:#f59e0b; --danger:#ef4444;
    --radius:16px; --shadow:0 10px 30px rgba(15,23,42,.08), 0 2px 8px rgba(15,23,42,.05);
    --glass:blur(10px) saturate(120%); --border:1px solid rgba(15,23,42,.06);
  }
  @media (prefers-color-scheme: dark){
    :root{ --bg:#0b1220; --panel:#0f172a; --panel-2:#0c1426; --text:#e5e7eb; --muted:#94a3b8;
           --brand:#60a5fa; --brand-2:#93c5fd; --shadow:0 10px 30px rgba(0,0,0,.45), 0 2px 8px rgba(0,0,0,.35);
           --border:1px solid rgba(255,255,255,.06); }
  }

  body{ background: radial-gradient(1200px 800px at 10% -10%, rgba(37,99,235,.08), transparent 40%), var(--bg); color:var(--text); }
  .container{ max-width:1120px; margin:0 auto; padding:22px; }
  .hero h1{ letter-spacing:.2px; font-weight:800; }
  .dim{ color:var(--muted); } .help{ color:var(--muted); font-size:.95rem; }

  .grid-3{ display:grid; grid-template-columns:repeat(auto-fit,minmax(340px,1fr)); gap:22px; }
  @media(min-width:1280px){ .grid-3{ grid-template-columns:repeat(auto-fit,minmax(380px,1fr)); gap:26px; } }
  .grid-2{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:22px; }
  @media(max-width:900px){ .grid-2{ grid-template-columns:1fr; } }
  .form-grid-3{ display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }
  @media(max-width:960px){ .form-grid-3{ grid-template-columns:1fr; } }

  .card{
    background: linear-gradient(180deg, rgba(255,255,255,.85), rgba(255,255,255,.75)) var(--panel);
    backdrop-filter: var(--glass);
    border-radius: var(--radius);
    border: var(--border);
    box-shadow: var(--shadow);
    padding: 18px 18px 16px;
  }
  @media (prefers-color-scheme: dark){
    .card{ background: linear-gradient(180deg, rgba(15,23,42,.75), rgba(15,23,42,.6)); }
  }
  .card-title{ font-size:1.125rem; font-weight:800; letter-spacing:.2px; }

  .plan-tile{
    background: var(--panel-2); border: var(--border);
    border-radius: calc(var(--radius) - 4px); padding: 18px;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.35);
    transition: transform .15s ease, box-shadow .15s ease;
  }
  .plan-tile:hover{ transform: translateY(-2px); box-shadow: var(--shadow); }
  .plan-tile .title{ font-size:1.06rem; font-weight:800; }
  .plan-tile .meta{ color: var(--muted); }
  .plan-tile .hr{ height:1px; background: linear-gradient(90deg, transparent, rgba(15,23,42,.08), transparent); margin:12px 0; }
  @media(prefers-color-scheme:dark){ .plan-tile .hr{ background: linear-gradient(90deg, transparent, rgba(255,255,255,.08), transparent); } }

  .btn{ border-radius:12px; border:var(--border); background:var(--panel);
        padding:10px 14px; font-weight:700; transition: transform .08s, box-shadow .2s, background .2s;
        box-shadow:0 2px 0 rgba(15,23,42,.08); cursor:pointer; user-select:none; }
  .btn:hover{ transform: translateY(-1px); box-shadow: var(--shadow); }
  .btn:active{ transform: translateY(0); }
  .btn.primary{ background: linear-gradient(180deg, var(--brand-2), var(--brand)); color:#fff; border:none; }
  .btn.ghost{ background: transparent; } .btn.danger{ background: linear-gradient(180deg, #fb7185, #ef4444); color:#fff; border:none; }
  .btn.small{ padding:8px 12px; font-size:.95rem; }

  .badge, .chip{ display:inline-flex; align-items:center; gap:6px; padding:6px 10px; border-radius:999px; border:var(--border); background:var(--panel-2); }
  .badge--exercise{ background: rgba(37,99,235,.1); border:1px solid rgba(37,99,235,.18); }
  @media (prefers-color-scheme: dark){
    .badge--exercise{ background: rgba(96,165,250,.12); border-color: rgba(147,197,253,.25); }
  }

  input, select, textarea{
    width:100%; background:var(--panel-2); color:var(--text); border-radius:12px; border:var(--border); padding:10px 12px;
    transition: box-shadow .2s, border-color .2s, background .2s; outline:none;
  }
  input:focus, select:focus, textarea:focus{
    box-shadow: 0 0 0 4px hsla(var(--ring)/.25), var(--shadow); border-color: hsl(var(--ring)); background: var(--panel);
  }
  textarea{ resize:vertical; }

  .slider-row{ display:grid; grid-template-columns:1fr auto; gap:10px; align-items:center; }
  input[type="range"]{ -webkit-appearance:none; appearance:none; height:6px; border-radius:999px; background:linear-gradient(90deg, var(--brand), rgba(37,99,235,.25)); outline:none; }
  input[type="range"]::-webkit-slider-thumb{ -webkit-appearance:none; width:18px; height:18px; border-radius:999px; background:#fff; border:2px solid var(--brand); box-shadow: var(--shadow); }
  .value-badge{ min-width:72px; text-align:right; font-weight:800; color:var(--muted); }

  .segmented{ display:flex; gap:8px; padding:6px; background:var(--panel-2); border-radius:14px; border:var(--border); flex-wrap:wrap; }
  .segmented button{ border:var(--border); background:var(--panel); padding:8px 12px; border-radius:10px; cursor:pointer; font-weight:700; transition: background .15s, box-shadow .15s, transform .05s; }
  .segmented button.active{ background:linear-gradient(180deg, rgba(37,99,235,.12), rgba(37,99,235,.06)); box-shadow: inset 0 0 0 2px rgba(37,99,235,.25), 0 3px 10px rgba(37,99,235,.15); transform: translateY(-1px); }
  .segmented button:focus{ outline:2px solid hsl(var(--ring)); outline-offset:2px; }

  .chips{ display:flex; gap:8px; flex-wrap:wrap; }
  .chip-toggle{ border:var(--border); padding:8px 12px; border-radius:999px; cursor:pointer; user-select:none; background:var(--panel); transition: background .15s, box-shadow .15s, transform .05s; }
  .chip-toggle.active{ background:var(--brand); color:#fff; border-color:transparent; box-shadow:0 6px 18px rgba(37,99,235,.25); transform: translateY(-1px); }

  .switch{ position:relative; width:52px; height:30px; background:rgba(100,116,139,.25); border-radius:999px; cursor:pointer; transition:.2s; border:var(--border); }
  .switch.on{ background:rgba(34,197,94,.85); }
  .switch .knob{ position:absolute; top:3px; left:3px; width:24px; height:24px; background:var(--panel); border-radius:999px; transition:.2s; box-shadow:var(--shadow); }
  .switch.on .knob{ left:25px; }

  .header-actions{ display:flex; gap:10px; align-items:center; margin-left:auto; }
  .meal-calendar{ display:grid; grid-template-columns: repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin-top:12px; }

  .row{ display:flex; justify-content:space-between; gap:12px; }
  .label{ color:var(--muted); }
  .mt-8{ margin-top:8px; } .mt-12{ margin-top:12px; } .mt-16{ margin-top:16px; } .mb-8{ margin-bottom:8px; }

  *{ scrollbar-width:thin; scrollbar-color: rgba(100,116,139,.4) transparent; }
  *::-webkit-scrollbar{ height:10px; width:10px; }
  *::-webkit-scrollbar-thumb{ background: rgba(100,116,139,.35); border-radius:999px; }

  .drop{ border:2px dashed rgba(15,23,42,.15); border-radius:14px; padding:16px; background:var(--panel-2); text-align:center; }
  .result-area{ background:#0b1220; color:#e5e7eb; border-radius:12px; padding:12px; overflow:auto; max-height:360px; font-family: ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12.5px; }
  @media (prefers-color-scheme: light){ .result-area{ background:#0f172a; color:#eef2ff; } }

  /* ---------- TABS ---------- */
  .tabs{ margin-top:16px; }
  .tabbar{
    display:flex; gap:10px; flex-wrap:wrap;
    background:var(--panel-2); border:var(--border); border-radius:14px; padding:6px;
  }
  .tabbar__btn{
    appearance:none; border:var(--border); background:var(--panel);
    padding:10px 14px; border-radius:12px; font-weight:800; cursor:pointer;
    transition: background .15s, box-shadow .15s, transform .05s;
  }
  .tabbar__btn.active{
    background:linear-gradient(180deg, rgba(37,99,235,.12), rgba(37,99,235,.06));
    box-shadow: inset 0 0 0 2px rgba(37,99,235,.25), 0 6px 18px rgba(37,99,235,.12);
    transform: translateY(-1px);
  }
  .tabpane{ margin-top:14px; }

  /* Panel group spacing inside Plan tab */
  .stack-lg{ display:grid; gap:16px; }

  /* ---------- YouTube embed ---------- */
  .yt-wrap{
    position: relative;
    width: 100%;
    padding-top: 56.25%; /* 16:9 */
    border-radius: 14px;
    overflow: hidden;
    background: #000;
    box-shadow: var(--shadow);
    border: var(--border);
  }
  .yt-wrap iframe{
    position: absolute; inset: 0;
    width: 100%; height: 100%;
    border: 0;
  }
`);

/* ------------------------------------------------
   Constants & Helpers
-------------------------------------------------*/
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
const cls = (...a) => a.filter(Boolean).join(" ");
const orderDays = ["mon","tue","wed","thu","fri","sat","sun"];

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const capitalize = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const three = (s) => s.trim().toLowerCase().slice(0, 3);
const day3ToNice = { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" };

const toNiceDaysString = (arr) =>
  Array.isArray(arr) && arr.length
    ? arr.map((d) => day3ToNice[d] || day3ToNice[three(d)]).filter(Boolean).join(", ")
    : "Mon, Wed, Fri";

const toDay3Array = (str) => {
  if (!str) return ["mon", "wed", "fri"];
  const tokens = str.split(/[,\s]+/).filter(Boolean);
  const out = [];
  for (const t of tokens) {
    const key = three(t);
    if (day3ToNice[key]) {
      if (!out.includes(key)) out.push(key);
    }
  }
  return out.length ? out : ["mon", "wed", "fri"];
};

const _slug = (s) => (s || "").toLowerCase().replace(/[^a-z]/g, "");
const findExercise = (card, needleSlug) =>
  (Array.isArray(card?.exercises) ? card.exercises : []).find((e) => _slug(e?.name).includes(needleSlug));

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  if (!res.ok) throw new Error(`${url} → ${res.status}`);
  return res.json();
}

/* ------------------------------------------------
   YouTube utilities + embed
-------------------------------------------------*/
function extractYouTubeId(input) {
  if (!input) return null;
  const s = String(input).trim();
  try {
    const u = new URL(s);
    const host = u.hostname.replace(/^www\./, "");
    if (host === "youtu.be") return u.pathname.slice(1);
    if (host.endsWith("youtube.com")) {
      if (u.pathname.startsWith("/shorts/")) return u.pathname.split("/")[2];
      if (u.pathname.startsWith("/embed/")) return u.pathname.split("/")[2];
      if (u.pathname === "/watch") return u.searchParams.get("v");
    }
  } catch {}
  const m = s.match(/(?:v=|\/shorts\/|youtu\.be\/|\/embed\/)([A-Za-z0-9_-]{6,12})/);
  return m ? m[1] : null;
}

function YouTubeEmbed({ url, id, autoplay = 0 }) {
  const vid = id || extractYouTubeId(url);
  if (!vid) return null;
  const src = `https://www.youtube-nocookie.com/embed/${vid}?rel=0&modestbranding=1&autoplay=${autoplay}&playsinline=1`;
  return (
    <div className="yt-wrap" role="region" aria-label="YouTube video">
      <iframe
        src={src}
        title="YouTube video player"
        loading="lazy"
        allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
        allowFullScreen
        referrerPolicy="strict-origin-when-cross-origin"
      />
    </div>
  );
}

/* ------------------------------------------------
   Dropdown option helpers
-------------------------------------------------*/
const APPARATUS_OPTIONS = {
  gymnastics: ["floor", "vault", "beam", "uneven_bars", "rings", "pommel_horse", "parallel_bars"],
  diving: ["springboard_1m", "springboard_3m", "platform_10m"],
  figure_skating: ["short_program", "free_skate", "pairs", "ice_dance"],
  taekwondo: ["forms", "sparring"],
  athletics: ["sprint_100m", "sprint_200m", "long_jump", "high_jump", "hurdles"],
  other: ["general", "custom"]
};

const SKILLS_BY_APPARATUS = {
  floor: ["back handspring", "front tuck", "double layout", "triple twist", "routine consistency"],
  vault: ["yurchenko", "handspring", "tsukahara", "landing stability"],
  beam: ["back walkover", "aerial", "connection", "dismount", "balance holds"],
  uneven_bars: ["giant swing", "pak salto", "tkatchev", "stalder", "dismount"],
  rings: ["iron cross", "maltese", "inverted cross", "swing to handstand"],
  pommel_horse: ["circles", "flairs", "busnari", "travel", "dismount"],
  parallel_bars: ["peach", "diamidov", "stutz", "double back dismount"],
  springboard_1m: ["forward 2½", "inward 1½", "twist entry"],
  springboard_3m: ["forward 3½", "reverse 2½", "twister"],
  platform_10m: ["armstand back 2½", "back 3½", "rip entry"],
  short_program: ["3Lz", "3A", "step sequence"],
  free_skate: ["quad toe", "combo jumps", "choreo sequence"],
  pairs: ["throw jumps", "lifts", "death spiral"],
  ice_dance: ["twizzles", "pattern dance", "lifts"],
  forms: ["poomsae accuracy", "tempo control"],
  sparring: ["counter-kick", "cut-kick", "ring control"],
  sprint_100m: ["start reaction", "drive phase"],
  sprint_200m: ["bend technique", "speed endurance"],
  long_jump: ["run-up rhythm", "takeoff mechanics"],
  high_jump: ["fosbury approach", "bar clearance"],
  hurdles: ["lead leg", "trail leg", "stride pattern"],
  general: ["mobility", "strength", "conditioning"],
  custom: ["custom focus"]
};

function focusOptionsFor(apparatusValue) {
  const key = (apparatusValue || "").toLowerCase();
  return SKILLS_BY_APPARATUS[key] || [
    "back handspring",
    "connection",
    "dismount",
    "routine consistency"
  ];
}

/* ------------------------------------------------
   Voice Parsers + Web Speech hooks
-------------------------------------------------*/
const parseName = (t) => {
  const m = t.match(/(?:my name is|name is|it's|i am|i'm)\s+([a-zA-Z]+)/);
  return m ? capitalize(m[1]) : capitalize(t.trim().split(/\s+/)[0] || "");
};
const parseNumber = (t) => {
  const m = t.match(/(\d{1,3})/);
  return m ? +m[1] : null;
};
const parseStyle = (t) => {
  if (/\bhiit\b/.test(t)) return "hiit";
  if (/\bcardio\b/.test(t)) return "cardio";
  if (/\byoga\b/.test(t)) return "yoga";
  if (/\bstrength|weights?|resistance\b/.test(t)) return "strength";
  return null;
};
const parseGender = (t) => {
  const s = (t || "").toLowerCase();
  if (/\b(female|woman|girl)\b/.test(s)) return "female";
  if (/\b(male|man|boy)\b/.test(s)) return "male";
  if (/\b(non.?binary|nonbinary)\b/.test(s)) return "nonbinary";
  if (/\b(unspecified|skip|rather not say)\b/.test(s)) return "unspecified";
  return null;
};
const parseFitness = (t) => {
  const s = (t || "").toLowerCase();
  if (/\bbeginner|new\b/.test(s)) return "beginner";
  if (/\b(intermediate|average|okay)\b/.test(s)) return "intermediate";
  if (/\b(advanced|expert|pro)\b/.test(s)) return "expert";
  return null;
};
const parseGoal = (t) => {
  const s = (t || "").toLowerCase().trim();
  if (/\b(?:lose|loose)\s*weight\b|\b(?:fat\s*loss|cut|cutting)\b/.test(s)) return "lose_weight";
  if (/\b(?:get\s*)?fit\b|\boverall\s*fitness\b|\bhealth\b|\btone\s*up\b/.test(s)) return "get_fit";
  if (/\b(?:gain|build)(?:\s*lean)?\s*muscle\b|\bhypertrophy\b|\bbulk(?:ing)?\b|\b(?:get\s*)?strong(?:er)?\b|\bstrength\b/.test(s)) return "gain_muscle";
  if (/\bflex(?:ible|ibility)\b|\bmobility\b|\bmore\s*flexible\b/.test(s)) return "more_flexible";
  return null;
};
const parseDays = (t) => {
  const text = (t || "").toLowerCase();
  if (/\b(keep(?:\s*it)?|same|no\s*change)\b/.test(text)) return "__KEEP__";
  const picked = [];
  const push = (lab) => !picked.includes(lab) && picked.push(lab);
  if (/\b(monday|mon)\b/.test(text)) push("Mon");
  if (/\b(tuesday|tue|tues)\b/.test(text)) push("Tue");
  if (/\b(wednesday|wed|weds)\b/.test(text)) push("Wed");
  if (/\b(thursday|thu|thur|thurs)\b/.test(text)) push("Thu");
  if (/\b(friday|fri)\b/.test(text)) push("Fri");
  if (/\b(saturday|sat)\b/.test(text)) push("Sat");
  if (/\b(sunday|sun)\b/.test(text)) push("Sun");
  if (picked.length) return picked.join(", ");
  const map = { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" };
  const tokens = text.split(/[,\s]+/).filter(Boolean).map((s) => s.slice(0, 3));
  const mapped = [];
  for (const tok of tokens) { const m = map[tok]; if (m && !mapped.includes(m)) mapped.push(m); }
  return mapped.length ? mapped.join(", ") : null;
};
const parseTimeOfDay = (t) => {
  if (/\bmorning\b/.test(t)) return "morning";
  if (/\b(afternoon|midday)\b/.test(t)) return "afternoon";
  if (/\b(evening|night)\b/.test(t)) return "evening";
  return null;
};

function useTTS() {
  const [supported, setSupported] = useState(false);
  useEffect(() => setSupported("speechSynthesis" in window), []);
  function speak(text, { onend } = {}) {
    if (!supported) return;
    try {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "en-US"; u.rate = 1; u.pitch = 1;
      u.onend = () => onend && onend();
      window.speechSynthesis.speak(u);
    } catch {}
  }
  function cancel(){ try{ window.speechSynthesis.cancel(); }catch{} }
  return { supported, speak, cancel };
}
function useSTT(onFinal) {
  const recRef = useRef(null);
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  useEffect(() => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return;
    const rec = new SR(); rec.lang = "en-US"; rec.interimResults = true; rec.continuous = false;
    rec.onresult = (e) => {
      let finalText = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalText += t + " "; else setInterim(t);
      }
      if (finalText.trim()) { setInterim(""); onFinal(finalText.toLowerCase()); }
    };
    rec.onend = () => setListening(false); rec.onerror = () => setListening(false);
    recRef.current = rec; setSupported(true);
  }, [onFinal]);
  const start = () => { if(!recRef.current) return; try{ recRef.current.start(); setListening(true);}catch{} };
  const stop  = () => { if(!recRef.current) return; try{ recRef.current.stop(); }catch{} setListening(false); };
  return { supported, listening, interim, start, stop };
}
function useVoiceWizard(initialForm, onApply) {
  const steps = useRef([
    { key: "name",  question: "What is your name?", parse: (t)=>parseName(t), confirm:(v)=>`Got it. Hello ${v}.` },
    { key: "gender",question: "What is your gender? female, male, or nonbinary?", parse: parseGender, confirm:(v)=>`Gender set to ${v}.` },
    { key: "age",   question: "How old are you?", parse:(t)=>clamp(parseNumber(t)??0,10,90), confirm:(v)=>`Age set to ${v} years.` },
    { key: "height",question: "What is your height in centimeters?", parse:(t)=>clamp(parseNumber(t)??0,120,230), confirm:(v)=>`Height set to ${v} centimeters.` },
    { key: "weight",question: "What is your weight in kilograms?", parse:(t)=>clamp(parseNumber(t)??0,30,250), confirm:(v)=>`Weight set to ${v} kilograms.` },
    { key: "goal",  question: "Main goal: lose weight, get fit, get stronger, gain muscle or be more flexible?", parse: parseGoal, confirm:(v)=>`Goal set to ${v.replace('_',' ')}.` },
    { key: "style", question: "Preferred style: cardio, H I I T, yoga, or strength?", parse: parseStyle, confirm:(v)=>`Preferred style set to ${v}.` },
    { key: "fitness_level",question: "Fitness level: beginner, intermediate, or expert?", parse: parseFitness, confirm:(v)=>`Fitness level set to ${v}.` },
    { key: "days",  question: "Which days to train? You can say keep it.", parse: parseDays, confirm:(v)=>`Training days set to ${v}.` },
    { key: "tod",   question: "Time of day: morning, afternoon, or evening?", parse: parseTimeOfDay, confirm:(v)=>`Time of day set to ${v}.` },
    { key: "mins",  question: "How many minutes per session?", parse:(t)=>clamp(parseNumber(t)??0,10,120), confirm:(v)=>`Session length set to ${v} minutes.` },
  ]);
  const [form, setForm] = useState(initialForm);
  const [i, setI] = useState(0);
  const [active, setActive] = useState(false);
  const { supported: ttsOK, speak, cancel } = useTTS();
  const { supported: sttOK, listening, interim, start, stop } = useSTT(handleFinal);

  function handleFinal(text) {
    const step = steps.current[i];
    const parsed = step?.parse?.(text);
    if (parsed === null || parsed === undefined || parsed === "" || Number.isNaN(parsed)) {
      speak("Sorry, I didn't hear you clearly. Please say it again.", { onend: () => start() }); return;
    }
    if (step.key === "days" && parsed === "__KEEP__") {
      speak(`Keeping your current training days: ${form.days}.`, { onend: () => nextStep() }); return;
    }
    const newForm = { ...form, [step.key]: parsed };
    setForm(newForm); onApply(newForm);
    speak(step.confirm(parsed), { onend: () => nextStep() });
  }
  function nextStep() {
    const next = i + 1;
    if (next < steps.current.length) {
      setI(next);
      setTimeout(() => { const step = steps.current[next];
        speak(step.question, { onend: () => start() }); }, 250);
    } else { setActive(false); stop(); speak("All set. Review your details and press Save when you're ready."); }
  }
  function startWizard() {
    if (!ttsOK || !sttOK) return; setActive(true); setI(0); cancel();
    setTimeout(() =>
      speak("Okay, let's set up your profile. We will go one by one.", {
        onend: () => speak(steps.current[0].question, { onend: () => start() }),
      }), 200 );
  }
  function stopWizard(){ setActive(false); stop(); cancel(); }
  useEffect(()=>()=>{ stop(); cancel(); },[]);
  return { supported: ttsOK && sttOK, active, listening, interim, startWizard, stopWizard };
}

/* ================================================================
   HOME PAGE
================================================================ */
function Home() {
  const navigate = useNavigate();
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loadingProfile, setLoadingProfile] = useState(true);

  const [form, setForm] = useState({
    name: "Athlete",
    gender: "unspecified",
    age: 30,
    height: 175,
    weight: 75,
    goal: "get_fit",
    style: "strength",
    fitness_level: "beginner",
    days: "Mon, Wed, Fri",
    tod: "evening",
    mins: 30,
    sport: "gymnastics",
    apparatus: "floor",
    focus_skill: "",
    focus_phase: "full_routine",
    hero_feature: "posture_correction",
    primary_kpi: "execution",
    target_value: 0,
    code_of_points_year: 2022,
    injury_history_text: "",
    risk_tolerance: "medium",
    camera_fps: 60,
    camera_resolution: "1080p",
    feedback_mode: "both",
    consent_data_use: false,
  });

  const apparatusOptions = useMemo(() => (APPARATUS_OPTIONS[form.sport] || APPARATUS_OPTIONS.other), [form.sport]);
  const skillOptions = useMemo(() => focusOptionsFor(form.apparatus), [form.apparatus]);

  useEffect(() => {
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/api/profile`);
        const p = await res.json();
        const injuryObj = p.injury_history_json && typeof p.injury_history_json === "object" ? p.injury_history_json : null;
        const next = {
          name: p.name ?? "Athlete",
          gender: p.gender ?? "unspecified",
          age: p.age ?? 30,
          height: p.height_cm ?? 175,
          weight: p.weight_kg ?? 75,
          goal: p.goal ?? "get_fit",
          style: p.preferred_style ?? "strength",
          fitness_level: p.fitness_level ?? "beginner",
          days: toNiceDaysString(p?.schedule?.days),
          tod: p?.schedule?.time_of_day ?? "evening",
          mins: Number(p?.schedule?.session_minutes ?? 30),
          sport: p.sport ?? "gymnastics",
          apparatus: p.discipline_or_apparatus ?? "floor",
          focus_skill: p.focus_skill ?? "",
          focus_phase: p.focus_phase ?? "full_routine",
          hero_feature: p.hero_feature ?? "posture_correction",
          primary_kpi: p.primary_kpi ?? "execution",
          target_value: Number(p.target_value ?? 0),
          code_of_points_year: Number(p.code_of_points_year ?? 2022),
          injury_history_text: injuryObj ? JSON.stringify(injuryObj) : "",
          risk_tolerance: p.risk_tolerance ?? "medium",
          camera_fps: Number(p.camera_fps ?? 60),
          camera_resolution: p.camera_resolution ?? "1080p",
          feedback_mode: p.feedback_mode ?? "both",
          consent_data_use: Boolean(p.consent_data_use ?? false),
        };
        setForm(next);
      } catch {} finally { setLoadingProfile(false); }
    })();
  }, []);

  const { supported: voiceOK, active: voiceActive, listening, interim, startWizard, stopWizard } =
    useVoiceWizard(form, (f) => setForm(f));

  function safeInjuryJSON(text) {
    if (!text || !text.trim()) return {};
    try { const obj = JSON.parse(text); return obj && typeof obj === "object" ? obj : { notes: String(text) }; }
    catch { return { notes: String(text) }; }
  }

  useEffect(() => {
    if (!apparatusOptions.includes(form.apparatus)) {
      setForm((prev) => ({ ...prev, apparatus: apparatusOptions[0] || "general", focus_skill: "" }));
    }
  }, [form.sport]); // eslint-disable-line

  useEffect(() => {
    if (form.focus_skill && !skillOptions.includes(form.focus_skill)) {
      setForm((prev) => ({ ...prev, focus_skill: "" }));
    }
  }, [form.apparatus]); // eslint-disable-line

  async function saveProfile() {
    setSaving(true);
    try {
      const minutes = Number(form.mins);
      const payload = {
        name: form.name,
        gender: form.gender,
        age: Number(form.age),
        height_cm: Number(form.height),
        weight_kg: Number(form.weight),
        goal: form.goal,
        preferred_style: form.style,
        fitness_level: form.fitness_level,
        schedule: { days: toDay3Array(form.days), time_of_day: form.tod, session_minutes: Number.isFinite(minutes) ? minutes : 30 },
        sport: form.sport,
        discipline_or_apparatus: form.apparatus,
        focus_skill: form.focus_skill,
        focus_phase: form.focus_phase,
        hero_feature: form.hero_feature,
        primary_kpi: form.primary_kpi,
        target_value: Number(form.target_value || 0),
        code_of_points_year: Number(form.code_of_points_year || 2022),
        injury_history_json: safeInjuryJSON(form.injury_history_text),
        risk_tolerance: form.risk_tolerance,
        camera_fps: Number(form.camera_fps || 60),
        camera_resolution: form.camera_resolution,
        feedback_mode: form.feedback_mode,
        consent_data_use: Boolean(form.consent_data_use),
      };
      const res = await fetch(`${API_BASE}/api/profile`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!res.ok) throw new Error(`Save failed: ${res.status}`);
      setSaved(true); navigate("/dashboard");
    } catch (e) { alert(e.message || "Failed to save profile."); }
    finally { setSaving(false); }
  }

  return (
    <div>
      <div className="container hero">
        <h1>Let’s build your plan ✨</h1>
        <p>Tap buttons and sliders below, or use voice onboarding.</p>

        <div className="card">
          <div className="card-title">Your basics</div>

          {loadingProfile ? (
            <div className="dim">Loading profile…</div>
          ) : (
            <>
              <div className="form-grid-3">
                <div style={{ gridColumn: "1 / span 2" }}>
                  <label>Name</label>
                  <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
                </div>

                <div>
                  <label>Gender</label>
                  <Segmented
                    value={form.gender}
                    onChange={(v) => setForm({ ...form, gender: v })}
                    options={[
                      { value: "unspecified", label: "Rather not say" },
                      { value: "female", label: "Female" },
                      { value: "male", label: "Male" },
                      { value: "nonbinary", label: "Non-binary" },
                    ]}
                  />
                </div>

                <div>
                  <label>Goal</label>
                  <Segmented
                    value={form.goal}
                    onChange={(v) => setForm({ ...form, goal: v })}
                    options={[
                      { value: "lose_weight", label: "Lose" },
                      { value: "get_fit", label: "Get fit" },
                      { value: "gain_muscle", label: "Muscle" },
                      { value: "get_stronger", label: "Stronger" },
                      { value: "more_flexible", label: "Flexible" },
                    ]}
                  />
                </div>

                <div style={{ gridColumn: "1 / -1" }}>
                  <label>Preferred style</label>
                  <Segmented
                    value={form.style}
                    onChange={(v) => setForm({ ...form, style: v })}
                    options={[
                      { value: "cardio", label: "Cardio", icon: <FaRunning /> },
                      { value: "hiit", label: "HIIT", icon: <GiMuscleUp /> },
                      { value: "yoga", label: "Yoga", icon: <GiLotus /> },
                      { value: "strength", label: "Strength", icon: <FaDumbbell /> },
                    ]}
                  />
                </div>

                <div>
                  <label>Fitness level</label>
                  <Segmented
                    value={form.fitness_level}
                    onChange={(v) => setForm({ ...form, fitness_level: v })}
                    options={[
                      { value: "beginner", label: "Beginner" },
                      { value: "intermediate", label: "Intermediate" },
                      { value: "expert", label: "Expert" },
                    ]}
                  />
                </div>

                <div>
                  <label>Time of day</label>
                  <Segmented
                    value={form.tod}
                    onChange={(v) => setForm({ ...form, tod: v })}
                    options={[
                      { value: "morning", label: "Morning" },
                      { value: "afternoon", label: "Afternoon" },
                      { value: "evening", label: "Evening" },
                    ]}
                  />
                </div>

                <div style={{ gridColumn: "1 / -1" }}>
                  <DayChips
                    valueStr={form.days}
                    onChange={(daysNice) => setForm({ ...form, days: daysNice })}
                  />
                </div>

                <SliderRow label="Age"    min={10}  max={90}  value={form.age}    onChange={(v)=>setForm({...form, age:v})} />
                <SliderRow label="Height" min={120} max={230} value={form.height} onChange={(v)=>setForm({...form, height:v})} suffix=" cm" />
                <SliderRow label="Weight" min={30}  max={250} value={form.weight} onChange={(v)=>setForm({...form, weight:v})} suffix=" kg" />
                <SliderRow label="Session length" min={10} max={120} value={form.mins} onChange={(v)=>setForm({...form, mins:v})} suffix=" min" />
              </div>

              <details className="settings" style={{ marginTop: 16 }}>
                <summary>Elite athlete settings</summary>
                <div className="form-grid-3" style={{ marginTop: 12 }}>
                  <div>
                    <label>Sport</label>
                    <Segmented
                      value={form.sport}
                      onChange={(v)=>setForm({...form, sport:v})}
                      options={[
                        { value:"gymnastics", label:"Gymnastics" },
                        { value:"diving", label:"Diving" },
                        { value:"figure_skating", label:"Skating" },
                        { value:"taekwondo", label:"Taekwondo" },
                        { value:"athletics", label:"Athletics" },
                        { value:"other", label:"Other" },
                      ]}
                    />
                  </div>

                  <div>
                    <label>Discipline / Apparatus</label>
                    <select
                      value={form.apparatus}
                      onChange={(e)=>setForm({...form, apparatus:e.target.value})}
                    >
                      {(apparatusOptions || []).map((opt) => (
                        <option key={opt} value={opt}>{opt.replaceAll("_"," ")}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label>Focus skill</label>
                    <select
                      value={form.focus_skill}
                      onChange={(e)=>setForm({...form, focus_skill:e.target.value})}
                    >
                      <option value="">Select skill</option>
                      {skillOptions.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label>Phase</label>
                    <Segmented
                      value={form.focus_phase}
                      onChange={(v)=>setForm({...form, focus_phase:v})}
                      options={[
                        { value:"approach", label:"Approach" },
                        { value:"takeoff", label:"Takeoff" },
                        { value:"flight", label:"Flight" },
                        { value:"landing", label:"Landing" },
                        { value:"full_routine", label:"Full" },
                      ]}
                    />
                  </div>

                  <div style={{ gridColumn:"1 / -1" }}>
                    <label>Injury history (JSON or free text)</label>
                    <textarea
                      rows={3}
                      placeholder='{"acl": "2019 recovery", "notes": "mild ankle sprain 2024"}'
                      value={form.injury_history_text}
                      onChange={(e)=>setForm({...form, injury_history_text:e.target.value})}
                    />
                  </div>

                  <div style={{ alignSelf:"end" }}>
                    <Switch
                      checked={form.consent_data_use}
                      onChange={(v)=>setForm({...form, consent_data_use:v})}
                      label="I consent to data use for training analytics"
                    />
                  </div>
                </div>
              </details>

              <div className="btn-row mt-16" style={{ alignItems: "center" }}>
                <button className={cls("btn","primary")} onClick={saveProfile} disabled={saving || loadingProfile}
                        style={{ opacity: saving ? .7 : 1 }}>
                  {saving ? "Saving…" : "Save profile"}
                </button>
                <span className={cls("chip", saved ? "" : "dim")}>{saved ? "Profile saved." : " "}</span>
              </div>
            </>
          )}
        </div>

        <div className="card mt-16">
          <div className="card-title">Voice onboarding</div>
          {!voiceOK ? (
            <div className="dim">Your browser does not support Web Speech. Use Chrome/Edge on desktop and allow the microphone.</div>
          ) : (
            <>
              <p className="mb-8">I’ll ask: <i>name → gender → age → height → weight → goal → style → fitness → days → time → minutes</i>.</p>
              <div className="btn-row">
                {!voiceActive ? (
                  <button className="btn primary" onClick={startWizard} disabled={loadingProfile}>🎙️ Start voice setup</button>
                ) : (
                  <button className="btn danger" onClick={stopWizard}>⏹ Stop</button>
                )}
                <span className="chip">{voiceActive ? (listening ? "Listening…" : "Speaking…") : "Idle"}</span>
              </div>
              {voiceActive && (
                <div className="help mt-8">
                  {listening ? `Say your answer…${interim ? ` (${interim})` : ""}` : "Listening paused while speaking…"}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ================================================================
   DASHBOARD – PROFILE + TABS (Plan • Assessment • Injury Risk • Coach)
================================================================ */
const iconForStyle = (style) => {
  switch ((style || "").toLowerCase()) {
    case "cardio": return <FaRunning />;
    case "hiit": return <GiMuscleUp />;
    case "yoga": return <GiLotus />;
    case "strength": return <FaDumbbell />;
    default: return <FaDumbbell />;
  }
};
const ExerciseBadge = ({ name }) => (
  <span className="badge badge--exercise"><FaDumbbell style={{ verticalAlign: "-10%" }} /> {name}</span>
);

function Segmented({ value, onChange, options }) {
  return (
    <div className="segmented">
      {options.map((opt) => (
        <button
          key={String(opt.value)}
          className={cls(value === opt.value && "active")}
          onClick={() => onChange(opt.value)}
          type="button"
          title={opt.title || opt.label}
          aria-pressed={value === opt.value}
        >
          {opt.icon ? <span style={{ marginRight: 6, verticalAlign: "-15%" }}>{opt.icon}</span> : null}
          {opt.label}
        </button>
      ))}
    </div>
  );
}
function SliderRow({ label, min, max, step = 1, value, onChange, suffix = "", toFixed = 0 }) {
  const show = useMemo(() => (value ?? min), [value, min]);
  return (
    <div>
      <label>{label}</label>
      <div className="slider-row">
        <input type="range" min={min} max={max} step={step} value={show}
          onChange={(e) => onChange(Number(e.target.value))} />
        <div className="value-badge">{Number(show).toFixed(toFixed)}{suffix}</div>
      </div>
    </div>
  );
}
function DayChips({ valueStr, onChange }) {
  const arr = useMemo(() => toDay3Array(valueStr), [valueStr]);
  const toggle = (d3) => {
    const set = new Set(arr);
    set.has(d3) ? set.delete(d3) : set.add(d3);
    const next = Array.from(set).sort((a, b) => orderDays.indexOf(a) - orderDays.indexOf(b));
    onChange(toNiceDaysString(next));
  };
  return (
    <div>
      <label>Training days</label>
      <div className="chips" style={{ marginTop: 6 }}>
        {orderDays.map((d3) => (
          <span
            key={d3}
            className={cls("chip-toggle", arr.includes(d3) && "active")}
            onClick={() => toggle(d3)}
            role="button"
          >
            {day3ToNice[d3]}
          </span>
        ))}
      </div>
      <div className="help mt-8">Click to toggle. We’ll save exactly these days.</div>
    </div>
  );
}
function Switch({ checked, onChange, label }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
      <div className={cls("switch", checked && "on")} onClick={() => onChange(!checked)} role="button" aria-checked={checked}>
        <div className="knob" />
      </div>
      <span>{label}</span>
    </div>
  );
}

/* ---------- Analyze video panel ---------- */
function AnalyzePanel() {
  const [videoPath, setVideoPath] = useState("videos/gym1.mp4");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function tryUpload(file) {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: fd });
      if (!res.ok) throw new Error("upload failed");
      const data = await res.json();
      if (data?.saved_path) setVideoPath(data.saved_path);
      else if (data?.path) setVideoPath(data.path);
      else if (data?.filename) setVideoPath(`videos/${data.filename}`);
    } catch {}
  }

  const run = async (kind) => {
    setBusy(true); setError(""); setResult(null);
    try {
      const payload = { video_path: videoPath, persist_to_dashboard: true };
      const url = kind === "coh"
        ? `${API_BASE}/api/analyze/coherence`
        : kind === "land"
        ? `${API_BASE}/api/analyze/landing`
        : `${API_BASE}/api/analyze/combined`;
      const data = await postJSON(url, payload);
      setResult(data);
    } catch (e) {
      setError(e.message || "Request failed");
    } finally { setBusy(false); }
  };

  const quickSet = (name) => setVideoPath(`videos/${name}.mp4`);

  const perf = result?.landing_raw?.performance_summary || result?.performance_summary || {};
  const elite = result?.landing_raw?.elite_comparison || {};
  const recs = result?.landing_raw?.coaching_recommendations || [];
  const coh  = result?.coherence_raw?.movement_coherence_analysis
            || result?.movement_coherence_analysis
            || {};
  const breakdown = coh?.component_breakdown || {};

  const Bar = ({ label, value }) => (
    <div style={{ display:"grid", gridTemplateColumns:"130px 1fr 48px", gap:8, alignItems:"center", margin:"6px 0" }}>
      <div className="dim">{label}</div>
      <div style={{ height:8, background:"rgba(100,116,139,.25)", borderRadius:999, overflow:"hidden" }}>
        <div style={{ height:"100%", width:`${Math.max(0, Math.min(1, value ?? 0))*100}%`, background:"var(--brand)" }} />
      </div>
      <div>{(value ?? 0).toFixed(2)}</div>
    </div>
  );

  const colorChip = perf?.performance_color || coh?.performance_level || coh?.coherence_level || "";

  return (
    <div className="card">
      <div className="card-title">Analyze a video (Coherence / Landing)</div>

      <div className="grid-2" style={{ alignItems: "start", marginTop: 8 }}>
        <div>
          <label>Upload video (optional)</label>
          <div className="drop" style={{ marginTop: 6 }}>
            <input type="file" accept="video/*" onChange={(e) => e.target.files?.[0] && tryUpload(e.target.files[0])} />
            <div className="help mt-8">If backend supports <code>/api/upload</code>, we’ll store it under <code>videos/</code> and fill the path below. Otherwise, type a server path manually.</div>
          </div>

          <div className="mt-12">
            <label>Quick pick</label>
            <div className="btn-row mt-8" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
              {["gym1","gym2","gym3","gym4"].map((n)=>(
                <button key={n} className="btn small" onClick={()=>quickSet(n)}>{n}.mp4</button>
              ))}
            </div>
          </div>

          <div className="mt-12">
            <label>Video path on server</label>
            <input value={videoPath} onChange={(e)=>setVideoPath(e.target.value)} placeholder="videos/gym1.mp4" />
          </div>

          <div className="btn-row mt-12" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
            <button className="btn primary" disabled={busy} onClick={()=>run("coh")}>Run Coherence</button>
            <button className="btn" disabled={busy} onClick={()=>run("land")}>Run Landing</button>
            <button className="btn ghost" disabled={busy} onClick={()=>run("both")}>Run Combined</button>
            <span className="chip dim">{busy ? "Analyzing…" : "Idle"}</span>
          </div>
        </div>

        <div>
          <label>Result</label>

          {error ? (
            <div className="plan-tile" style={{ borderColor:"rgba(239,68,68,.35)", background:"rgba(239,68,68,.08)" }}>
              <div className="title">Error</div>
              <div className="mt-8">{error}</div>
            </div>
          ) : result ? (
            <>
              <div className="plan-tile">
                <div className="title">Summary {colorChip && <span style={{ marginLeft:8 }}>{colorChip}</span>}</div>
                <div className="meta mt-8" style={{ display:"grid", gap:6 }}>
                  {Object.keys(perf).length > 0 && (
                    <>
                      <div className="row"><span className="label">Landing quality</span><span className="value">{Number(perf.landing_quality_score ?? 0).toFixed(3)}</span></div>
                      <div className="row"><span className="label">Level</span><span className="value">{perf.performance_level}</span></div>
                      <div className="row"><span className="label">Stability index</span><span className="value">{perf.stability_index ?? "—"}</span></div>
                    </>
                  )}
                  {Object.keys(coh).length > 0 && (
                    <>
                      <div className="row"><span className="label">Coherence</span><span className="value">{Number(coh.overall_score ?? coh.overall_coherence ?? 0).toFixed(3)}</span></div>
                      <div className="row"><span className="label">Level</span><span className="value">{coh.performance_level || coh.coherence_level}</span></div>
                    </>
                  )}
                </div>
              </div>

              {Object.keys(breakdown).length > 0 && (
                <div className="plan-tile" style={{ marginTop: 12 }}>
                  <div className="title">Coherence breakdown</div>
                  <div style={{ marginTop: 8 }}>
                    {Object.entries(breakdown).map(([k, v]) => (
                      <Bar key={k} label={k.replaceAll("_", " ")} value={v} />
                    ))}
                  </div>
                </div>
              )}

              {(recs?.length || 0) > 0 && (
                <div className="plan-tile" style={{ marginTop: 12 }}>
                  <div className="title">Coaching tips</div>
                  <ul className="list" style={{ marginTop: 8 }}>
                    {recs.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}

              {(elite?.metrics?.length || 0) > 0 && (
                <div className="plan-tile" style={{ marginTop: 12 }}>
                  <div className="title">Landing metrics vs elite</div>
                  <ul className="list" style={{ marginTop: 8 }}>
                    {elite.metrics.map((m, i) => (
                      <li key={i}>
                        {m}: <b>{elite.athlete_values?.[i]}</b>{" "}
                        <span className="dim">• Elite: {elite.elite_standards?.[i]}</span>{" "}
                        <span>→ {elite.assessment?.[i]}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <details className="settings" style={{ marginTop: 12 }}>
                <summary>Developer view (raw JSON)</summary>
                <div className="result-area" style={{ marginTop: 8 }}>
                  <pre style={{ margin:0 }}>{JSON.stringify(result, null, 2)}</pre>
                </div>
              </details>
            </>
          ) : (
            <div className="dim">No result yet. Choose a clip and run an analysis.</div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ============ NEW: Injury Risk panel ============ */
function InjuryRiskPanel() {
  // NOTE: your backend expects paths relative to VIDEOS_DIR (e.g. "gym1.mp4"), not "videos/gym1.mp4".
  const [videoPath, setVideoPath] = useState("gym1.mp4");
  const [busy, setBusy] = useState(false);
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  async function tryUpload(file) {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: fd });
      if (!res.ok) throw new Error("upload failed");
      const j = await res.json();
      // Normalize to a bare filename if possible
      const fname = (j?.filename || "").replace(/^.*[\\/]/, "");
      if (fname) setVideoPath(fname);
      else if (j?.saved_path) setVideoPath(String(j.saved_path).replace(/^videos[\\/]/, ""));
      else if (j?.path) setVideoPath(String(j.path).replace(/^videos[\\/]/, ""));
    } catch (e) {
      alert("Upload failed. Check backend /api/upload.");
    }
  }

  const run = async () => {
    setBusy(true); setErr(""); setData(null);
    try {
      const normalized = String(videoPath || "").replace(/^videos[\\/]/, "");
      const res = await postJSON(`${API_BASE}/api/analyze/injury-risk`, {
        video_path: normalized,
        persist_to_dashboard: true
      });
      setData(res);
    } catch (e) { setErr(e.message || "Request failed"); }
    finally { setBusy(false); }
  };

  const ir = data?.injury_risk || null;
  const va = ir?.video_analysis || {};
  const assess = ir?.injury_risk_assessment || {};
  const risks = ir?.detailed_risks || {};

  const RiskPill = ({ level }) => {
    const lv = String(level || "").toUpperCase();
    const style = {
      LOW:  { background:"rgba(22,163,74,.1)", borderColor:"rgba(22,163,74,.3)" },
      MODERATE: { background:"rgba(245,158,11,.1)", borderColor:"rgba(245,158,11,.3)" },
      HIGH: { background:"rgba(239,68,68,.12)", borderColor:"rgba(239,68,68,.35)" },
    }[lv] || {};
    return <span className="chip" style={style}>{level || "—"}</span>;
  };

  return (
    <div className="card">
      <div className="card-title">Injury Risk (TrueGym)</div>
      <div className="help">Upload/select a clip, then run the detector. Paths are relative to the server’s videos folder (e.g., <code>gym1.mp4</code>).</div>

      <div className="grid-2" style={{ alignItems:"start", marginTop:12 }}>
        <div>
          <label>Upload video (optional)</label>
          <div className="drop" style={{ marginTop:6 }}>
            <input type="file" accept="video/*" onChange={(e)=>e.target.files?.[0] && tryUpload(e.target.files[0])} />
            <div className="help mt-8">We’ll store under <code>videos/</code> server folder and use just the filename.</div>
          </div>

          <div className="mt-12">
            <label>Quick pick</label>
            <div className="btn-row mt-8" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
              {["gym1","gym2","gym3","gym4"].map((n)=>(
                <button key={n} className="btn small" onClick={()=>setVideoPath(`${n}.mp4`)}>{n}.mp4</button>
              ))}
            </div>
          </div>

          <div className="mt-12">
            <label>Video filename (relative)</label>
            <input value={videoPath} onChange={(e)=>setVideoPath(e.target.value)} placeholder="gym1.mp4" />
          </div>

          <div className="btn-row mt-12" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
            <button className="btn primary" onClick={run} disabled={busy}>{busy ? "Analyzing…" : "Run Injury Risk"}</button>
            {data && <span className="chip">OK</span>}
            <span className="chip dim">{busy ? "Working…" : "Idle"}</span>
          </div>
        </div>

        <div>
          <label>Result</label>

          {err ? (
            <div className="plan-tile" style={{ borderColor:"rgba(239,68,68,.35)", background:"rgba(239,68,68,.08)" }}>
              <div className="title">Error</div>
              <div className="mt-8">{err}</div>
            </div>
          ) : !ir ? (
            <div className="dim">No result yet. Pick a file and run.</div>
          ) : (
            <>
              <div className="plan-tile">
                <div className="title">Overall risk</div>
                <div className="meta mt-8" style={{ display:"grid", gap:8 }}>
                  <div className="row">
                    <span className="label">Level</span>
                    <span className="value">{assess.overall_risk_level || "—"}</span>
                  </div>
                  <div className="row">
                    <span className="label">Score</span>
                    <span className="value">{Number(assess.overall_risk_score ?? 0).toFixed(2)}</span>
                  </div>
                  <div className="row">
                    <span className="label">Intensity</span>
                    <span className="value">{assess.video_intensity || va.intensity_level || "—"}</span>
                  </div>
                  <div className="row">
                    <span className="label">Technique issues</span>
                    <span className="value">{assess.technique_issues ?? va.technique_issues ?? 0}</span>
                  </div>
                </div>
              </div>

              <div className="plan-tile" style={{ marginTop:12 }}>
                <div className="title">Key biomechanics</div>
                <div className="meta mt-8" style={{ display:"grid", gap:6 }}>
                  <div className="row"><span className="label">Max knee valgus</span><span className="value">{Number(va.max_knee_valgus ?? 0).toFixed(1)}°</span></div>
                  <div className="row"><span className="label">Max shoulder flexion</span><span className="value">{Number(va.max_shoulder_flexion ?? 0).toFixed(1)}°</span></div>
                  <div className="row"><span className="label">Max spine extension</span><span className="value">{Number(va.max_spine_extension ?? 0).toFixed(1)}°</span></div>
                  <div className="row"><span className="label">Avg balance</span><span className="value">{Number(va.avg_balance ?? 0).toFixed(2)}</span></div>
                </div>
                {va.movement_distribution && (
                  <>
                    <div className="hr" />
                    <div className="title" style={{ fontSize:"1rem" }}>Movement distribution</div>
                    <div className="chips" style={{ marginTop:8 }}>
                      {Object.entries(va.movement_distribution).map(([k,v])=>(
                        <span className="chip" key={k}>{k}: {v}</span>
                      ))}
                    </div>
                  </>
                )}
              </div>

              <div className="plan-tile" style={{ marginTop:12 }}>
                <div className="title">Per-injury risks</div>
                <div className="meta mt-8" style={{ display:"grid", gap:10 }}>
                  {Object.entries(risks).map(([k, r]) => (
                    <div key={k} style={{ display:"grid", gridTemplateColumns:"1fr auto", alignItems:"center", gap:10 }}>
                      <div>
                        <div style={{ fontWeight:700 }}>{k.replaceAll("_"," ")}</div>
                        <div className="help" style={{ marginTop:4 }}>
                          {(r?.risk_factors || []).length ? r.risk_factors.join(" • ") : "—"}
                        </div>
                      </div>
                      <div style={{ display:"flex", gap:8, alignItems:"center" }}>
                        <RiskPill level={r?.risk_level} />
                        <span className="chip">{Number(r?.probability ?? 0).toFixed(2)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <details className="settings" style={{ marginTop:12 }}>
                <summary>Developer view (raw JSON)</summary>
                <div className="result-area" style={{ marginTop:8 }}>
                  <pre style={{ margin:0 }}>{JSON.stringify(ir, null, 2)}</pre>
                </div>
              </details>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ============ Coach (guidance) panel WITH VIDEO UPLOAD + YouTube embed ============ */
function CoachPanel({ profile }) {
  const { supported: ttsOK, speak, cancel } = useTTS();

  // Defaults from profile when possible
  const defaultGender = useMemo(() => {
    const g = (profile?.gender || "").toLowerCase();
    return g === "male" ? "MAG" : "WAG";
  }, [profile]);

  const [gender, setGender] = useState(defaultGender || "WAG"); // "WAG" | "MAG"
  const [apparatus, setApparatus] = useState(profile?.discipline_or_apparatus || "floor");
  const [skill, setSkill] = useState(profile?.focus_skill || "full twist");
  const [phase, setPhase] = useState(profile?.focus_phase || "landing");
  const [videos, setVideos] = useState(6);
  const [serverSpeak, setServerSpeak] = useState(false);

  // Feedback UI state (moved here)
  const [feedbackMsg, setFeedbackMsg] = useState("");

  // user-selected clip for guidance
  const [videoPath, setVideoPath] = useState(""); // empty = let backend use its own latest
  const quickSet = (name) => setVideoPath(`videos/${name}.mp4`);

  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [data, setData] = useState(null);

  useEffect(() => { setGender(defaultGender || "WAG"); }, [defaultGender]);

  const skillOpts = useMemo(() => focusOptionsFor(apparatus), [apparatus]);

  function buildSpeechText(advice) {
    if (!advice) return "";
    const s = (advice.summary || "").trim();
    const tips = Array.isArray(advice.top3) ? advice.top3.filter(Boolean) : [];
    const m = (advice.mindset || "").trim();
    const parts = [];
    if (s) parts.push(s);
    if (tips.length) parts.push("Tips: " + tips.join("; ") + ".");
    if (m) parts.push(m);
    return parts.join(" ");
  }

  // Upload handler (reuses backend /api/upload like Assessment tab)
  async function tryUpload(file) {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: fd });
      if (!res.ok) throw new Error("upload failed");
      const data = await res.json();
      if (data?.saved_path) setVideoPath(data.saved_path);
      else if (data?.path) setVideoPath(data.path);
      else if (data?.filename) setVideoPath(`videos/${data.filename}`);
    } catch (e) {
      alert("Upload failed. Check backend /api/upload.");
    }
  }

  async function runCoach() {
    setBusy(true); setErr(""); setData(null);
    try {
      const url = new URL(`${API_BASE}/api/coach/guidance`);
      url.searchParams.set("gender", gender);
      url.searchParams.set("apparatus", apparatus);
      url.searchParams.set("skill", skill || "full twist");
      url.searchParams.set("phase", phase || "landing");
      url.searchParams.set("videos", String(videos));
      url.searchParams.set("speak", serverSpeak ? "true" : "false");
      url.searchParams.set("verbose", "false");
      if (videoPath && videoPath.trim()) url.searchParams.set("video_path", videoPath.trim());

      const res = await fetch(url.toString());
      if (!res.ok) throw new Error(`Coach failed: ${res.status}`);
      const json = await res.json();
      setData(json);
    } catch (e) {
      setErr(e.message || "Failed to get guidance");
    } finally {
      setBusy(false);
    }
  }

  const canSpeakClient = ttsOK && data?.advice;

  const bestUrl = data?.youtube_best?.url || "";
  const bestId = extractYouTubeId(bestUrl);

  // ---- Feedback sender (scoped here so it can read `data` and update `feedbackMsg`)
  async function sendFeedback(type) {
    const url = data?.youtube_best?.url || "";
    if (!url) { alert("No recommended video to rate yet."); return; }
    const liked = type === "like";
    try {
      const res = await fetch(`${API_BASE}/api/coach/yt-feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, liked }),
      });
      if (!res.ok) {
        const txt = await res.text();
        throw new Error(`${res.status} ${txt}`);
      }
      setFeedbackMsg(liked ? "Thanks! We'll surface more like this." : "Got it. We'll avoid similar picks.");
      setTimeout(() => setFeedbackMsg(""), 2500);
    } catch (e) {
      alert(`Feedback failed: ${e.message || e}`);
    }
  }

  return (
    <div className="card">
      <div className="card-title">Coach</div>
      <div className="help">Upload a clip (optional), then get targeted tips + a best YouTube pick.</div>

      {/* Upload + quick pick + manual path */}
      <div className="plan-tile" style={{ marginTop: 12 }}>
        <div className="title">Pick a video (optional)</div>
        <div className="mt-8">
          <div className="drop">
            <input type="file" accept="video/*" onChange={(e)=>e.target.files?.[0] && tryUpload(e.target.files[0])} />
            <div className="help mt-8">Uses <code>/api/upload</code> and fills the server path below if available.</div>
          </div>

          <div className="mt-12">
            <label>Quick pick</label>
            <div className="btn-row mt-8" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
              {["gym1","gym2","gym3","gym4","gym5"].map((n)=>(
                <button key={n} className="btn small" onClick={()=>quickSet(n)}>{n}.mp4</button>
              ))}
            </div>
          </div>

          <div className="mt-12">
            <label>Video path on server (optional)</label>
            <input
              value={videoPath}
              onChange={(e)=>setVideoPath(e.target.value)}
              placeholder="videos/gym1.mp4"
            />
          </div>
        </div>
      </div>

      {/* Guidance controls */}
      <div className="form-grid-3" style={{ marginTop: 12 }}>
        <div>
          <label>Gender code</label>
          <Segmented
            value={gender}
            onChange={setGender}
            options={[
              { value: "WAG", label: "WAG (Women)" },
              { value: "MAG", label: "MAG (Men)" },
            ]}
          />
        </div>

        <div>
          <label>Apparatus</label>
          <select value={apparatus} onChange={(e)=>setApparatus(e.target.value)}>
            {(APPARATUS_OPTIONS[(profile?.sport || "gymnastics")] || APPARATUS_OPTIONS.gymnastics).map((opt)=>(
              <option key={opt} value={opt}>{opt.replaceAll("_"," ")}</option>
            ))}
          </select>
        </div>

        <div>
          <label>Focus skill</label>
          <select value={skill} onChange={(e)=>setSkill(e.target.value)}>
            <option value="">Select</option>
            {skillOpts.map((s)=>(<option key={s} value={s}>{s}</option>))}
          </select>
        </div>

        <div>
          <label>Phase</label>
          <Segmented
            value={phase}
            onChange={setPhase}
            options={[
              { value:"approach", label:"Approach" },
              { value:"takeoff", label:"Takeoff" },
              { value:"flight", label:"Flight" },
              { value:"landing", label:"Landing" },
              { value:"full_routine", label:"Full" },
            ]}
          />
        </div>

        <div>
          <label>
            Video results
            <span className="help">
              {" "}
              (Number of YouTube clips to analyze — higher = more options, slower)
            </span>
          </label>
          <input type="range" min={1} max={12} value={videos} onChange={(e)=>setVideos(Number(e.target.value))} />
          <div className="value-badge" style={{ textAlign:"left", paddingTop:6 }}>Top {videos}</div>
        </div>

        <div style={{ alignSelf: "end" }}>
          <Switch
            checked={serverSpeak}
            onChange={setServerSpeak}
            label="Generate WAV on server"
          />
          <div className="help">If enabled, backend tries TTS and returns a file path.</div>
        </div>
      </div>

      <div className="btn-row mt-12" style={{ display:"flex", gap:8, flexWrap:"wrap" }}>
        <button className="btn primary" onClick={runCoach} disabled={busy}>
          {busy ? "Coaching…" : "Get guidance"}
        </button>
        {canSpeakClient && (
          <button className="btn" onClick={()=>speak(buildSpeechText(data.advice))}>
            🔊 Speak tips
          </button>
        )}
        {data?.audio_file ? <span className="chip">Server WAV: {String(data.audio_file).split(/[\\/]/).pop()}</span> : null}
        <span className="chip dim">{busy ? "Working…" : "Idle"}</span>
      </div>

      {/* Results */}
      <div className="mt-12">
        {!data && !err && <div className="dim">Run the coach to see your personalized tips.</div>}
        {err && (
          <div className="plan-tile" style={{ borderColor:"rgba(239,68,68,.35)", background:"rgba(239,68,68,.08)" }}>
            <div className="title">Error</div>
            <div className="mt-8">{err}</div>
          </div>
        )}
        {data && (
          <>
            <div className="plan-tile">
              <div className="title">
                Primary fault: <span style={{ textTransform:"none" }}>{String(data.primary_fault || "").replaceAll("_"," ") || "—"}</span>
              </div>
              <div className="meta mt-8" style={{ display:"grid", gap:6 }}>
                <div className="row"><span className="label">Summary</span><span className="value">{data?.advice?.summary || "—"}</span></div>
                <div className="row"><span className="label">Mindset</span><span className="value">{data?.advice?.mindset || "—"}</span></div>
              </div>
              {Array.isArray(data?.advice?.top3) && data.advice.top3.length > 0 && (
                <>
                  <div className="hr" />
                  <div className="title" style={{ fontSize: "1rem" }}>Top tips</div>
                  <ul className="mt-8" style={{ marginTop:6, paddingLeft:18, lineHeight:1.55 }}>
                    {data.advice.top3.map((t, i) => <li key={i}>{t}</li>)}
                  </ul>
                </>
              )}
            </div>

            {bestId && (
              <div className="plan-tile" style={{ marginTop:12 }}>
                <div className="title">Recommended video</div>
                <div className="mt-8">
                  <YouTubeEmbed id={bestId} />
                  <div className="mt-8">
                    <div><b>{data.youtube_best.title || "YouTube video"}</b></div>
                    <div className="dim">Channel: {data.youtube_best.channel || "—"}</div>
                    <div className="mt-8">
                      <a className="btn small" href={bestUrl} target="_blank" rel="noreferrer">Open on YouTube</a>
                    </div>

                    {/* Feedback buttons + status */}
                    <div className="mt-8">
                      <button className="btn small" onClick={() => sendFeedback('like')} disabled={!bestUrl}>👍 Like</button>
                      <button className="btn small" onClick={() => sendFeedback('dislike')} disabled={!bestUrl}>👎 Dislike</button>
                    </div>
                    {feedbackMsg && <div className="help mt-8">{feedbackMsg}</div>}
                  </div>
                </div>
              </div>
            )}

            {!bestId && data?.youtube_best?.url && (
              <div className="plan-tile" style={{ marginTop:12 }}>
                <div className="title">Recommended video</div>
                <div className="mt-8">
                  <a className="btn small" href={data.youtube_best.url} target="_blank" rel="noreferrer">Open YouTube</a>
                </div>
              </div>
            )}

            <div className="plan-tile" style={{ marginTop:12 }}>
              <div className="title">Sources</div>
              {!Array.isArray(data.sources) || data.sources.length === 0 ? (
                <div className="dim mt-8">No ranked sources returned.</div>
              ) : (
                <ul className="mt-8" style={{ display:"grid", gap:8, paddingLeft:0, listStyle:"none" }}>
                  {data.sources.map((s, i) => (
                    <li key={i} className="meta">
                      <a href={s.url} target="_blank" rel="noreferrer">{s.title || s.url}</a>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

/* ---------- Sessions grid ---------- */
function SessionsGrid({ sessions, running, onStartFirst }) {
  return (
    <div className="card">
      <div className="card-title">This week’s sessions</div>
      {!sessions.length ? (
        <div className="dim">No sessions yet. Click “Generate plan for me”.</div>
      ) : (
        <div className="grid-3">
          {sessions.map((s, i) => {
            const duration = Number(s.duration ?? s.minutes ?? 0);
            const goalCals = Math.round(s.target_calories ?? s.targetCalories ?? (duration ? duration * 7 : 0));
            const cpm = duration > 0 && goalCals > 0 ? Math.round(goalCals / duration) : null;
            return (
              <div className="plan-tile" key={i}>
                <div className="title">{iconForStyle(s.type)} &nbsp; {String(s.day).toUpperCase()} • {s.type} • {duration} min</div>
                <div className="meta mt-8" style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                  <span className="chip">Intensity: {s.intensity}</span>
                  <span className="chip">Goal: {goalCals} kcal{cpm ? ` (${cpm} kcal/min)` : ""}</span>
                </div>
                <div className="hr" />
                <div className="meta">
                  <span className="label" style={{ opacity: .9 }}>Exercises:</span>
                  <div className="exercise-badges">
                    {Array.isArray(s.exercises) && s.exercises.length ? (
                      s.exercises.map((e, idx) => <ExerciseBadge key={idx} name={`${e.name} ${e.sets}×${e.reps}`} />)
                    ) : (<span className="dim">—</span>)}
                  </div>
                </div>
                <div className="btn-row mt-12">
                  {i === 0 ? (
                    <button className="btn small primary" onClick={() => onStartFirst(s)} disabled={running}
                            title="Runs Squats first, then Push-ups">
                      {running ? "Running…" : "Start"}
                    </button>
                  ) : (
                    <button className="btn small ghost" disabled title="Start is only on the first session">Start</button>
                  )}
                  <button className="btn small ghost">Swap day</button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ======= Meal calendar ======= */
function MealCalendar({ mealPlan }) {
  return (
    <div className="card">
      <div className="card-title">Meal prep calendar (this week)</div>
      {(!mealPlan || !mealPlan.length) ? (
        <div className="dim">No meals yet.</div>
      ) : (
        <div className="meal-calendar" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16, marginTop: 12 }}>
          {orderDays.map((k) => {
            const entry = mealPlan.find((d) => (d?.day ? three(String(d.day)) : "") === k) || null;
            const label = day3ToNice[k] || k.toUpperCase();
            return (
              <div key={k} className="plan-tile" style={{ padding: 14, display: "flex", flexDirection: "column", borderRadius: 14 }}>
                <div className="title" style={{ fontWeight:700, letterSpacing:.2, marginBottom:8, display:"flex", alignItems:"center", gap:8, whiteSpace:"nowrap" }}>{label}</div>
                {!entry || !Array.isArray(entry.meals) || !entry.meals.length ? (
                  <div className="dim" style={{ marginTop: 6 }}>—</div>
                ) : (
                  <ul className="mt-8" style={{ marginTop:6, paddingLeft:0, listStyleType:"disc", listStylePosition:"inside", display:"flex", flexDirection:"column", gap:6, lineHeight:1.45, overflowWrap:"anywhere", wordBreak:"break-word" }}>
                    {entry.meals.map((m, j) => (<li key={j} className="meta" style={{ opacity:.95 }}>{m}</li>))}
                  </ul>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/* ======= Generate Panel (plan & meals) ======= */
function GeneratePanel({ profile, allergy, setAllergy, mealPrompt, setMealPrompt, generating, onGenerate }) {
  return (
    <div className="card">
      <div className="card-title">Generate plan & meals</div>

      <div className="mb-8">
        <label>Food allergy / avoid (optional)</label>
        <input placeholder="e.g., peanuts, gluten, dairy" value={allergy} onChange={(e)=>setAllergy(e.target.value)} />
        <div className="help mt-8">We’ll respect these when crafting your meals.</div>
      </div>

      <div className="mb-8">
        <label>Meal prompt (preferences/goals)</label>
        <textarea
          rows={3}
          placeholder="High-protein, ~2300 kcal/day, budget-friendly, Tunisian flavors, quick breakfasts…"
          value={mealPrompt}
          onChange={(e)=>setMealPrompt(e.target.value)}
        />
        <div className="help mt-8">Add constraints like macros, cuisine style, prep time, budget, or ingredients to use/avoid.</div>
      </div>

      <div className="help mb-8">
        If your style is <b>cardio</b>, sessions must include <b>Squats</b> and <b>Push-ups</b>. The first cardio session includes only those two.
      </div>

      <div className="btn-row">
        <button className="btn primary" onClick={onGenerate} disabled={!profile || generating}>
          {generating ? "Generating…" : "Generate plan for me"}
        </button>
        {!profile && <span className="chip dim">Save a profile first</span>}
      </div>
    </div>
  );
}

function ProfileCard({ profile, loading }) {
  return (
    <div className="card">
      <div className="card-title">Profile</div>
      {loading ? (
        <div className="dim">Loading…</div>
      ) : profile ? (
        <div className="profile-card">
          <div className="profile-card__header" style={{ display: "flex", gap: 12, alignItems: "center" }}>
            <div className="profile-card__avatar" style={{ width: 42, height: 42, borderRadius: 999, background: "#eee", display: "grid", placeItems: "center", fontWeight: 700 }}>
              {(profile.name || "A")[0]}
            </div>
            <div>
              <div className="profile-card__name" style={{ fontWeight: 700 }}>{profile.name}</div>
              <div className="profile-card__subtitle">{profile.preferred_style} • {profile.schedule?.time_of_day}</div>
            </div>
          </div>

          <div className="profile-card__grid" style={{ marginTop: 10, display: "grid", gap: 6 }}>
            <div className="row"><span className="label">Gender</span><span className="value">{profile.gender}</span></div>
            <div className="row"><span className="label">Age</span><span className="value">{profile.age}</span></div>
            <div className="row"><span className="label">Height</span><span className="value">{profile.height_cm} cm</span></div>
            <div className="row"><span className="label">Weight</span><span className="value">{profile.weight_kg} kg</span></div>
            <div className="row"><span className="label">Goal</span><span className="value">{(profile.goal || "").replace("_"," ")}</span></div>
            <div className="row"><span className="label">Style</span><span className="value badge">{profile.preferred_style}</span></div>
            <div className="row"><span className="label">Fitness</span><span className="value">{profile.fitness_level || "—"}</span></div>
            <div className="row row--full">
              <span className="label">Schedule</span>
              <span className="value">
                {(profile.schedule?.days || []).map((d) => day3ToNice[d] || d).join(", ")} • {profile.schedule?.session_minutes} min
              </span>
            </div>

            <div className="plan-tile hr" />
            <div className="row"><span className="label">Sport</span><span className="value">{profile.sport} ({profile.discipline_or_apparatus})</span></div>
            <div className="row"><span className="label">Focus</span><span className="value">{profile.focus_skill || "—"} • {profile.focus_phase}</span></div>
          </div>
        </div>
      ) : (
        <div className="dim">No profile found.</div>
      )}
    </div>
  );
}

/* ---------- TabBar ---------- */
function TabBar({ active, onChange }) {
  const mk = (key, label) => (
    <button
      key={key}
      className={cls("tabbar__btn", active === key && "active")}
      onClick={() => onChange(key)}
      type="button"
    >
      {label}
    </button>
  );
  return (
    <div className="tabbar">
      {mk("plan", "Plan (Workouts & Meals)")}
      {mk("assessment", "Assessment")}
      {mk("injury", "Injury Risk")}
      {mk("next", "Coach")}
    </div>
  );
}

/* ---------- Dashboard with TABS ---------- */
function Dashboard() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const [allergy, setAllergy] = useState("");
  const [mealPrompt, setMealPrompt] = useState("");
  const [generating, setGenerating] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [mealPlan, setMealPlan] = useState([]);
  const [running, setRunning] = useState(false);
  const [lastDashboard, setLastDashboard] = useState(null);

  const [tab, setTab] = useState("plan"); // 'plan' | 'assessment' | 'injury' | 'next'

  useEffect(() => {
    (async () => {
      try { const res = await fetch(`${API_BASE}/api/profile`); const data = await res.json(); setProfile(data); }
      catch {}
      setLoading(false);
    })();
  }, []);

  async function handleGenerate() {
    if (!profile) return;
    setGenerating(true);
    try {
      const res = await fetch(`${API_BASE}/api/generate`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ allergy: allergy || "", meal_prompt: mealPrompt || "" }),
      });
      if (!res.ok) throw new Error("Failed to generate plan.");
      const data = await res.json();
      setSessions(data.sessions || []);
      setMealPlan(data.meals || []);
      setTab("plan");
    } catch (e) { alert(e.message || "Failed to generate."); }
    finally { setGenerating(false); }
  }

  async function startFirstSessionFromCard(card) {
    if (!card || !Array.isArray(card.exercises)) return alert("This session has no exercises.");
    const squat = findExercise(card, "squats") || findExercise(card, "squat");
    const push  = findExercise(card, "pushups") || findExercise(card, "pushup") || findExercise(card, "push");
    if (!squat || !push) return alert("First session must include Squats and Push-ups.");
    const squat_sets = Number(squat.sets),   squat_reps = Number(squat.reps);
    const push_sets  = Number(push.sets),    push_reps  = Number(push.reps);
    if (![squat_sets, squat_reps, push_sets, push_reps].every(Number.isFinite)) return alert("Missing or invalid sets/reps on the card.");
    setRunning(true);
    try {
      const res = await fetch(`${API_BASE}/api/run-first-session`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ squat_sets, squat_reps, push_sets, push_reps }),
      });
      if (!res.ok) throw new Error(`Run failed: ${res.status}`);
      const dashboard = await res.json(); setLastDashboard(dashboard);
      alert("Session complete. Dashboard summary saved.");
    } catch (e) { alert(e.message || "Could not start session."); }
    finally { setRunning(false); }
  }

  return (
    <div>
      <div className="container">
        {/* Header */}
        <div className="card session-highlight" style={{ display:"flex", alignItems:"center" }}>
          <div>
            <div className="card-title">Your dashboard</div>
            <div className="dim">Profile on top • switch tabs to navigate</div>
          </div>
          <div className="header-actions">
            <Link className="btn ghost" to="/">Edit profile</Link>
            <Link className="btn primary" to="/showcase">Open LIVE Showcase</Link>
          </div>
        </div>

        {/* PROFILE */}
        <div className="mt-16">
          <ProfileCard profile={profile} loading={loading} />
        </div>

        {lastDashboard && (
          <div className="chip" style={{ marginTop: 8 }}>
            Last session: Squat {lastDashboard?.quick?.squat_label || "—"} • Push {lastDashboard?.quick?.push_label || "—"}
          </div>
        )}

        {/* TABS */}
        <div className="tabs">
          <TabBar active={tab} onChange={setTab} />

          {/* PLAN TAB */}
          {tab === "plan" && (
            <div className="tabpane stack-lg">
              <GeneratePanel
                profile={profile}
                allergy={allergy}
                setAllergy={setAllergy}
                mealPrompt={mealPrompt}
                setMealPrompt={setMealPrompt}
                generating={generating}
                onGenerate={handleGenerate}
              />
              <SessionsGrid
                sessions={sessions}
                running={running}
                onStartFirst={startFirstSessionFromCard}
              />
              <MealCalendar mealPlan={mealPlan} />
            </div>
          )}

          {/* ASSESSMENT TAB */}
          {tab === "assessment" && (
            <div className="tabpane">
              <AnalyzePanel />
            </div>
          )}

          {/* INJURY RISK TAB */}
          {tab === "injury" && (
            <div className="tabpane">
              <InjuryRiskPanel />
            </div>
          )}

          {/* COACH TAB */}
          {tab === "next" && (
            <div className="tabpane">
              <CoachPanel profile={profile} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------
   App & Mount
-------------------------------------------------*/
function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/showcase" element={<ShowcaseDashboard />} />
      </Routes>
    </BrowserRouter>
  );
}

const root = createRoot(document.getElementById("root"));
root.render(<App />);
