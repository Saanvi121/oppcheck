"""Interactive Veriscope components (Streamlit components v2: mounted in the page, no iframe).

hero():       the illustrative before/after claim investigation on the landing page.
accordion():  the "Behind the verdict" evaluation files, built from content.CATEGORIES.

Both are data-driven: edit content.py, not the markup. Only trusted, escaped content goes into the HTML.
"""

from __future__ import annotations

import html
import json

import streamlit as st

from content import CATEGORIES, HERO_CLAIMS, HERO_STATUS, ILLUSTRATIONS

esc = lambda s: html.escape(str(s), quote=True)  # noqa: E731


# =========================================================================== HERO
def _claim(cid: str, inner: str, cls: str = "") -> str:
    c = next(x for x in HERO_CLAIMS if x["id"] == cid)
    return (f'<button type="button" class="claim {cls}" data-claim="{cid}" data-n="{c["n"]}" '
            f'aria-pressed="false" aria-describedby="claimdesc-{cid}">{inner}'
            f'<span class="sr" id="claimdesc-{cid}">claim {c["n"]}, {esc(c["title"])}</span></button>')


def _advert() -> str:
    crest = ('<svg class="crest" viewBox="0 0 48 48" aria-hidden="true"><circle cx="24" cy="24" r="21" fill="none" '
             'stroke="currentColor" stroke-width="2"/><circle cx="24" cy="24" r="15" fill="none" stroke="currentColor" '
             'stroke-width="1"/><path d="M17 31V17M31 31V17M17 24h14" stroke="currentColor" stroke-width="2.4" fill="none"/>'
             '<path d="M9 32c4 6 9 9 15 9s11-3 15-9" fill="none" stroke="currentColor" stroke-width="1"/></svg>')
    return f"""
<div class="ad-head">
  <div class="ad-brand">{crest}<div><div class="ad-org">Halvorsen Institute</div><div class="ad-org2">for Advanced Research</div></div></div>
  {_claim("aff", "In association with <b>Northbridge University</b>", "aff")}
</div>
<div class="ad-body">
  <div class="ad-eyebrow">Applications open · Class 10–12</div>
  <h3 class="ad-title">Global Young Researchers Fellowship 2027</h3>
  {_claim("dates", "14 June – 8 August 2027 · online, 8 weeks", "dates")}
  <ul class="ad-list">
    <li>{_claim("pub", "Guaranteed publication in an international journal")}</li>
    <li><span class="plain">One-to-one mentorship from senior researchers</span></li>
    <li>{_claim("admit", "Certificate that strengthens university admissions")}</li>
  </ul>
  {_claim("urgency", "Only 12 seats left · offer closes in 48 hours", "urgency")}
  <div class="ad-fee">{_claim("fee", "Pay <b>₹18,500</b> to UPI <b>halvorsen.admissions@okaxis</b> to reserve your seat", "fee")}</div>
</div>
<div class="ad-foot">{_claim("contact", "halvorsen-fellowship.in · WhatsApp +91 9xxxx 10427", "contact")}</div>
"""


HERO_HTML = """
<section class="hero" aria-labelledby="vs-hero-h">
  <div class="intro">
    <p class="kick"><b>Exhibit A</b> An investigation you can run yourself</p>
    <h1 id="vs-hero-h">Not everything that looks like an opportunity is one.</h1>
    <p class="lede">Research programmes, internships and academic opportunities deserve a closer look. Veriscope investigates the claims, credibility and evidence behind them.</p>
    <div class="ctas">
      <button type="button" class="btn primary" data-scroll="vs-check">Investigate an opportunity</button>
      <button type="button" class="btn ghost" data-scroll="vs-how">See how it works</button>
    </div>
  </div>

  <div class="stage">
    <div class="toolbar" role="toolbar" aria-label="Investigation controls">
      <div class="modes" role="group" aria-label="View">
        <button type="button" class="mode on" data-mode="advert" aria-pressed="true">As advertised</button>
        <button type="button" class="mode" data-mode="forensic" aria-pressed="false">Forensic view</button>
        <button type="button" class="mode" data-mode="compare" aria-pressed="false">Compare</button>
      </div>
      <div class="acts">
        <span class="progress" aria-live="polite"><span class="pcount">0</span> of __TOTAL__ claims explored</span>
        <button type="button" class="btn lime" data-act="all">Investigate all claims</button>
        <button type="button" class="btn ghost small" data-act="reset">Reset</button>
      </div>
    </div>

    <div class="board">
      <div class="adwrap">
        <p class="tag">Fictional advert, made up for this demonstration</p>
        <div class="layers">
          <article class="ad orig" aria-label="Advert as a student would see it">__AD__</article>
          <article class="ad forensic" aria-hidden="true">__AD__</article>
          <div class="scan" aria-hidden="true"></div>
          <div class="handle" aria-hidden="true"><span></span></div>
          <input class="slider" type="range" min="0" max="100" value="50" aria-label="Compare the advert with its forensic breakdown" hidden>
        </div>
        <p class="hint">Select any underlined claim, in any order.</p>
      </div>

      <aside class="notes" aria-label="Investigation notes">
        <div class="chips" role="list">__CHIPS__</div>
        <div class="detail" aria-live="polite">
          <div class="empty">
            <p class="etitle">Seven claims. Which ones hold up?</p>
            <p>Select a claim in the advert to see why it deserves a closer look and what evidence would settle it. Or press <b>Investigate all claims</b> to break the whole advert down.</p>
          </div>
        </div>
        <div class="summary" hidden>
          <p class="stitle">Investigation summary</p>
          <div class="stats">__STATS__</div>
          <p class="disclaimer">Illustrative example with a fictional programme. These counts are not a Veriscope result.</p>
          <div class="ctas"><button type="button" class="btn primary" data-scroll="vs-check">Check a real message</button>
          <button type="button" class="btn ghost small" data-act="reset">Start over</button></div>
        </div>
      </aside>
      <svg class="wire" aria-hidden="true"><path class="wpath"/><circle class="wa" r="3.5"/><circle class="wb" r="3.5"/></svg>
    </div>
  </div>
</section>
"""

