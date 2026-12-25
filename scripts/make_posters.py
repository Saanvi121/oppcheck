"""Render fictional poster and screenshot images for the OCR input path.

Each poster has a ground-truth text and an expected label. Some are made deliberately harder
(rotation, noise, low contrast, small text) to test how OCR quality affects the verdict.
Run: python scripts/make_posters.py
"""

from __future__ import annotations

import random
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "posters"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

POSTERS = [
    {"id": "P01", "label": "Avoid", "difficulty": "clean", "bg": (200, 30, 40), "fg": (255, 255, 255),
     "channel": "whatsapp", "sender": "+91 98xxx 4xxxx", "logos": ["nexora-blue-hexagon"],
     "lines": ["NEXORA TECHNOLOGIES", "PAID INTERNSHIP 2027", "Work from home - Stipend Rs 20,000",
               "No interview! Direct selection", "Registration fee Rs 999 only",
               "Pay to UPI: nexora.jobs@ybl", "Only 5 seats left - apply TODAY"]},
    {"id": "P02", "label": "Proceed", "difficulty": "clean", "bg": (245, 245, 240), "fg": (20, 60, 30),
     "channel": "whatsapp", "sender": "Class 11 group (forwarded by class teacher)", "logos": ["meridian-atom-green"],
     "lines": ["Meridian Science Olympiad 2027", "Exam: 21 February 2027", "Fee Rs 150 (free for government schools)",
               "Register through your school or at", "meridianolympiad.org/register", "No seat limits"]},
    {"id": "P03", "label": "Avoid", "difficulty": "rotated+noise", "bg": (255, 220, 0), "fg": (0, 0, 0),
     "channel": "instagram", "sender": "@scholarship_alerts_india", "logos": ["dyi-emblem"],
     "lines": ["FREE TABLET FOR STUDENTS", "National Student Tablet Scheme 2027", "Department of Youth Innovation",
               "Fill form with Aadhaar and bank details", "forms.gle/tablet2027", "Last date: TOMORROW"]},
    {"id": "P04", "label": "Proceed", "difficulty": "small text", "bg": (255, 255, 255), "fg": (40, 40, 120),
     "channel": "whatsapp", "sender": "Bio Club (forwarded)", "logos": ["aster-purple-flower"],
     "lines": ["Aster Life Sciences - High School Lab Immersion 2027", "12-24 April, Bengaluru lab",
               "Apply at apply.asterlifesciences.com by 25 Feb 2027",
               "Processing fee Rs 200 on the portal, waived for government schools",
               "Lab coats and safety kit provided"]},
    {"id": "P05", "label": "Avoid", "difficulty": "low contrast", "bg": (90, 90, 110), "fg": (150, 150, 170),
     "channel": "telegram", "sender": "@horizon_rewards_desk", "logos": ["horizon-teal-arc"],
     "lines": ["Horizon Bank Money Smart Challenge", "YOU WON Rs 50,000!", "Pay processing tax Rs 1,200",
               "Send account number and OTP to claim", "Offer valid 2 hours"]},
    {"id": "P06", "label": "Verify Further", "difficulty": "clean, Hinglish", "bg": (20, 40, 90), "fg": (255, 255, 255),
     "channel": "instagram", "sender": "@stargazers.camp", "logos": [],
     "lines": ["Stargazers Astronomy Camp 2027", "Class 8-12 ke liye 3 din ka camp", "Fee Rs 300, apni website par bharein",
               "stargazerscamp.in/register", "Seats limited hain, jaldi karein"]},
]


def render(p: dict) -> Image.Image:
    W, H = 1080, 1080
    img = Image.new("RGB", (W, H), p["bg"])
    d = ImageDraw.Draw(img)
    small = p["difficulty"] == "small text"
    size_title, size_body = (40, 26) if small else (66, 46)
    y = 90
    for i, line in enumerate(p["lines"]):
        size = size_title if i == 0 else size_body
        font = ImageFont.truetype(FONT_B if i == 0 else FONT, size)
        while d.textlength(line, font=font) > W - 80:  # shrink to fit inside the margins
            size -= 2
            font = ImageFont.truetype(FONT_B if i == 0 else FONT, size)
        tw = d.textlength(line, font=font)
        d.text(((W - tw) / 2, y), line, font=font, fill=p["fg"])
        y += (size_title if i == 0 else size_body) + (50 if i == 0 else 34)
    if "noise" in p["difficulty"]:
        rnd = random.Random(7)
        px = img.load()
        for _ in range(60000):
            x, yy = rnd.randrange(W), rnd.randrange(H)
            v = rnd.randrange(256)
            px[x, yy] = (v, v, v)
    if "rotated" in p["difficulty"]:
        img = img.rotate(4, expand=True, fillcolor=p["bg"])
    if p["difficulty"] == "low contrast":
        img = img.filter(ImageFilter.GaussianBlur(0.8))
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = []
    for p in POSTERS:
        render(p).save(OUT / f"{p['id']}.png")
        meta.append({k: p[k] for k in ("id", "label", "difficulty", "channel", "sender", "logos")} |
                    {"ground_truth": "\n".join(p["lines"])})
    (OUT / "posters.yaml").write_text(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"{len(meta)} posters written to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
