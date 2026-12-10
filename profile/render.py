#!/usr/bin/env python3
"""Generate dark & light animated, font-subsetted GitHub profile SVG cards into profile/cards/{dark,light}/."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
import html
import io
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import urllib.request

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Paths & Environment
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
PROFILE_DIR = ROOT / "profile"
FONTS_DIR = PROFILE_DIR / "fonts"
CARDS_DIR = PROFILE_DIR / "cards"
ICONS_PATH = PROFILE_DIR / "icons.json"

STATIC = os.environ.get("STATIC", "0").strip() == "1"
USERNAME = os.environ.get("GH_USERNAME", "Jinanshi9460").strip() or "Jinanshi9460"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()


# ---------------------------------------------------------------------------
# Dual Themes (clipy.online Sketchbook Light & Midnight Ink Dark)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    surface: str
    surface_alt: str
    ink: str
    card_stroke: str
    shadow: str
    border: str
    text: str
    muted: str
    tangerine: str      # Signal Coral (#FF4D29)
    butter: str         # Marker Yellow (#FACC15)
    sage: str           # Marker Emerald (#22C55E / #34D399)
    blush: str          # Marker Cobalt / Sky (#3B82F6 / #00C2FF)
    accent_text: str    # High-contrast small text coral
    yellow_text: str    # High-contrast small text amber
    sage_text: str      # High-contrast small text green
    blue_text: str      # High-contrast small text blue
    pitch: str          # Deep Pitch Violet (#4F2BB5)
    ruled: str          # Ruled notebook horizontal rule
    dot: str            # Dot-grid ink dot color
    dot_op: str         # Dot-grid opacity
    heat: list[str]
    grid_line: str
    rail: str
    pedestal_top: str
    pedestal_front: str
    shadow_opacity: str
    is_light: bool


DARK_THEME = Theme(
    name="dark",
    bg="#0A0D16",
    surface="#11151F",
    surface_alt="#1A1F2D",
    ink="#EEF0F5",
    card_stroke="#363D4E",
    shadow="#252B3A",
    border="#252B3A",
    text="#EEF0F5",
    muted="#9CA3B5",
    tangerine="#FF4D29",
    butter="#FACC15",
    sage="#34D399",
    blush="#00C2FF",
    accent_text="#FF7352",
    yellow_text="#FFB020",
    sage_text="#34D399",
    blue_text="#00C2FF",
    pitch="#4F2BB5",
    ruled="#1D2436",
    dot="#EEF0F5",
    dot_op="0.09",
    heat=["#1A1F2D", "#164E3B", "#22C55E", "#FACC15", "#FF7849", "#FF4D29"],
    grid_line="#252B3A",
    rail="#363D4E",
    pedestal_top="#1A1F2D",
    pedestal_front="#11151F",
    shadow_opacity="0.48",
    is_light=False,
)

LIGHT_THEME = Theme(
    name="light",
    bg="#FAF6F0",
    surface="#FFFFFF",
    surface_alt="#F3EDE3",
    ink="#0A0D16",
    card_stroke="#0A0D16",
    shadow="#0A0D16",
    border="#D0CABE",
    text="#0A0D16",
    muted="#5B6172",
    tangerine="#FF4D29",
    butter="#FACC15",
    sage="#22C55E",
    blush="#3B82F6",
    accent_text="#BF2F12",
    yellow_text="#8A5A00",
    sage_text="#047857",
    blue_text="#0B6E99",
    pitch="#4F2BB5",
    ruled="#DCE6F8",
    dot="#0A0D16",
    dot_op="0.12",
    heat=["#EFE9DF", "#BBF7D0", "#22C55E", "#FACC15", "#FB923C", "#FF4D29"],
    grid_line="#E6E2DA",
    rail="#0A0D16",
    pedestal_top="#F3EDE3",
    pedestal_front="#E6E2DA",
    shadow_opacity="0.18",
    is_light=True,
)


# ---------------------------------------------------------------------------
# User Profile Configuration
# ---------------------------------------------------------------------------
PROFILE = {
    "name": "Jinanshi",
    "username": USERNAME,
    "roles": [
        "Full-Stack Developer",
        "AI / ML Engineer",
        "Agentic AI Builder",
        "Backend Architect",
    ],
    "location": "Moradabad, India",
    "college": "Teerthanker Mahaveer University · 2023–Present",
    "learning": "Agentic AI, RAG Systems & Deep Learning",
    "status": "open to build",
    "chat": [
        ("q", "Hey Jinanshi! What are you building right now?"),
        ("a", "Shipping full-stack apps & agentic AI workflows like ResolveAI."),
        ("q", "What is your core engineering stack?"),
        ("a", "C++ & DSA (graphs, DP, trees & STL), paired with Python, FastAPI, React & Node.js."),
        ("q", "Any measurable impact from your internships?"),
        ("a", "3+ apps & ~30% faster deploys at Codec; 89%+ ML accuracy at Edunet."),
        ("q", "What keeps you curious outside coursework?"),
        ("a", "ISRO START 2026, Smart India Hackathon & scalable backend systems."),
    ],
    "rings": [
        {
            "title": "01 · LANGUAGES & CORE",
            "color_key": "tangerine",
            "tools": [
                "python", "javascript", "typescript", "cplusplus",
                "openjdk", "html5", "css", "gnubash",
                "git", "github", "docker", "linux",
            ],
        },
        {
            "title": "02 · FULL-STACK & DATA",
            "color_key": "butter",
            "tools": [
                "react", "nodedotjs", "express", "fastapi",
                "django", "tailwindcss", "vite", "mongodb",
                "mysql", "sqlite", "sqlalchemy", "socketdotio",
            ],
        },
        {
            "title": "03 · AI / ML & PLATFORMS",
            "color_key": "sage",
            "tools": [
                "tensorflow", "scikitlearn", "keras", "numpy",
                "pandas", "pytorch", "googlegemini", "streamlit",
                "jupyter", "cloudinary", "razorpay", "vercel",
            ],
        },
    ],
    "coding_platforms": [
        {
            "name": "LeetCode",
            "icon": "leetcode",
            "fill": "#FF4D29",
            "handle": "@Jinanshi9460",
            "metric": "Sample · 150+",
            "sub": "DSA & Problem Solving",
            "progress": 0.62,
        },
        {
            "name": "CodeChef",
            "icon": "codechef",
            "fill": "#4F2BB5",
            "handle": "@jinanshi9460",
            "metric": "Sample · 2★",
            "sub": "Competitive Contests",
            "progress": 0.54,
        },
        {
            "name": "GeeksforGeeks",
            "icon": "geeksforgeeks",
            "fill": "#22C55E",
            "handle": "@jinanshi9460",
            "metric": "Sample · 120+",
            "sub": "Algorithms & Practice",
            "progress": 0.58,
        },
        {
            "name": "HackerRank",
            "icon": "hackerrank",
            "fill": "#FACC15",
            "handle": "@jinanshi9460",
            "metric": "Sample · 5★",
            "sub": "Python & Problem Solving",
            "progress": 0.72,
        },
    ],
    "projects": [
        {
            "name": "ResolveAI",
            "url": f"https://github.com/{USERNAME}/ResolveAI",
            "fill": "#FF4D29",
            "line1": "Agentic LLM customer support pipeline with ~97% ticket",
            "line2": "classification & SQLite FTS5 RAG reducing latency by ~35%.",
            "lang": "Python",
            "tech": ["python", "fastapi", "googlegemini", "streamlit", "sqlite"],
        },
        {
            "name": "Waste-Vison",
            "url": f"https://github.com/{USERNAME}/Waste-Vison",
            "fill": "#4F2BB5",
            "line1": "Real-time IoT smart-bin dashboard tracking 50+ bins with",
            "line2": "automated >=70% fill scheduling & ~40% fewer inspection runs.",
            "lang": "JavaScript",
            "tech": ["nodedotjs", "express", "sqlite", "chartdotjs", "jsonwebtokens"],
        },
        {
            "name": "Lobby",
            "url": f"https://github.com/{USERNAME}/Lobby",
            "fill": "#22C55E",
            "line1": "Multi-vendor campus marketplace for 4 user roles with",
            "line2": "Razorpay/COD payments, Socket.io chat & hashed OTP delivery.",
            "lang": "JavaScript",
            "tech": ["react", "nodedotjs", "mongodb", "socketdotio", "razorpay"],
        },
        {
            "name": "E-waste-generation-classification",
            "url": f"https://github.com/{USERNAME}/E-waste-generation-classification",
            "fill": "#FACC15",
            "line1": "10-class e-waste image classifier via EfficientNetV2B0",
            "line2": "achieving 95.00% test accuracy with an interactive Gradio UI.",
            "lang": "Python",
            "tech": ["python", "tensorflow", "keras", "scikitlearn", "jupyter"],
        },
    ],
    "links": [
        {"label": "Email", "icon": "gmail", "color_key": "tangerine"},
        {"label": "LinkedIn", "icon": "linkedin", "color_key": "butter"},
        {"label": "GitHub", "icon": "github", "color_key": "sage"},
        {"label": "LeetCode", "icon": "leetcode", "color_key": "blush"},
        {"label": "CodeChef", "icon": "codechef", "color_key": "tangerine"},
        {"label": "GFG", "icon": "geeksforgeeks", "color_key": "sage"},
        {"label": "HackerRank", "icon": "hackerrank", "color_key": "butter"},
    ],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def hex_to_rgb(hx: str) -> tuple[int, int, int]:
    hx = hx.lstrip("#")
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)


def darken_for_cream(hx: str) -> str:
    r, g, b = hex_to_rgb(hx)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if lum > 0.54:
        factor = 0.54 / max(lum, 0.01)
        r, g, b = int(r * factor), int(g * factor), int(b * factor)
    return f"#{r:02X}{g:02X}{b:02X}"


def lerp_color(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    t = max(0.0, min(1.0, t))
    return f"#{int(r1 + (r2 - r1) * t):02X}{int(g1 + (g2 - g1) * t):02X}{int(b1 + (b2 - b1) * t):02X}"


# ---------------------------------------------------------------------------
# Font Management (hmtx measurement + per-card WOFF subsetting)
# ---------------------------------------------------------------------------
FONT_FILES = {
    ("Gabarito", 500): "gabarito-latin-500-normal.woff",
    ("Gabarito", 700): "gabarito-latin-700-normal.woff",
    ("Gabarito", 800): "gabarito-latin-800-normal.woff",
    ("Caveat", 700): "caveat-latin-700-normal.woff",
    ("Bricolage Grotesque", 500): "bricolage-grotesque-latin-500-normal.woff",
    ("Bricolage Grotesque", 700): "bricolage-grotesque-latin-700-normal.woff",
    ("Bricolage Grotesque", 800): "bricolage-grotesque-latin-800-normal.woff",
    ("Fragment Mono", 400): "fragment-mono-latin-400-normal.woff",
}


class FontManager:
    def __init__(self, fonts_dir: Path):
        self.paths = {k: fonts_dir / v for k, v in FONT_FILES.items()}
        self.fonts = {k: TTFont(p) for k, p in self.paths.items()}
        self.cmaps = {k: f.getBestCmap() or {} for k, f in self.fonts.items()}
        self.hmtx = {k: f["hmtx"] for k, f in self.fonts.items()}
        self.upm = {k: f["head"].unitsPerEm for k, f in self.fonts.items()}

    def measure(self, text: str, family: str, weight: int, size: float) -> float:
        key = (family, weight)
        if key not in self.fonts:
            key = ("Gabarito", 500)
        cmap = self.cmaps[key]
        hmtx = self.hmtx[key]
        upm = self.upm[key]
        total = 0.0
        for ch in text:
            g = cmap.get(ord(ch)) or cmap.get(ord(" "))
            if g and g in hmtx.metrics:
                total += hmtx[g][0]
            else:
                total += upm * 0.55
        return total * size / upm

    def wrap(self, text: str, family: str, weight: int, size: float, max_width: float) -> list[str]:
        words = text.split()
        if not words:
            return [""]
        lines: list[str] = []
        cur = words[0]
        for w in words[1:]:
            cand = f"{cur} {w}"
            if self.measure(cand, family, weight, size) <= max_width:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        return lines

    def subset_css(self, used: dict[tuple[str, int], set[str]]) -> str:
        rules: list[str] = []
        for (family, weight), chars in sorted(used.items()):
            if not chars:
                continue
            path = self.paths.get((family, weight))
            if not path or not path.exists():
                continue
            text_chars = "".join(sorted(chars | {" "}))
            font = TTFont(path)
            opts = ft_subset.Options()
            opts.flavor = "woff"
            opts.layout_features = ["*"]
            subsetter = ft_subset.Subsetter(options=opts)
            subsetter.populate(text=text_chars)
            subsetter.subset(font)
            buf = io.BytesIO()
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
                f"src:url(data:font/woff;base64,{b64}) format('woff');}}"
            )
        return "".join(rules)


@dataclass
class CardCanvas:
    fm: FontManager
    theme: Theme
    width: int
    height: int
    used_chars: dict[tuple[str, int], set[str]] = field(default_factory=dict)

    def track(self, text: str, family: str, weight: int) -> None:
        self.used_chars.setdefault((family, weight), set()).update(text)

    def text(
        self,
        x: float,
        y: float,
        content: str,
        *,
        family: str = "Gabarito",
        weight: int = 500,
        size: float = 14,
        fill: str | None = None,
        anchor: str = "start",
        cls: str = "",
        extra: str = "",
    ) -> str:
        fill = fill or self.theme.text
        self.track(content, family, weight)
        c_attr = f' class="{cls}"' if cls else ""
        a_attr = f' text-anchor="{anchor}"' if anchor != "start" else ""
        x_attr = f"{x:.1f}" if isinstance(x, float) else str(x)
        y_attr = f"{y:.1f}" if isinstance(y, float) else str(y)
        return (
            f'<text x="{x_attr}" y="{y_attr}" font-family="\'{family}\', sans-serif" '
            f'font-weight="{weight}" font-size="{size}" fill="{fill}"{a_attr}{c_attr} {extra}>{esc(content)}</text>'
        )

    def hand(
        self,
        x: float,
        y: float,
        content: str,
        *,
        size: float = 22,
        fill: str | None = None,
        anchor: str = "start",
        rotate: float = 0.0,
        extra: str = "",
    ) -> str:
        fill = fill or self.theme.accent_text
        self.track(content, "Caveat", 700)
        a_attr = f' text-anchor="{anchor}"' if anchor != "start" else ""
        x_attr = f"{x:.1f}" if isinstance(x, float) else str(x)
        y_attr = f"{y:.1f}" if isinstance(y, float) else str(y)
        r_attr = f' transform="rotate({rotate:.1f} {x_attr} {y_attr})"' if rotate else ""
        return (
            f'<text x="{x_attr}" y="{y_attr}" font-family="\'Caveat\', cursive" '
            f'font-weight="700" font-size="{size}" fill="{fill}"{a_attr}{r_attr} {extra}>{esc(content)}</text>'
        )

    def mono(
        self,
        x: float,
        y: float,
        content: str,
        *,
        size: float = 13,
        fill: str | None = None,
        anchor: str = "start",
        cls: str = "",
        extra: str = "",
    ) -> str:
        fill = fill or self.theme.text
        self.track(content, "Fragment Mono", 400)
        c_attr = f' class="{cls}"' if cls else ""
        a_attr = f' text-anchor="{anchor}"' if anchor != "start" else ""
        x_attr = f"{x:.1f}" if isinstance(x, float) else str(x)
        y_attr = f"{y:.1f}" if isinstance(y, float) else str(y)
        return (
            f'<text x="{x_attr}" y="{y_attr}" font-family="\'Fragment Mono\', monospace" '
            f'font-weight="400" font-size="{size}" fill="{fill}"{a_attr}{c_attr} {extra}>{esc(content)}</text>'
        )

    def render(self, body: str, css: str = "", defs: str = "", title: str = "") -> str:
        font_css = self.fm.subset_css(self.used_chars)
        reduced_css = (
            "@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important;}}"
            if not STATIC
            else "*{animation:none!important;}"
        )
        aria = f' role="img" aria-label="{esc(title)}"' if title else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}"{aria}>\n'
            f"<defs>{defs}</defs>\n"
            f"<style>{font_css}\n{css}\n{reduced_css}</style>\n"
            f"{body}\n"
            f"</svg>\n"
        )


def dot_pattern_def(th: Theme, pid: str = "dotGrid") -> str:
    return (
        f'<pattern id="{pid}" width="26" height="26" patternUnits="userSpaceOnUse">'
        f'<circle cx="13" cy="13" r="1.15" fill="{th.dot}" fill-opacity="{th.dot_op}"/>'
        f"</pattern>"
    )


def ruled_pattern_def(th: Theme, pid: str = "ruledLines") -> str:
    return (
        f'<pattern id="{pid}" width="32" height="32" patternUnits="userSpaceOnUse">'
        f'<line x1="0" y1="31" x2="32" y2="31" stroke="{th.ruled}" stroke-width="1"/>'
        f"</pattern>"
    )


def sketch_frame(
    w: int,
    h: int,
    th: Theme,
    *,
    fill: str | None = None,
    stroke: str | None = None,
    shadow_col: str | None = None,
    radius: int = 14,
    pad: int = 8,
    shadow: int = 5,
    show_dots: bool = True,
    ruled: bool = False,
) -> tuple[str, str]:
    """Return (defs_snippet, body_bg_svg) matching clipy.online's dot-grid paper + hard-ink offset cards."""
    fill = fill or th.surface
    stroke = stroke or th.card_stroke
    shadow_col = shadow_col or th.shadow
    iw = w - pad * 2 - shadow
    ih = h - pad * 2 - shadow
    defs = dot_pattern_def(th) if show_dots else ""
    if ruled:
        defs += ruled_pattern_def(th)
    parts = []
    if show_dots:
        parts.append(f'<rect x="0" y="0" width="{w}" height="{h}" rx="18" fill="{th.bg}"/>')
        parts.append(f'<rect x="0" y="0" width="{w}" height="{h}" rx="18" fill="url(#dotGrid)"/>')
    parts.append(f'<rect x="{pad + shadow}" y="{pad + shadow}" width="{iw}" height="{ih}" rx="{radius}" fill="{shadow_col}"/>')
    parts.append(f'<rect x="{pad}.5" y="{pad}.5" width="{iw - 1}" height="{ih - 1}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
    if ruled:
        parts.append(f'<rect x="{pad + 2}" y="{pad + 2}" width="{iw - 4}" height="{ih - 4}" rx="{max(2, radius - 2)}" fill="url(#ruledLines)" opacity="0.9"/>')
    return defs, "".join(parts)


def card_frame(w: int, h: int, fill: str, stroke: str, radius: int = 18) -> str:
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'


def marker_swash(x: float, y: float, w: float, h: float, fill: str = "#FACC15", stroke: str = "#F5B800") -> str:
    """Brush highlighter swash behind text (.lpv3-swash)."""
    sx = w / 200.0
    sy = h / 50.0
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.3f},{sy:.3f})" opacity="0.90">'
        f'<path d="M6 16 C 46 9 118 6 197 10 C 199 20 196 30 198 40 C 140 43 66 47 3 45 C 5 36 2 26 6 16 Z" fill="{fill}"/>'
        f'<path d="M10 40 C 70 37 140 37 194 35" stroke="{stroke}" stroke-width="3" fill="none" stroke-linecap="round"/>'
        f"</g>"
    )