HERO_CSS = """
:host { display:block; }
* { box-sizing: border-box; }
.hero { color: var(--vs-text, #F0F0EC); font-family: var(--vs-body, Inter, sans-serif); }
.intro { max-width: 760px; margin: .5rem 0 2.2rem; }
.kick { font: 500 .8rem/1 var(--vs-display); color: var(--vs-muted,#999B9D); display:flex; gap:.6rem; margin:0 0 1.2rem; }
.kick b { color: var(--vs-lime,#C8F15A); font-weight:600; }
h1 { font: 600 clamp(2.3rem, 5.6vw, 4.4rem)/1.0 var(--vs-display); letter-spacing: -0.045em; margin: 0 0 1.1rem; }
.lede { color: var(--vs-muted); font-size: 1.08rem; line-height: 1.6; max-width: 58ch; margin: 0 0 1.6rem; }
.ctas { display:flex; gap:.7rem; flex-wrap:wrap; }
.btn { font: 600 .92rem/1 var(--vs-body); border-radius: 4px; padding: .8rem 1.15rem; cursor:pointer;
  border: 1px solid var(--vs-border,#343638); background: transparent; color: var(--vs-text); transition: border-color .15s, background .15s, color .15s; }
.btn.primary { background: var(--vs-lime); border-color: var(--vs-lime); color: var(--vs-obsidian,#0C0D0F); }
.btn.primary:hover { background: #D6F77A; }
.btn.ghost:hover { border-color: var(--vs-text); }
.btn.lime { border-color: var(--vs-lime); color: var(--vs-lime); }
.btn.lime:hover { background: rgba(200,241,90,.1); }
.btn.small { padding: .55rem .8rem; font-size: .82rem; }
button:focus-visible, input:focus-visible { outline: 2px solid var(--vs-lime); outline-offset: 2px; }

.stage { border-top: 1px solid var(--vs-border); padding-top: 1rem; }
.toolbar { display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap; margin-bottom: 1rem; }
.modes { display:inline-flex; border:1px solid var(--vs-border); border-radius:4px; padding:2px; }
.mode { font: 500 .82rem/1 var(--vs-body); background:none; border:0; color: var(--vs-muted); padding:.55rem .8rem; border-radius:3px; cursor:pointer; }
.mode.on { background: var(--vs-raised,#222427); color: var(--vs-text); }
.acts { display:flex; align-items:center; gap:.7rem; flex-wrap:wrap; }
.progress { font: 500 .82rem/1 var(--vs-display); color: var(--vs-muted); }
.pcount { color: var(--vs-lime); }

.board { position: relative; display:grid; grid-template-columns: minmax(0, 470px) minmax(0, 1fr); gap: clamp(1.5rem, 5vw, 4.5rem); align-items: start; }
.adwrap { position: relative; }
.tag, .hint { font: 500 .75rem/1.3 var(--vs-display); color: var(--vs-faint,#6F7275); margin: 0 0 .6rem; }
.hint { margin: .7rem 0 0; }
.layers { position: relative; }

/* ---------- the advert as advertised (deliberately "glossy", not Veriscope's own style) ---------- */
.ad { border-radius: 6px; overflow: hidden; background: #FBFAF6; color: #1A2235; font-family: Georgia, 'Times New Roman', serif;
  box-shadow: 0 18px 40px -24px rgba(0,0,0,.8); }
.ad-head { background: #14233F; color: #F3E7C6; padding: 1rem 1.2rem .9rem; display:flex; flex-direction:column; gap:.55rem; }
.ad-brand { display:flex; align-items:center; gap:.7rem; }
.crest { width: 42px; height: 42px; color: #C9A54B; flex: none; }
.ad-org { font-size: 1.15rem; font-weight: 700; letter-spacing: .01em; }
.ad-org2 { font-size: .8rem; color: #C9A54B; letter-spacing: .12em; text-transform: uppercase; }
.ad-body { padding: 1.2rem 1.25rem .6rem; }
.ad-eyebrow { font: 600 .72rem/1 Arial, sans-serif; letter-spacing: .14em; text-transform: uppercase; color: #7D6321; margin-bottom: .5rem; }
.ad-title { font-size: 1.7rem; line-height: 1.12; margin: 0 0 .6rem; color: #14233F; }
.ad-list { margin: .9rem 0; padding: 0 0 0 1.2rem; font-size: .98rem; line-height: 1.45; }
.ad-list li { margin: .35rem 0; list-style: disc outside; }
.ad-fee { background: #F1EBDA; border-left: 3px solid #C9A54B; padding: .7rem .8rem; margin: .8rem 0 .6rem; font-size: .92rem; }
.ad-foot { border-top: 1px solid #E2DCCB; padding: .7rem 1.25rem .9rem; font: .82rem/1.3 Arial, sans-serif; color: #4B5468; }

.claim { all: unset; cursor: pointer; position: relative; border-radius: 2px; display: inline;
  background-image: linear-gradient(transparent 92%, rgba(201,165,75,.55) 92%); transition: background-color .15s, box-shadow .15s; }
.claim.dates { display:block; font-style: italic; color:#4B5468; }
.claim.urgency { display:block; background-color:#B3261E; background-image:none; color:#fff; font: 700 .85rem/1.2 Arial, sans-serif; padding:.55rem .7rem; border-radius:3px; margin:.2rem 0 0; }
.claim.aff { font-size:.85rem; color:#F3E7C6; background-image: linear-gradient(transparent 90%, rgba(201,165,75,.7) 90%); }
.claim:hover, .claim.hot { box-shadow: 0 0 0 2px var(--vs-lime); background-color: rgba(200,241,90,.18); }
.claim.sel { box-shadow: 0 0 0 2px var(--vs-lime); background-color: rgba(200,241,90,.28); }
.claim:focus-visible { outline: 2px solid var(--vs-lime); outline-offset: 3px; }
.orig.focus .claim:not(.sel), .orig.focus .plain, .orig.focus .ad-title, .orig.focus .ad-eyebrow, .orig.focus .ad-org, .orig.focus .ad-org2, .orig.focus .crest { opacity: .32; transition: opacity .2s; }

/* ---------- the forensic reconstruction (same markup, redrawn as line work) ---------- */
.forensic { position:absolute; inset:0; pointer-events:none; clip-path: inset(0 0 0 100%);
  background: var(--vs-obsidian,#0C0D0F); color: var(--vs-text); box-shadow:none;
  background-image: linear-gradient(rgba(52,54,56,.55) 1px, transparent 1px), linear-gradient(90deg, rgba(52,54,56,.55) 1px, transparent 1px);
  background-size: 24px 24px; border: 1px solid var(--vs-border); }
.forensic .ad-head, .forensic .ad-fee, .forensic .ad-foot { background: transparent; color: var(--vs-text); border-color: var(--vs-border); }
.forensic .ad-head { border-bottom: 1px dashed var(--vs-faint); }
.forensic .ad-fee { border: 1px dashed var(--vs-faint); }
.forensic .ad-foot { border-top: 1px dashed var(--vs-faint); color: var(--vs-text); }
.forensic .crest { color: var(--vs-text); }
.forensic .ad-org2, .forensic .ad-eyebrow { color: var(--vs-muted); }
.forensic .ad-title { color: var(--vs-text); }
.forensic .plain { color: var(--vs-faint); }
.forensic .claim { background: none !important; box-shadow: none; color: var(--vs-text); outline: 1px solid rgba(240,240,236,.55); outline-offset: 3px; }
.forensic .claim.urgency { color: var(--vs-text); }
.forensic .claim::before { content: attr(data-n); position:absolute; left:-4px; top:-1.35em; font: 600 .62rem/1 var(--vs-display);
  color: var(--vs-obsidian); background: var(--vs-text); padding: 2px 4px; border-radius: 2px; }
.forensic .claim.ok::before { background: var(--vs-green,#8FC79B); }
.forensic .claim.bad::before { background: var(--vs-orange,#E58A59); }
.forensic .claim.sel { outline: 2px solid var(--vs-lime); }
.forensic .claim.sel::before { background: var(--vs-lime); }
.forensic.reveal .claim::before { animation: pop .35s both; animation-delay: calc(var(--i) * 140ms + 700ms); }
@keyframes pop { from { opacity:0; transform: translateY(4px); } to { opacity:1; transform:none; } }

.scan { position:absolute; top:0; bottom:0; width:2px; left:100%; background: var(--vs-lime); box-shadow: 0 0 14px rgba(200,241,90,.6); opacity:0; pointer-events:none; }
.handle { position:absolute; top:0; bottom:0; width:2px; background: var(--vs-lime); display:none; pointer-events:none; }
.handle span { position:absolute; top:50%; left:50%; width:30px; height:30px; margin:-15px 0 0 -15px; border-radius:50%; background: var(--vs-obsidian); border: 2px solid var(--vs-lime); }
.compare .handle { display:block; }
.layers:has(.slider:focus-visible) .handle span { box-shadow: 0 0 0 3px var(--vs-lime); }
.sr { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap; }
.slider { position:absolute; inset:0; width:100%; height:100%; opacity:0; cursor: ew-resize; margin:0; }
.compare .slider { pointer-events: auto; }
.compare .orig .claim { pointer-events: none; }

/* ---------- notes rail ---------- */
.notes { min-height: 100%; }
.chips { display:flex; flex-wrap:wrap; gap:.4rem; margin: 1.6rem 0 1.2rem; }
.chip { font: 600 .78rem/1 var(--vs-display); color: var(--vs-muted); background: none; border: 1px solid var(--vs-border); border-radius: 3px;
  padding: .45rem .55rem; cursor: pointer; display:inline-flex; gap:.35rem; align-items:center; }
.chip .dot { width:6px; height:6px; border-radius:50%; background: var(--vs-border); }
.chip.seen { color: var(--vs-text); }
.chip.seen .dot { background: var(--c); }
.chip.sel { border-color: var(--vs-lime); color: var(--vs-lime); }
.chip:hover { border-color: var(--vs-text); }
.detail { border: 1px solid var(--vs-border); border-radius: 4px; background: var(--vs-graphite,#191B1E); padding: 1.3rem 1.4rem; min-height: 300px; position: relative; }
.detail::before { content:""; position:absolute; top:-1px; left:-1px; width:14px; height:14px; border-top:2px solid var(--vs-lime); border-left:2px solid var(--vs-lime); }
.empty .etitle, .stitle { font: 600 1.25rem/1.2 var(--vs-display); letter-spacing:-.02em; margin: 0 0 .6rem; }
.empty p { color: var(--vs-muted); line-height: 1.6; margin: 0 0 .6rem; }
.empty b { color: var(--vs-text); }
.dhead { display:flex; align-items: baseline; gap:.7rem; margin-bottom: .2rem; }
.dn { font: 600 .82rem/1 var(--vs-display); color: var(--vs-lime); }
.dtitle { font: 600 1.35rem/1.15 var(--vs-display); letter-spacing: -.02em; margin: 0; }
.status { display:inline-block; font: 600 .75rem/1 var(--vs-display); color: var(--c); border: 1px solid var(--c); border-radius: 3px; padding: .3rem .45rem; margin: .7rem 0 .9rem; }
.quote { font-family: Georgia, serif; font-style: italic; color: var(--vs-muted); border-left: 2px solid var(--vs-border); padding-left: .8rem; margin: 0 0 1rem; }
.dl { font: 600 .78rem/1 var(--vs-display); color: var(--vs-muted); margin: 1rem 0 .35rem; }
.dtext { margin: 0; line-height: 1.6; }
.nav { display:flex; justify-content: space-between; margin-top: 1.3rem; padding-top: 1rem; border-top: 1px solid var(--vs-border); }
.detail.in .dbody { animation: fade .25s both; }
@keyframes fade { from { opacity: 0; transform: translateX(6px);} to { opacity:1; transform:none; } }
.summary { margin-top: 1rem; border: 1px solid var(--vs-lime); border-radius: 4px; padding: 1.2rem 1.4rem; }
.stats { display:grid; grid-template-columns: repeat(4, 1fr); gap: .8rem; margin: .4rem 0 .8rem; }
.stat b { display:block; font: 600 2rem/1 var(--vs-display); letter-spacing: -.03em; }
.stat span { font-size: .8rem; color: var(--vs-muted); line-height: 1.3; display:block; margin-top:.35rem; }
.disclaimer { font-size: .8rem; color: var(--vs-faint); margin: 0 0 1rem; }

.wire { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; overflow: visible; }
.wpath { fill:none; stroke: var(--vs-lime); stroke-width: 1.3; }
.wa, .wb { fill: var(--vs-obsidian); stroke: var(--vs-lime); stroke-width: 1.3; }
.wire.off { display:none; }
.wpath.draw { stroke-dasharray: var(--len); stroke-dashoffset: var(--len); animation: draw .45s ease-out forwards; }
@keyframes draw { to { stroke-dashoffset: 0; } }

@media (max-width: 880px) {
  .board { grid-template-columns: 1fr; }
  .chips { margin-top: .5rem; }
  .wire { display:none; }
  .stats { grid-template-columns: repeat(2, 1fr); }
  .toolbar { flex-direction: column; align-items: stretch; }
  .acts { justify-content: space-between; }
  .chip, .btn, .btn.small { min-height: 44px; }
}
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
"""

