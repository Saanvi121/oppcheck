"""Veriscope design tokens and global CSS. Every colour, font and radius used in custom markup comes from here.

Direction: dark investigative technology. Obsidian surfaces, fine technical grid, monochrome line work,
one lime accent for actions, selection and scanning. Orange is reserved for genuine concerns and green for
verified facts; "needs checking" is neutral light, because an unknown is not a colour-coded verdict.
"""

from __future__ import annotations

T = {
    "obsidian": "#0C0D0F",
    "graphite": "#191B1E",
    "raised": "#222427",
    "lime": "#C8F15A",
    "lime_dim": "#8FA945",
    "text": "#F0F0EC",
    "muted": "#999B9D",
    "faint": "#6F7275",
    "border": "#343638",
    "orange": "#E58A59",
    "green": "#8FC79B",
    "display": "'Space Grotesk', 'Inter', system-ui, sans-serif",
    "body": "'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif",
    "r_sm": "3px",
    "r_md": "4px",
}

# Verdict colours: green = verified safe to apply, neutral = not proven either way, orange = warning signs.
VERDICT = {"Proceed": T["green"], "Verify Further": T["text"], "Avoid": T["orange"]}
STATUS = {  # evidence status -> (colour, plain label)
    "verified": (T["green"], "Verified"),
    "contradicted": (T["orange"], "Contradicted"),
    "unverified": (T["text"], "Could not verify"),
    "conflict": (T["orange"], "Sources disagree"),
    "info": (T["faint"], "Context"),
}

FONTS = ("https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700"
         "&family=Inter:wght@400;500;600&display=swap")

GLOBAL_CSS = f"""
<style>
@import url('{FONTS}');
:root {{
  --vs-obsidian: {T['obsidian']}; --vs-graphite: {T['graphite']}; --vs-raised: {T['raised']};
  --vs-lime: {T['lime']}; --vs-text: {T['text']}; --vs-muted: {T['muted']}; --vs-faint: {T['faint']};
  --vs-border: {T['border']}; --vs-orange: {T['orange']}; --vs-green: {T['green']};
  --vs-display: {T['display']}; --vs-body: {T['body']};
}}
.block-container {{ padding-top: 2.4rem; max-width: 1240px; }}
h1, h2, h3 {{ font-family: var(--vs-display); letter-spacing: -0.025em; }}
h4, h5, h6 {{ font-family: var(--vs-display); letter-spacing: -0.01em; }}
p, li {{ line-height: 1.6; }}
::selection {{ background: var(--vs-lime); color: var(--vs-obsidian); }}

/* Primary buttons: lime with dark text; secondary: outlined */
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {{
  color: var(--vs-obsidian) !important; font-weight: 600; border: 1px solid var(--vs-lime); }}
.stButton button[kind="secondary"], .stDownloadButton button[kind="secondary"] {{
  background: transparent; border: 1px solid var(--vs-border); }}
.stButton button[kind="secondary"]:hover, .stDownloadButton button:hover {{ border-color: var(--vs-lime); color: var(--vs-lime); }}
button:focus-visible, a:focus-visible, [tabindex]:focus-visible {{ outline: 2px solid var(--vs-lime) !important; outline-offset: 2px; }}

/* Top navigation: the "Check an opportunity" page is the call to action */
[data-testid="stTopNavLink"] span, [data-testid="stNavSectionHeader"] {{ font-family: var(--vs-body); }}
[data-testid="stTopNavLink"][href$="check"] {{ border: 1px solid var(--vs-lime); }}
[data-testid="stTopNavLink"][href$="check"] span {{ color: var(--vs-lime) !important; }}

/* Section labels and technical index marks */
.vs-kicker {{ font: 500 .78rem/1 var(--vs-display); color: var(--vs-muted); letter-spacing: .02em;
  display: flex; gap: .6rem; align-items: center; margin: 0 0 .9rem; }}
.vs-kicker b {{ color: var(--vs-lime); font-weight: 600; }}
.vs-kicker::after {{ content: ""; flex: 1; height: 1px; background: var(--vs-border); }}
.vs-section {{ margin: 4.5rem 0 1.2rem; }}
.vs-h2 {{ font: 600 clamp(1.7rem, 3.2vw, 2.5rem)/1.08 var(--vs-display); letter-spacing: -0.03em; margin: 0 0 .8rem; max-width: 30ch; text-wrap: balance; }}
.vs-lede {{ color: var(--vs-muted); font-size: 1.02rem; max-width: 62ch; margin: 0 0 1.6rem; }}
.vs-grid-bg {{ background-image: linear-gradient(var(--vs-border) 1px, transparent 1px),
  linear-gradient(90deg, var(--vs-border) 1px, transparent 1px); background-size: 32px 32px; }}

/* Framed panel with corner brackets (scanning frame). Used sparingly: verdict, sample report. */
.vs-frame {{ position: relative; border: 1px solid var(--vs-border); background: var(--vs-graphite);
  border-radius: {T['r_md']}; padding: 1.3rem 1.4rem; }}
.vs-frame::before, .vs-frame::after {{ content: ""; position: absolute; width: 14px; height: 14px; border: 0 solid var(--vs-lime); }}
.vs-frame::before {{ top: -1px; left: -1px; border-top-width: 2px; border-left-width: 2px; }}
.vs-frame::after {{ bottom: -1px; right: -1px; border-bottom-width: 2px; border-right-width: 2px; }}

.vs-foot-logo svg {{ height: 28px; width: auto; display: block; }}
[data-testid="stSidebar"] .stRadio label, [data-testid="stSidebar"] label {{ font-size: .9rem; }}
[data-testid="stExpander"] details {{ border-color: var(--vs-border); }}
[data-testid="stDataFrame"] {{ border-radius: {T['r_md']}; }}
@media (prefers-reduced-motion: reduce) {{ *, *::before, *::after {{ animation: none !important; transition: none !important; scroll-behavior: auto !important; }} }}
</style>
"""

LOGO_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 196 40" role="img" aria-label="Veriscope">
<g fill="none" stroke="{T['text']}" stroke-width="2"><path d="M4 12V4h8M28 4h8v8M36 28v8h-8M12 36H4v-8"/></g>
<circle cx="20" cy="20" r="6.5" fill="none" stroke="{T['text']}" stroke-width="2"/>
<circle cx="23.5" cy="16.5" r="2.6" fill="{T['lime']}"/>
<text x="48" y="28" fill="{T['text']}" font-family="Space Grotesk, Inter, sans-serif" font-size="22" font-weight="600" letter-spacing="-0.6">Veriscope</text>
</svg>"""

ICON_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<g fill="none" stroke="{T['text']}" stroke-width="2.4"><path d="M4 12V4h8M28 4h8v8M36 28v8h-8M12 36H4v-8"/></g>
<circle cx="20" cy="20" r="6.5" fill="none" stroke="{T['text']}" stroke-width="2.4"/>
<circle cx="23.5" cy="16.5" r="2.8" fill="{T['lime']}"/></svg>"""


def kicker(index: str, label: str) -> str:
    """Small section marker, e.g. kicker('02', 'Check a message')."""
    return f"<div class='vs-kicker'><b>{index}</b><span>{label}</span></div>"