def marker_underline(x: float, y: float, w: float, color: str = "#FF4D29") -> str:
    """Double-stroke hand-drawn marker underline (.lpv3-u-*)."""
    sx = w / 300.0
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.3f},0.75)">'
        f'<path d="M4 12 C 60 5 140 3 296 8" stroke="{color}" stroke-width="6" fill="none" stroke-linecap="round"/>'
        f'<path d="M24 19 C 100 12 180 12 286 15" stroke="{color}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f"</g>"
    )


def marker_circle(cx: float, cy: float, rx: float, ry: float, color: str = "#FF4D29", *, animate: bool = False) -> str:
    """Hand-drawn open marker oval loop (.lpv3-c-*) with optional SMIL stroke animation."""
    sx = (rx * 2.15) / 220.0
    sy = (ry * 2.15) / 90.0
    tx = cx - rx * 1.07
    ty = cy - ry * 1.07
    anim = ""
    if animate and not STATIC:
        anim = (
            '<animate attributeName="stroke-dashoffset" values="0;0;100;0;0" '
            'keyTimes="0;0.68;0.74;0.90;1" dur="9s" repeatCount="indefinite"/>'
        )
    return (
        f'<g transform="translate({tx:.1f},{ty:.1f}) scale({sx:.3f},{sy:.3f})">'
        f'<path d="M58 10 C 120 0 206 8 213 38 C 219 66 150 84 92 82 C 36 80 4 66 6 44 C 8 22 46 10 104 7 C 140 5 170 9 186 14" '
        f'stroke="{color}" stroke-width="4.2" fill="none" stroke-linecap="round" vector-effect="non-scaling-stroke" '
        f'pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">{anim}</path></g>'
    )


def hand_arrow(d: str, tip_d: str, color: str = "#FF4D29", *, sw: float = 2.4, animate: bool = True) -> str:
    """Handwritten curved arrow with SMIL draw-in loop starting visible at t=0."""
    anim = ""
    if animate and not STATIC:
        anim = (
            '<animate attributeName="stroke-dashoffset" values="0;0;100;0;0" '
            'keyTimes="0;0.70;0.76;0.92;1" dur="8.5s" repeatCount="indefinite"/>'
        )
    return (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" '
        f'pathLength="100" stroke-dasharray="100" stroke-dashoffset="0">{anim}</path>'
        f'<path d="{tip_d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def recording_dot(cx: float, cy: float, color: str = "#FF4D29", r: float = 4.2) -> str:
    """Clipy live recording dot with concentric SMIL ripple ring."""
    if STATIC:
        return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{color}"/>'
    ripple = (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="{color}" stroke-width="1.6">'
        f'<animate attributeName="r" values="{r};{r * 2.7:.1f}" dur="1.8s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.85;0" dur="1.8s" repeatCount="indefinite"/>'
        f"</circle>"
    )
    return f'{ripple}<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{color}"/>'


def step_pill(c: CardCanvas, x: float, y: float, label: str, th: Theme, accent: str | None = None) -> tuple[str, float]:
    """Monospace rounded ink badge like clipy.online STEP 01 -> pills."""
    accent = accent or th.tangerine
    pw = c.fm.measure(label, "Fragment Mono", 400, 11) + 20
    fg = "#FFFFFF" if th.is_light else "#0A0D16"
    bg = th.ink if th.is_light else accent
    svg = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="22" rx="11" fill="{bg}"/>'
        + c.mono(x + pw / 2, y + 14.5, label, size=11, fill=fg, anchor="middle")
    )
    return svg, pw


# ---------------------------------------------------------------------------
# Data Fetching
# ---------------------------------------------------------------------------
def build_sample_data() -> dict:
    today = date.today()
    start = today - timedelta(days=364)
    start -= timedelta(days=(start.weekday() + 1) % 7)
    rng = random.Random(42)
    weeks = []
    cur = start
    total = 0
    for w_idx in range(53):
        days = []
        for d_idx in range(7):
            if cur <= today:
                base = rng.choice([0, 0, 1, 2, 3, 4, 6, 8, 11]) if w_idx > 20 else rng.choice([0, 0, 0, 1, 2, 3])
                if w_idx in (46, 48, 51) and d_idx in (2, 4):
                    base += 6
            else:
                base = 0
            total += base
            days.append({"date": cur.isoformat(), "contributionCount": base, "weekday": d_idx})
            cur += timedelta(days=1)
        weeks.append({"contributionDays": days})
    return {
        "is_sample": True,
        "name": PROFILE["name"],
        "followers": 12,
        "stars": 18,
        "public_repos": 9,
        "contributed_to": 7,
        "commits": 214,
        "prs": 19,
        "issues": 8,
        "years": 1.5,
        "total_contributions": total,
        "weeks": weeks,
        "languages": [
            {"name": "Python", "bytes": 148000},
            {"name": "JavaScript", "bytes": 112000},
            {"name": "HTML", "bytes": 46000},
            {"name": "CSS", "bytes": 38000},
            {"name": "C++", "bytes": 24000},
            {"name": "Jupyter Notebook", "bytes": 19000},
        ],
    }


def fetch_github_data(username: str, token: str) -> dict:
    if not token:
        return build_sample_data()
    query = """
    query($login: String!) {
      user(login: $login) {
        name
        avatarUrl(size: 400)
        createdAt
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name }
              }
            }
          }
        }
        repositoriesContributedTo(contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) {
          totalCount
        }
        contributionsCollection {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-renderer",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        user = raw.get("data", {}).get("user")
        if not user:
            return build_sample_data()

        repos = user["repositories"]["nodes"]
        stars = sum(r.get("stargazerCount", 0) for r in repos)
        lang_bytes: dict[str, int] = {}
        for r in repos:
            for edge in r.get("languages", {}).get("edges", []):
                name = edge["node"]["name"]
                lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

        sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
        languages = [{"name": n, "bytes": b} for n, b in sorted_langs] or build_sample_data()["languages"]

        created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
        years = max(0.1, (datetime.now(timezone.utc) - created).days / 365.25)

        cc = user["contributionsCollection"]
        cal = cc["contributionCalendar"]
        return {
            "is_sample": False,
            "name": user.get("name") or PROFILE["name"],
            "avatar_url": user.get("avatarUrl") or f"https://avatars.githubusercontent.com/{username}?s=400",
            "followers": user["followers"]["totalCount"],
            "stars": stars,
            "public_repos": user["repositories"]["totalCount"],
            "contributed_to": user["repositoriesContributedTo"]["totalCount"],
            "commits": cc["totalCommitContributions"] + cc.get("restrictedContributionsCount", 0),
            "prs": cc["totalPullRequestContributions"],
            "issues": cc["totalIssueContributions"],
            "years": years,
            "total_contributions": cal["totalContributions"],
            "weeks": cal["weeks"],
            "languages": languages,
        }
    except Exception:
        return build_sample_data()


def _http_get_bytes(url: str) -> bytes:
    """Fetch bytes via urllib, falling back to curl if local SSL handshake resets."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read()
    except Exception:
        res = subprocess.run(
            ["curl", "-fsSL", "--max-time", "15", "-A", "Mozilla/5.0", url],
            capture_output=True,
            check=True,
        )
        return res.stdout