HERO_JS = r"""
export default function (component) {
  const { parentElement: root, data, setTriggerValue } = component;
  const $ = (s) => root.querySelector(s), $$ = (s) => Array.from(root.querySelectorAll(s));
  const claims = data.claims, ids = claims.map((c) => c.id), byId = Object.fromEntries(claims.map((c) => [c.id, c]));
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const st = { sel: null, seen: new Set(), mode: "advert", pos: 50 };
  const orig = $(".orig"), foren = $(".forensic"), layers = $(".layers"), wire = $(".wire");
  const esc = (s) => String(s).replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));

  // status classes on the forensic markers
  claims.forEach((c, i) => $$(`.forensic [data-claim="${c.id}"]`).forEach((el) => {
    el.style.setProperty("--i", i);
    el.classList.add(c.status === "supported" ? "ok" : c.status === "concern" ? "bad" : "q");
  }));

  function setMode(m, animate) {
    st.mode = m;
    $$(".mode").forEach((b) => { const on = b.dataset.mode === m; b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); });
    layers.classList.toggle("compare", m === "compare");
    const slider = $(".slider"); slider.hidden = m !== "compare";
    if (m === "advert") foren.style.clipPath = "inset(0 0 0 100%)";
    if (m === "compare") setPos(st.pos);
    if (m === "forensic") {
      if (animate && !reduce) {
        const scan = $(".scan"); foren.classList.remove("reveal"); void foren.offsetWidth; foren.classList.add("reveal");
        const t0 = performance.now(), dur = 900;
        scan.style.opacity = 1;
        const step = (t) => {
          const k = Math.min(1, (t - t0) / dur), x = 100 - 100 * (1 - Math.pow(1 - k, 3));
          foren.style.clipPath = `inset(0 0 0 ${x}%)`; scan.style.left = x + "%";
          if (k < 1) requestAnimationFrame(step); else { scan.style.opacity = 0; foren.style.clipPath = "inset(0 0 0 0)"; wireTo(); }
        };
        requestAnimationFrame(step);
      } else foren.style.clipPath = "inset(0 0 0 0)";
    }
    $(".hint").textContent = m === "compare" ? "Drag across the advert, or use the arrow keys, to compare." :
      "Select any underlined claim, in any order.";
    wireTo();
  }
  function setPos(p) {
    st.pos = p; foren.style.clipPath = `inset(0 0 0 ${p}%)`; $(".handle").style.left = `calc(${p}% - 1px)`;
  }

  function select(id) {
    st.sel = id;
    if (id) st.seen.add(id);
    $$("[data-claim]").forEach((el) => {
      const on = el.dataset.claim === id; el.classList.toggle("sel", on);
      if (el.closest(".orig")) el.setAttribute("aria-pressed", on);
    });
    orig.classList.toggle("focus", !!id);
    $$(".chip").forEach((ch) => {
      ch.classList.toggle("sel", ch.dataset.claim === id);
      ch.classList.toggle("seen", st.seen.has(ch.dataset.claim));
      ch.setAttribute("aria-pressed", ch.dataset.claim === id);
    });
    $(".pcount").textContent = st.seen.size;
    renderDetail();
    if (st.seen.size === ids.length) $(".summary").hidden = false;
    wireTo(true);
  }

  function renderDetail() {
    const box = $(".detail");
    if (!st.sel) { box.innerHTML = data.empty; box.classList.remove("in"); return; }
    const c = byId[st.sel], i = ids.indexOf(st.sel), [lab, col] = data.status[c.status];
    box.innerHTML = `<div class="dbody">
      <div class="dhead"><span class="dn">Claim ${esc(c.n)}</span></div>
      <h3 class="dtitle">${esc(c.title)}</h3>
      <span class="status" style="--c:${col}">${esc(lab)}</span>
      <p class="quote">“${esc(c.quote)}”</p>
      <p class="dl">${c.status === "supported" ? "Why it holds up" : "Why it needs a closer look"}</p><p class="dtext">${esc(c.why)}</p>
      <p class="dl">${c.status === "supported" ? "The evidence" : "What would substantiate it"}</p><p class="dtext">${esc(c.evidence)}</p>
      <p class="dl">How Veriscope treats this</p><p class="dtext">${esc(c.veriscope)}</p>
      <div class="nav"><button type="button" class="btn ghost small" data-step="-1" ${i === 0 ? "disabled" : ""}>Previous claim</button>
      <button type="button" class="btn ghost small" data-step="1" ${i === ids.length - 1 ? "disabled" : ""}>Next claim</button></div></div>`;
    box.classList.remove("in"); void box.offsetWidth; box.classList.add("in");
    if (window.matchMedia("(max-width: 880px)").matches) box.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "nearest" });
  }

  function wireTo(draw) {
    const path = $(".wpath");
    const narrow = window.matchMedia("(max-width: 880px)").matches;
    if (!st.sel || narrow) { wire.classList.add("off"); return; }
    const visible = root.querySelector(st.mode === "advert" ? `.orig [data-claim="${st.sel}"]` : `.forensic [data-claim="${st.sel}"]`)
      || root.querySelector(`.orig [data-claim="${st.sel}"]`);
    const board = $(".board").getBoundingClientRect(), a = visible.getBoundingClientRect(), b = $(".detail").getBoundingClientRect();
    const x1 = a.right - board.left + 6, y1 = a.top + a.height / 2 - board.top;
    const x2 = b.left - board.left, y2 = b.top + 34 - board.top;
    const mx = x1 + (x2 - x1) * 0.5;
    path.setAttribute("d", `M${x1},${y1} C${mx},${y1 + 6} ${mx - 8},${y2 - 4} ${x2},${y2}`);
    $(".wa").setAttribute("cx", x1); $(".wa").setAttribute("cy", y1);
    $(".wb").setAttribute("cx", x2); $(".wb").setAttribute("cy", y2);
    wire.classList.remove("off");
    if (draw && !reduce) { const len = path.getTotalLength(); path.style.setProperty("--len", len); path.classList.remove("draw"); void path.getBBox(); path.classList.add("draw"); }
    else path.classList.remove("draw");
  }

  // Steps through every claim in turn, then shows the summary. Any click stops the tour.
  let tour = null;
  function stopTour() { if (tour) { clearTimeout(tour); tour = null; } }
  function investigateAll() {
    stopTour();
    setMode("forensic", true);
    const gap = reduce ? 0 : 1100;
    let k = 0;
    const stepTo = () => {
      if (k >= ids.length) { tour = null; select(null); $(".summary").hidden = false; return; }
      select(ids[k++]);
      tour = setTimeout(stepTo, gap);
    };
    tour = setTimeout(stepTo, reduce ? 0 : 950);
  }

  function reset() {
    stopTour(); st.seen.clear(); select(null); $(".summary").hidden = true; setMode("advert");
    foren.classList.remove("reveal");
  }

  // ---- events (delegated, so they survive re-rendering of the detail panel) ----
  root.addEventListener("click", (e) => {
    const t = e.target.closest("button, [data-claim]"); if (!t || !root.contains(t)) return;
    if (t.dataset.act !== "all") stopTour();
    if (t.dataset.claim) return select(st.sel === t.dataset.claim && t.classList.contains("claim") ? null : t.dataset.claim);
    if (t.dataset.mode) return setMode(t.dataset.mode, t.dataset.mode === "forensic");
    if (t.dataset.step) {
      const dir = t.dataset.step, i = ids.indexOf(st.sel) + Number(dir);
      if (ids[i]) {
        select(ids[i]);
        const again = $(`.detail [data-step="${dir}"]:not([disabled])`) || $(".detail .dtitle");
        if (again) { if (!again.matches("button")) again.setAttribute("tabindex", "-1"); again.focus(); }
      }
      return;
    }
    if (t.dataset.act === "all") return investigateAll();
    if (t.dataset.act === "reset") return reset();
    if (t.dataset.cta) return setTriggerValue("cta", t.dataset.cta);
    if (t.dataset.scroll) { const el = document.getElementById(t.dataset.scroll); if (el) el.scrollIntoView({ behavior: reduce ? "auto" : "smooth" }); }
  });
  // hovering a chip highlights its claim in the advert, and the reverse
  root.addEventListener("mouseover", (e) => {
    const t = e.target.closest("[data-claim]"); $$(".hot").forEach((x) => x.classList.remove("hot"));
    if (t) $$(`.orig [data-claim="${t.dataset.claim}"], .chip[data-claim="${t.dataset.claim}"]`).forEach((x) => x.classList.add("hot"));
  });
  root.addEventListener("keydown", (e) => {
    if (e.key === "Escape") { select(null); return; }
    if (!st.sel || !e.target.closest(".notes, .orig")) return;
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      if (e.target.classList.contains("slider")) return;
      const i = ids.indexOf(st.sel) + (e.key === "ArrowRight" ? 1 : -1); if (ids[i]) { e.preventDefault(); select(ids[i]); }
    }
  });
  $(".slider").addEventListener("input", (e) => {
    setPos(Number(e.target.value));
    e.target.setAttribute("aria-valuetext", `${Math.round(Number(e.target.value))}% forensic view`);
  });
  const ro = new ResizeObserver(() => wireTo()); ro.observe($(".board"));
  window.addEventListener("resize", () => wireTo());
  setMode("advert");
  return () => ro.disconnect();
}
"""


