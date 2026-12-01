"""
Short-form motion video renderer: a list of text scenes -> a 9:16 MP4.

Pure Python (Pillow + numpy) with ffmpeg from the imageio-ffmpeg wheel, so it
runs the same on a laptop and inside the Apify Docker image. No network calls,
no API keys.

Scene types
-----------
hook  : badge, headline, subtext
list  : headline, items (up to 5 lines)
stat  : headline, value (number, counts up), prefix, suffix, label
cta   : headline, subtext, button

In any headline, wrap words in *asterisks* to draw them in the accent colour.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BOLD = os.path.join(HERE, "fonts", "BeVietnamPro-Bold.ttf")
FONT_REGULAR = os.path.join(HERE, "fonts", "BeVietnamPro-Regular.ttf")

W, H = 720, 1280
MARGIN = 64


@dataclass(frozen=True)
class Theme:
    bg_top: tuple[int, int, int]
    bg_bottom: tuple[int, int, int]
    glow: tuple[int, int, int]
    text: tuple[int, int, int]
    muted: tuple[int, int, int]
    accent: tuple[int, int, int]
    card: tuple[int, int, int, int]
    button_text: tuple[int, int, int]


THEMES: dict[str, Theme] = {
    "midnight_cyan": Theme((8, 12, 28), (18, 32, 64), (0, 200, 255), (245, 248, 255), (160, 175, 205), (0, 220, 255), (255, 255, 255, 22), (8, 12, 28)),
    "warm_amber": Theme((28, 16, 8), (64, 34, 12), (255, 160, 40), (255, 246, 232), (214, 186, 150), (255, 176, 48), (255, 255, 255, 20), (28, 16, 8)),
    "editorial_cream": Theme((246, 240, 228), (232, 222, 204), (230, 70, 40), (28, 24, 20), (100, 90, 80), (214, 56, 32), (0, 0, 0, 14), (255, 250, 240)),
    "commerce_red": Theme((20, 6, 10), (70, 10, 24), (255, 40, 80), (255, 245, 246), (230, 170, 180), (255, 214, 0), (255, 255, 255, 22), (20, 6, 10)),
    "mono_black": Theme((6, 6, 6), (22, 22, 22), (255, 255, 255), (250, 250, 250), (150, 150, 150), (255, 255, 255), (255, 255, 255, 18), (6, 6, 6)),
}


# --------------------------------------------------------------------------- #
# Easing and small helpers
# --------------------------------------------------------------------------- #
def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def appear(t: float, start: float, dur: float = 0.45) -> float:
    """0..1 progress of an element that starts animating at `start` seconds."""
    return ease_out((t - start) / dur)


_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


# A word is a list of runs: [(text, emphasised)], so "*da*?" stays one word
# with the "?" attached instead of being pushed one space to the right.
Word = list[tuple[str, bool]]


def parse_emphasis(text: str) -> list[Word]:
    """'Save *20 hours*!' -> [[('Save', F)], [('20', T)], [('hours', T), ('!', F)]]"""
    words: list[Word] = []
    cur: Word = []
    buf, emph = "", False
    for ch in text:
        if ch == "*" or ch.isspace():
            if buf:
                cur.append((buf, emph))
                buf = ""
            if ch == "*":
                emph = not emph
            elif cur:
                words.append(cur)
                cur = []
        else:
            buf += ch
    if buf:
        cur.append((buf, emph))
    if cur:
        words.append(cur)
    return words


def word_length(word: Word, f: ImageFont.FreeTypeFont) -> float:
    return sum(f.getlength(t) for t, _ in word)


def wrap_words(words: list[Word], f: ImageFont.FreeTypeFont, max_w: int) -> list[list[Word]]:
    lines: list[list[Word]] = [[]]
    space = f.getlength(" ")
    width = 0.0
    for w in words:
        ww = word_length(w, f)
        if lines[-1] and width + space + ww > max_w:
            lines.append([])
            width = 0.0
        width += (space if lines[-1] else 0) + ww
        lines[-1].append(w)
    return [ln for ln in lines if ln]


def fit_headline(text: str, max_w: int, max_lines: int, start: int, minimum: int) -> tuple[ImageFont.FreeTypeFont, list]:
    words = parse_emphasis(text)
    size = start
    while size > minimum:
        f = font(FONT_BOLD, size)
        lines = wrap_words(words, f, max_w)
        if len(lines) <= max_lines:
            return f, lines
        size -= 4
    f = font(FONT_BOLD, minimum)
    return f, wrap_words(words, f, max_w)


def wrap_plain(text: str, f: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    return [" ".join(w[0][0] for w in ln) for ln in wrap_words([[(w, False)] for w in text.split()], f, max_w)]


# --------------------------------------------------------------------------- #
# Drawing
# --------------------------------------------------------------------------- #
class Canvas:
    """One RGBA layer per frame, with alpha-aware text and card helpers."""

    def __init__(self, base: Image.Image):
        self.img = base.copy()
        self.overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.overlay)

    def text(self, xy, s, f, color, alpha: float, anchor="la"):
        a = int(255 * max(0.0, min(1.0, alpha)))
        if a:
            self.draw.text(xy, s, font=f, fill=(*color, a), anchor=anchor)

    def rich_lines(self, lines, f, y, theme: Theme, alpha: float, line_gap: float = 1.18) -> int:
        lh = int(f.size * line_gap)
        space = f.getlength(" ")
        for ln in lines:
            total = sum(word_length(w, f) for w in ln) + space * (len(ln) - 1)
            x = (W - total) / 2
            for w in ln:
                for t, emph in w:
                    self.text((x, y), t, f, theme.accent if emph else theme.text, alpha)
                    x += f.getlength(t)
                x += space
            y += lh
        return y

    def card(self, box, theme: Theme, alpha: float, radius: int = 28):
        r, g, b, a = theme.card
        self.draw.rounded_rectangle(box, radius=radius, fill=(r, g, b, int(a * alpha)),
                                    outline=(*theme.text, int(40 * alpha)), width=2)

    def pill(self, center_x, y, label, f, fill, text_color, alpha: float, pad=(26, 12)):
        tw = f.getlength(label)
        box = (center_x - tw / 2 - pad[0], y, center_x + tw / 2 + pad[0], y + f.size + pad[1] * 2)
        self.draw.rounded_rectangle(box, radius=int((box[3] - box[1]) / 2), fill=(*fill, int(255 * alpha)))
        self.text((center_x, y + pad[1] + f.size / 2), label, f, text_color, alpha, anchor="mm")
        return box[3]

    def frame(self) -> np.ndarray:
        out = Image.alpha_composite(self.img, self.overlay).convert("RGB")
        return np.asarray(out)


def make_background(theme: Theme) -> Image.Image:
    grad = np.linspace(0, 1, H)[:, None, None]
    top = np.array(theme.bg_top)[None, None, :]
    bottom = np.array(theme.bg_bottom)[None, None, :]
    arr = (top * (1 - grad) + bottom * grad).repeat(W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def make_glow(theme: Theme, size: int = 520) -> Image.Image:
    orb = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(orb).ellipse((size * 0.2, size * 0.2, size * 0.8, size * 0.8), fill=(*theme.glow, 70))
    return orb.filter(ImageFilter.GaussianBlur(size // 7))


def background_at(bg: Image.Image, glow: Image.Image, t: float) -> Image.Image:
    img = bg.copy()
    gx = int(W * 0.5 + math.sin(t * 0.6) * 160 - glow.width / 2)
    gy = int(H * 0.32 + math.cos(t * 0.45) * 120 - glow.height / 2)
    img.alpha_composite(glow, (gx, gy))
    gx2 = int(W * 0.3 + math.cos(t * 0.5) * 120 - glow.width / 2)
    gy2 = int(H * 0.8 + math.sin(t * 0.7) * 90 - glow.height / 2)
    img.alpha_composite(glow, (gx2, gy2))
    return img


# --------------------------------------------------------------------------- #
# Scene painters. Each receives the local time t (seconds into the scene).
# --------------------------------------------------------------------------- #
def paint_hook(c: Canvas, s: dict, th: Theme, t: float) -> None:
    y = 380
    if s.get("badge"):
        a = appear(t, 0.0)
        y = c.pill(W / 2, y - 30 * (1 - a), s["badge"].upper(), font(FONT_BOLD, 26), th.accent, th.button_text, a) + 48
    f, lines = fit_headline(s.get("headline", ""), W - 2 * MARGIN, 4, 76, 44)
    a = appear(t, 0.25)
    y = c.rich_lines(lines, f, y + 40 * (1 - a), th, a) + 30
    if s.get("subtext"):
        fs = font(FONT_REGULAR, 32)
        a = appear(t, 0.6)
        for ln in wrap_plain(s["subtext"], fs, W - 2 * MARGIN):
            c.text((W / 2, y + 20 * (1 - a)), ln, fs, th.muted, a, anchor="ma")
            y += 44


def paint_list(c: Canvas, s: dict, th: Theme, t: float) -> None:
    f, lines = fit_headline(s.get("headline", ""), W - 2 * MARGIN, 3, 60, 40)
    a = appear(t, 0.0)
    y = c.rich_lines(lines, f, 230 + 30 * (1 - a), th, a) + 50
    items = [str(i) for i in (s.get("items") or [])][:5]
    fi = font(FONT_BOLD, 34)
    fn = font(FONT_BOLD, 30)
    for i, item in enumerate(items):
        a = appear(t, 0.35 + i * 0.3)
        wrapped = wrap_plain(item, fi, W - 2 * MARGIN - 130)[:2]
        h = 56 + 44 * len(wrapped)
        dx = 60 * (1 - a)
        c.card((MARGIN + dx, y, W - MARGIN + dx, y + h), th, a)
        c.text((MARGIN + 34 + dx, y + h / 2), f"{i + 1:02d}", fn, th.accent, a, anchor="lm")
        ty = y + (h - 44 * len(wrapped)) / 2 + 4
        for ln in wrapped:
            c.text((MARGIN + 108 + dx, ty), ln, fi, th.text, a)
            ty += 44
        y += h + 22


def paint_stat(c: Canvas, s: dict, th: Theme, t: float, duration: float) -> None:
    f, lines = fit_headline(s.get("headline", ""), W - 2 * MARGIN, 3, 56, 40)
    a = appear(t, 0.0)
    c.rich_lines(lines, f, 260 + 30 * (1 - a), th, a)
    try:
        target = float(s.get("value", 0))
    except (TypeError, ValueError):
        target = 0.0
    progress = ease_out((t - 0.3) / max(0.6, duration * 0.55))
    shown = target * progress
    decimals = 0 if float(target).is_integer() else 1
    number = f"{s.get('prefix', '')}{shown:,.{decimals}f}{s.get('suffix', '')}"
    fv = font(FONT_BOLD, 150)
    while fv.getlength(number) > W - 2 * MARGIN and fv.size > 60:
        fv = font(FONT_BOLD, fv.size - 10)
    a = appear(t, 0.2)
    c.text((W / 2, 640), number, fv, th.accent, a, anchor="mm")
    if s.get("label"):
        fl = font(FONT_REGULAR, 32)
        a = appear(t, 0.7)
        y = 760
        for ln in wrap_plain(s["label"], fl, W - 2 * MARGIN)[:3]:
            c.text((W / 2, y), ln, fl, th.muted, a, anchor="ma")
            y += 44


def paint_cta(c: Canvas, s: dict, th: Theme, t: float) -> None:
    f, lines = fit_headline(s.get("headline", ""), W - 2 * MARGIN, 3, 68, 44)
    a = appear(t, 0.0)
    y = c.rich_lines(lines, f, 420 + 30 * (1 - a), th, a) + 30
    if s.get("subtext"):
        fs = font(FONT_REGULAR, 32)
        a = appear(t, 0.3)
        for ln in wrap_plain(s["subtext"], fs, W - 2 * MARGIN)[:3]:
            c.text((W / 2, y), ln, fs, th.muted, a, anchor="ma")
            y += 44
    if s.get("button"):
        a = appear(t, 0.6)
        pulse = 1 + 0.04 * math.sin(max(0.0, t - 0.6) * 6)
        fb = font(FONT_BOLD, int(34 * pulse))
        c.pill(W / 2, y + 60, s["button"], fb, th.accent, th.button_text, a, pad=(40, 22))


PAINTERS = {"hook": paint_hook, "list": paint_list, "stat": paint_stat, "cta": paint_cta}


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
# Symbols people type often that Be Vietnam Pro has no glyph for.
GLYPH_SUBSTITUTES = {"→": "»", "➜": "»", "➔": "»", "⇒": "»", "⟶": "»", "←": "«",
                     "✓": "•", "✔": "•", "★": "•", "☆": "•", "♥": "•", "❤": "•"}
_glyph_ok: dict[str, bool] = {}


def has_glyph(ch: str) -> bool:
    if ch not in _glyph_ok:
        _glyph_ok[ch] = ch.isspace() or font(FONT_BOLD, 40).getmask(ch).getbbox() is not None
    return _glyph_ok[ch]


def clean_text(text: str) -> str:
    """Swap unsupported symbols for close equivalents and drop the rest (emoji, CJK...)."""
    out = []
    for ch in text:
        if has_glyph(ch):
            out.append(ch)
        elif ch in GLYPH_SUBSTITUTES:
            out.append(GLYPH_SUBSTITUTES[ch])
    return re.sub(r"[ \t]{2,}", " ", "".join(out))


def _clean(value: Any) -> Any:
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def validate_scenes(scenes: Any) -> list[dict]:
    if not isinstance(scenes, list) or not scenes:
        raise ValueError("`scenes` must be a non-empty list")
    if len(scenes) > 12:
        raise ValueError("at most 12 scenes per video")
    out = []
    for i, s in enumerate(scenes):
        if not isinstance(s, dict):
            raise ValueError(f"scene {i + 1} must be an object")
        kind = s.get("type", "hook")
        if kind not in PAINTERS:
            raise ValueError(f"scene {i + 1}: unknown type {kind!r} (use one of {sorted(PAINTERS)})")
        if not s.get("headline"):
            raise ValueError(f"scene {i + 1}: `headline` is required")
        s = {k: (_clean(v) if k != "type" else v) for k, v in s.items()}
        if not str(s.get("headline", "")).strip():
            raise ValueError(f"scene {i + 1}: `headline` has no printable characters")
        out.append({**s, "type": kind})
    return out


def render_video(scenes: list[dict], theme_name: str, out_path: str, seconds_per_scene: float = 3.0,
                 fps: int = 30, preview_path: str | None = None) -> dict:
    import imageio_ffmpeg

    scenes = validate_scenes(scenes)
    theme = THEMES.get(theme_name, THEMES["midnight_cyan"])
    seconds_per_scene = max(1.5, min(10.0, float(seconds_per_scene)))
    bg, glow = make_background(theme), make_glow(theme)
    frames_per_scene = int(round(seconds_per_scene * fps))
    fade = int(fps * 0.25)

    writer = imageio_ffmpeg.write_frames(
        out_path, (W, H), fps=fps, codec="libx264", pix_fmt_out="yuv420p",
        output_params=["-preset", "veryfast", "-crf", "20", "-movflags", "+faststart"], macro_block_size=16,
    )
    writer.send(None)
    thumbs: list[Image.Image] = []
    total = 0
    try:
        for idx, scene in enumerate(scenes):
            painter = PAINTERS[scene["type"]]
            for fi in range(frames_per_scene):
                t_local = fi / fps
                t_global = total / fps
                c = Canvas(background_at(bg, glow, t_global))
                if scene["type"] == "stat":
                    painter(c, scene, theme, t_local, seconds_per_scene)
                else:
                    painter(c, scene, theme, t_local)
                frame = c.frame()
                if fi >= frames_per_scene - fade and idx < len(scenes) - 1:
                    k = (frames_per_scene - fi) / fade  # fade to the background colour
                    frame = (frame * k + np.array(theme.bg_top) * (1 - k)).astype(np.uint8)
                writer.send(np.ascontiguousarray(frame))
                if fi == int(frames_per_scene * 0.8):
                    thumbs.append(Image.fromarray(frame))
                total += 1
    finally:
        writer.close()

    if preview_path and thumbs:
        tw = 240
        th_ = int(H * tw / W)
        sheet = Image.new("RGB", (tw * len(thumbs) + 8 * (len(thumbs) + 1), th_ + 16), theme.bg_top)
        for i, im in enumerate(thumbs):
            sheet.paste(im.resize((tw, th_)), (8 + i * (tw + 8), 8))
        sheet.save(preview_path, quality=88)

    return {"frames": total, "fps": fps, "duration_seconds": round(total / fps, 2), "width": W, "height": H,
            "scenes": len(scenes), "theme": theme_name if theme_name in THEMES else "midnight_cyan"}


def scenes_from_topic(topic: str, cta: str = "Follow for more") -> list[dict]:
    """A plain 3-scene outline from a topic, for users who do not write scenes.

    It invents no facts or numbers: write `scenes` yourself for real content.
    """
    topic = topic.strip() or "Your topic"
    return [
        {"type": "hook", "badge": "Watch this", "headline": f"*{topic}*", "subtext": "Explained in 10 seconds"},
        {"type": "list", "headline": "The *3 steps*", "items": ["Start with the problem", "Show the simple fix", "Check the result"]},
        {"type": "cta", "headline": f"*{cta}*", "subtext": "Save this video for later", "button": "Follow"},
    ]