def scrape_achievements(username: str) -> tuple[list[dict], bool]:
    known = {
        "quickdraw": "Quickdraw",
        "pull-shark": "Pull Shark",
        "yolo": "YOLO",
        "pair-extraordinaire": "Pair Extraordinaire",
        "galaxy-brain": "Galaxy Brain",
        "starstruck": "Starstruck",
        "public-sponsor": "Heart On Your Sleeve",
        "arctic-code-vault-contributor": "Arctic Code Vault",
    }
    url = f"https://github.com/{username}?tab=achievements"
    try:
        page = _http_get_bytes(url).decode("utf-8", errors="ignore")
        found: dict[str, dict] = {}
        for m in re.finditer(r"achievement=([a-z0-9-]+)", page):
            slug = m.group(1)
            if slug in known and slug not in found:
                snippet = page[m.start(): m.start() + 800]
                tier_m = re.search(r"achievement-tier-label[^>]*>\s*(x\d+)", snippet)
                found[slug] = {
                    "slug": slug,
                    "title": known[slug],
                    "tier": tier_m.group(1) if tier_m else "x1",
                    "unlocked": True,
                }
        if found:
            return list(found.values()), False
    except Exception:
        pass
    return [
        {"slug": "quickdraw", "title": "Quickdraw", "tier": "x1", "unlocked": True},
        {"slug": "pull-shark", "title": "Pull Shark", "tier": "x2", "unlocked": True},
        {"slug": "yolo", "title": "YOLO", "tier": "x1", "unlocked": True},
        {"slug": "pair-extraordinaire", "title": "Pair Extraordinaire", "tier": "x3", "unlocked": True},
    ], True


def fetch_avatar_and_tiles(username: str, avatar_url: str | None = None) -> tuple[str, str, list[tuple[float, float, str]]]:
    img: Image.Image | None = None
    urls = [u for u in [avatar_url, f"https://avatars.githubusercontent.com/{username}?s=400"] if u]
    for url in urls:
        try:
            raw = _http_get_bytes(url)
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            break
        except Exception:
            img = None

    if img is None:
        img = Image.new("RGB", (240, 240), (23, 25, 29))
        draw = ImageDraw.Draw(img)
        draw.ellipse((20, 20, 220, 220), fill=(38, 41, 46))
        draw.ellipse((78, 52, 162, 136), fill=(255, 138, 61))
        draw.pieslice((44, 134, 196, 250), 180, 360, fill=(255, 212, 92))

    def make_circle_b64(size: int) -> str:
        resized = img.resize((size, size), Image.Resampling.LANCZOS).quantize(colors=96).convert("RGBA")
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        resized.putalpha(mask)
        buf = io.BytesIO()
        resized.save(buf, format="PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    large_b64 = make_circle_b64(188)
    mini_b64 = make_circle_b64(48)

    sample_img = img.resize((192, 192), Image.Resampling.BILINEAR)
    px = sample_img.load()
    tiles: list[tuple[float, float, str]] = []
    step = 9.0
    r_lim = 92.0
    y = -90.0
    while y <= 90.0:
        x = -90.0
        while x <= 90.0:
            if x * x + y * y <= r_lim * r_lim:
                ix = max(0, min(191, int(x + 96)))
                iy = max(0, min(191, int(y + 96)))
                r, g, b = px[ix, iy]
                tiles.append((x, y, f"#{r:02X}{g:02X}{b:02X}"))
            x += step
        y += step

    return large_b64, mini_b64, tiles


# ---------------------------------------------------------------------------
# Streak & Calendar Calculations
# ---------------------------------------------------------------------------
def compute_calendar_metrics(weeks: list[dict]) -> dict:
    days: list[dict] = []
    for w_idx, w in enumerate(weeks):
        for d_idx, d in enumerate(w["contributionDays"]):
            days.append({**d, "col": w_idx, "row": d_idx})

    today_str = date.today().isoformat()
    active_days = [d for d in days if d["date"] <= today_str] or days
    peak = max(active_days, key=lambda d: d["contributionCount"])

    longest_len = 0
    longest_start = active_days[0]["date"]
    longest_end = active_days[0]["date"]
    cur_len = 0
    cur_start = active_days[0]["date"]
    for d in active_days:
        if d["contributionCount"] > 0:
            if cur_len == 0:
                cur_start = d["date"]
            cur_len += 1
            if cur_len >= longest_len:
                longest_len = cur_len
                longest_start = cur_start
                longest_end = d["date"]
        else:
            cur_len = 0

    curr_len = 0
    curr_start = active_days[-1]["date"]
    curr_end = active_days[-1]["date"]
    idx = len(active_days) - 1
    if idx >= 0 and active_days[idx]["contributionCount"] == 0 and idx > 0 and active_days[idx - 1]["contributionCount"] > 0:
        idx -= 1
    if idx >= 0 and active_days[idx]["contributionCount"] > 0:
        curr_end = active_days[idx]["date"]
        while idx >= 0 and active_days[idx]["contributionCount"] > 0:
            curr_start = active_days[idx]["date"]
            curr_len += 1
            idx -= 1

    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks[-52:]]

    return {
        "days": days,
        "active_days": active_days,
        "peak": peak,
        "longest": (longest_len, longest_start, longest_end),
        "current": (curr_len, curr_start, curr_end),
        "range": (active_days[0]["date"], active_days[-1]["date"]),
        "weekly_totals": weekly_totals,
        "today": active_days[-1]["date"],
    }


def fmt_date(iso: str) -> str:
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%b %d, %Y")
    except Exception:
        return iso


def heat_color(count: int, max_count: int, heat: list[str]) -> str:
    if count <= 0:
        return heat[0]
    ratio = count / max(max_count, 1)
    if ratio <= 0.18:
        return heat[1]
    if ratio <= 0.36:
        return heat[2]
    if ratio <= 0.58:
        return heat[3]
    if ratio <= 0.80:
        return heat[4]
    return heat[5]


# ---------------------------------------------------------------------------
# Card 01: Header
# ---------------------------------------------------------------------------
def render_card_01(fm: FontManager, th: Theme, icons: dict, data: dict, cal: dict, avatar_b64: str, tiles: list) -> str:
    W, H = 1280, 456
    c = CardCanvas(fm, th, W, H)
    cx, cy = 228, 226

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    defs = sf_defs + f"""
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{th.tangerine}"/>
      <stop offset="50%" stop-color="{th.butter}"/>
      <stop offset="100%" stop-color="{th.sage}"/>
    </linearGradient>
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFDF7" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="94"/></clipPath>
    """

    wt = cal["weekly_totals"]
    max_w = max(wt) if wt else 1
    radial_parts = []
    for i, val in enumerate(wt):
        ang = (i / max(len(wt), 1)) * 2 * math.pi - math.pi / 2
        r0 = 152
        r1 = r0 + 6 + (val / max(max_w, 1)) * 26
        x1, y1 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x2, y2 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        col = heat_color(val, max_w, th.heat)
        radial_parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="3.6" stroke-linecap="round"/>'
        )

    orbit_slugs = ["python", "react", "nodedotjs", "fastapi", "tensorflow", "mongodb", "docker", "googlegemini"]
    orbit_items = []
    badge_bg = "#FFFFFF" if th.is_light else "#1A1F2D"
    badge_stroke = th.ink if th.is_light else "#363D4E"
    for idx, slug in enumerate(orbit_slugs):
        ang = (idx / 8) * 2 * math.pi
        ox = cx + 130 * math.cos(ang)
        oy = cy + 130 * math.sin(ang)
        ic = icons[slug]
        col = darken_for_cream(ic["hex"]) if th.is_light else ic["hex"]
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<g>'
            + ("" if STATIC else '<animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="36s" repeatCount="indefinite"/>')
            + f'<circle r="13.5" fill="{badge_bg}" stroke="{badge_stroke}" stroke-width="1.4"/>'
            f'<g transform="translate(-8,-8) scale(0.667)"><path d="{ic["path"]}" fill="{col}"/></g>'
            f'</g></g>'
        )

    # Group ~333 tiles into 16 sector clusters animated with pure SMIL (intact pixel scatter & reassembly!)
    rng = random.Random(9460)
    clusters: dict[int, list[tuple[float, float, str]]] = {}
    for (tx, ty, tcol) in tiles:
        ang_bin = int(((math.atan2(ty, tx) + math.pi) / (2 * math.pi)) * 8) % 8
        rad_bin = 0 if (tx * tx + ty * ty) < (52.0 * 52.0) else 1
        clusters.setdefault(ang_bin * 2 + rad_bin, []).append((tx, ty, tcol))

    tile_els = []
    if not STATIC:
        for cid, c_tiles in sorted(clusters.items()):
            mx = sum(t[0] for t in c_tiles) / len(c_tiles)
            my = sum(t[1] for t in c_tiles) / len(c_tiles)
            dx = rng.randint(-165, 165)
            dy = rng.randint(-165, 165)
            s = (cid % 8) * 0.015
            t_sc = 0.46 + s
            t_bk = 0.72 + s * 0.6
            rects = "".join(
                f'<rect x="{tx - mx - 4.4:.1f}" y="{ty - my - 4.4:.1f}" width="8.8" height="8.8" rx="1.8" fill="{tcol}"/>'
                for (tx, ty, tcol) in c_tiles
            )
            smil = (
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0,0;0,0;{dx},{dy};{dx},{dy};0,0;0,0" '
                f'keyTimes="0;0.34;{t_sc:.3f};0.60;{t_bk:.3f};1" '
                f'dur="10s" repeatCount="indefinite"/>'
                f'<animateTransform attributeName="transform" type="scale" additive="sum" '
                f'values="1;1;0.4;0.4;1;1" '
                f'keyTimes="0;0.34;{t_sc:.3f};0.60;{t_bk:.3f};1" '
                f'dur="10s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
                f'keyTimes="0;0.24;0.32;0.82;0.92;1" '
                f'dur="10s" repeatCount="indefinite"/>'
            )
            tile_els.append(
                f'<g transform="translate({cx + mx:.1f},{cy + my:.1f})">'
                f'<g opacity="0">{smil}{rects}</g></g>'
            )

    rx = 452
    eyebrow_txt = "THE ENGINEER FOR HUMANS & AI AGENTS"
    ew = fm.measure(eyebrow_txt, "Fragment Mono", 400, 11.5) + 28
    eyebrow = (
        f'<rect x="{rx}" y="44" width="{ew:.1f}" height="26" rx="13" fill="{th.surface_alt}" stroke="{th.border}" stroke-width="1.2"/>'
        f'<circle cx="{rx + 14}" cy="57" r="3.5" fill="{th.tangerine}"/>'
        + c.mono(rx + 23, 61, eyebrow_txt, size=11.5, fill=th.accent_text)
    )

    note = (
        c.hand(1148, 60, "start here", size=24, fill=th.accent_text, anchor="end", rotate=-4.5)
        + hand_arrow("M1156 58 Q1196 58 1202 88", "M1196 81 L1202 90 L1209 82", th.tangerine)
    )

    greet = "Hi, I'm "
    gw = fm.measure(greet, "Gabarito", 800, 62)
    nw = fm.measure(PROFILE["name"], "Gabarito", 800, 62)
    swash_fill = "#FACC15" if th.is_light else "#715206"
    swash_stroke = "#F5B800" if th.is_light else "#FACC15"
    name_svg = (
        marker_swash(rx + gw - 6, 98, nw + 16, 46, fill=swash_fill, stroke=swash_stroke)
        + c.text(rx, 138, greet, weight=800, size=62, fill=th.text)
        + c.text(rx + gw, 138, PROFILE["name"], weight=800, size=62, fill=th.text)
    )

    role_svgs = []
    max_role_w = 0.0
    for i, r in enumerate(PROFILE["roles"]):
        rw = fm.measure(r, "Fragment Mono", 400, 19)
        max_role_w = max(max_role_w, rw)
        c.track(r, "Fragment Mono", 400)
        if STATIC:
            if i == 0:
                role_svgs.append(
                    f'<text x="{rx + 28}" y="191" font-family="\'Fragment Mono\', monospace" font-size="19" fill="{th.text}">{esc(r)}</text>'
                )
        else:
            vals = ";".join("1" if k == i else "0" for k in range(4)) + (";1" if i == 0 else ";0")
            role_svgs.append(
                f'<text x="{rx + 28}" y="191" font-family="\'Fragment Mono\', monospace" font-size="19" fill="{th.text}" opacity="{"1" if i == 0 else "0"}">'
                f'<animate attributeName="opacity" values="{vals}" keyTimes="0;0.25;0.5;0.75;1" calcMode="discrete" dur="12s" repeatCount="indefinite"/>'
                f'{esc(r)}</text>'
            )
    cursor_x = rx + 28 + max_role_w + 8
    cur_anim = "" if STATIC else '<animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="0.85s" repeatCount="indefinite"/>'

    prompt_bar = (
        f'<rect x="{rx}" y="162" width="465" height="44" rx="11" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.5"/>'
        + c.mono(rx + 12, 190, ">_", size=15, fill=th.tangerine)
        + "".join(role_svgs)
        + f'<rect x="{cursor_x:.1f}" y="174" width="10" height="20" rx="2" fill="{th.tangerine}">{cur_anim}</rect>'
        + marker_underline(rx + 26, 198, min(260, max_role_w + 10), th.tangerine)
    )

    info_items = [
        (
            f'<path d="M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5c-1.4 0-2.5-1.1-2.5-2.5S10.6 6.5 12 6.5s2.5 1.1 2.5 2.5-1.1 2.5-2.5 2.5z" fill="{th.tangerine}"/>',
            PROFILE["location"],
            246,
        ),
        (
            f'<path d="M12 3L1 9l11 6 9-4.91V17h2V9L12 3zm-7 9.18V16l7 3.82L19 16v-3.82l-7 3.82-7-3.82z" fill="{th.yellow_text}"/>',
            PROFILE["college"],
            278,
        ),
        (
            f'<path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8L12 2z" fill="{th.sage_text}"/>',
            f"Exploring {PROFILE['learning']}",
            310,
        ),
    ]
    info_svg = []
    for path_d, label, iy in info_items:
        info_svg.append(
            f'<g transform="translate({rx},{iy - 15}) scale(0.75)">{path_d}</g>'
            + c.text(rx + 26, iy, label, weight=500, size=15.5, fill=th.muted)
        )

    stats_pills = [
        ("Followers", str(data["followers"]), th.tangerine),
        ("Stars", str(data["stars"]), th.butter),
        ("Repos", str(data["public_repos"]), th.sage),
        ("Yearly Contribs", str(data["total_contributions"]), th.blush),
    ]
    px_cur = rx
    pills_svg = []
    for lbl, val, col in stats_pills:
        txt = f"{val} {lbl}"
        tw = fm.measure(txt, "Fragment Mono", 400, 12.5)
        pw = tw + 34
        pills_svg.append(
            f'<rect x="{px_cur + 3:.1f}" y="347" width="{pw:.1f}" height="34" rx="10" fill="{th.shadow}"/>'
            f'<rect x="{px_cur:.1f}" y="344" width="{pw:.1f}" height="34" rx="10" fill="{th.surface}" stroke="{th.card_stroke}" stroke-width="1.6"/>'
            f'<circle cx="{px_cur + 14:.1f}" cy="361" r="4" fill="{col}"/>'
            + c.mono(px_cur + 24, 365.5, txt, size=12.5, fill=th.text)
        )
        px_cur += pw + 14

    if data.get("is_sample"):
        pills_svg.append(c.mono(1240, 422, "sample data (offline fallback)", size=11, fill=th.muted, anchor="end"))

    st_text = PROFILE["status"]
    st_w = fm.measure(st_text, "Fragment Mono", 400, 12) + 34
    status_bubble = (
        f'<rect x="{cx + 46}" y="{cy + 91}" width="{st_w:.1f}" height="28" rx="14" fill="{th.shadow}"/>'
        f'<rect x="{cx + 43}" y="{cy + 88}" width="{st_w:.1f}" height="28" rx="14" fill="{th.surface}" stroke="{th.card_stroke}" stroke-width="1.6"/>'
        + recording_dot(cx + 58, cy + 102, th.tangerine, r=3.8)
        + c.mono(cx + 68, cy + 106, st_text, size=12, fill=th.text)
    )

    ring_anim = "" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="12s" repeatCount="indefinite"/>'
    orbit_rot = "" if STATIC else f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="36s" repeatCount="indefinite"/>'
    av_anim = "" if STATIC else '<animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;0.24;0.34;0.82;0.92;1" dur="10s" repeatCount="indefinite"/>'
    sweep_el = "" if STATIC else (
        f'<g opacity="0">'
        f'<animateTransform attributeName="transform" type="translate" values="-220,-220;-220,-220;220,220;220,220" keyTimes="0;0.05;0.22;1" dur="10s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;0.04;0.13;0.23;1" dur="10s" repeatCount="indefinite"/>'
        f'<rect x="{cx - 120}" y="{cy - 20}" width="240" height="44" transform="rotate(-35 {cx} {cy})" fill="url(#sweepGrad)"/>'
        f'</g>'
    )

    body = f"""
    {sf_bg}
    {''.join(radial_parts)}
    <circle cx="{cx}" cy="{cy}" r="130" fill="none" stroke="{th.border}" stroke-width="1.5" stroke-dasharray="5 5"/>
    <g>{orbit_rot}{''.join(orbit_items)}</g>
    <circle cx="{cx}" cy="{cy}" r="106" fill="none" stroke="url(#ringGrad)" stroke-width="5" stroke-dasharray="220 90 140 60">{ring_anim}</circle>
    <circle cx="{cx}" cy="{cy}" r="96" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="2"/>
    <g clip-path="url(#avClip)">
      {''.join(tile_els)}
      <g opacity="1">{av_anim}<image href="{avatar_b64}" x="{cx - 94}" y="{cy - 94}" width="188" height="188"/></g>
      {sweep_el}
    </g>
    {status_bubble}
    {eyebrow}
    {note}
    {name_svg}
    {prompt_bar}
    {''.join(info_svg)}
    {''.join(pills_svg)}
    """
    return c.render(body, defs=defs, title=f"{PROFILE['name']} GitHub Profile Header")