def _hero_html() -> str:
    chips = "".join(
        f'<span role="listitem"><button type="button" class="chip" data-claim="{c["id"]}" aria-pressed="false" '
        f'style="--c:{HERO_STATUS[c["status"]][1]}"><span class="dot"></span>{c["n"]} {esc(c["title"])}</button></span>'
        for c in HERO_CLAIMS)
    counts = {k: sum(c["status"] == k for c in HERO_CLAIMS) for k in HERO_STATUS}
    stats = "".join(f'<div class="stat"><b>{n}</b><span>{lab}</span></div>' for n, lab in [
        (len(HERO_CLAIMS), "claims examined"), (counts["supported"], "supported by evidence"),
        (counts["verify"], "need further verification"), (counts["concern"], "notable concerns")])
    ad = _advert()
    clone = ad.replace('<button type="button" class="claim', '<button type="button" tabindex="-1" class="claim')
    page = HERO_HTML.replace('<article class="ad orig" aria-label="Advert as a student would see it">__AD__',
                             f'<article class="ad orig" aria-label="Advert as a student would see it">{ad}')
    return (page.replace("__AD__", clone).replace("__CHIPS__", chips)
            .replace("__STATS__", stats).replace("__TOTAL__", str(len(HERO_CLAIMS))))


_EMPTY = ('<div class="empty"><p class="etitle">Seven claims. Which ones hold up?</p><p>Select a claim in the advert to see why '
          'it deserves a closer look and what evidence would settle it. Or press <b>Investigate all claims</b> to break the '
          'whole advert down.</p></div>')

