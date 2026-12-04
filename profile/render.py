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
# Dual Themes (Dark & Warm Editorial Light — never purple or cyan neon)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    surface: str
    surface_alt: str
    border: str
    text: str
    muted: str
    tangerine: str
    butter: str
    sage: str
    blush: str
    heat: list[str]
    grid_line: str
    rail: str
    pedestal_top: str
    pedestal_front: str
    shadow_opacity: str
    is_light: bool


DARK_THEME = Theme(
    name="dark",
    bg="#0F1012",
    surface="#17191D",
    surface_alt="#1B1D22",
    border="#26292E",
    text="#F3EEE6",
    muted="#A29C94",
    tangerine="#FF8A3D",
    butter="#FFD45C",
    sage="#8FD694",
    blush="#FF9EB1",
    heat=["#1C1E22", "#2E4429", "#4C7A38", "#8FD694", "#FFD45C", "#FF8A3D"],
    grid_line="#22252A",
    rail="#383C44",
    pedestal_top="#2A2D34",
    pedestal_front="#181A1F",
    shadow_opacity="0.55",
    is_light=False,
)

LIGHT_THEME = Theme(
    name="light",
    bg="#FBF8F3",
    surface="#EFE9DF",
    surface_alt="#E7DFD3",
    border="#D8CFC0",
    text="#181614",
    muted="#686158",
    tangerine="#E56817",
    butter="#C98A04",
    sage="#2F855A",
    blush="#D94868",
    heat=["#EAE3D7", "#CDE2C7", "#92C98A", "#4F9E61", "#F2B632", "#E56817"],
    grid_line="#E3DDD2",
    rail="#C6BDB0",
    pedestal_top="#DFD7CA",
    pedestal_front="#CFC6B8",
    shadow_opacity="0.22",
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
            "fill": "#FF8A3D",
            "handle": "@Jinanshi9460",
            "metric": "Sample · 150+",
            "sub": "DSA & Problem Solving",
            "progress": 0.62,
        },
        {
            "name": "CodeChef",
            "icon": "codechef",
            "fill": "#FF9EB1",
            "handle": "@jinanshi9460",
            "metric": "Sample · 2★",
            "sub": "Competitive Contests",
            "progress": 0.54,
        },
        {
            "name": "GeeksforGeeks",
            "icon": "geeksforgeeks",
            "fill": "#8FD694",
            "handle": "@jinanshi9460",
            "metric": "Sample · 120+",
            "sub": "Algorithms & Practice",
            "progress": 0.58,
        },
        {
            "name": "HackerRank",
            "icon": "hackerrank",
            "fill": "#FFD45C",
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
            "fill": "#FF8A3D",
            "line1": "Agentic LLM customer support pipeline with ~97% ticket",
            "line2": "classification & SQLite FTS5 RAG reducing latency by ~35%.",
            "lang": "Python",
            "tech": ["python", "fastapi", "googlegemini", "streamlit", "sqlite"],
        },
        {
            "name": "Waste-Vison",
            "url": f"https://github.com/{USERNAME}/Waste-Vison",
            "fill": "#FF9EB1",
            "line1": "Real-time IoT smart-bin dashboard tracking 50+ bins with",
            "line2": "automated >=70% fill scheduling & ~40% fewer inspection runs.",
            "lang": "JavaScript",
            "tech": ["nodedotjs", "express", "sqlite", "chartdotjs", "jsonwebtokens"],
        },
        {
            "name": "Lobby",
            "url": f"https://github.com/{USERNAME}/Lobby",
            "fill": "#8FD694",
            "line1": "Multi-vendor campus marketplace for 4 user roles with",
            "line2": "Razorpay/COD payments, Socket.io chat & hashed OTP delivery.",
            "lang": "JavaScript",
            "tech": ["react", "nodedotjs", "mongodb", "socketdotio", "razorpay"],
        },
        {
            "name": "E-waste-generation-classification",
            "url": f"https://github.com/{USERNAME}/E-waste-generation-classification",
            "fill": "#FFD45C",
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
            key = ("Bricolage Grotesque", 500)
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
        family: str = "Bricolage Grotesque",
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


def card_frame(w: int, h: int, fill: str, stroke: str, radius: int = 18) -> str:
    return f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'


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
    W, H = 1280, 440
    c = CardCanvas(fm, th, W, H)
    cx, cy = 225, 220

    defs = f"""
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{th.tangerine}"/>
      <stop offset="50%" stop-color="{th.butter}"/>
      <stop offset="100%" stop-color="{th.sage}"/>
    </linearGradient>
    <linearGradient id="sweepGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFF7E6" stop-opacity="0.45"/>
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
        r1 = r0 + 6 + (val / max(max_w, 1)) * 28
        x1, y1 = cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)
        x2, y2 = cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)
        col = heat_color(val, max_w, th.heat)
        radial_parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="3.6" stroke-linecap="round"/>'
        )

    orbit_slugs = ["python", "react", "nodedotjs", "fastapi", "tensorflow", "mongodb", "docker", "googlegemini"]
    orbit_items = []
    for idx, slug in enumerate(orbit_slugs):
        ang = (idx / 8) * 2 * math.pi
        ox = cx + 130 * math.cos(ang)
        oy = cy + 130 * math.sin(ang)
        ic = icons[slug]
        col = darken_for_cream(ic["hex"])
        orbit_items.append(
            f'<g transform="translate({ox:.1f},{oy:.1f})">'
            f'<g>'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="-360" dur="36s" repeatCount="indefinite"/>'
            f'<circle r="13" fill="#F3EEE6" stroke="{th.border}" stroke-width="1.2"/>'
            f'<g transform="translate(-8,-8) scale(0.667)"><path d="{ic["path"]}" fill="{col}"/></g>'
            f'</g></g>'
        )

    # Group ~333 tiles into 16 sector clusters with explicit keyframes (no CSS var() for universal mobile support)
    rng = random.Random(9460)
    clusters: dict[int, list[tuple[float, float, str]]] = {}
    for (tx, ty, tcol) in tiles:
        ang_bin = int(((math.atan2(ty, tx) + math.pi) / (2 * math.pi)) * 8) % 8
        rad_bin = 0 if (tx * tx + ty * ty) < (52.0 * 52.0) else 1
        clusters.setdefault(ang_bin * 2 + rad_bin, []).append((tx, ty, tcol))

    tile_els = []
    tile_css = []
    for cid, c_tiles in sorted(clusters.items()):
        mx = sum(t[0] for t in c_tiles) / len(c_tiles)
        my = sum(t[1] for t in c_tiles) / len(c_tiles)
        dx = rng.randint(-165, 165)
        dy = rng.randint(-165, 165)
        rot = rng.randint(-160, 160)
        delay = round((cid % 8) * 0.08, 2)
        rects = "".join(
            f'<rect x="{tx - mx - 4.4:.1f}" y="{ty - my - 4.4:.1f}" width="8.8" height="8.8" rx="1.8" fill="{tcol}"/>'
            for (tx, ty, tcol) in c_tiles
        )
        tile_els.append(
            f'<g transform="translate({cx + mx:.1f},{cy + my:.1f})">'
            f'<g class="mt mc{cid}">{rects}</g></g>'
        )
        tile_css.append(
            f".mc{cid}{{animation:mt{cid} 10s cubic-bezier(.22,.61,.36,1) {delay}s infinite;}}"
            f"@keyframes mt{cid}{{0%{{opacity:0;transform:translate({dx}px,{dy}px) rotate({rot}deg) scale(0.3);}}"
            f"16%,32%{{opacity:1;transform:translate(0,0) rotate(0deg) scale(1);}}"
            f"40%,74%{{opacity:0;transform:translate(0,0) rotate(0deg) scale(1);}}"
            f"82%{{opacity:1;transform:translate(0,0) rotate(0deg) scale(1);}}"
            f"94%,100%{{opacity:0;transform:translate({dx}px,{dy}px) rotate({rot}deg) scale(0.3);}}}}"
        )

    rx = 455
    whoami = c.mono(rx, 86, "~/github $ whoami", size=14, fill=th.tangerine)
    name_svg = c.text(rx, 162, PROFILE["name"], family="Bricolage Grotesque", weight=800, size=70, fill=th.text)

    role_svgs = []
    max_role_w = 0.0
    for i, r in enumerate(PROFILE["roles"]):
        rw = fm.measure(r, "Fragment Mono", 400, 20)
        max_role_w = max(max_role_w, rw)
        c.track(r, "Fragment Mono", 400)
        cls_r = f"role r{i}" if not STATIC else ("role_static" if i == 0 else "role_hide")
        role_svgs.append(
            f'<text x="{rx}" y="206" font-family="\'Fragment Mono\', monospace" font-size="20" fill="{th.butter}" class="{cls_r}">{esc(r)}</text>'
        )
    cursor_x = rx + max_role_w + 8

    info_items = [
        (
            f'<path d="M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5c-1.4 0-2.5-1.1-2.5-2.5S10.6 6.5 12 6.5s2.5 1.1 2.5 2.5-1.1 2.5-2.5 2.5z" fill="{th.tangerine}"/>',
            PROFILE["location"],
            246,
        ),
        (
            f'<path d="M12 3L1 9l11 6 9-4.91V17h2V9L12 3zm-7 9.18V16l7 3.82L19 16v-3.82l-7 3.82-7-3.82z" fill="{th.butter}"/>',
            PROFILE["college"],
            278,
        ),
        (
            f'<path d="M12 2l2.4 7.2L22 12l-7.6 2.8L12 22l-2.4-7.2L2 12l7.6-2.8L12 2z" fill="{th.sage}"/>',
            f"Exploring {PROFILE['learning']}",
            310,
        ),
    ]
    info_svg = []
    for path_d, label, iy in info_items:
        info_svg.append(
            f'<g transform="translate({rx},{iy - 15}) scale(0.75)">{path_d}</g>'
            + c.text(rx + 26, iy, label, family="Bricolage Grotesque", weight=500, size=15.5, fill=th.muted)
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
        tw = fm.measure(txt, "Fragment Mono", 400, 13)
        pw = tw + 34
        pills_svg.append(
            f'<rect x="{px_cur:.1f}" y="344" width="{pw:.1f}" height="34" rx="10" fill="{th.surface}" stroke="{th.border}"/>'
            f'<circle cx="{px_cur + 14:.1f}" cy="361" r="4" fill="{col}"/>'
            + c.mono(px_cur + 24, 365.5, txt, size=13, fill=th.text)
        )
        px_cur += pw + 12

    if data.get("is_sample"):
        pills_svg.append(c.mono(1252, 418, "sample data (offline fallback)", size=11, fill=th.muted, anchor="end"))

    st_text = PROFILE["status"]
    st_w = fm.measure(st_text, "Fragment Mono", 400, 12) + 32
    status_bubble = (
        f'<rect x="{cx + 48}" y="{cy + 84}" width="{st_w:.1f}" height="28" rx="14" fill="{th.surface}" stroke="{th.sage}" stroke-width="1.2"/>'
        f'<circle cx="{cx + 62}" cy="{cy + 98}" r="4" fill="{th.sage}"/>'
        + c.mono(cx + 72, cy + 102, st_text, size=12, fill=th.text)
    )

    css = f"""
    .spin {{ transform-origin: {cx}px {cy}px; animation: spinRing 12s linear infinite; }}
    .av-real {{ animation: photoLoop 10s ease-in-out infinite; }}
    .sweep {{ animation: scanSweep 10s ease-in-out infinite; }}
    .cursor {{ animation: blink 0.85s steps(2, start) infinite; }}
    .role {{ opacity: 0; }}
    .r0 {{ animation: roleCycle 12s steps(1, end) infinite 0s; }}
    .r1 {{ animation: roleCycle 12s steps(1, end) infinite 3s; }}
    .r2 {{ animation: roleCycle 12s steps(1, end) infinite 6s; }}
    .r3 {{ animation: roleCycle 12s steps(1, end) infinite 9s; }}
    .role_static {{ opacity: 1; }}
    .role_hide {{ opacity: 0; }}
    @keyframes spinRing {{ to {{ transform: rotate(360deg); }} }}
    @keyframes photoLoop {{
      0%, 28% {{ opacity: 0; }}
      38%, 74% {{ opacity: 1; }}
      83%, 100% {{ opacity: 0; }}
    }}
    @keyframes scanSweep {{
      0%, 40% {{ transform: translate(-220px, -220px); opacity: 0; }}
      48% {{ opacity: 1; }}
      60%, 100% {{ transform: translate(220px, 220px); opacity: 0; }}
    }}
    @keyframes blink {{ 50% {{ opacity: 0; }} }}
    @keyframes roleCycle {{
      0%, 24.9% {{ opacity: 1; }}
      25%, 100% {{ opacity: 0; }}
    }}
    """ + "\n".join(tile_css)
    if STATIC:
        css += "\n.mt{display:none!important;} .av-real{opacity:1!important;} .sweep{display:none!important;}"

    body = f"""
    {card_frame(W, H, th.bg, th.border)}
    {''.join(radial_parts)}
    <circle cx="{cx}" cy="{cy}" r="130" fill="none" stroke="{th.border}" stroke-width="1.4" stroke-dasharray="5 5"/>
    <g>
      <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="36s" repeatCount="indefinite"/>
      {''.join(orbit_items)}
    </g>
    <circle cx="{cx}" cy="{cy}" r="106" fill="none" stroke="url(#ringGrad)" stroke-width="5" stroke-dasharray="220 90 140 60" class="spin"/>
    <circle cx="{cx}" cy="{cy}" r="96" fill="{th.surface}"/>
    <g clip-path="url(#avClip)">
      {''.join(tile_els)}
      <g class="av-real"><image href="{avatar_b64}" x="{cx - 94}" y="{cy - 94}" width="188" height="188"/></g>
      <rect x="{cx - 120}" y="{cy - 20}" width="240" height="44" transform="rotate(-35 {cx} {cy})" fill="url(#sweepGrad)" class="sweep"/>
    </g>
    {status_bubble}
    {whoami}
    {name_svg}
    {''.join(role_svgs)}
    <rect x="{cursor_x:.1f}" y="188" width="11" height="22" rx="2" fill="{th.tangerine}" class="cursor"/>
    {''.join(info_svg)}
    {''.join(pills_svg)}
    """
    return c.render(body, css=css, defs=defs, title=f"{PROFILE['name']} GitHub Profile Header")


# ---------------------------------------------------------------------------
# Card 02: About as Chat App (Always crisp opacity=1 for early bubbles!)
# ---------------------------------------------------------------------------
def render_card_02(fm: FontManager, th: Theme, mini_avatar_b64: str) -> str:
    W, H = 1280, 595
    c = CardCanvas(fm, th, W, H)

    hdr = (
        f'<rect x="1" y="1" width="{W - 2}" height="74" rx="17" fill="{th.surface}"/>'
        f'<rect x="1" y="55" width="{W - 2}" height="20" fill="{th.surface}"/>'
        f'<line x1="1" y1="75" x2="{W - 1}" y2="75" stroke="{th.border}"/>'
        f'<image href="{mini_avatar_b64}" x="28" y="15" width="44" height="44"/>'
        f'<circle cx="64" cy="51" r="6" fill="{th.sage}" stroke="{th.surface}" stroke-width="2"/>'
        + c.text(86, 35, PROFILE["name"], weight=700, size=18, fill=th.text)
        + c.mono(86, 56, "online · usually replies in a commit", size=12.5, fill=th.sage)
        + c.mono(1248, 44, "02 · ABOUT // CHAT", size=12.5, fill=th.muted, anchor="end")
    )

    msgs_svg = []
    css_parts = []
    y = 96
    loop_s = 18.0
    for idx, (side, msg) in enumerate(PROFILE["chat"]):
        lines = fm.wrap(msg, "Bricolage Grotesque", 500, 14.5, 620)
        max_lw = max(fm.measure(ln, "Bricolage Grotesque", 500, 14.5) for ln in lines)
        bw = max_lw + 34
        bh = 22 + len(lines) * 20
        is_q = side == "q"
        bx = 34 if is_q else W - 34 - bw
        bg = th.surface_alt if is_q else "#FF8A3D"
        fg = th.text if is_q else "#0F1012"
        stroke = f' stroke="{th.border}"' if is_q else ""

        tx = bx if is_q else W - 34 - 58
        msgs_svg.append(
            f'<g class="ty ty{idx}">'
            f'<rect x="{tx:.1f}" y="{y + 6}" width="58" height="30" rx="15" fill="{bg}"{stroke}/>'
            f'<circle cx="{tx + 17:.1f}" cy="{y + 21}" r="3.2" fill="{fg}" class="dot d1"/>'
            f'<circle cx="{tx + 29:.1f}" cy="{y + 21}" r="3.2" fill="{fg}" class="dot d2"/>'
            f'<circle cx="{tx + 41:.1f}" cy="{y + 21}" r="3.2" fill="{fg}" class="dot d3"/>'
            f"</g>"
        )

        txt_els = "".join(
            c.text(bx + 17, y + 25 + li * 20, ln, weight=500 if is_q else 700, size=14.5, fill=fg)
            for li, ln in enumerate(lines)
        )
        msgs_svg.append(
            f'<g class="mb mb{idx}">'
            f'<rect x="{bx:.1f}" y="{y}" width="{bw:.1f}" height="{bh}" rx="15" fill="{bg}"{stroke}/>'
            f"{txt_els}</g>"
        )

        # First 4 bubbles stay full bright opacity=1; bubbles 4..7 type in and stay bright
        if idx < 4:
            css_parts.append(f".ty{idx}{{display:none;}} .mb{idx}{{opacity:1;}}")
        else:
            step_i = idx - 4
            t_type_start = 0.6 + step_i * 3.4
            t_msg_show = t_type_start + 1.15
            p_ts = (t_type_start / loop_s) * 100
            p_te = (t_msg_show / loop_s) * 100
            p_ms = p_te
            p_fade = 93.0
            css_parts.append(
                f".ty{idx}{{opacity:0;animation:tyAnim{idx} {loop_s}s linear infinite;}}"
                f"@keyframes tyAnim{idx}{{0%,{p_ts:.2f}%{{opacity:0;}}{min(p_ts + 1.5, p_te):.2f}%,{max(p_te - 0.5, p_ts):.2f}%{{opacity:1;}}{p_te:.2f}%,100%{{opacity:0;}}}}"
                f".mb{idx}{{opacity:0;animation:mbAnim{idx} {loop_s}s ease-out infinite;}}"
                f"@keyframes mbAnim{idx}{{0%,{p_ms:.2f}%{{opacity:0;transform:translateY(6px);}}{min(p_ms + 2.5, 92.0):.2f}%,{p_fade}%{{opacity:1;transform:translateY(0);}}98%,100%{{opacity:0;}}}}"
            )
        y += bh + 14

    css = (
        """
    .dot { animation: dotBounce 0.8s ease-in-out infinite; }
    .d2 { animation-delay: 0.15s; }
    .d3 { animation-delay: 0.30s; }
    @keyframes dotBounce { 0%,100%{transform:translateY(0);} 50%{transform:translateY(-4px);} }
    """
        + "\n".join(css_parts)
    )
    if STATIC:
        css += "\n.ty{display:none!important;} .mb{opacity:1!important;transform:none!important;}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{hdr}\n{''.join(msgs_svg)}"
    return c.render(body, css=css, title="About Jinanshi Chat")


# ---------------------------------------------------------------------------
# Card 03: Tech Stack
# ---------------------------------------------------------------------------
def render_card_03(fm: FontManager, th: Theme, icons: dict) -> str:
    W, H = 1280, 520
    c = CardCanvas(fm, th, W, H)

    defs = f"""
    <radialGradient id="creamBall" cx="35%" cy="28%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="58%" stop-color="#ECE5D8"/>
      <stop offset="100%" stop-color="#B7AD9E"/>
    </radialGradient>
    """
    ring_centers = [(222, 290), (640, 290), (1058, 290)]
    rx, ry = 174.0, 62.0

    for ri, (rcx, rcy) in enumerate(ring_centers):
        defs += (
            f'<clipPath id="backClip{ri}"><rect x="{rcx - 230}" y="{rcy - 140}" width="460" height="140"/></clipPath>'
            f'<clipPath id="frontClip{ri}"><rect x="{rcx - 230}" y="{rcy}" width="460" height="140"/></clipPath>'
        )

    header = (
        c.text(32, 46, "Tech Stack", weight=800, size=24, fill=th.text)
        + c.mono(1248, 46, "36 TOOLS · 3D ORBITAL RINGS", size=12.5, fill=th.muted, anchor="end")
    )

    ring_layers = []
    steps = 12
    shadow_op = "0.14" if th.is_light else "0.28"
    for ri, ring in enumerate(PROFILE["rings"]):
        rcx, rcy = ring_centers[ri]
        col = getattr(th, ring["color_key"])
        dur = 22 + ri * 3
        direction = 1 if ri % 2 == 0 else -1

        title_el = c.mono(rcx, 128, ring["title"], size=13, fill=col, anchor="middle")
        ellipse_bg = (
            f'<ellipse cx="{rcx}" cy="{rcy}" rx="{rx}" ry="{ry}" fill="none" stroke="{col}" stroke-opacity="0.38" '
            f'stroke-width="1.5" stroke-dasharray="6 5"/>'
        )
        hub = (
            f'<ellipse cx="{rcx}" cy="{rcy}" rx="42" ry="18" fill="{th.surface}" stroke="{col}" stroke-opacity="0.7" stroke-width="1.4"/>'
            + c.mono(rcx, rcy + 4, f"RING 0{ri + 1}", size=11, fill=col, anchor="middle")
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
                opacs.append(f"{0.45 + depth * 0.55:.2f}")

            p0_x = rcx + rx * math.cos(base_ang)
            p0_y = rcy + ry * math.sin(base_ang)
            d0 = (math.sin(base_ang) + 1.0) * 0.5

            if STATIC:
                ball_inner = f'<g id="rb_{ri}_{idx}" transform="translate({p0_x:.1f},{p0_y:.1f}) scale({0.64 + d0 * 0.44:.2f})" opacity="{0.45 + d0 * 0.55:.2f}">'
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
                f'<circle cy="3.2" r="19" fill="#000000" opacity="{shadow_op}"/>'
                f'<circle r="19" fill="url(#creamBall)" stroke="#8A8175" stroke-width="0.9"/>'
                f'<ellipse cx="-6" cy="-7" rx="7" ry="4" transform="rotate(-25 -6 -7)" fill="#FFFFFF" opacity="0.65"/>'
                f'<g transform="translate(-10,-10) scale(0.833)"><path d="{ic["path"]}" fill="{icon_col}"/></g>'
                f"</g>"
            )
            ball_uses.append(f'<use href="#rb_{ri}_{idx}"/>')

        ring_layers.append(
            f"{title_el}\n{ellipse_bg}\n"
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

    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(ring_layers)}\n{''.join(legend_rows)}"
    return c.render(body, defs=defs, title="Tech Stack 3D Rings")


# ---------------------------------------------------------------------------
# Card 04a: GitHub Stats
# ---------------------------------------------------------------------------
def render_card_04a(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 630, 360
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

    defs = f"""
    <linearGradient id="coinGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF2B2"/>
      <stop offset="45%" stop-color="#FFD45C"/>
      <stop offset="100%" stop-color="#D97706"/>
    </linearGradient>
    <linearGradient id="coinRim" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF8A3D"/>
      <stop offset="100%" stop-color="#92400E"/>
    </linearGradient>
    """

    header = (
        c.text(28, 42, "GitHub Stats", weight=800, size=22, fill=th.text)
        + c.mono(602, 42, "LOG-SCALED 3D METRICS", size=11.5, fill=th.muted, anchor="end")
    )
    floor = f'<line x1="36" y1="296" x2="404" y2="296" stroke="{th.border}" stroke-width="1.5"/>'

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
        by_floor = 292
        bh = 36 + (math.log1p(val) / max_log) * 145
        bw, dx, dy = 38, 14, -10
        top_y = by_floor - bh

        bar_g = (
            f'<g transform="translate({bx},{by_floor})">'
            f'<g class="iso-bar b{i}">'
            f'<polygon points="0,0 {bw},0 {bw},{-bh:.1f} 0,{-bh:.1f}" fill="{front_col}"/>'
            f'<polygon points="{bw},0 {bw + dx},{dy} {bw + dx},{-bh + dy:.1f} {bw},{-bh:.1f}" fill="{side_col}"/>'
            f'<polygon points="0,{-bh:.1f} {bw},{-bh:.1f} {bw + dx},{-bh + dy:.1f} {dx},{-bh + dy:.1f}" fill="{top_col}"/>'
            f"</g></g>"
        )
        val_svg = c.mono(bx + bw / 2 + 5, top_y - 18, str(val), size=14, fill=th.text, anchor="middle", cls=f"pop p{i}")
        lbl_svg = c.mono(bx + bw / 2 + 4, by_floor + 24, lbl, size=12, fill=th.muted, anchor="middle")
        bars_svg.append(bar_g + val_svg + lbl_svg)

    coin_cx, coin_cy = 514, 184
    coin = (
        f'<g transform="translate({coin_cx},{coin_cy})">'
        f'<g class="coin-flip">'
        f'<circle cx="4" cy="4" r="64" fill="url(#coinRim)"/>'
        f'<circle cx="0" cy="0" r="64" fill="url(#coinGold)" stroke="#FFF2B2" stroke-width="2"/>'
        f'<circle cx="0" cy="0" r="52" fill="none" stroke="#92400E" stroke-opacity="0.45" stroke-width="1.5" stroke-dasharray="4 3"/>'
        + c.text(0, 18, rank, weight=800, size=50, fill="#1B1306", anchor="middle")
        + f"</g></g>"
        + c.mono(coin_cx, 278, "RANK GRADE", size=12, fill=th.butter, anchor="middle")
    )

    css = """
    .iso-bar { animation: growBar 5.5s cubic-bezier(.22,.61,.36,1) infinite; }
    .b1 { animation-delay: 0.14s; } .b2 { animation-delay: 0.28s; } .b3 { animation-delay: 0.42s; }
    .pop { animation: popVal 5.5s ease-out infinite; }
    .p1 { animation-delay: 0.14s; } .p2 { animation-delay: 0.28s; } .p3 { animation-delay: 0.42s; }
    .coin-flip { animation: coinFlip 6s ease-in-out infinite; }
    @keyframes growBar {
      0% { transform: scaleY(0.15); }
      18%, 74% { transform: scaleY(1); }
      88% { transform: scaleY(0.15); }
      100% { transform: scaleY(1); }
    }
    @keyframes popVal {
      0% { opacity: 0.85; transform: translateY(10px); }
      18%, 74% { opacity: 1; transform: translateY(0); }
      88% { opacity: 0.85; transform: translateY(10px); }
      100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes coinFlip { 0%,68%,100% { transform: scaleX(1); } 80% { transform: scaleX(0.08); } 92% { transform: scaleX(1); } }
    """
    if STATIC:
        css += "\n.iso-bar{transform:scaleY(1)!important;} .pop{opacity:1!important;}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{floor}\n{''.join(bars_svg)}\n{coin}"
    return c.render(body, css=css, defs=defs, title="GitHub Stats Isometric 3D")


# ---------------------------------------------------------------------------
# Card 04b: Most Used Languages
# ---------------------------------------------------------------------------
def render_card_04b(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 630, 360
    c = CardCanvas(fm, th, W, H)

    langs = data["languages"][:6]
    total_b = sum(l["bytes"] for l in langs) or 1
    palette_cycle = [th.tangerine, th.butter, th.sage, th.blush, "#B5A897" if th.is_light else "#D8C9B5", th.muted]

    header = (
        c.text(28, 42, "Most Used Languages", weight=800, size=22, fill=th.text)
        + c.mono(602, 42, "BY REPO BYTES", size=11.5, fill=th.muted, anchor="end")
    )

    cx, cy = 195, 195
    rx, ry = 132.0, 68.0
    irx, iry = 66.0, 34.0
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

        cls = "sl-top" if idx == 0 else f"sl s{idx}"
        delay = round(idx * 0.14, 2)
        depth_key = math.sin((a0 + a1) * 0.5)
        group = (
            f'<g class="{cls}" style="animation-delay:{delay}s">'
            + "".join(f'<path d="{wp}" fill="{wall_col}"/>' for wp in wall_parts)
            + f'<path d="{top_path}" fill="{col}" stroke="{th.bg}" stroke-width="1.2"/>'
            + "</g>"
        )
        walls_svg.append((depth_key, group))

        ly = 112 + idx * 38
        pct = f"{frac * 100:.1f}%"
        legend_svg.append(
            f'<rect x="374" y="{ly - 12}" width="12" height="12" rx="3" fill="{col}"/>'
            + c.text(396, ly - 1, lang["name"], weight=700, size=14, fill=th.text)
            + c.mono(596, ly - 1, pct, size=13.5, fill=col, anchor="end")
            + f'<rect x="374" y="{ly + 8}" width="222" height="4" rx="2" fill="{th.surface}"/>'
            + f'<rect x="374" y="{ly + 8}" width="{max(6, 222 * frac):.1f}" height="4" rx="2" fill="{col}"/>'
        )

    css = """
    .sl { animation: sliceWave 6.5s cubic-bezier(.22,.61,.36,1) infinite; }
    .sl-top { animation: sliceTop 6.5s cubic-bezier(.22,.61,.36,1) infinite; }
    @keyframes sliceWave {
      0% { opacity: 0.9; transform: translateY(-20px); }
      18%, 74% { opacity: 1; transform: translateY(0); }
      88% { opacity: 0.9; transform: translateY(-16px); }
      100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes sliceTop {
      0% { opacity: 0.9; transform: translateY(-20px); }
      18% { opacity: 1; transform: translateY(0); }
      38%, 58% { opacity: 1; transform: translateY(-11px); }
      74% { opacity: 1; transform: translateY(0); }
      88% { opacity: 0.9; transform: translateY(-16px); }
      100% { opacity: 1; transform: translateY(0); }
    }
    """
    if STATIC:
        css += "\n.sl{opacity:1!important;transform:none!important;} .sl-top{opacity:1!important;transform:translateY(-6px)!important;}"

    ordered_slices = [g for _, g in sorted(walls_svg, key=lambda item: item[0])]
    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(ordered_slices)}\n{''.join(legend_svg)}"
    return c.render(body, css=css, title="Most Used Languages 3D Donut")


# ---------------------------------------------------------------------------
# Card 05: Streak Card
# ---------------------------------------------------------------------------
def render_card_05(fm: FontManager, th: Theme, data: dict, cal: dict) -> str:
    W, H = 1280, 215
    c = CardCanvas(fm, th, W, H)

    curr_len, curr_s, curr_e = cal["current"]
    long_len, long_s, long_e = cal["longest"]
    r_s, r_e = cal["range"]
    total = data["total_contributions"]

    divs = (
        f'<line x1="426" y1="28" x2="426" y2="187" stroke="{th.border}"/>'
        f'<line x1="854" y1="28" x2="854" y2="187" stroke="{th.border}"/>'
    )

    left = (
        c.mono(213, 52, "TOTAL CONTRIBUTIONS", size=12.5, fill=th.muted, anchor="middle")
        + c.text(213, 122, f"{total:,}", weight=800, size=56, fill=th.tangerine, anchor="middle")
        + c.mono(213, 166, f"{fmt_date(r_s)} – {fmt_date(r_e)}", size=12.5, fill=th.muted, anchor="middle")
    )

    cx, cy = 640, 102
    circ = 2 * math.pi * 54
    fill_ratio = min(1.0, max(0.15, curr_len / max(long_len, 7)))
    target_off = circ * (1 - fill_ratio)
    flame = (
        f'<g class="flame" transform="translate({cx},{cy - 54})">'
        f'<path d="M0 -18 C8 -8 12 -1 10 7 C9 13 4 17 0 17 C-6 17 -11 12 -10 5 C-9 -2 -3 -8 0 -18 Z" fill="{th.tangerine}"/>'
        f'<path d="M0 -8 C4 -2 6 3 5 8 C4 12 2 14 0 14 C-3 14 -5 11 -5 7 C-4 2 -1 -3 0 -8 Z" fill="#FFD45C"/>'
        f"</g>"
    )
    center = (
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{th.surface}" stroke-width="7"/>'
        f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{th.butter}" stroke-width="7" stroke-linecap="round" '
        f'stroke-dasharray="{circ:.1f}" stroke-dashoffset="{target_off:.1f}" transform="rotate(-90 {cx} {cy})" class="ring-anim"/>'
        + flame
        + c.text(cx, cy + 16, str(curr_len), weight=800, size=40, fill=th.text, anchor="middle")
        + c.mono(cx, 178, "CURRENT STREAK", size=12, fill=th.butter, anchor="middle")
        + c.mono(cx, 196, f"{fmt_date(curr_s)} – {fmt_date(curr_e)}", size=11.5, fill=th.muted, anchor="middle")
    )

    right = (
        c.mono(1067, 52, "LONGEST STREAK", size=12.5, fill=th.muted, anchor="middle")
        + c.text(1067, 122, f"{long_len}d", weight=800, size=56, fill=th.sage, anchor="middle")
        + c.mono(1067, 166, f"{fmt_date(long_s)} – {fmt_date(long_e)}", size=12.5, fill=th.muted, anchor="middle")
    )

    css = f"""
    .flame {{ transform-origin: {cx}px {cy - 44}px; animation: flicker 1.4s ease-in-out infinite; }}
    .ring-anim {{ animation: ringFill 1.5s ease-out both; }}
    @keyframes flicker {{ 0%,100%{{transform:translate({cx}px,{cy - 54}px) scale(1);}} 50%{{transform:translate({cx}px,{cy - 56}px) scale(1.09,0.94);}} }}
    @keyframes ringFill {{ from {{ stroke-dashoffset: {circ:.1f}; }} to {{ stroke-dashoffset: {target_off:.1f}; }} }}
    """
    if STATIC:
        css += f"\n.flame{{transform:translate({cx}px,{cy - 54}px) scale(1)!important;}}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{divs}\n{left}\n{center}\n{right}"
    return c.render(body, css=css, title="Contribution Streak")


# ---------------------------------------------------------------------------
# Card 06: Contribution Tetris
# ---------------------------------------------------------------------------
def render_card_06(fm: FontManager, th: Theme, data: dict, cal: dict) -> str:
    W, H = 1280, 345
    c = CardCanvas(fm, th, W, H)

    gx, gy = 76, 98
    pitch, cell = 21.5, 17.5
    days = cal["days"]
    max_cnt = max((d["contributionCount"] for d in days), default=1) or 1
    weeks = data["weeks"]

    header = (
        c.text(32, 42, "Contribution Tetris", weight=800, size=22, fill=th.text)
        + c.mono(1248, 42, f"{data['total_contributions']} CONTRIBUTIONS IN LAST YEAR", size=12, fill=th.muted, anchor="end")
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
        c.mono(30, gy + 1 * pitch + 13, "Mon", size=11, fill=th.muted)
        + c.mono(30, gy + 3 * pitch + 13, "Wed", size=11, fill=th.muted)
        + c.mono(30, gy + 5 * pitch + 13, "Fri", size=11, fill=th.muted)
    )

    cols_svg = []
    col_delays = []
    num_cols = min(53, len(weeks))
    for col_idx in range(num_cols):
        col_cells = []
        for row_idx, d in enumerate(weeks[col_idx]["contributionDays"]):
            cx_cell = gx + col_idx * pitch
            cy_cell = gy + row_idx * pitch
            col_c = heat_color(d["contributionCount"], max_cnt, th.heat)
            cls_today = ' class="today-cell"' if d["date"] == cal["today"] else ""
            col_cells.append(
                f'<rect x="{cx_cell:.1f}" y="{cy_cell:.1f}" width="{cell}" height="{cell}" rx="4" '
                f'fill="{col_c}"{cls_today}/>'
            )
        delay = round(col_idx * 0.10, 2)
        cols_svg.append(f'<g class="tcol c{col_idx}">{"".join(col_cells)}</g>')
        col_delays.append(f".c{col_idx}{{animation-delay:{delay}s;}}")

    rail_y = gy - 34
    end_x = gx + 52 * pitch + cell / 2
    start_x = gx + cell / 2
    crane = (
        f'<line x1="{gx - 8}" y1="{rail_y}" x2="{end_x + 16:.1f}" y2="{rail_y}" stroke="{th.rail}" stroke-width="3" stroke-linecap="round"/>'
        f'<g class="crane">'
        f'<rect x="{start_x - 16:.1f}" y="{rail_y - 8}" width="32" height="14" rx="4" fill="{th.butter}"/>'
        f'<line x1="{start_x:.1f}" y1="{rail_y + 6}" x2="{start_x:.1f}" y2="{rail_y + 20}" stroke="{th.butter}" stroke-width="2"/>'
        f'<path d="M{start_x - 8:.1f} {rail_y + 20} L{start_x:.1f} {rail_y + 16} L{start_x + 8:.1f} {rail_y + 20}" fill="none" stroke="{th.tangerine}" stroke-width="2"/>'
        f'<rect x="{start_x - 6:.1f}" y="{rail_y + 21}" width="12" height="10" rx="2" fill="{th.tangerine}" class="crane-block"/>'
        f"</g>"
    )

    pk = cal["peak"]
    pk_x = gx + pk["col"] * pitch + cell / 2
    pk_y = gy + pk["row"] * pitch
    pk_txt = f"Peak: {pk['contributionCount']} on {pk['date']}"
    pk_w = fm.measure(pk_txt, "Fragment Mono", 400, 11.5) + 20
    tip_x = max(gx, min(W - 32 - pk_w, pk_x - pk_w / 2))
    tip_y = gy + 7 * pitch + 16
    tooltip = (
        f'<line x1="{pk_x:.1f}" y1="{pk_y + cell:.1f}" x2="{pk_x:.1f}" y2="{tip_y}" stroke="{th.tangerine}" stroke-dasharray="3 2" stroke-width="1.2"/>'
        f'<rect x="{tip_x:.1f}" y="{tip_y}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.surface}" stroke="{th.tangerine}" stroke-width="1"/>'
        + c.mono(tip_x + 10, tip_y + 16, pk_txt, size=11.5, fill=th.tangerine if th.is_light else th.butter)
    )

    leg_x, leg_y = 1046, 304
    leg = [c.mono(leg_x, leg_y + 13, "Less", size=11.5, fill=th.muted)]
    for hi, hcol in enumerate(th.heat):
        leg.append(f'<rect x="{leg_x + 38 + hi * 22}" y="{leg_y}" width="16" height="16" rx="3.5" fill="{hcol}"/>')
    leg.append(c.mono(leg_x + 38 + 6 * 22 + 6, leg_y + 13, "More", size=11.5, fill=th.muted))

    defs = f"""
    <clipPath id="tetrisClip"><rect x="{gx}" y="{gy}" width="{53 * pitch:.1f}" height="{7 * pitch:.1f}" rx="4"/></clipPath>
    <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFF7E6" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    sweep_layer = (
        f'<g clip-path="url(#tetrisClip)">'
        f'<rect x="{gx - 120}" y="{gy}" width="120" height="{7 * pitch:.1f}" fill="url(#tetrisSweep)" class="light-sweep"/>'
        f"</g>"
    )

    travel_dx = end_x - start_x
    css = f"""
    .tcol {{ animation: colDrop 12s cubic-bezier(.22,.61,.36,1) infinite; }}
    .crane {{ animation: craneMove 12s linear infinite; }}
    .light-sweep {{ animation: sweepPass 12s ease-in-out infinite; }}
    .today-cell {{ stroke: {th.butter}; stroke-width: 1.6; animation: todayPulse 2s ease-in-out infinite; }}
    @keyframes colDrop {{
      0% {{ opacity: 0; transform: translateY(-86px); }}
      5% {{ opacity: 1; transform: translateY(4px); }}
      7%, 78% {{ opacity: 1; transform: translateY(0); }}
      89%, 100% {{ opacity: 0; transform: translateY(16px); }}
    }}
    @keyframes craneMove {{
      0% {{ transform: translateX(0); opacity: 1; }}
      44% {{ transform: translateX({travel_dx:.1f}px); opacity: 1; }}
      50%, 92% {{ transform: translateX({travel_dx:.1f}px); opacity: 0.25; }}
      100% {{ transform: translateX(0); opacity: 1; }}
    }}
    @keyframes sweepPass {{ 0%,48%{{transform:translateX(0);}} 68%,100%{{transform:translateX(1320px);}} }}
    @keyframes todayPulse {{ 0%,100%{{stroke-opacity:1;}} 50%{{stroke-opacity:0.35;}} }}
    """ + "".join(col_delays)
    if STATIC:
        css += "\n.tcol{opacity:1!important;transform:none!important;} .crane{transform:translateX(" + f"{travel_dx:.1f}px" + ")!important;} .light-sweep{display:none!important;}"

    body = (
        f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(months_svg)}\n{wday_svg}\n"
        f"{crane}\n{''.join(cols_svg)}\n{sweep_layer}\n{tooltip}\n{''.join(leg)}"
    )
    return c.render(body, css=css, defs=defs, title="Contribution Tetris")


# ---------------------------------------------------------------------------
# Card 07: Last 60 Days 3D Extruded Ribbon
# ---------------------------------------------------------------------------
def render_card_07(fm: FontManager, th: Theme, cal: dict) -> str:
    W, H = 1280, 315
    c = CardCanvas(fm, th, W, H)

    last60 = cal["active_days"][-60:]
    max_v = max((d["contributionCount"] for d in last60), default=1) or 1

    header = (
        c.text(32, 42, "Contribution Activity · Last 60 Days", weight=800, size=22, fill=th.text)
        + c.mono(1248, 42, "3D EXTRUDED RIBBON", size=12, fill=th.muted, anchor="end")
    )

    x0, y0 = 78.0, 266.0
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

    defs = f"""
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
        col = lerp_color("#FFD45C", "#FF8A3D", (t1 + t2) * 0.5)
        roof_quads.append(
            f'<polygon points="{fx1:.1f},{fy1:.1f} {fx2:.1f},{fy2:.1f} {bx2:.1f},{by2:.1f} {bx1:.1f},{by1:.1f}" fill="{col}" stroke="{col}" stroke-width="0.6"/>'
        )

    ridge_path_d = "M " + " L ".join(f"{fx:.1f} {fy:.1f}" for fx, fy, _ in front_pts)
    ridge_line = f'<path d="{ridge_path_d}" fill="none" stroke="{th.butter}" stroke-width="2"/>'

    if STATIC:
        rider = f'<circle cx="{front_pts[peak_i][0]:.1f}" cy="{front_pts[peak_i][1]:.1f}" r="5.5" fill="#FFF7E6" stroke="{th.tangerine}" stroke-width="2"/>'
    else:
        rider = (
            f'<circle r="5.5" fill="#FFF7E6" stroke="{th.tangerine}" stroke-width="2">'
            f'<animateMotion dur="7s" repeatCount="indefinite" path="{ridge_path_d}"/>'
            f"</circle>"
        )

    pk_fx, pk_fy, _ = front_pts[peak_i]
    pk_val = last60[peak_i]["contributionCount"]
    pk_txt = f"Peak: {pk_val} ({last60[peak_i]['date'][5:]})"
    pk_w = fm.measure(pk_txt, "Fragment Mono", 400, 11.5) + 20
    pk_x = max(32.0, min(W - 32 - pk_w, pk_fx - pk_w / 2))
    pk_y = max(52.0, pk_fy + depth_dy - 34)
    peak_tag = (
        f'<line x1="{pk_fx:.1f}" y1="{pk_fy:.1f}" x2="{pk_fx:.1f}" y2="{pk_y + 24:.1f}" stroke="{th.tangerine}" stroke-dasharray="3 2"/>'
        f'<rect x="{pk_x:.1f}" y="{pk_y:.1f}" width="{pk_w:.1f}" height="24" rx="6" fill="{th.surface}" stroke="{th.tangerine}"/>'
        + c.mono(pk_x + 10, pk_y + 16, pk_txt, size=11.5, fill=th.tangerine if th.is_light else th.butter)
    )

    css = f"""
    .rib-rise {{ transform-origin: 640px {y0}px; animation: ribGrow 8s cubic-bezier(.22,.61,.36,1) infinite; }}
    @keyframes ribGrow {{ 0%,75%,100% {{ transform: scaleY(1); opacity: 1; }} 85% {{ transform: scaleY(0.2); opacity: 0.45; }} 94% {{ transform: scaleY(1); opacity: 1; }} }}
    """
    if STATIC:
        css += "\n.rib-rise{transform:scaleY(1)!important;opacity:1!important;}"

    body = (
        f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(grid)}\n"
        f'<g class="rib-rise">{front_wall}{"".join(roof_quads)}{ridge_line}{rider}</g>\n{peak_tag}'
    )
    return c.render(body, css=css, defs=defs, title="60-Day Activity 3D Ribbon")


# ---------------------------------------------------------------------------
# Card 08: Trophy Cabinet
# ---------------------------------------------------------------------------
def render_card_08(fm: FontManager, th: Theme, data: dict) -> str:
    W, H = 1280, 305
    c = CardCanvas(fm, th, W, H)

    header = (
        c.text(32, 42, "Trophy Cabinet", weight=800, size=22, fill=th.text)
        + c.mono(1248, 42, "AUTO-RANKED BY THRESHOLDS", size=12, fill=th.muted, anchor="end")
    )

    spot_col = "#D69506" if th.is_light else "#FFF2CC"
    spot_op = "0.14" if th.is_light else "0.22"
    defs = f"""
    <linearGradient id="spotCone" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{spot_col}" stop-opacity="{spot_op}"/>
      <stop offset="100%" stop-color="{spot_col}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="goldCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#B45309"/><stop offset="30%" stop-color="#FFD45C"/>
      <stop offset="50%" stop-color="#FFF7D6"/><stop offset="70%" stop-color="#FF8A3D"/><stop offset="100%" stop-color="#B45309"/>
      <animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="4s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="silverCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#6B7280"/><stop offset="30%" stop-color="#E5E7EB"/>
      <stop offset="50%" stop-color="#FFFFFF"/><stop offset="70%" stop-color="#9CA3AF"/><stop offset="100%" stop-color="#6B7280"/>
      <animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="4.5s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="bronzeCyl" x1="0%" y1="0%" x2="100%" y2="0%" spreadMethod="repeat">
      <stop offset="0%" stop-color="#7C2D12"/><stop offset="30%" stop-color="#D97745"/>
      <stop offset="50%" stop-color="#FDBA74"/><stop offset="70%" stop-color="#9A3412"/><stop offset="100%" stop-color="#7C2D12"/>
      <animateTransform attributeName="gradientTransform" type="translate" from="-1 0" to="1 0" dur="5s" repeatCount="indefinite"/>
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
            grad, rank, accent, next_t = "silverCyl", "A", "#64748B" if th.is_light else "#E5E7EB", gold_t
        else:
            grad, rank, accent, next_t = "bronzeCyl", "B", th.tangerine, silver_t

        prog = min(1.0, float(val) / max(next_t, 1))
        delay = round(i * 0.25, 2)

        spot = f'<polygon points="{cx - 18},58 {cx + 18},58 {cx + 64},228 {cx - 64},228" fill="url(#spotCone)"/>'
        pedestal = (
            f'<polygon points="{cx - 42},216 {cx + 42},216 {cx + 52},228 {cx - 52},228" fill="{th.pedestal_top}"/>'
            f'<rect x="{cx - 52}" y="228" width="104" height="16" rx="3" fill="{th.pedestal_front}" stroke="{th.border}"/>'
        )
        cup = (
            f'<g class="tr-float" style="animation-delay:{delay}s">'
            f'<path d="M{cx - 24} 112 C{cx - 42} 112 {cx - 42} 142 {cx - 20} 144" fill="none" stroke="url(#{grad})" stroke-width="4.5"/>'
            f'<path d="M{cx + 24} 112 C{cx + 42} 112 {cx + 42} 142 {cx + 20} 144" fill="none" stroke="url(#{grad})" stroke-width="4.5"/>'
            f'<path d="M{cx - 26} 102 L{cx + 26} 102 L{cx + 18} 152 Q{cx} 166 {cx} 166 Q{cx} 166 {cx - 18} 152 Z" fill="url(#{grad})"/>'
            f'<rect x="{cx - 5}" y="164" width="10" height="22" fill="url(#{grad})"/>'
            f'<rect x="{cx - 20}" y="186" width="40" height="10" rx="3" fill="url(#{grad})"/>'
            + c.text(cx, 140, rank, weight=800, size=22, fill="#14110B", anchor="middle")
            + "</g>"
        )
        meta = (
            c.text(cx, 264, f"{label} ({val})", weight=700, size=13, fill=th.text, anchor="middle")
            + f'<rect x="{cx - 46}" y="274" width="92" height="6" rx="3" fill="{th.surface}"/>'
            + f'<rect x="{cx - 46}" y="274" width="{max(6, 92 * prog):.1f}" height="6" rx="3" fill="{accent}"/>'
        )
        trophies_svg.append(spot + pedestal + cup + meta)

    css = """
    .tr-float { animation: trFloat 3.4s ease-in-out infinite; }
    @keyframes trFloat { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-7px); } }
    """
    if STATIC:
        css += "\n.tr-float{transform:none!important;}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(trophies_svg)}"
    return c.render(body, css=css, defs=defs, title="Trophy Cabinet")


# ---------------------------------------------------------------------------
# Card 09: GitHub Achievements
# ---------------------------------------------------------------------------
def render_card_09(fm: FontManager, th: Theme, achievements: list[dict], is_sample: bool) -> str:
    W, H = 1280, 260
    c = CardCanvas(fm, th, W, H)

    tag = "SCRAPED FROM PROFILE" if not is_sample else "SAMPLE ACHIEVEMENTS"
    header = (
        c.text(32, 42, "GitHub Achievements", weight=800, size=22, fill=th.text)
        + c.mono(1248, 42, tag, size=12, fill=th.muted, anchor="end")
    )

    def hex_points(cx: float, cy: float, r: float) -> str:
        return " ".join(
            f"{cx + r * math.cos(math.radians(60 * k - 30)):.1f},{cy + r * math.sin(math.radians(60 * k - 30)):.1f}"
            for k in range(6)
        )

    def glyph(slug: str, cx: float, cy: float, col: str) -> str:
        if slug == "quickdraw":
            return f'<path d="M{cx + 4} {cy - 20} L{cx - 10} {cy + 2} H{cx} L{cx - 4} {cy + 20} L{cx + 12} {cy - 3} H{cx + 2} Z" fill="{col}"/>'
        if slug == "pull-shark":
            return f'<path d="M{cx - 16} {cy + 10} Q{cx - 4} {cy - 18} {cx + 8} {cy - 18} Q{cx + 4} {cy} {cx + 16} {cy + 10} Z" fill="{col}"/>'
        if slug == "yolo":
            return f'<path d="M{cx} {cy - 18} C{cx + 12} {cy - 6} {cx + 10} {cy + 10} {cx} {cy + 16} C{cx - 10} {cy + 10} {cx - 12} {cy - 6} {cx} {cy - 18} Z" fill="{col}"/>'
        return (
            f'<circle cx="{cx - 7}" cy="{cy - 4}" r="7" fill="{col}"/>'
            f'<circle cx="{cx + 8}" cy="{cy - 4}" r="7" fill="{col}" opacity="0.85"/>'
            f'<path d="M{cx - 16} {cy + 14} Q{cx} {cy + 2} {cx + 16} {cy + 14}" fill="none" stroke="{col}" stroke-width="3.5" stroke-linecap="round"/>'
        )

    colors = [th.tangerine, th.butter, th.sage, th.blush]
    n = len(achievements)
    spacing = min(280, (W - 120) / max(n, 1))
    start_x = W / 2 - ((n - 1) * spacing) / 2

    badges = []
    for i, ach in enumerate(achievements):
        cx, cy = start_x + i * spacing, 144
        col = colors[i % len(colors)]
        delay = round(i * 0.25, 2)
        chip_fg = "#FFFFFF" if th.is_light else "#0F1012"
        badge = (
            f'<g class="hex-wrap h{i}" style="transform-origin:{cx:.1f}px {cy}px;animation-delay:{delay}s">'
            f'<polygon points="{hex_points(cx, cy, 52)}" fill="{th.surface}" stroke="{col}" stroke-width="2.5"/>'
            f'<polygon points="{hex_points(cx, cy, 43)}" fill="{th.bg}" stroke="{col}" stroke-opacity="0.35" stroke-width="1"/>'
            + glyph(ach["slug"], cx, cy, col)
            + f'<rect x="{cx + 22:.1f}" y="{cy - 48}" width="34" height="22" rx="11" fill="{col}"/>'
            + c.mono(cx + 39, cy - 33, ach["tier"], size=11.5, fill=chip_fg, anchor="middle")
            + "</g>"
            + c.text(cx, 224, ach["title"], weight=700, size=14.5, fill=th.text, anchor="middle")
        )
        badges.append(badge)

    css = """
    .hex-wrap { animation: hexFlip 7s ease-in-out infinite; }
    @keyframes hexFlip {
      0%, 65%, 100% { transform: scaleX(1) rotate(0deg); }
      75% { transform: scaleX(0.1) rotate(8deg); }
      85% { transform: scaleX(1) rotate(0deg); }
    }
    """
    if STATIC:
        css += "\n.hex-wrap{transform:none!important;}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(badges)}"
    return c.render(body, css=css, title="GitHub Achievements")


# ---------------------------------------------------------------------------
# Card 10: Competitive Programming
# ---------------------------------------------------------------------------
def render_card_10(fm: FontManager, th: Theme, icons: dict) -> str:
    W, H = 1280, 240
    c = CardCanvas(fm, th, W, H)

    header = (
        c.text(32, 40, "Competitive Programming", weight=800, size=22, fill=th.text)
        + c.mono(1248, 40, "PROBLEM SOLVING PLATFORMS", size=12, fill=th.muted, anchor="end")
    )

    defs = """
    <linearGradient id="cardShine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """
    cards_svg = []
    cw, ch = 294, 158
    for i, plat in enumerate(PROFILE["coding_platforms"]):
        x, y = 28 + i * (cw + 16), 62
        ic = icons[plat["icon"]]
        col = plat["fill"]
        clip_id = f"cpClip{i}"
        defs += f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14"/></clipPath>'
        delay = round(i * 0.4, 2)

        cards_svg.append(
            f'<g class="cp-float" style="animation-delay:{delay}s">'
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="{col}"/>'
            f'<g clip-path="url(#{clip_id})">'
            f'<g transform="translate({x + cw - 84},{y + ch - 84}) scale(3.5)" opacity="0.14"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            f'<rect x="{x - 100}" y="{y - 20}" width="90" height="{ch + 40}" transform="rotate(22 {x} {y})" fill="url(#cardShine)" class="shine"/>'
            f"</g>"
            + c.text(x + 20, y + 34, plat["name"], weight=800, size=20, fill="#0F1012")
            + c.mono(x + 20, y + 56, plat["handle"], size=12, fill="#2A241E")
            + c.text(x + 20, y + 96, plat["metric"], weight=800, size=24, fill="#0F1012")
            + c.text(x + 20, y + 118, plat["sub"], weight=500, size=12.5, fill="#24201C")
            + f'<rect x="{x + 20}" y="{y + 132}" width="{cw - 40}" height="7" rx="3.5" fill="#0F1012" fill-opacity="0.22"/>'
            + f'<rect x="{x + 20}" y="{y + 132}" width="{(cw - 40) * plat["progress"]:.1f}" height="7" rx="3.5" fill="#0F1012"/>'
            + "</g>"
        )

    css = """
    .cp-float { animation: cpFloat 4s ease-in-out infinite; }
    .shine { animation: cpShine 5.5s ease-in-out infinite; }
    @keyframes cpFloat { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-4px); } }
    @keyframes cpShine { 0%,45% { transform: translateX(0); } 75%,100% { transform: translateX(460px); } }
    """
    if STATIC:
        css += "\n.cp-float{transform:none!important;} .shine{display:none!important;}"

    body = f"{card_frame(W, H, th.bg, th.border)}\n{header}\n{''.join(cards_svg)}"
    return c.render(body, css=css, defs=defs, title="Competitive Programming Platforms")


# ---------------------------------------------------------------------------
# Card 11: Four Pinned-Repo Style Project Cards
# ---------------------------------------------------------------------------
def render_project_card(fm: FontManager, th: Theme, icons: dict, proj: dict) -> str:
    W, H = 630, 228
    c = CardCanvas(fm, th, W, H)
    col = proj["fill"]

    pub_w = fm.measure("Public", "Fragment Mono", 400, 11.5) + 18
    title_el = c.text(28, 44, proj["name"], weight=800, size=21, fill="#0F1012")
    title_w = fm.measure(proj["name"], "Bricolage Grotesque", 800, 21)
    pub_x = min(W - 28 - pub_w, 28 + title_w + 14)

    pub_chip = (
        f'<rect x="{pub_x:.1f}" y="25" width="{pub_w:.1f}" height="24" rx="12" fill="#0F1012" fill-opacity="0.14" stroke="#0F1012" stroke-opacity="0.35"/>'
        + c.mono(pub_x + pub_w / 2, 41, "Public", size=11.5, fill="#0F1012", anchor="middle")
    )

    desc = (
        c.text(28, 84, proj["line1"], weight=500, size=15, fill="#1B1916")
        + c.text(28, 108, proj["line2"], weight=500, size=15, fill="#1B1916")
    )

    lang_w = fm.measure(proj["lang"], "Fragment Mono", 400, 12.5) + 32
    lang_pill = (
        f'<rect x="28" y="164" width="{lang_w:.1f}" height="32" rx="16" fill="#0F1012"/>'
        f'<circle cx="44" cy="180" r="4.5" fill="{col}"/>'
        + c.mono(55, 184.5, proj["lang"], size=12.5, fill="#F3EEE6")
    )

    tx = 28 + lang_w + 12
    tech_chips = []
    for slug in proj["tech"]:
        ic = icons[slug]
        chip_txt = ic["title"]
        tw = fm.measure(chip_txt, "Fragment Mono", 400, 11) + 32
        if tx + tw > W - 20:
            break
        tech_chips.append(
            f'<rect x="{tx:.1f}" y="166" width="{tw:.1f}" height="28" rx="8" fill="#0F1012" fill-opacity="0.14"/>'
            f'<g transform="translate({tx + 8:.1f},172) scale(0.667)"><path d="{ic["path"]}" fill="#0F1012"/></g>'
            + c.mono(tx + 28, 184, chip_txt, size=11, fill="#0F1012")
        )
        tx += tw + 8

    arrow = c.mono(W - 26, 42, "↗", size=18, fill="#0F1012", anchor="end")
    stroke_col = "#0F1012" if not th.is_light else "#181614"
    body = (
        card_frame(W, H, fill=col, stroke=stroke_col)
        + title_el
        + pub_chip
        + arrow
        + desc
        + lang_pill
        + "".join(tech_chips)
    )
    return c.render(body, title=f"Project: {proj['name']}")


# ---------------------------------------------------------------------------
# Card 12: Link Buttons + Card 13: Footer
# ---------------------------------------------------------------------------
def render_link_button(fm: FontManager, th: Theme, icons: dict, link: dict, idx: int) -> str:
    W, H = 172, 62
    c = CardCanvas(fm, th, W, H)
    ic = icons[link["icon"]]
    col = getattr(th, link["color_key"])
    delay = round(idx * 0.28, 2)

    css = f"""
    .ul{idx} {{ animation: glowPulse 3.2s ease-in-out infinite; animation-delay: {delay}s; }}
    @keyframes glowPulse {{ 0%,100%{{opacity:0.55;}} 50%{{opacity:1;}} }}
    """
    body = (
        card_frame(W, H, fill=th.bg, stroke=th.border, radius=14)
        + f'<g transform="translate(16,20) scale(0.9)"><path d="{ic["path"]}" fill="{col}"/></g>'
        + c.text(46, 36, link["label"], weight=700, size=14, fill=th.text)
        + f'<rect x="14" y="49.5" width="144" height="6" rx="3" fill="{col}" opacity="0.22" class="ul{idx}"/>'
        + f'<rect x="16" y="51" width="140" height="3" rx="1.5" fill="{col}" class="ul{idx}"/>'
    )
    return c.render(body, css=css, title=link["label"])


def render_footer(fm: FontManager, th: Theme) -> str:
    W, H = 1280, 88
    c = CardCanvas(fm, th, W, H)
    msg = "Thanks for stopping by — let's build something that scales."
    tw = fm.measure(msg, "Fragment Mono", 400, 18)
    start_x = (W - tw) / 2

    css = f"""
    .ft-clip {{ animation: ftType 9s steps({len(msg)}, end) infinite; }}
    .ft-cur {{ animation: ftBlink 0.8s steps(2, start) infinite, ftMove 9s steps({len(msg)}, end) infinite; }}
    @keyframes ftType {{
      0%, 42% {{ width: {tw + 12:.1f}px; }}
      52% {{ width: 0; }}
      90%, 100% {{ width: {tw + 12:.1f}px; }}
    }}
    @keyframes ftMove {{
      0%, 42% {{ transform: translateX({tw + 6:.1f}px); }}
      52% {{ transform: translateX(0); }}
      90%, 100% {{ transform: translateX({tw + 6:.1f}px); }}
    }}
    @keyframes ftBlink {{ 50% {{ opacity: 0; }} }}
    """
    if STATIC:
        css += f"\n.ft-clip{{width:{tw + 12:.1f}px!important;}} .ft-cur{{transform:translateX({tw + 6:.1f}px)!important;}}"

    defs = f'<clipPath id="ftClip"><rect x="{start_x:.1f}" y="22" width="{tw + 12:.1f}" height="42" class="ft-clip"/></clipPath>'
    body = (
        card_frame(W, H, fill=th.bg, stroke=th.border)
        + f'<g clip-path="url(#ftClip)">'
        + c.mono(start_x, 50, msg, size=18, fill=th.text)
        + "</g>"
        + f'<rect x="{start_x:.1f}" y="32" width="10" height="22" rx="2" fill="{th.tangerine}" class="ft-cur"/>'
    )
    return c.render(body, css=css, defs=defs, title="Footer")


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