# ---------------------------------------------------------------------------
# Card 02: About as Chat App (Always crisp opacity=1 for early bubbles!)
# ---------------------------------------------------------------------------
def render_card_02(fm: FontManager, th: Theme, mini_avatar_b64: str) -> str:
    W, H = 1280, 610
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5, ruled=True)
    pill_svg, pw = step_pill(c, W - 26, 28, "02 · QUICK ANSWER", th, th.tangerine)
    # Re-align pill right edge cleanly at W - 32
    pill_x = W - 32 - pw
    pill_svg, _ = step_pill(c, pill_x, 32, "02 · QUICK ANSWER", th, th.tangerine)

    hdr = (
        f'<rect x="9" y="9" width="{W - 23}" height="74" rx="14" fill="{th.surface}"/>'
        f'<rect x="9" y="63" width="{W - 23}" height="20" fill="{th.surface}"/>'
        f'<line x1="9" y1="83" x2="{W - 14}" y2="83" stroke="{th.card_stroke}" stroke-width="1.5"/>'
        f'<image href="{mini_avatar_b64}" x="30" y="23" width="44" height="44"/>'
        f'<circle cx="52" cy="45" r="22" fill="none" stroke="{th.card_stroke}" stroke-width="1.5"/>'
        + recording_dot(68, 60, th.sage, r=4.5)
        + c.mono(88, 41, ">_", size=13, fill=th.tangerine)
        + c.text(110, 42, PROFILE["name"], weight=800, size=18, fill=th.text)
        + c.hand(88, 65, "online · usually replies in a commit", size=20, fill=th.sage_text)
        + pill_svg
    )

    msgs_svg = []
    y = 104
    loop_s = 18.0
    for idx, (side, msg) in enumerate(PROFILE["chat"]):
        lines = fm.wrap(msg, "Gabarito", 500, 14.5, 620)
        max_lw = max(fm.measure(ln, "Gabarito", 500, 14.5) for ln in lines)
        bw = max_lw + 34
        bh = 22 + len(lines) * 20
        is_q = side == "q"
        bx = 34 if is_q else W - 38 - bw
        bg = th.surface if is_q else th.tangerine
        fg = th.text if is_q else "#FFFFFF"
        b_stroke = th.card_stroke if is_q else (th.ink if th.is_light else "#FF7352")

        txt_els = "".join(
            c.text(bx + 17, y + 25 + li * 20, ln, weight=500 if is_q else 700, size=14.5, fill=fg)
            for li, ln in enumerate(lines)
        )
        bubble_shape = (
            f'<rect x="{bx + 3:.1f}" y="{y + 3}" width="{bw:.1f}" height="{bh}" rx="14" fill="{th.shadow}"/>'
            f'<rect x="{bx:.1f}" y="{y}" width="{bw:.1f}" height="{bh}" rx="14" fill="{bg}" stroke="{b_stroke}" stroke-width="1.5"/>'
        )

        # First 4 bubbles stay full bright opacity=1 at t=0; bubbles 4..7 use pure SMIL typing & reveal
        if idx < 4 or STATIC:
            msgs_svg.append(f"<g>{bubble_shape}{txt_els}</g>")
        else:
            step_i = idx - 4
            t0 = round((0.6 + step_i * 3.4) / loop_s, 3)
            t1 = round((0.6 + step_i * 3.4 + 1.15) / loop_s, 3)
            tx = bx if is_q else W - 38 - 58
            dots = "".join(
                f'<circle cx="{tx + 17 + di * 12:.1f}" cy="{y + 21}" r="3.2" fill="{fg}">'
                f'<animateTransform attributeName="transform" type="translate" values="0,0;0,-4;0,0" keyTimes="0;0.5;1" dur="0.8s" begin="{di * 0.15:.2f}s" repeatCount="indefinite"/>'
                f"</circle>"
                for di in range(3)
            )
            msgs_svg.append(
                f'<g opacity="0">'
                f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{t0:.3f};{t0 + 0.01:.3f};{t1 - 0.01:.3f};{t1:.3f};1" dur="{loop_s}s" repeatCount="indefinite"/>'
                f'<rect x="{tx:.1f}" y="{y + 6}" width="58" height="30" rx="14" fill="{bg}" stroke="{b_stroke}" stroke-width="1.5"/>'
                f"{dots}</g>"
            )
            msgs_svg.append(
                f'<g opacity="0">'
                f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{t1 - 0.01:.3f};{t1 + 0.025:.3f};0.93;0.98;1" dur="{loop_s}s" repeatCount="indefinite"/>'
                f'<animateTransform attributeName="transform" type="translate" values="0,8;0,8;0,0;0,0" keyTimes="0;{t1 - 0.01:.3f};{t1 + 0.03:.3f};1" dur="{loop_s}s" repeatCount="indefinite"/>'
                f"{bubble_shape}{txt_els}</g>"
            )
        y += bh + 14

    body = f"{sf_bg}\n{hdr}\n{''.join(msgs_svg)}"
    return c.render(body, defs=sf_defs, title="About Jinanshi Chat")


# ---------------------------------------------------------------------------
# Card 03: Tech Stack (Clipy Multi-Layer Bento Studio)
# ---------------------------------------------------------------------------
def render_card_03(fm: FontManager, th: Theme, icons: dict) -> str:
    W, H = 1280, 540
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    defs = sf_defs + f"""
    <radialGradient id="creamBall" cx="35%" cy="28%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="62%" stop-color="#FAF6F0"/>
      <stop offset="100%" stop-color="#D0CABE"/>
    </radialGradient>
    """
    ring_centers = [(226, 304), (640, 304), (1054, 304)]
    rx, ry = 166.0, 60.0

    for ri, (rcx, rcy) in enumerate(ring_centers):
        defs += (
            f'<clipPath id="backClip{ri}"><rect x="{rcx - 220}" y="{rcy - 140}" width="440" height="140"/></clipPath>'
            f'<clipPath id="frontClip{ri}"><rect x="{rcx - 220}" y="{rcy}" width="440" height="140"/></clipPath>'
        )

    h1 = "One engineer, "
    h1_w = fm.measure(h1, "Gabarito", 800, 26)
    h2 = "every layer."
    h2_w = fm.measure(h2, "Gabarito", 800, 26)
    sw_fill = "#FACC15" if th.is_light else "#715206"
    sw_stroke = "#F5B800" if th.is_light else "#FACC15"

    pill_svg, pw = step_pill(c, 0, 0, "36 TOOLS · ORBITAL STUDIO", th, th.butter)
    pill_svg, _ = step_pill(c, W - 34 - pw, 34, "36 TOOLS · ORBITAL STUDIO", th, th.butter)

    header = (
        marker_swash(34 + h1_w - 4, 34, h2_w + 10, 26, fill=sw_fill, stroke=sw_stroke)
        + c.text(34, 54, h1, weight=800, size=26, fill=th.text)
        + c.text(34 + h1_w, 54, h2, weight=800, size=26, fill=th.text)
        + c.hand(34 + h1_w + h2_w + 16, 53, "hover-free pure SMIL orbits", size=20, fill=th.muted)
        + pill_svg
    )

    ring_layers = []
    steps = 12
    shadow_op = "0.14" if th.is_light else "0.32"
    pod_w = 392
    for ri, ring in enumerate(PROFILE["rings"]):
        rcx, rcy = ring_centers[ri]
        pod_x = rcx - pod_w / 2
        col = getattr(th, ring["color_key"])

        pod_box = (
            f'<rect x="{pod_x + 3:.1f}" y="89" width="{pod_w}" height="414" rx="12" fill="{th.shadow}"/>'
            f'<rect x="{pod_x:.1f}" y="86" width="{pod_w}" height="414" rx="12" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.5"/>'
            f'<rect x="{pod_x + 14:.1f}" y="100" width="84" height="5" rx="2.5" fill="{col}"/>'
        )

        dur = 22 + ri * 3
        direction = 1 if ri % 2 == 0 else -1

        title_col = th.accent_text if ring["color_key"] == "tangerine" else (th.yellow_text if ring["color_key"] == "butter" else th.sage_text)
        title_el = c.mono(rcx, 128, ring["title"], size=13, fill=title_col, anchor="middle")
        ellipse_bg = (
            f'<ellipse cx="{rcx}" cy="{rcy}" rx="{rx}" ry="{ry}" fill="none" stroke="{col}" stroke-opacity="0.45" '
            f'stroke-width="1.6" stroke-dasharray="6 5"/>'
        )
        hub = (
            f'<ellipse cx="{rcx}" cy="{rcy}" rx="42" ry="18" fill="{th.surface}" stroke="{th.card_stroke}" stroke-width="1.5"/>'
            + c.mono(rcx, rcy + 4, f"RING 0{ri + 1}", size=11, fill=title_col, anchor="middle")
        )

        ball_uses = []
        for idx, slug in enumerate(ring["tools"]):
            ic = icons[slug]
            icon_col = darken_for_cream(ic["hex"])
            base_ang = (idx / 12.0) * 2 * math.pi
            pts, scales, opacs = [], [], []
            for s in range(steps + 1):
                ang = base_ang + direction * (s / steps) * 2 * math.pi
                px = rcx + rx * math.cos(ang)
                py = rcy + ry * math.sin(ang)
                depth = (math.sin(ang) + 1.0) * 0.5
                pts.append(f"{px:.1f},{py:.1f}")
                scales.append(f"{0.64 + depth * 0.44:.2f}")
                opacs.append(f"{0.48 + depth * 0.52:.2f}")

            p0_x = rcx + rx * math.cos(base_ang)
            p0_y = rcy + ry * math.sin(base_ang)
            d0 = (math.sin(base_ang) + 1.0) * 0.5

            if STATIC:
                ball_inner = f'<g id="rb_{ri}_{idx}" transform="translate({p0_x:.1f},{p0_y:.1f}) scale({0.64 + d0 * 0.44:.2f})" opacity="{0.48 + d0 * 0.52:.2f}">'
                anim_tags = ""
            else:
                ball_inner = f'<g id="rb_{ri}_{idx}">'
                anim_tags = (
                    f'<animateTransform attributeName="transform" type="translate" values="{";".join(pts)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animateTransform attributeName="transform" type="scale" additive="sum" values="{";".join(scales)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(opacs)}" dur="{dur}s" repeatCount="indefinite"/>'
                )

            defs += (
                f"{ball_inner}{anim_tags}"
                f'<circle cy="3.2" r="18.5" fill="#0A0D16" opacity="{shadow_op}"/>'
                f'<circle r="18.5" fill="url(#creamBall)" stroke="#0A0D16" stroke-width="1.2"/>'
                f'<ellipse cx="-6" cy="-7" rx="6.5" ry="3.8" transform="rotate(-25 -6 -7)" fill="#FFFFFF" opacity="0.65"/>'
                f'<g transform="translate(-10,-10) scale(0.833)"><path d="{ic["path"]}" fill="{icon_col}"/></g>'
                f"</g>"
            )
            ball_uses.append(f'<use href="#rb_{ri}_{idx}"/>')

        ring_layers.append(
            f"{pod_box}\n{title_el}\n{ellipse_bg}\n"
            f'<g clip-path="url(#backClip{ri})">{"".join(ball_uses)}</g>\n'
            f"{hub}\n"
            f'<g clip-path="url(#frontClip{ri})">{"".join(ball_uses)}</g>'
        )

    legend_rows = []
    for ri, ring in enumerate(PROFILE["rings"]):
        rcx = ring_centers[ri][0]
        r1 = " · ".join(icons[s]["title"] for s in ring["tools"][0:4])
        r2 = " · ".join(icons[s]["title"] for s in ring["tools"][4:8])
        r3 = " · ".join(icons[s]["title"] for s in ring["tools"][8:12])
        legend_rows.append(c.mono(rcx, 444, r1, size=10, fill=th.muted, anchor="middle"))
        legend_rows.append(c.mono(rcx, 462, r2, size=10, fill=th.muted, anchor="middle"))
        legend_rows.append(c.mono(rcx, 480, r3, size=10, fill=th.muted, anchor="middle"))

    body = f"{sf_bg}\n{header}\n{''.join(ring_layers)}\n{''.join(legend_rows)}"
    return c.render(body, defs=defs, title="Tech Stack 3D Rings")