_hero = st.components.v2.component("veriscope.hero", html=_hero_html(), css=HERO_CSS, js=HERO_JS)


def hero():
    """Mount the hero. Returns "check" when a visitor asks to investigate a real opportunity."""
    res = _hero(key="vs-hero", data={"claims": HERO_CLAIMS, "status": HERO_STATUS, "empty": _EMPTY},
                on_cta_change=lambda: None)
    return getattr(res, "cta", None)


# =========================================================================== ACCORDION
ACC_CSS = """
:host { display:block; }
* { box-sizing: border-box; }
.files { display:flex; flex-direction:column; border-top: 1px solid var(--vs-border,#343638); color: var(--vs-text,#F0F0EC); font-family: var(--vs-body, Inter, sans-serif); }
.file { border-bottom: 1px solid var(--vs-border); }
.tab { all: unset; box-sizing: border-box; width:100%; cursor:pointer; display:grid; grid-template-columns: 3rem 120px minmax(0,1fr) auto; gap: 1.2rem; align-items:center; padding: 1rem .2rem; }
.tab:focus-visible { outline: 2px solid var(--vs-lime,#C8F15A); outline-offset: 2px; }
.num { font: 600 .85rem/1 var(--vs-display); color: var(--vs-faint,#6F7275); }
.thumb { color: var(--vs-muted,#999B9D); height: 70px; overflow:hidden; border: 1px solid var(--vs-border); border-radius: 3px; background: var(--vs-graphite,#191B1E); transition: height .3s ease, border-color .2s; }
.thumb svg { width: 100%; height: 100%; display:block; }
.thumb .ann { opacity: 0; transition: opacity .35s .1s; }
.ttl { font: 600 1.2rem/1.2 var(--vs-display); letter-spacing: -.02em; margin: 0 0 .25rem; }
.sum { color: var(--vs-muted); margin: 0; font-size: .95rem; }
.meta { font: 500 .78rem/1.3 var(--vs-display); color: var(--vs-faint); text-align:right; white-space: nowrap; }
.meta b { color: var(--vs-orange,#E58A59); font-weight:600; }
.chev { display:inline-block; width:10px; height:10px; border-right: 1.5px solid currentColor; border-bottom: 1.5px solid currentColor; transform: rotate(45deg); margin-left:.6rem; transition: transform .2s; }
.file:hover .num, .file.open .num { color: var(--vs-lime); }
.file.open .chev { transform: rotate(225deg); }
.panel { display:grid; grid-template-rows: 0fr; transition: grid-template-rows .35s ease; }
.file.open .panel { grid-template-rows: 1fr; }
.inner { overflow:hidden; }
.body { display:grid; align-items:start; grid-template-columns: minmax(0, 360px) minmax(0, 1fr); gap: 2.2rem; padding: .4rem 0 1.8rem 4.2rem; }
.big { color: var(--vs-text); border: 1px solid var(--vs-border); border-radius: 3px; background: var(--vs-graphite); padding: .6rem; }
.big svg { width: 100%; display:block; }
.big .ann { opacity: 1; }
.file.open .thumb { border-color: var(--vs-lime); }
.lbl { font: 600 .78rem/1 var(--vs-display); color: var(--vs-muted); margin: 0 0 .5rem; }
.txt { margin: 0 0 1.2rem; line-height: 1.6; }
.cols { display:grid; grid-template-columns: 1fr 1fr; gap: 1.4rem; }
ul { margin: 0 0 1.2rem; padding: 0; list-style: none; }
li { padding-left: 1.1rem; position: relative; margin: 0 0 .55rem; line-height: 1.5; font-size: .93rem; }
li::before { content:""; position:absolute; left:0; top:.55em; width:7px; height:7px; border-radius:50%; }
.pos li::before { background: var(--vs-green,#8FC79B); }
.neg li::before { background: var(--vs-orange); }
.counts { border-left: 2px solid var(--vs-lime); padding: .2rem 0 .2rem .9rem; margin: 0; line-height: 1.55; }
.ids { margin-top: 1rem; font: 500 .72rem/1.6 var(--vs-display); color: var(--vs-faint); }
@media (max-width: 880px) {
  .tab { grid-template-columns: 2rem minmax(0,1fr) auto; }
  .thumb { display:none; }
  .meta .mtext { display:none; }
  .body { grid-template-columns: 1fr; padding-left: 0; gap: 1.2rem; }
  .cols { grid-template-columns: 1fr; gap: 0; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
"""