# ---------------------------------------------------------------------------
# Card 04a: GitHub Stats
# ---------------------------------------------------------------------------
def render_card_04a(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 630, 366
    c = CardCanvas(fm, th, W, H)

    score = data["commits"] * 1.0 + data["prs"] * 4.0 + data["stars"] * 5.0 + data["followers"] * 2.0
    if score >= 800:
        rank = "S"
    elif score >= 450:
        rank = "A+"
    elif score >= 250:
        rank = "A"
    elif score >= 140:
        rank = "A-"
    elif score >= 70:
        rank = "B+"
    else:
        rank = "B"

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=14, pad=8, shadow=5)
    defs = sf_defs + """
    <linearGradient id="coinGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FEF08A"/>
      <stop offset="50%" stop-color="#FACC15"/>
      <stop offset="100%" stop-color="#CA8A04"/>
    </linearGradient>
    <linearGradient id="coinRim" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF4D29"/>
      <stop offset="100%" stop-color="#9A3412"/>
    </linearGradient>
    """

    header = (
        c.text(32, 46, "GitHub Stats", weight=800, size=23, fill=th.text)
        + marker_underline(32, 52, 130, th.tangerine)
        + c.mono(596, 44, "LOG-SCALED 3D METRICS", size=11, fill=th.muted, anchor="end")
    )
    floor = f'<line x1="36" y1="302" x2="404" y2="302" stroke="{th.card_stroke}" stroke-width="1.6"/>'

    metrics = [
        ("Commits", data["commits"], th.tangerine, lerp_color(th.tangerine, "#000000", 0.25), lerp_color(th.tangerine, "#FFFFFF", 0.22)),
        ("PRs", data["prs"], th.butter, lerp_color(th.butter, "#000000", 0.25), lerp_color(th.butter, "#FFFFFF", 0.22)),
        ("Issues", data["issues"], th.sage, lerp_color(th.sage, "#000000", 0.25), lerp_color(th.sage, "#FFFFFF", 0.22)),
        ("Stars", data["stars"], th.blush, lerp_color(th.blush, "#000000", 0.25), lerp_color(th.blush, "#FFFFFF", 0.22)),
    ]
    max_log = max(math.log1p(m[1]) for m in metrics) or 1.0
    bars_svg = []
    for i, (lbl, val, front_col, side_col, top_col) in enumerate(metrics):
        bx = 62 + i * 86
        by_floor = 298
        bh = 36 + (math.log1p(val) / max_log) * 145
        bw, dx, dy = 38, 14, -10
        top_y = by_floor - bh

        delay = round(i * 0.14, 2)
        drop_dy = round(bh * 0.65, 1)
        bar_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="scale" values="1,1;1,1;1,0.35;1,1;1,1" '
            f'keyTimes="0;0.10;0.24;0.42;1" dur="5.5s" begin="{delay}s" repeatCount="indefinite"/>'
        )
        val_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="translate" values="0,0;0,0;0,{drop_dy};0,0;0,0" '
            f'keyTimes="0;0.10;0.24;0.42;1" dur="5.5s" begin="{delay}s" repeatCount="indefinite"/>'
        )
        bar_g = (
            f'<g transform="translate({bx},{by_floor})">'
            f'<g>{bar_anim}'
            f'<polygon points="0,0 {bw},0 {bw},{-bh:.1f} 0,{-bh:.1f}" fill="{front_col}"/>'
            f'<polygon points="{bw},0 {bw + dx},{dy} {bw + dx},{-bh + dy:.1f} {bw},{-bh:.1f}" fill="{side_col}"/>'
            f'<polygon points="0,{-bh:.1f} {bw},{-bh:.1f} {bw + dx},{-bh + dy:.1f} {dx},{-bh + dy:.1f}" fill="{top_col}"/>'
            f"</g></g>"
        )
        val_svg = f'<g>{val_anim}' + c.mono(bx + bw / 2 + 5, top_y - 18, str(val), size=14, fill=th.text, anchor="middle") + "</g>"
        lbl_svg = c.mono(bx + bw / 2 + 4, by_floor + 24, lbl, size=12, fill=th.muted, anchor="middle")
        bars_svg.append(bar_g + val_svg + lbl_svg)

    coin_cx, coin_cy = 508, 186
    coin_anim = "" if STATIC else (
        '<animateTransform attributeName="transform" type="scale" values="1,1;1,1;0.08,1;1,1" '
        'keyTimes="0;0.68;0.82;1" dur="6s" repeatCount="indefinite"/>'
    )
    coin = (
        marker_circle(coin_cx, coin_cy, 74, 72, th.tangerine, animate=True)
        + f'<g transform="translate({coin_cx},{coin_cy})">'
        f'<g>{coin_anim}'
        f'<circle cx="4" cy="4" r="60" fill="url(#coinRim)"/>'
        f'<circle cx="0" cy="0" r="60" fill="url(#coinGold)" stroke="#0A0D16" stroke-width="2"/>'
        f'<circle cx="0" cy="0" r="49" fill="none" stroke="#92400E" stroke-opacity="0.45" stroke-width="1.5" stroke-dasharray="4 3"/>'
        + c.text(0, 18, rank, weight=800, size=48, fill="#0A0D16", anchor="middle")
        + f"</g></g>"
        + c.hand(coin_cx, 288, "rank grade", size=22, fill=th.accent_text, anchor="middle", rotate=-3)
    )

    body = f"{sf_bg}\n{header}\n{floor}\n{''.join(bars_svg)}\n{coin}"
    return c.render(body, defs=defs, title="GitHub Stats Isometric 3D")


# ---------------------------------------------------------------------------
# Card 04b: Most Used Languages
# ---------------------------------------------------------------------------
def render_card_04b(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 630, 366
    c = CardCanvas(fm, th, W, H)

    langs = data["languages"][:6]
    total_b = sum(l["bytes"] for l in langs) or 1
    palette_cycle = [th.tangerine, th.butter, th.sage, th.blush, th.pitch, th.muted]

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=14, pad=8, shadow=5)
    header = (
        c.text(32, 46, "Most Used Languages", weight=800, size=23, fill=th.text)
        + marker_underline(32, 52, 195, th.butter)
        + c.mono(596, 44, "BY REPO BYTES", size=11, fill=th.muted, anchor="end")
    )

    cx, cy = 194, 198
    rx, ry = 130.0, 67.0
    irx, iry = 65.0, 33.5
    extrude = 24.0

    ang_cur = -math.pi * 0.75
    walls_svg = []
    legend_svg = []

    for idx, lang in enumerate(langs):
        frac = lang["bytes"] / total_b
        sweep = frac * 2 * math.pi
        a0 = ang_cur
        a1 = ang_cur + sweep
        ang_cur = a1

        col = palette_cycle[idx % len(palette_cycle)]
        wall_col = lerp_color(col, "#000000", 0.35 if th.is_light else 0.42)
        large = 1 if sweep > math.pi else 0

        x0, y0 = cx + rx * math.cos(a0), cy + ry * math.sin(a0)
        x1, y1 = cx + rx * math.cos(a1), cy + ry * math.sin(a1)
        ix0, iy0 = cx + irx * math.cos(a0), cy + iry * math.sin(a0)
        ix1, iy1 = cx + irx * math.cos(a1), cy + iry * math.sin(a1)

        top_path = (
            f"M {x0:.2f} {y0:.2f} A {rx} {ry} 0 {large} 1 {x1:.2f} {y1:.2f} "
            f"L {ix1:.2f} {iy1:.2f} A {irx} {iry} 0 {large} 0 {ix0:.2f} {iy0:.2f} Z"
        )

        front_segs = []
        for lo, hi in [(0.0, math.pi), (2 * math.pi, 3 * math.pi)]:
            s0, s1 = max(a0, lo), min(a1, hi)
            if s1 > s0 + 0.02:
                front_segs.append((s0, s1))
        inner_segs = []
        for lo, hi in [(-math.pi, 0.0), (math.pi, 2 * math.pi)]:
            s0, s1 = max(a0, lo), min(a1, hi)
            if s1 > s0 + 0.02:
                inner_segs.append((s0, s1))

        wall_parts = []
        for s0, s1 in inner_segs:
            sx0, sy0 = cx + irx * math.cos(s0), cy + iry * math.sin(s0)
            sx1, sy1 = cx + irx * math.cos(s1), cy + iry * math.sin(s1)
            sl = 1 if (s1 - s0) > math.pi else 0
            wall_parts.append(
                f"M {sx0:.2f} {sy0:.2f} A {irx} {iry} 0 {sl} 1 {sx1:.2f} {sy1:.2f} "
                f"L {sx1:.2f} {sy1 + extrude:.2f} A {irx} {iry} 0 {sl} 0 {sx0:.2f} {sy0 + extrude:.2f} Z"
            )
        for s0, s1 in front_segs:
            sx0, sy0 = cx + rx * math.cos(s0), cy + ry * math.sin(s0)
            sx1, sy1 = cx + rx * math.cos(s1), cy + ry * math.sin(s1)
            sl = 1 if (s1 - s0) > math.pi else 0
            wall_parts.append(
                f"M {sx0:.2f} {sy0:.2f} A {rx} {ry} 0 {sl} 1 {sx1:.2f} {sy1:.2f} "
                f"L {sx1:.2f} {sy1 + extrude:.2f} A {rx} {ry} 0 {sl} 0 {sx0:.2f} {sy0 + extrude:.2f} Z"
            )

        delay = round(idx * 0.14, 2)
        depth_key = math.sin((a0 + a1) * 0.5)
        if STATIC:
            sl_anim = ""
            static_tr = ' transform="translate(0,-6)"' if idx == 0 else ""
        elif idx == 0:
            static_tr = ""
            sl_anim = (
                '<animateTransform attributeName="transform" type="translate" '
                'values="0,-18;0,0;0,-12;0,-12;0,0;0,-16;0,0" '
                'keyTimes="0;0.18;0.38;0.58;0.74;0.88;1" dur="6.5s" repeatCount="indefinite"/>'
            )
        else:
            static_tr = ""
            sl_anim = (
                '<animateTransform attributeName="transform" type="translate" '
                'values="0,-18;0,0;0,0;0,-14;0,0" '
                f'keyTimes="0;0.18;0.74;0.88;1" dur="6.5s" begin="{delay}s" repeatCount="indefinite"/>'
            )
        group = (
            f"<g{static_tr}>{sl_anim}"
            + "".join(f'<path d="{wp}" fill="{wall_col}"/>' for wp in wall_parts)
            + f'<path d="{top_path}" fill="{col}" stroke="{th.surface}" stroke-width="1.3"/>'
            + "</g>"
        )
        walls_svg.append((depth_key, group))

        ly = 116 + idx * 38
        pct = f"{frac * 100:.1f}%"
        pct_col = th.accent_text if idx == 0 else (th.yellow_text if idx == 1 else (th.sage_text if idx == 2 else (th.blue_text if idx == 3 else th.muted)))
        legend_svg.append(
            f'<rect x="372" y="{ly - 12}" width="12" height="12" rx="3" fill="{col}" stroke="{th.card_stroke}" stroke-width="1"/>'
            + c.text(394, ly - 1, lang["name"], weight=700, size=14, fill=th.text)
            + c.mono(592, ly - 1, pct, size=13.5, fill=pct_col, anchor="end")
            + f'<rect x="372" y="{ly + 8}" width="220" height="5" rx="2.5" fill="{th.surface_alt}"/>'
            + f'<rect x="372" y="{ly + 8}" width="{max(6, 220 * frac):.1f}" height="5" rx="2.5" fill="{col}"/>'
        )

    ordered_slices = [g for _, g in sorted(walls_svg, key=lambda item: item[0])]
    body = f"{sf_bg}\n{header}\n{''.join(ordered_slices)}\n{''.join(legend_svg)}"
    return c.render(body, defs=sf_defs, title="Most Used Languages 3D Donut")


# ---------------------------------------------------------------------------
# Card 05: Streak Card (clipy.online Big-Number Strip + Pure SMIL)
# ---------------------------------------------------------------------------
def render_card_05(fm: FontManager, th: Theme, data: dict, cal: dict) -> str:
    W, H = 1280, 228
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=14, pad=8, shadow=5)
    curr_len, curr_s, curr_e = cal["current"]
    long_len, long_s, long_e = cal["longest"]
    r_s, r_e = cal["range"]
    total = data["total_contributions"]

    divs = (
        f'<line x1="426" y1="32" x2="426" y2="192" stroke="{th.border}" stroke-width="1.5" stroke-dasharray="5 5"/>'
        f'<line x1="854" y1="32" x2="854" y2="192" stroke="{th.border}" stroke-width="1.5" stroke-dasharray="5 5"/>'
    )

    left = (
        c.mono(213, 52, "TOTAL CONTRIBUTIONS", size=12, fill=th.muted, anchor="middle")
        + c.text(213, 124, f"{total:,}", weight=800, size=58, fill=th.tangerine, anchor="middle")
        + marker_underline(165, 130, 96, th.butter)
        + c.mono(213, 174, f"{fmt_date(r_s)} – {fmt_date(r_e)}", size=12, fill=th.muted, anchor="middle")
    )

    cx, cy = 640, 104
    circ = 2 * math.pi * 54
    fill_ratio = min(1.0, max(0.15, curr_len / max(long_len, 7)))
    target_off = circ * (1 - fill_ratio)
    flame_anim = "" if STATIC else (
        '<animateTransform attributeName="transform" type="scale" values="1,1;1.1,0.92;1,1" '
        'keyTimes="0;0.5;1" dur="1.4s" repeatCount="indefinite"/>'
    )
    ring_anim = "" if STATIC else (
        f'<animate attributeName="stroke-dashoffset" values="{target_off:.1f};{target_off:.1f};{circ:.1f};{target_off:.1f};{target_off:.1f}" '
        f'keyTimes="0;0.68;0.74;0.90;1" dur="7s" repeatCount="indefinite"/>'
    )
    flame = (
        f'<g transform="translate({cx},{cy - 54})"><g>{flame_anim}'
        f'<path d="M0 -18 C8 -8 12 -1 10 7 C9 13 4 17 0 17 C-6 17 -11 12 -10 5 C-9 -2 -3 -8 0 -18 Z" fill="{th.tangerine}"/>'
        f'<path d="M0 -8 C4 -2 6 3 5 8 C4 12 2 14 0 14 C-3 14 -5 11 -5 7 C-4 2 -1 -3 0 -8 Z" fill="{th.butter}"/>'
        f"</g></g>"
    )
    center = (
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{th.surface_alt}" stroke-width="7.5"/>'
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{th.butter}" stroke-width="7.5" stroke-linecap="round" '
        f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{target_off:.1f}" transform="rotate(-90 {cx} {cy})">{ring_anim}</circle>'
        + flame
        + c.text(cx, cy + 16, str(curr_len), weight=800, size=40, fill=th.text, anchor="middle")
        + c.mono(cx, 180, "CURRENT STREAK", size=12, fill=th.yellow_text, anchor="middle")
        + c.mono(cx, 198, f"{fmt_date(curr_s)} – {fmt_date(curr_e)}", size=11.5, fill=th.muted, anchor="middle")
    )

    right = (
        c.mono(1067, 52, "LONGEST STREAK", size=12, fill=th.muted, anchor="middle")
        + marker_circle(1067, 108, 56, 36, th.sage, animate=True)
        + c.text(1067, 126, f"{long_len}d", weight=800, size=58, fill=th.sage_text, anchor="middle")
        + c.mono(1067, 174, f"{fmt_date(long_s)} – {fmt_date(long_e)}", size=12, fill=th.muted, anchor="middle")
    )

    body = f"{sf_bg}\n{divs}\n{left}\n{center}\n{right}"
    return c.render(body, defs=sf_defs, title="Contribution Streak")