ACC_JS = r"""
export default function (component) {
  const { parentElement: root } = component;
  const files = Array.from(root.querySelectorAll(".file"));
  function toggle(f, open) {
    f.classList.toggle("open", open);
    f.querySelector(".tab").setAttribute("aria-expanded", open);
    f.querySelector(".panel").setAttribute("aria-hidden", !open);
  }
  root.addEventListener("click", (e) => {
    const tab = e.target.closest(".tab"); if (!tab) return;
    const f = tab.closest(".file"); const open = !f.classList.contains("open");
    toggle(f, open);
  });
  root.addEventListener("keydown", (e) => {
    const tab = e.target.closest(".tab"); if (!tab) return;
    const i = files.indexOf(tab.closest(".file"));
    if (e.key === "ArrowDown" && files[i + 1]) { e.preventDefault(); files[i + 1].querySelector(".tab").focus(); }
    if (e.key === "ArrowUp" && files[i - 1]) { e.preventDefault(); files[i - 1].querySelector(".tab").focus(); }
  });
}
"""


def _acc_html(open_first: bool) -> str:
    out = ['<div class="files">']
    for i, c in enumerate(CATEGORIES, 1):
        opened = open_first and i == 1
        hard = any(s in c["counts"].lower() for s in ("hard rule",))
        concrete = "concrete red flag" in c["counts"].lower()
        flag = "<b>Hard rule</b>" if hard else "<b>Concrete flag</b>" if concrete else "Adds points"
        li = lambda xs: "".join(f"<li>{esc(x)}</li>" for x in xs)  # noqa: E731
        out.append(f"""
<div class="file{' open' if opened else ''}">
  <button type="button" class="tab" aria-expanded="{str(opened).lower()}" aria-controls="p-{c['id']}" id="t-{c['id']}">
    <span class="num">{i:02d}</span>
    <span class="thumb">{ILLUSTRATIONS[c['id']]}</span>
    <span><span class="ttl" style="display:block">{esc(c['title'])}</span><span class="sum" style="display:block">{esc(c['summary'])}</span></span>
    <span class="meta"><span class="mtext">{flag}</span><span class="chev"></span></span>
  </button>
  <div class="panel" id="p-{c['id']}" role="region" aria-labelledby="t-{c['id']}" aria-hidden="{str(not opened).lower()}">
    <div class="inner"><div class="body">
      <div class="big">{ILLUSTRATIONS[c['id']]}</div>
      <div>
        <p class="lbl">What is examined</p><p class="txt">{esc(c['examines'])}</p>
        <div class="cols">
          <div><p class="lbl">Reassuring signs</p><ul class="pos">{li(c['positive'])}</ul></div>
          <div><p class="lbl">Warning signs</p><ul class="neg">{li(c['warning'])}</ul></div>
        </div>
        <p class="lbl">How it counts</p><p class="counts">{esc(c['counts'])}</p>
        <p class="ids">Indicators: {esc(', '.join(c['indicators']))}</p>
      </div>
    </div></div>
  </div>
</div>""")
    out.append("</div>")
    return "".join(out)


_acc = {}


def accordion(key: str = "vs-acc", open_first: bool = True):
    name = f"veriscope.accordion.{int(open_first)}"
    if name not in _acc:
        _acc[name] = st.components.v2.component(name, html=_acc_html(open_first), css=ACC_CSS, js=ACC_JS)
    _acc[name](key=key)