# ---------------------------------------------------------------------------
# Card 06: Contribution Tetris
# ---------------------------------------------------------------------------
def render_card_06(fm: FontManager, th: Theme, data: dict, cal: dict) -> str:
    W, H = 1280, 370
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    gx, gy = 76, 118
    pitch, cell = 21.5, 17.5
    days = cal["days"]
    max_cnt = max((d["contributionCount"] for d in days), default=1) or 1
    weeks = data["weeks"]

    pill_svg, pw = step_pill(c, 0, 0, f"{data['total_contributions']} CONTRIBUTIONS IN LAST YEAR", th, th.tangerine)
    pill_svg, _ = step_pill(c, W - 34 - pw, 28, f"{data['total_contributions']} CONTRIBUTIONS IN LAST YEAR", th, th.tangerine)
    header = (
        c.text(34, 48, "Contribution Tetris", weight=800, size=24, fill=th.text)
        + marker_underline(34, 54, 195, th.sage)
        + c.hand(242, 47, "drop & rebuild", size=21, fill=th.muted)
        + pill_svg
    )

    months_svg = []
    last_m = ""
    last_mx = -100.0
    for wi, w in enumerate(weeks[:53]):
        first_d = w["contributionDays"][0]["date"]
        m_name = datetime.strptime(first_d, "%Y-%m-%d").strftime("%b")
        mx = gx + wi * pitch
        if m_name != last_m and (mx - last_mx) >= 36:
            months_svg.append(c.mono(mx, gy - 12, m_name, size=11.5, fill=th.muted))
            last_m = m_name
            last_mx = mx

    wday_svg = (
        c.mono(32, gy + 1 * pitch + 13, "Mon", size=11, fill=th.muted)
        + c.mono(32, gy + 3 * pitch + 13, "Wed", size=11, fill=th.muted)
        + c.mono(32, gy + 5 * pitch + 13, "Fri", size=11, fill=th.muted)
    )

    cols_svg = []
    num_cols = min(53, len(weeks))
    for col_idx in range(num_cols):
        col_cells = []
        for row_idx, d in enumerate(weeks[col_idx]["contributionDays"]):
            cx_cell = gx + col_idx * pitch
            cy_cell = gy + row_idx * pitch
            col_c = heat_color(d["contributionCount"], max_cnt, th.heat)
            if d["date"] == cal["today"]:
                pulse = "" if STATIC else '<animate attributeName="stroke-opacity" values="1;0.3;1" keyTimes="0;0.5;1" dur="2s" repeatCount="indefinite"/>'
                col_cells.append(
                    f'<rect x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" '
                    f'fill="{col_c}" stroke="{th.card_stroke}" stroke-width="1.8">{pulse}</rect>'
                )
            else:
                col_cells.append(
                    f'<rect x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" fill="{col_c}"/>'
                )
        if STATIC:
            cols_svg.append(f'<g>{"".join(col_cells)}</g>')
        else:
            t_drop = 0.32 + (col_idx / max(1, num_cols - 1)) * 0.48
            t_pre = t_drop - 0.015
            t_hit = t_drop + 0.045
            t_settle = t_drop + 0.065
            col_smil = (
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0,0;0,0;0,14;0,-84;0,-84;0,4;0,0;0,0" '
                f'keyTimes="0;0.18;0.26;{t_pre:.3f};{t_drop:.3f};{t_hit:.3f};{t_settle:.3f};1" '
                f'dur="12s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="1;1;0;0;1;1" '
                f'keyTimes="0;0.18;0.26;{t_pre:.3f};{t_drop:.3f};1" '
                f'dur="12s" repeatCount="indefinite"/>'
            )
            cols_svg.append(f'<g opacity="1">{col_smil}{"".join(col_cells)}</g>')

    rail_y = gy - 40
    end_x = gx + 52 * pitch + cell / 2
    start_x = gx + cell / 2
    travel_dx = end_x - start_x
    crane_anim = "" if STATIC else (
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0,0;0,0;0,0;{travel_dx:.1f},0;{travel_dx:.1f},0;0,0" '
        f'keyTimes="0;0.28;0.32;0.80;0.90;1" dur="12s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.35;0.35;1;1;0.35;0.35" '
        f'keyTimes="0;0.28;0.32;0.80;0.90;1" dur="12s" repeatCount="indefinite"/>'
    )
    crane_tr = f' transform="translate({travel_dx:.1f},0)"' if STATIC else ""
    crane = (
        f'<line x1="{gx - 8}" y1="{rail_y}" x2="{end_x + 16:.1f}" y2="{rail_y}" stroke="{th.rail}" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="6 4"/>'
        f'<g{crane_tr}>{crane_anim}'
        f'<rect x="{start_x - 16:.1f}" y="{rail_y - 8}" width="32" height="14" rx="4" fill="{th.butter}" stroke="{th.card_stroke}" stroke-width="1.3"/>'
        f'<line x1="{start_x:.1f}" y1="{rail_y + 6}" x2="{start_x:.1f}" y2="{rail_y + 18}" stroke="{th.card_stroke}" stroke-width="1.8"/>'
        f'<path d="M{start_x - 8:.1f} {rail_y + 18} L{start_x:.1f} {rail_y + 14} L{start_x + 8:.1f} {rail_y + 18}" fill="none" stroke="{th.tangerine}" stroke-width="2"/>'
        f'<rect x="{start_x - 6:.1f}" y="{rail_y + 19}" width="12" height="9" rx="2" fill="{th.tangerine}"/>'
        f"</g>"
    )

    pk = cal["peak"]
    pk_x = gx + pk["col"] * pitch + cell / 2
    pk_y = gy + pk["row"] * pitch
    pk_txt = f"Peak: {pk['contributionCount']} on {pk['date']}"
    pk_w = fm.measure(pk_txt, "Fragment Mono", 400, 11.5) + 22
    tip_x = max(gx, min(W - 34 - pk_w, pk_x - pk_w / 2))
    tip_y = gy + 7 * pitch + 16
    tooltip = (
        f'<line x1="{pk_x:.1f}" y1="{pk_y + cell:.1f}" x2="{pk_x:.1f}" y2="{tip_y}" stroke="{th.tangerine}" stroke-dasharray="3 2" stroke-width="1.4"/>'
        f'<rect x="{tip_x + 3:.1f}" y="{tip_y + 3}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.shadow}"/>'
        f'<rect x="{tip_x:.1f}" y="{tip_y}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.butter if th.is_light else th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.4"/>'
        + c.mono(tip_x + 11, tip_y + 16, pk_txt, size=11.5, fill="#0A0D16" if th.is_light else th.yellow_text)
    )

    leg_x, leg_y = 1044, 322
    leg = [c.mono(leg_x, leg_y + 13, "Less", size=11.5, fill=th.muted)]
    for hi, hcol in enumerate(th.heat):
        leg.append(f'<rect x="{leg_x + 38 + hi * 22}" y="{leg_y}" width="16" height="16" rx="3.5" fill="{hcol}" stroke="{th.border}" stroke-width="0.8"/>')
    leg.append(c.mono(leg_x + 38 + 6 * 22 + 6, leg_y + 13, "More", size=11.5, fill=th.muted))

    defs = sf_defs + f"""
    <clipPath id="tetrisClip"><rect x="{gx}" y="{gy}" width="{53 * pitch:.1f}" height="{7 * pitch:.1f}" rx="4"/></clipPath>
    <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFF7E6" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    sweep_layer = "" if STATIC else (
        f'<g clip-path="url(#tetrisClip)">'
        f'<rect x="{gx - 120}" y="{gy}" width="120" height="{7 * pitch:.1f}" fill="url(#tetrisSweep)">'
        f'<animateTransform attributeName="transform" type="translate" values="0,0;0,0;1320,0;1320,0" keyTimes="0;0.03;0.18;1" dur="12s" repeatCount="indefinite"/>'
        f"</rect></g>"
    )

    body = (
        f"{sf_bg}\n{header}\n{''.join(months_svg)}\n{wday_svg}\n"
        f"{crane}\n{''.join(cols_svg)}\n{sweep_layer}\n{tooltip}\n{''.join(leg)}"
    )
    return c.render(body, defs=defs, title="Contribution Tetris")


# ---------------------------------------------------------------------------
# Card 07: Last 60 Days 3D Extruded Ribbon
# ---------------------------------------------------------------------------
def render_card_07(fm: FontManager, th: Theme, cal: dict) -> str:
    W, H = 1280, 326
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    last60 = cal["active_days"][-60:]
    max_v = max((d["contributionCount"] for d in last60), default=1) or 1

    pill_svg, pw = step_pill(c, 0, 0, "3D EXTRUDED RIBBON", th, th.blush)
    pill_svg, _ = step_pill(c, W - 34 - pw, 28, "3D EXTRUDED RIBBON", th, th.blush)
    header = (
        c.text(34, 48, "Contribution Activity · Last 60 Days", weight=800, size=24, fill=th.text)
        + marker_underline(34, 54, 240, th.blush)
        + pill_svg
    )

    x0, y0 = 78.0, 272.0
    dx_step = 18.4
    depth_dx, depth_dy = 34.0, -24.0

    grid = []
    for r in range(4):
        frac = r / 3.0
        gy_l = y0 + depth_dy * frac
        gx_l = x0 + depth_dx * frac
        grid.append(f'<line x1="{gx_l:.1f}" y1="{gy_l:.1f}" x2="{gx_l + 59 * dx_step:.1f}" y2="{gy_l:.1f}" stroke="{th.grid_line}" stroke-width="1"/>')
    for i in range(0, 60, 10):
        px = x0 + i * dx_step
        grid.append(f'<line x1="{px:.1f}" y1="{y0}" x2="{px + depth_dx:.1f}" y2="{y0 + depth_dy:.1f}" stroke="{th.grid_line}" stroke-width="1"/>')
        grid.append(c.mono(px, y0 + 22, last60[i]["date"][5:], size=11, fill=th.muted, anchor="middle"))

    defs = sf_defs + f"""
    <linearGradient id="ribFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{th.tangerine}" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="{th.heat[0]}" stop-opacity="0.88"/>
    </linearGradient>
    """

    front_pts, back_pts = [], []
    peak_i = 0
    for i, d in enumerate(last60):
        cnt = d["contributionCount"]
        if cnt >= last60[peak_i]["contributionCount"]:
            peak_i = i
        h_px = 10.0 + (cnt / max_v) * 148.0
        fx, fy = x0 + i * dx_step, y0 - h_px
        front_pts.append((fx, fy, cnt / max_v))
        back_pts.append((fx + depth_dx, fy + depth_dy))

    wall_coords = [f"{front_pts[0][0]:.1f},{y0}"] + [f"{fx:.1f},{fy:.1f}" for fx, fy, _ in front_pts] + [f"{front_pts[-1][0]:.1f},{y0}"]
    front_wall = f'<polygon points="{" ".join(wall_coords)}" fill="url(#ribFront)"/>'

    roof_quads = []
    for i in range(len(front_pts) - 1):
        fx1, fy1, t1 = front_pts[i]
        fx2, fy2, t2 = front_pts[i + 1]
        bx1, by1 = back_pts[i]
        bx2, by2 = back_pts[i + 1]
        col = lerp_color("#FACC15", "#FF4D29", (t1 + t2) * 0.5)
        roof_quads.append(
            f'<polygon points="{fx1:.1f},{fy1:.1f} {fx2:.1f},{fy2:.1f} {bx2:.1f},{by2:.1f} {bx1:.1f},{by1:.1f}" fill="{col}" stroke="{col}" stroke-width="0.6"/>'
        )

    ridge_path_d = "M " + " L ".join(f"{fx:.1f} {fy:.1f}" for fx, fy, _ in front_pts)
    ridge_line = f'<path d="{ridge_path_d}" fill="none" stroke="{th.butter}" stroke-width="2.2"/>'

    if STATIC:
        rider = f'<circle cx="{front_pts[peak_i][0]:.1f}" cy="{front_pts[peak_i][1]:.1f}" r="5.5" fill="#FFFFFF" stroke="{th.card_stroke}" stroke-width="2"/>'
        rib_scale = ""
        rib_op = ""
    else:
        rider = (
            f'<circle r="5.5" fill="#FFFFFF" stroke="{th.card_stroke}" stroke-width="2">'
            f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_path_d}"/>'
            f"</circle>"
        )
        rib_scale = (
            '<animateTransform attributeName="transform" type="scale" values="1,1;1,1;1,0.28;1,1;1,1" '
            'keyTimes="0;0.74;0.84;0.94;1" dur="8s" repeatCount="indefinite"/>'
        )
        rib_op = '<animate attributeName="opacity" values="1;1;0.45;1;1" keyTimes="0;0.74;0.84;0.94;1" dur="8s" repeatCount="indefinite"/>'

    pk_fx, pk_fy, _ = front_pts[peak_i]
    pk_val = last60[peak_i]["contributionCount"]
    pk_txt = f"Peak: {pk_val} ({last60[peak_i]['date'][5:]})"
    pk_w = fm.measure(pk_txt, "Fragment Mono", 400, 11.5) + 22
    pk_x = max(34.0, min(W - 34 - pk_w, pk_fx - pk_w / 2))
    pk_y = max(62.0, pk_fy + depth_dy - 36)
    peak_tag = (
        f'<line x1="{pk_fx:.1f}" y1="{pk_fy:.1f}" x2="{pk_fx:.1f}" y2="{pk_y + 24:.1f}" stroke="{th.tangerine}" stroke-dasharray="3 2" stroke-width="1.4"/>'
        f'<rect x="{pk_x + 3:.1f}" y="{pk_y + 3:.1f}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.shadow}"/>'
        f'<rect x="{pk_x:.1f}" y="{pk_y:.1f}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.butter if th.is_light else th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.4"/>'
        + c.mono(pk_x + 11, pk_y + 16, pk_txt, size=11.5, fill="#0A0D16" if th.is_light else th.yellow_text)
    )

    ribbon_group = (
        f'<g transform="translate(640,{y0:.1f})"><g>{rib_scale}{rib_op}'
        f'<g transform="translate(-640,{-y0:.1f})">{front_wall}{"".join(roof_quads)}{ridge_line}{rider}</g>'
        f"</g></g>"
    )

    body = f"{sf_bg}\n{header}\n{''.join(grid)}\n{ribbon_group}\n{peak_tag}"
    return c.render(body, defs=defs, title="60-Day Activity 3D Ribbon")


# ---------------------------------------------------------------------------
# Card 08: Trophy Cabinet (Sketchbook Cards + Pure SMIL)
# ---------------------------------------------------------------------------
def render_card_08(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 1280, 316
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    pill_svg, pw = step_pill(c, 0, 0, "AUTO-RANKED BY THRESHOLDS", th, th.butter)
    pill_svg, _ = step_pill(c, W - 34 - pw, 28, "AUTO-RANKED BY THRESHOLDS", th, th.butter)
    header = (
        c.text(34, 48, "Trophy Cabinet", weight=800, size=24, fill=th.text)
        + marker_underline(34, 54, 158, th.butter)
        + pill_svg
    )

    spot_col = "#D69506" if th.is_light else "#FEF08A"
    spot_op = "0.14" if th.is_light else "0.20"
    g1 = "" if STATIC else '<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="4s" repeatCount="indefinite"/>'
    g2 = "" if STATIC else '<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="4.5s" repeatCount="indefinite"/>'
    g3 = "" if STATIC else '<animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="5s" repeatCount="indefinite"/>'
    defs = sf_defs + f"""
    <linearGradient id="spotCone" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{spot_col}" stop-opacity="{spot_op}"/>
      <stop offset="100%" stop-color="{spot_col}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="goldCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#CA8A04"/><stop offset="30%" stop-color="#FACC15"/>
      <stop offset="50%" stop-color="#FEF9C3"/><stop offset="70%" stop-color="#FF4D29"/><stop offset="100%" stop-color="#CA8A04"/>
      {g1}
    </linearGradient>
    <linearGradient id="silverCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#64748B"/><stop offset="30%" stop-color="#E2E8F0"/>
      <stop offset="50%" stop-color="#FFFFFF"/><stop offset="70%" stop-color="#94A3B8"/><stop offset="100%" stop-color="#64748B"/>
      {g2}
    </linearGradient>
    <linearGradient id="bronzeCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#9A3412"/><stop offset="30%" stop-color="#FB923C"/>
      <stop offset="50%" stop-color="#FFEDD5"/><stop offset="70%" stop-color="#FF4D29"/><stop offset="100%" stop-color="#9A3412"/>
      {g3}
    </linearGradient>
    """

    specs = [
        ("Commits", data["commits"], 500, 150),
        ("Stars", data["stars"], 50, 10),
        ("PRs", data["prs"], 40, 10),
        ("Repos", data["public_repos"], 20, 6),
        ("Followers", data["followers"], 50, 10),
        ("Issues", data["issues"], 30, 5),
        ("Years", round(data["years"], 1), 3, 1),
    ]

    trophies_svg = []
    for i, (label, val, gold_t, silver_t) in enumerate(specs):
        cx = 104 + i * 178
        if val >= gold_t:
            grad, rank, accent, next_t = "goldCyl", "S", th.butter, gold_t
        elif val >= silver_t:
            grad, rank, accent, next_t = "silverCyl", "A", th.blush, gold_t
        else:
            grad, rank, accent, next_t = "bronzeCyl", "B", th.tangerine, silver_t

        prog = min(1.0, float(val) / max(next_t, 1))
        delay = round(i * 0.25, 2)
        float_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="translate" values="0,0;0,-7;0,0" '
            f'keyTimes="0;0.5;1" dur="3.4s" begin="{delay}s" repeatCount="indefinite"/>'
        )

        spot = f'<polygon points="{cx - 18},64 {cx + 18},64 {cx + 64},232 {cx - 64},232" fill="url(#spotCone)"/>'
        pedestal = (
            f'<polygon points="{cx - 42},220 {cx + 42},220 {cx + 52},232 {cx - 52},232" fill="{th.pedestal_top}" stroke="{th.border}" stroke-width="1"/>'
            f'<rect x="{cx - 52}" y="232" width="104" height="16" rx="3" fill="{th.pedestal_front}" stroke="{th.card_stroke}" stroke-width="1.3"/>'
        )
        cup = (
            f'<g>{float_anim}'
            f'<path d="M{cx - 24} 116 C{cx - 42} 116 {cx - 42} 146 {cx - 20} 148" fill="none" stroke="url(#{grad})" stroke-width="4.5"/>'
            f'<path d="M{cx + 24} 116 C{cx + 42} 116 {cx + 42} 146 {cx + 20} 148" fill="none" stroke="url(#{grad})" stroke-width="4.5"/>'
            f'<path d="M{cx - 26} 106 L{cx + 26} 106 L{cx + 18} 156 Q{cx} 170 {cx} 170 Q{cx} 170 {cx - 18} 156 Z" fill="url(#{grad})" stroke="{th.card_stroke}" stroke-width="1"/>'
            f'<rect x="{cx - 5}" y="168" width="10" height="22" fill="url(#{grad})"/>'
            f'<rect x="{cx - 20}" y="190" width="40" height="10" rx="3" fill="url(#{grad})" stroke="{th.card_stroke}" stroke-width="1"/>'
            + c.text(cx, 144, rank, weight=800, size=22, fill="#0A0D16", anchor="middle")
            + "</g>"
        )
        meta = (
            c.text(cx, 270, f"{label} ({val})", weight=700, size=13.5, fill=th.text, anchor="middle")
            + f'<rect x="{cx - 46}" y="280" width="92" height="6" rx="3" fill="{th.surface_alt}"/>'
            + f'<rect x="{cx - 46}" y="280" width="{max(6, 92 * prog):.1f}" height="6" rx="3" fill="{accent}"/>'
        )
        trophies_svg.append(spot + pedestal + cup + meta)

    body = f"{sf_bg}\n{header}\n{''.join(trophies_svg)}"
    return c.render(body, defs=defs, title="Trophy Cabinet")


# ---------------------------------------------------------------------------
# Card 09: GitHub Achievements (Sketchbook Hex Badges + Pure SMIL)
# ---------------------------------------------------------------------------
def render_card_09(fm: FontManager, th: Theme, achievements: list[dict], is_sample: bool) -> str:
    W, H = 1280, 272
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    tag = "SCRAPED FROM PROFILE" if not is_sample else "SAMPLE ACHIEVEMENTS"
    pill_svg, pw = step_pill(c, 0, 0, tag, th, th.sage)
    pill_svg, _ = step_pill(c, W - 34 - pw, 28, tag, th, th.sage)
    header = (
        c.text(34, 48, "GitHub Achievements", weight=800, size=24, fill=th.text)
        + marker_underline(34, 54, 210, th.sage)
        + pill_svg
    )

    def hex_points(cx: float, cy: float, r: float) -> str:
        return " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )

    def glyph(slug: str, col: str) -> str:
        if slug == "quickdraw":
            return f'<path d="M4 -20 L-10 2 H0 L-4 20 L12 -3 H2 Z" fill="{col}"/>'
        if slug == "pull-shark":
            return f'<path d="M-16 10 Q-4 -18 8 -18 Q4 0 16 10 Z" fill="{col}"/>'
        if slug == "yolo":
            return f'<path d="M0 -18 C12 -6 10 10 0 16 C-10 10 -12 -6 0 -18 Z" fill="{col}"/>'
        return (
            f'<circle cx="-7" cy="-4" r="7" fill="{col}"/>'
            f'<circle cx="8" cy="-4" r="7" fill="{col}" opacity="0.85"/>'
            f'<path d="M-16 14 Q0 2 16 14" fill="none" stroke="{col}" stroke-width="3.5" stroke-linecap="round"/>'
        )

    colors = [th.tangerine, th.butter, th.sage, th.blush]
    n = len(achievements)
    spacing = min(280, (W - 120) / max(n, 1))
    start_x = W / 2 - ((n - 1) * spacing) / 2

    badges = []
    for i, ach in enumerate(achievements):
        cx, cy = start_x + i * spacing, 148
        col = colors[i % len(colors)]
        delay = round(i * 0.25, 2)
        chip_fg = "#FFFFFF" if (th.is_light and col != th.butter) else "#0A0D16"
        flip_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="scale" values="1,1;1,1;0.14,1;1,1;1,1" '
            f'keyTimes="0;0.66;0.74;0.82;1" dur="7s" begin="{delay}s" repeatCount="indefinite"/>'
        )
        badge = (
            f'<g transform="translate({cx:.1f},{cy})"><g>{flip_anim}'
            f'<polygon points="{hex_points(3, 3, 52)}" fill="{th.shadow}"/>'
            f'<polygon points="{hex_points(0, 0, 52)}" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="2"/>'
            f'<polygon points="{hex_points(0, 0, 42)}" fill="{th.surface}" stroke="{col}" stroke-width="1.8"/>'
            + glyph(ach["slug"], col)
            + f'<rect x="20" y="-48" width="34" height="22" rx="11" fill="{col}" stroke="{th.card_stroke}" stroke-width="1.2"/>'
            + c.mono(37, -33, ach["tier"], size=11.5, fill=chip_fg, anchor="middle")
            + "</g></g>"
            + c.text(cx, 232, ach["title"], weight=700, size=15, fill=th.text, anchor="middle")
        )
        badges.append(badge)

    body = f"{sf_bg}\n{header}\n{''.join(badges)}"
    return c.render(body, defs=sf_defs, title="GitHub Achievements")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming (Pure SMIL + Sketchbook Tiles)
# ---------------------------------------------------------------------------
def render_card_10(fm: FontManager, th: Theme, icons: dict) -> str:
    W, H = 1280, 250
    c = CardCanvas(fm, th, W, H)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=16, pad=8, shadow=5)
    pill_svg, pw = step_pill(c, 0, 0, "PROBLEM SOLVING PLATFORMS", th, th.tangerine)
    pill_svg, _ = step_pill(c, W - 34 - pw, 26, "PROBLEM SOLVING PLATFORMS", th, th.tangerine)
    header = (
        c.text(34, 44, "Competitive Programming", weight=800, size=22, fill=th.text)
        + pill_svg
    )

    defs = sf_defs + """
    <linearGradient id="cardShine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    cards_svg = []
    cw, ch = 290, 156
    for i, plat in enumerate(PROFILE["coding_platforms"]):
        x, y = 32 + i * (cw + 16), 66
        ic = icons[plat["icon"]]
        col = plat["fill"]
        clip_id = f"cpClip{i}"
        defs += f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12"/></clipPath>'
        delay = round(i * 0.4, 2)
        float_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="translate" values="0,0;0,-4;0,0" '
            f'keyTimes="0;0.5;1" dur="4s" begin="{delay}s" repeatCount="indefinite"/>'
        )
        shine_anim = "" if STATIC else (
            f'<animateTransform attributeName="transform" type="translate" values="0,0;0,0;460,0;460,0" '
            f'keyTimes="0;0.45;0.75;1" dur="5.5s" begin="{delay}s" repeatCount="indefinite"/>'
        )

        cards_svg.append(
            f'<g>{float_anim}'
            f'<rect x="{x + 4}" y="{y + 4}" width="{cw}" height="{ch}" rx="12" fill="{th.shadow}"/>'
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.6"/>'
            f'<rect x="{x}" y="{y}" width="{cw}" height="8" rx="4" fill="{col}"/>'
            f'<g clip-path="url(#{clip_id})">'
            f'<g transform="translate({x + cw - 82},{y + ch - 82}) scale(3.4)" opacity="0.10"><path d="{ic["path"]}" fill="{col}"/></g>'
            f'<g>{shine_anim}<rect x="{x - 100}" y="{y - 20}" width="90" height="{ch + 40}" transform="rotate(22 {x} {y})" fill="url(#cardShine)"/></g>'
            f"</g>"
            + c.text(x + 20, y + 36, plat["name"], weight=800, size=20, fill=th.text)
            + c.mono(x + 20, y + 58, plat["handle"], size=12, fill=th.muted)
            + c.text(x + 20, y + 98, plat["metric"], weight=800, size=24, fill=th.text)
            + c.text(x + 20, y + 120, plat["sub"], weight=500, size=12.5, fill=th.muted)
            + f'<rect x="{x + 20}" y="{y + 132}" width="{cw - 40}" height="7" rx="3.5" fill="{th.surface}" stroke="{th.border}" stroke-width="0.8"/>'
            + f'<rect x="{x + 20}" y="{y + 132}" width="{(cw - 40) * plat["progress"]:.1f}" height="7" rx="3.5" fill="{col}"/>'
            + "</g>"
        )

    body = f"{sf_bg}\n{header}\n{''.join(cards_svg)}"
    return c.render(body, defs=defs, title="Competitive Programming Platforms")


# ---------------------------------------------------------------------------
# Card 11: Four Pinned-Repo Style Project Cards
# ---------------------------------------------------------------------------
def render_project_card(fm: FontManager, th: Theme, icons: dict, proj: dict) -> str:
    W, H = 630, 238
    c = CardCanvas(fm, th, W, H)
    col = proj["fill"]

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=14, pad=7, shadow=5)
    ribbon = f'<rect x="7" y="7" width="{W - 19}" height="9" rx="4.5" fill="{col}"/>'

    pub_w = fm.measure("Public", "Fragment Mono", 400, 11.5) + 18
    title_el = c.text(28, 52, proj["name"], weight=800, size=22, fill=th.text)
    title_w = fm.measure(proj["name"], "Gabarito", 800, 22)
    ul = marker_underline(28, 58, min(260, title_w + 8), col)
    pub_x = min(W - 58 - pub_w, 28 + title_w + 14)

    pub_chip = (
        f'<rect x="{pub_x:.1f}" y="33" width="{pub_w:.1f}" height="24" rx="12" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.2"/>'
        + c.mono(pub_x + pub_w / 2, 49, "Public", size=11.5, fill=th.text, anchor="middle")
    )

    desc = (
        c.text(28, 94, proj["line1"], weight=500, size=15, fill=th.muted)
        + c.text(28, 118, proj["line2"], weight=500, size=15, fill=th.muted)
    )

    lang_w = fm.measure(proj["lang"], "Fragment Mono", 400, 12.5) + 32
    lang_bg = "#0A0D16" if th.is_light else "#EEF0F5"
    lang_fg = "#FFFFFF" if th.is_light else "#0A0D16"
    lang_pill = (
        f'<rect x="28" y="168" width="{lang_w:.1f}" height="32" rx="16" fill="{lang_bg}"/>'
        f'<circle cx="44" cy="184" r="4.5" fill="{col}"/>'
        + c.mono(55, 188.5, proj["lang"], size=12.5, fill=lang_fg)
    )

    tx = 28 + lang_w + 10
    tech_chips = []
    for slug in proj["tech"]:
        ic = icons[slug]
        chip_txt = ic["title"]
        tw = fm.measure(chip_txt, "Fragment Mono", 400, 11) + 29
        if tx + tw > W - 28:
            break
        ic_col = darken_for_cream(ic["hex"]) if th.is_light else ic["hex"]
        tech_chips.append(
            f'<rect x="{tx:.1f}" y="170" width="{tw:.1f}" height="28" rx="8" fill="{th.surface_alt}" stroke="{th.border}" stroke-width="1"/>'
            f'<g transform="translate({tx + 7:.1f},176) scale(0.667)"><path d="{ic["path"]}" fill="{ic_col}"/></g>'
            + c.mono(tx + 25, 188, chip_txt, size=11, fill=th.text)
        )
        tx += tw + 7

    arrow_btn = (
        f'<rect x="{W - 56}" y="31" width="30" height="30" rx="8" fill="{th.surface_alt}" stroke="{th.card_stroke}" stroke-width="1.3"/>'
        + c.mono(W - 41, 51, "↗", size=16, fill=th.text, anchor="middle")
    )
    body = (
        sf_bg
        + ribbon
        + title_el
        + ul
        + pub_chip
        + arrow_btn
        + desc
        + lang_pill
        + "".join(tech_chips)
    )
    return c.render(body, defs=sf_defs, title=f"Project: {proj['name']}")


# ---------------------------------------------------------------------------
# Card 12: Link Buttons (.lpv3-btn) + Card 13: Clipy Pitch Footer
# ---------------------------------------------------------------------------
def render_link_button(fm: FontManager, th: Theme, icons: dict, link: dict, idx: int) -> str:
    W, H = 172, 64
    c = CardCanvas(fm, th, W, H)
    ic = icons[link["icon"]]
    col = getattr(th, link["color_key"])
    delay = round(idx * 0.28, 2)

    sf_defs, sf_bg = sketch_frame(W, H, th, radius=12, pad=2, shadow=4, show_dots=False)
    pulse = "" if STATIC else (
        f'<animate attributeName="opacity" values="0.6;1;0.6" keyTimes="0;0.5;1" dur="3.2s" begin="{delay}s" repeatCount="indefinite"/>'
    )
    body = (
        sf_bg
        + f'<g transform="translate(15,19) scale(0.9)"><path d="{ic["path"]}" fill="{col}"/></g>'
        + c.text(44, 35, link["label"], weight=700, size=14, fill=th.text)
        + f'<rect x="14" y="47" width="138" height="3.5" rx="1.75" fill="{col}" opacity="0.85">{pulse}</rect>'
    )
    return c.render(body, defs=sf_defs, title=link["label"])


def render_footer(fm: FontManager, th: Theme) -> str:
    W, H = 1280, 114
    c = CardCanvas(fm, th, W, H)
    pitch_stroke = th.ink if th.is_light else "#7C5CE8"
    sf_defs, sf_bg = sketch_frame(W, H, th, fill=th.pitch, stroke=pitch_stroke, radius=16, pad=8, shadow=5)

    eyebrow = "OPEN TO COLLABORATE · NO SIGN-UP NEEDED"
    ew = fm.measure(eyebrow, "Fragment Mono", 400, 10.5) + 22
    chip = (
        f'<rect x="{(W - ew) / 2:.1f}" y="20" width="{ew:.1f}" height="20" rx="10" fill="#FFFFFF" fill-opacity="0.16"/>'
        + c.mono(W / 2, 33.5, eyebrow, size=10.5, fill="#FFFFFF", anchor="middle")
    )

    msg = "Thanks for stopping by — let's build something that scales."
    tw = fm.measure(msg, "Fragment Mono", 400, 18)
    start_x = (W - tw) / 2
    full_w = tw + 12

    if STATIC:
        clip_anim = ""
        cur_tr = f' transform="translate({tw + 6:.1f},0)"'
        cur_anim = ""
    else:
        clip_anim = (
            f'<animate attributeName="width" values="{full_w:.1f};{full_w:.1f};0;{full_w:.1f};{full_w:.1f}" '
            f'keyTimes="0;0.42;0.52;0.90;1" dur="9s" repeatCount="indefinite"/>'
        )
        cur_tr = ""
        cur_anim = (
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{tw + 6:.1f},0;{tw + 6:.1f},0;0,0;{tw + 6:.1f},0;{tw + 6:.1f},0" '
            f'keyTimes="0;0.42;0.52;0.90;1" dur="9s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" calcMode="discrete" dur="0.8s" repeatCount="indefinite"/>'
        )

    defs = sf_defs + f'<clipPath id="ftClip"><rect x="{start_x:.1f}" y="46" width="{full_w:.1f}" height="42">{clip_anim}</rect></clipPath>'
    body = (
        sf_bg
        + chip
        + '<g clip-path="url(#ftClip)">'
        + c.mono(start_x, 73, msg, size=18, fill="#FFFFFF")
        + "</g>"
        + f'<rect x="{start_x:.1f}" y="55" width="10" height="22" rx="2" fill="{th.butter}"{cur_tr}>{cur_anim}</rect>'
    )
    return c.render(body, defs=defs, title="Footer")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------
def render_theme(
    th: Theme,
    fm: FontManager,
    icons: dict,
    data: dict,
    cal: dict,
    achievements: list[dict],
    ach_sample: bool,
    avatar_b64: str,
    mini_b64: str,
    tiles: list,
) -> int:
    out_dir = CARDS_DIR / th.name
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {
        "01-header.svg": render_card_01(fm, th, icons, data, cal, avatar_b64, tiles),
        "02-about-chat.svg": render_card_02(fm, th, mini_b64),
        "03-tech-stack.svg": render_card_03(fm, th, icons),
        "04a-stats.svg": render_card_04a(fm, th, data),
        "04b-languages.svg": render_card_04b(fm, th, data),
        "05-streak.svg": render_card_05(fm, th, data, cal),
        "06-tetris.svg": render_card_06(fm, th, data, cal),
        "07-activity-ribbon.svg": render_card_07(fm, th, cal),
        "08-trophies.svg": render_card_08(fm, th, data),
        "09-achievements.svg": render_card_09(fm, th, achievements, ach_sample),
        "10-coding-platforms.svg": render_card_10(fm, th, icons),
        "13-footer.svg": render_footer(fm, th),
    }
    for i, proj in enumerate(PROFILE["projects"], start=1):
        outputs[f"11-project-{i}.svg"] = render_project_card(fm, th, icons, proj)
    for i, link in enumerate(PROFILE["links"], start=1):
        outputs[f"12-link-{i}.svg"] = render_link_button(fm, th, icons, link, i)

    for name, content in outputs.items():
        (out_dir / name).write_text(content, encoding="utf-8")
    return len(outputs)


def main() -> None:
    fm = FontManager(FONTS_DIR)
    icons = json.loads(ICONS_PATH.read_text(encoding="utf-8"))

    data = fetch_github_data(USERNAME, GITHUB_TOKEN)
    achievements, ach_sample = scrape_achievements(USERNAME)
    avatar_b64, mini_b64, tiles = fetch_avatar_and_tiles(USERNAME, data.get("avatar_url"))
    cal = compute_calendar_metrics(data["weeks"])

    n_dark = render_theme(DARK_THEME, fm, icons, data, cal, achievements, ach_sample, avatar_b64, mini_b64, tiles)
    n_light = render_theme(LIGHT_THEME, fm, icons, data, cal, achievements, ach_sample, avatar_b64, mini_b64, tiles)

    mode = "STATIC=1" if STATIC else "ANIMATED"
    src = "sample fallback" if data["is_sample"] else "live GitHub GraphQL"
    print(f"Rendered {n_dark} dark + {n_light} light SVG cards ({mode}, {src}, {len(tiles)} avatar tiles) -> {CARDS_DIR}")


if __name__ == "__main__":
    main()
