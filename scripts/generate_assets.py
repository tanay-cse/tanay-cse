#!/usr/bin/env python3
"""
Deterministic 16-bit pixel-art asset generator for the
"AI ENGINEER ON GUARD" GitHub profile README (tanay-cse).

Uses only Pillow and NumPy. All artwork is original, drawn on native low-res
pixel grids, and upscaled with nearest-neighbor resampling for razor-sharp
edges.

Usage:
    py scripts/generate_assets.py
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"

# ---------------------------------------------------------------------------
# Design System Color Palette
# ---------------------------------------------------------------------------
def hex_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


PALETTE = {
    "bg_deep": hex_rgb("#0B1120"),       # Primary deep background
    "bg_night": hex_rgb("#0D1526"),      # Night sky top
    "bg_sky_mid": hex_rgb("#101A2E"),    # Night sky mid
    "bg_sky_low": hex_rgb("#142138"),    # Night sky horizon glow
    "bg_sec": hex_rgb("#111827"),        # Secondary background / panels
    "panel_dark": hex_rgb("#0F172A"),    # Monitor / recessed screen bg
    "slate": hex_rgb("#1E293B"),         # Structures / furniture
    "slate_mid": hex_rgb("#334155"),     # Borders / bevels / rack trim
    "slate_hi": hex_rgb("#475569"),      # Specular edge highlights
    "city_far": hex_rgb("#0E1729"),      # Far skyline silhouette
    "city_near": hex_rgb("#162238"),     # Near skyline silhouette
    "emerald": hex_rgb("#00E5A0"),       # Primary accent
    "emerald_mid": hex_rgb("#059669"),   # Mid emerald
    "emerald_dim": hex_rgb("#064E3B"),   # Dim emerald / glow base
    "emerald_glow": hex_rgb("#0C2D2B"),  # Subtle ambient screen wash
    "teal": hex_rgb("#14B8A6"),          # Muted teal
    "teal_dark": hex_rgb("#0F766E"),     # Dark teal
    "amber": hex_rgb("#FFB454"),         # Secondary warm accent
    "amber_dark": hex_rgb("#D97706"),    # Dark amber
    "amber_dim": hex_rgb("#78350F"),     # Dim amber
    "text": hex_rgb("#E6EDF3"),          # Primary text
    "text_muted": hex_rgb("#8B949E"),    # Secondary text
    "text_dim": hex_rgb("#4E5B6B"),      # Subtle labels / grid lines
    "skin": hex_rgb("#D4A373"),          # Engineer subtle skin tone
    "skin_shade": hex_rgb("#B07D52"),    # Engineer skin shadow
    "hair": hex_rgb("#1C2433"),          # Hair / headphones base
    "hoodie": hex_rgb("#1F2937"),        # Engineer hoodie
    "hoodie_hi": hex_rgb("#2C3A4F"),     # Hoodie highlight
    "chair": hex_rgb("#172030"),         # Chair silhouette
    "red_led": hex_rgb("#E06C75"),       # Subtle status LED only
    "scan_tint": hex_rgb("#08101C"),     # Restrained scanline darkener
}

# Fixed master palette list for flicker-free, banding-free GIF quantization
MASTER_COLORS: List[Tuple[int, int, int]] = list(dict.fromkeys(PALETTE.values()))


def make_master_palette_image() -> Image.Image:
    """Create a 256-color 'P' mode palette image seeded with MASTER_COLORS."""
    pal_img = Image.new("P", (1, 1))
    flat: List[int] = []
    for r, g, b in MASTER_COLORS:
        flat.extend([r, g, b])
    # Pad remaining palette entries with bg_deep
    while len(flat) < 256 * 3:
        flat.extend(PALETTE["bg_deep"])
    pal_img.putpalette(flat[: 256 * 3])
    return pal_img


def to_indexed_frames(frames: Sequence[Image.Image]) -> List[Image.Image]:
    """Quantize RGB frames to the exact fixed master palette (no dithering)."""
    pal_img = make_master_palette_image()
    out: List[Image.Image] = []
    for f in frames:
        rgb = f.convert("RGB")
        # quantize against our fixed palette without error diffusion for crisp pixels
        q = rgb.quantize(palette=pal_img, dither=Image.Resampling.NEAREST if False else Image.Dither.NONE)
        out.append(q)
    return out


def save_gif(frames: Sequence[Image.Image], path: Path, duration_ms: int) -> None:
    """Save crisp, loop-seamless, palette-optimized GIF using delta frames."""
    indexed = to_indexed_frames(frames)
    indexed[0].save(
        path,
        save_all=True,
        append_images=indexed[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=1,
    )


def upscale_nearest(img: Image.Image, scale: int) -> Image.Image:
    return img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST)


def blend(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


# ---------------------------------------------------------------------------
# Crisp Built-in Bitmap Fonts (5x7 and 3x5)
# ---------------------------------------------------------------------------
FONT_5X7: Dict[str, List[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00110", "00100", "01000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    "<": ["00001", "00010", "00100", "01000", "00100", "00010", "00001"],
    "[": ["01110", "01000", "01000", "01000", "01000", "01000", "01110"],
    "]": ["01110", "00010", "00010", "00010", "00010", "00010", "01110"],
    "|": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

FONT_3X5: Dict[str, List[str]] = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["111", "101", "101", "101", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "111", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "101", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "001", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    ".": ["0", "0", "0", "0", "1"],
    ":": ["0", "1", "0", "1", "0"],
    "/": ["001", "001", "010", "100", "100"],
    "-": ["000", "000", "111", "000", "000"],
    "_": ["000", "000", "000", "000", "111"],
    ">": ["100", "010", "001", "010", "100"],
    "+": ["000", "010", "111", "010", "000"],
    " ": ["00", "00", "00", "00", "00"],
}


def draw_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: int,
    y: int,
    color: Tuple[int, int, int],
    font: str = "5x7",
    spacing: int = 1,
    scale: int = 1,
    shadow: Tuple[int, int, int] | None = None,
) -> int:
    glyphs = FONT_5X7 if font == "5x7" else FONT_3X5
    cx = x
    for ch in text.upper():
        g = glyphs.get(ch, glyphs[" "])
        gw = len(g[0])
        if shadow is not None:
            for ry, row in enumerate(g):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        px = cx + rx * scale + 1
                        py = y + ry * scale + 1
                        draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=shadow)
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == "1":
                    px = cx + rx * scale
                    py = y + ry * scale
                    draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)
        cx += (gw + spacing) * scale
    return cx - x


def measure_text(text: str, font: str = "5x7", spacing: int = 1, scale: int = 1) -> int:
    glyphs = FONT_5X7 if font == "5x7" else FONT_3X5
    total = 0
    for ch in text.upper():
        g = glyphs.get(ch, glyphs[" "])
        total += (len(g[0]) + spacing) * scale
    return max(0, total - spacing * scale)


# ---------------------------------------------------------------------------
# Reusable Emblem: Original "AI Engineer on Guard" Shield + Neural Node
# ---------------------------------------------------------------------------
def draw_guard_shield(
    draw: ImageDraw.ImageDraw,
    ox: int,
    oy: int,
    pulse: float = 0.0,
) -> None:
    """15x17 original pixel shield emblem with internal neural triangle."""
    border = PALETTE["emerald"] if pulse > 0.35 else PALETTE["teal"]
    fill = PALETTE["bg_deep"]
    inner = PALETTE["emerald_dim"] if pulse > 0.5 else PALETTE["slate"]
    node_hi = PALETTE["emerald"]
    node_warm = PALETTE["amber"] if pulse > 0.65 else PALETTE["teal"]

    mask = [
        "000011111110000",
        "001111111111100",
        "011222222222110",
        "112222222222211",
        "122223333322221",
        "122233333332221",
        "122233333332221",
        "122233333332221",
        "122233333332221",
        "012223333322210",
        "012222333222210",
        "001222232222100",
        "001222222222100",
        "000112222211000",
        "000011222110000",
        "000001121100000",
        "000000111000000",
    ]
    for ry, row in enumerate(mask):
        for rx, ch in enumerate(row):
            if ch == "1":
                draw.point((ox + rx, oy + ry), fill=border)
            elif ch == "2":
                draw.point((ox + rx, oy + ry), fill=fill)
            elif ch == "3":
                draw.point((ox + rx, oy + ry), fill=inner)

    # Neural node connections inside shield
    nodes = [(ox + 7, oy + 4), (ox + 4, oy + 9), (ox + 10, oy + 9), (ox + 7, oy + 12)]
    edges = [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3), (0, 3)]
    for a, b in edges:
        draw.line([nodes[a], nodes[b]], fill=PALETTE["teal_dark"], width=1)
    for idx, (nx, ny) in enumerate(nodes):
        c = node_warm if idx == 0 else node_hi
        draw.rectangle([nx, ny, nx, ny], fill=c)
    draw.point((ox + 7, oy + 8), fill=PALETTE["amber"] if pulse > 0.4 else PALETTE["emerald"])


# ---------------------------------------------------------------------------
# Asset 1: Animated Hero Banner (300x105 native -> 1200x420 @ 4x)
# ---------------------------------------------------------------------------
def build_hero_frames(num_frames: int = 48) -> List[Image.Image]:
    W, H = 300, 105
    rng = np.random.default_rng(42)

    # Precompute stars inside window (x: 24..168, y: 10..56)
    stars = [
        (int(rng.integers(26, 166)), int(rng.integers(11, 37)), float(rng.random() * 2 * math.pi))
        for _ in range(28)
    ]

    # Precompute skyline buildings (far + near) inside window
    far_buildings = [
        (24, 34, 14), (39, 29, 10), (50, 36, 12), (63, 25, 11),
        (75, 32, 16), (92, 28, 12), (105, 35, 14), (120, 26, 11),
        (132, 31, 15), (148, 24, 12), (160, 33, 10),
    ]
    near_buildings = [
        (24, 41, 18), (44, 37, 13), (59, 43, 15), (76, 35, 14),
        (93, 40, 17), (112, 34, 12), (126, 39, 16), (144, 36, 13), (159, 42, 11),
    ]
    # Fixed lit windows for near buildings
    city_windows = []
    for bx, by, bw in near_buildings:
        for wy in range(by + 3, 55, 4):
            for wx in range(bx + 2, bx + bw - 2, 3):
                r = rng.random()
                if r < 0.22:
                    color = PALETTE["amber"] if r < 0.14 else PALETTE["emerald"]
                    phase = float(rng.random() * 2 * math.pi)
                    city_windows.append((wx, wy, color, phase, r < 0.05))

    frames: List[Image.Image] = []

    for fi in range(num_frames):
        t = fi / num_frames  # 0..1 seamless cycle
        ang = 2 * math.pi * t

        img = Image.new("RGB", (W, H), PALETTE["bg_deep"])
        d = ImageDraw.Draw(img)

        # ---- Outer Lab Frame ----
        d.rectangle([0, 0, W - 1, H - 1], fill=PALETTE["bg_deep"])
        d.rectangle([0, 0, W - 1, 1], fill=PALETTE["slate"])
        d.rectangle([0, H - 2, W - 1, H - 1], fill=PALETTE["slate"])

        # ---- Wall behind workstation (left section x: 0..176) ----
        d.rectangle([0, 2, 176, 102], fill=PALETTE["bg_sec"])
        # Subtle vertical structural pillars
        d.rectangle([0, 2, 22, 102], fill=PALETTE["slate"])
        d.rectangle([168, 2, 176, 102], fill=PALETTE["slate"])
        d.rectangle([22, 2, 22, 102], fill=PALETTE["slate_mid"])
        d.rectangle([168, 2, 168, 102], fill=PALETTE["slate_mid"])

        # ---- Panoramic Window (x: 24..166, y: 8..56) ----
        d.rectangle([23, 7, 167, 57], fill=PALETTE["slate_mid"])
        for wy in range(8, 57):
            if wy < 24:
                sky_c = PALETTE["bg_night"]
            elif wy < 40:
                sky_c = PALETTE["bg_sky_mid"]
            else:
                sky_c = PALETTE["bg_sky_low"]
            d.line([(24, wy), (166, wy)], fill=sky_c)

        # Subtle stars (twinkling)
        for sx, sy, sp in stars:
            tw = math.sin(ang + sp)
            if tw > 0.45:
                d.point((sx, sy), fill=PALETTE["text"])
            elif tw > -0.2:
                d.point((sx, sy), fill=PALETTE["text_muted"])
            else:
                d.point((sx, sy), fill=PALETTE["text_dim"])

        # Slow drifting cloud/satellite beacon across night sky
        sat_x = 26 + int((t * 140) % 138)
        sat_y = 14 + (1 if math.sin(ang) > 0.3 else 0)
        d.point((sat_x, sat_y), fill=PALETTE["amber"] if fi % 6 < 3 else PALETTE["text"])
        if 25 < sat_x - 1 < 166:
            d.point((sat_x - 1, sat_y), fill=PALETTE["text_dim"])

        # Subtle thin cloud band drifting slowly
        cloud_x = 24 + int(((t * 60) % 140))
        for dx_off in range(-10, 12):
            cx = 24 + ((cloud_x + dx_off - 24) % 142)
            if -6 <= dx_off <= 6:
                d.point((cx, 21), fill=PALETTE["slate"])
            if -9 <= dx_off <= 9:
                d.point((cx, 22), fill=PALETTE["bg_sky_low"])

        # Far skyline
        for bx, by, bw in far_buildings:
            d.rectangle([bx, by, min(166, bx + bw), 56], fill=PALETTE["city_far"])
            # Antenna
            if bw >= 12:
                d.line([(bx + bw // 2, by - 3), (bx + bw // 2, by - 1)], fill=PALETTE["slate_mid"])
                if (fi + bx) % 12 < 3:
                    d.point((bx + bw // 2, by - 4), fill=PALETTE["amber"])

        # Near skyline
        for bx, by, bw in near_buildings:
            d.rectangle([bx, by, min(166, bx + bw), 56], fill=PALETTE["city_near"])
            d.line([(bx, by), (min(166, bx + bw), by)], fill=PALETTE["slate"])

        # City windows
        for wx, wy, wc, wp, blinks in city_windows:
            if wx >= 166:
                continue
            if blinks and math.sin(ang * 2 + wp) < -0.2:
                d.point((wx, wy), fill=PALETTE["slate"])
            else:
                d.point((wx, wy), fill=wc)

        # Window mullions & subtle horizontal glass bar
        d.line([(70, 8), (70, 56)], fill=PALETTE["slate"])
        d.line([(120, 8), (120, 56)], fill=PALETTE["slate"])
        d.line([(24, 56), (166, 56)], fill=PALETTE["slate_hi"])

        # ---- Left Server Rack Column (x: 3..19, y: 14..94) ----
        d.rectangle([3, 14, 19, 96], fill=PALETTE["bg_deep"], outline=PALETTE["slate_mid"])
        for ry in range(18, 88, 10):
            d.rectangle([5, ry, 17, ry + 7], fill=PALETTE["bg_sec"])
            d.line([(6, ry + 2), (12, ry + 2)], fill=PALETTE["slate_mid"])
            d.line([(6, ry + 4), (12, ry + 4)], fill=PALETTE["slate_mid"])
            # Animated LEDs
            led_on = ((fi // 4) + ry) % 3 != 0
            c1 = PALETTE["emerald"] if led_on else PALETTE["emerald_dim"]
            c2 = PALETTE["amber"] if ((fi // 6) + ry) % 4 == 0 else PALETTE["slate_mid"]
            d.point((15, ry + 2), fill=c1)
            d.point((15, ry + 5), fill=c2)

        # Overhead ambient lab light strip
        d.rectangle([42, 3, 150, 4], fill=PALETTE["emerald_dim"])
        light_pulse = 0.5 + 0.5 * math.sin(ang)
        if light_pulse > 0.3:
            d.line([(56, 4), (136, 4)], fill=PALETTE["teal_dark"])

        # ---- Floor ----
        d.rectangle([0, 92, 176, 102], fill=PALETTE["bg_deep"])
        d.line([(0, 92), (176, 92)], fill=PALETTE["slate_mid"])

        # ---- Workstation Desk ----
        d.rectangle([24, 70, 168, 74], fill=PALETTE["slate_mid"])
        d.rectangle([24, 74, 168, 76], fill=PALETTE["slate"])
        # Glowing emerald under-desk trim
        d.line([(28, 74), (164, 74)], fill=PALETTE["emerald_dim"])
        pulse_x = 28 + int((t * 136) % 136)
        d.line([(max(28, pulse_x - 6), 74), (min(164, pulse_x + 6), 74)], fill=PALETTE["emerald"])
        # Desk legs & under-cabinet
        d.rectangle([28, 76, 33, 94], fill=PALETTE["slate"])
        d.rectangle([159, 76, 164, 94], fill=PALETTE["slate"])
        d.rectangle([136, 76, 158, 92], fill=PALETTE["bg_deep"], outline=PALETTE["slate_mid"])
        # PC tower LEDs
        d.rectangle([140, 80, 144, 81], fill=PALETTE["emerald"])
        d.point((150, 80), fill=PALETTE["amber"] if fi % 8 < 4 else PALETTE["amber_dim"])

        # Subtle ambient glow on desk from monitors
        d.line([(42, 70), (150, 70)], fill=PALETTE["teal_dark"])

        # ---- Three Monitors ----
        # 1. Left Monitor: Neural Network Signal Propagation (x: 29..67, y: 38..66)
        d.rectangle([29, 38, 67, 65], fill=PALETTE["slate_mid"])
        d.rectangle([31, 40, 65, 63], fill=PALETTE["panel_dark"])
        # Stand
        d.rectangle([46, 65, 50, 70], fill=PALETTE["slate_hi"])
        d.rectangle([42, 69, 54, 70], fill=PALETTE["slate_mid"])
        # Neural net layers
        l1 = [(35, 44), (35, 51), (35, 58)]
        l2 = [(48, 42), (48, 48), (48, 54), (48, 60)]
        l3 = [(61, 46), (61, 56)]
        # Draw base edges
        for a in l1:
            for b in l2:
                d.line([a, b], fill=PALETTE["emerald_dim"])
        for a in l2:
            for b in l3:
                d.line([a, b], fill=PALETTE["emerald_dim"])
        # Animated signal propagation wave
        phase_wave = (fi % 24) / 24.0
        for idx, (ax, ay) in enumerate(l1):
            bx, by = l2[(idx + (fi // 12)) % len(l2)]
            if phase_wave < 0.5:
                u = phase_wave * 2.0
                px = int(round(ax + (bx - ax) * u))
                py = int(round(ay + (by - ay) * u))
                d.point((px, py), fill=PALETTE["emerald"])
        for idx, (ax, ay) in enumerate(l2):
            bx, by = l3[idx % len(l3)]
            if phase_wave >= 0.5:
                u = (phase_wave - 0.5) * 2.0
                px = int(round(ax + (bx - ax) * u))
                py = int(round(ay + (by - ay) * u))
                d.point((px, py), fill=PALETTE["amber"] if idx == 1 else PALETTE["emerald"])
        # Nodes
        for nx, ny in l1:
            c = PALETTE["emerald"] if phase_wave < 0.25 else PALETTE["teal"]
            d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=c)
        for nx, ny in l2:
            c = PALETTE["amber"] if 0.35 < phase_wave < 0.65 else PALETTE["emerald_mid"]
            d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=c)
        for nx, ny in l3:
            c = PALETTE["emerald"] if phase_wave > 0.72 else PALETTE["teal"]
            d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=c)

        # 2. Center Monitor: Code & Terminal Logs (x: 71..119, y: 34..66)
        d.rectangle([71, 34, 119, 65], fill=PALETTE["slate_hi"])
        d.rectangle([73, 36, 117, 63], fill=PALETTE["panel_dark"])
        # Top bar
        d.rectangle([73, 36, 117, 39], fill=PALETTE["slate"])
        d.point((75, 37), fill=PALETTE["amber"])
        d.point((77, 37), fill=PALETTE["emerald"])
        d.point((79, 37), fill=PALETTE["teal"])
        # Stand
        d.rectangle([93, 65, 97, 70], fill=PALETTE["slate_hi"])
        d.rectangle([88, 69, 102, 70], fill=PALETTE["slate_mid"])
        # Scrolling code/log lines
        code_colors = [PALETTE["emerald"], PALETTE["teal"], PALETTE["text_muted"], PALETTE["amber"], PALETTE["text"]]
        scroll = (fi // 4) % 8
        for row in range(6):
            ly = 42 + row * 3
            pattern_idx = (row + scroll) % 8
            indent = 75 + (4 if pattern_idx in (2, 3, 5) else 0)
            seg_len = [18, 26, 22, 14, 30, 16, 24, 12][pattern_idx]
            col = code_colors[pattern_idx % len(code_colors)]
            d.line([(indent, ly), (min(115, indent + seg_len), ly)], fill=col)
            if seg_len > 20 and indent + seg_len + 4 < 115:
                d.line([(indent + seg_len + 2, ly), (indent + seg_len + 5, ly)], fill=PALETTE["text_dim"])
        # Blinking terminal cursor
        if fi % 6 < 3:
            d.rectangle([75, 60, 77, 61], fill=PALETTE["emerald"])
        else:
            d.rectangle([75, 60, 77, 61], fill=PALETTE["emerald_dim"])

        # 3. Right Monitor: Model Eval Telemetry (x: 123..161, y: 38..66)
        d.rectangle([123, 38, 161, 65], fill=PALETTE["slate_mid"])
        d.rectangle([125, 40, 159, 63], fill=PALETTE["panel_dark"])
        # Stand
        d.rectangle([140, 65, 144, 70], fill=PALETTE["slate_hi"])
        d.rectangle([136, 69, 148, 70], fill=PALETTE["slate_mid"])
        # Mini loss curve at top
        pts = []
        for i in range(10):
            gx = 127 + i * 3
            drop = int(round(8 * math.exp(-i * 0.28) + math.sin(ang + i * 0.7) * 0.8))
            gy = min(50, max(42, 50 - drop))
            pts.append((gx, gy))
        d.line(pts, fill=PALETTE["amber"], width=1)
        # Eval bars at bottom
        for bi in range(6):
            bx = 127 + bi * 5
            bh = 3 + int(round(4 + 3 * math.sin(ang + bi * 1.1)))
            bc = PALETTE["emerald"] if bi % 2 == 0 else PALETTE["teal"]
            d.rectangle([bx, 61 - bh, bx + 3, 61], fill=bc)
        # Status pixel
        d.point((157, 42), fill=PALETTE["emerald"] if fi % 8 < 5 else PALETTE["emerald_dim"])

        # ---- Mug with subtle steam ----
        d.rectangle([156, 66, 161, 70], fill=PALETTE["text_muted"])
        d.point((162, 67), fill=PALETTE["text_muted"])
        d.point((162, 68), fill=PALETTE["text_muted"])
        d.line([(157, 66), (160, 66)], fill=PALETTE["amber"])
        steam_off = (fi // 6) % 3
        d.point((158, 64 - steam_off), fill=PALETTE["text_dim"])
        if steam_off > 0:
            d.point((159, 63 - steam_off), fill=PALETTE["slate_hi"])

        # ---- Keyboard on desk ----
        d.rectangle([80, 68, 108, 70], fill=PALETTE["slate_hi"])
        d.line([(82, 69), (106, 69)], fill=PALETTE["emerald_dim"])

        # ---- Pixel-Art AI Engineer (restrained breathing + typing) ----
        breath = 1 if math.sin(ang) > 0.45 else 0
        ex = 88
        ey = 56 + breath

        # Chair backrest (lowered so engineer head & shoulders read clearly)
        d.rectangle([ex - 5, 74, ex + 17, 92], fill=PALETTE["chair"])
        d.rectangle([ex - 4, 75, ex + 16, 77], fill=PALETTE["slate"])
        d.rectangle([ex + 4, 92, ex + 8, 96], fill=PALETTE["slate_mid"])

        # Hoodie torso
        d.rectangle([ex - 2, ey + 13, ex + 14, 79 + breath], fill=PALETTE["hoodie"])
        d.rectangle([ex, ey + 12, ex + 12, ey + 14], fill=PALETTE["hoodie_hi"])
        # Emerald trim stripe on hood back
        d.line([(ex + 5, ey + 13), (ex + 7, ey + 13)], fill=PALETTE["emerald"])
        d.line([(ex + 6, ey + 14), (ex + 6, ey + 19)], fill=PALETTE["emerald_dim"])

        # Head & headphones
        d.rectangle([ex + 1, ey + 2, ex + 11, ey + 11], fill=PALETTE["hair"])
        d.rectangle([ex + 2, ey + 1, ex + 10, ey + 2], fill=PALETTE["hair"])
        # Headphones band & cups
        d.line([(ex + 1, ey + 2), (ex + 11, ey + 2)], fill=PALETTE["slate_hi"])
        d.rectangle([ex, ey + 4, ex + 1, ey + 8], fill=PALETTE["slate_hi"])
        d.rectangle([ex + 11, ey + 4, ex + 12, ey + 8], fill=PALETTE["slate_hi"])
        d.point((ex, ey + 6), fill=PALETTE["emerald"])
        d.point((ex + 12, ey + 6), fill=PALETTE["emerald"])
        # Subtle screen rim light on shoulders
        d.point((ex - 2, ey + 13), fill=PALETTE["teal"])
        d.point((ex + 14, ey + 13), fill=PALETTE["teal"])

        # Typing hands moving subtly near keyboard
        hand_l_y = 68 - (1 if fi % 4 == 0 else 0)
        hand_r_y = 68 - (1 if fi % 4 == 2 else 0)
        d.rectangle([ex - 2, hand_l_y, ex, hand_l_y + 1], fill=PALETTE["skin"])
        d.rectangle([ex + 12, hand_r_y, ex + 14, hand_r_y + 1], fill=PALETTE["skin"])

        # ---- Right Identity Panel (x: 179..296, y: 5..99) ----
        d.rectangle([179, 5, 296, 99], fill=PALETTE["bg_sec"], outline=PALETTE["slate_mid"])
        # Subtle top header bar inside panel
        d.rectangle([180, 6, 295, 13], fill=PALETTE["slate"])
        d.point((183, 9), fill=PALETTE["emerald"])
        d.point((186, 9), fill=PALETTE["amber"])
        d.point((189, 9), fill=PALETTE["teal"])
        draw_text(d, "STATION 01", 194, 7, PALETTE["text_muted"], font="3x5", spacing=1)

        # Corner brackets in emerald
        br = PALETTE["emerald"]
        d.line([(179, 5), (185, 5)], fill=br)
        d.line([(179, 5), (179, 11)], fill=br)
        d.line([(290, 5), (296, 5)], fill=br)
        d.line([(296, 5), (296, 11)], fill=br)
        d.line([(179, 99), (185, 99)], fill=br)
        d.line([(179, 93), (179, 99)], fill=br)
        d.line([(290, 99), (296, 99)], fill=br)
        d.line([(296, 93), (296, 99)], fill=br)

        # Shield emblem centered above title
        emblem_pulse = 0.5 + 0.5 * math.sin(ang)
        draw_guard_shield(d, 230, 17, pulse=emblem_pulse)

        # Crisp Pixel Typography
        # "TANAY BEWTRA"
        t1 = "TANAY BEWTRA"
        t1_w = measure_text(t1, font="5x7", spacing=1, scale=1)
        t1_x = 179 + (117 - t1_w) // 2
        draw_text(d, t1, t1_x, 40, PALETTE["text"], font="5x7", spacing=1, shadow=PALETTE["bg_deep"])

        # Divider line
        d.line([(192, 50), (283, 50)], fill=PALETTE["emerald_dim"])
        d.line([(216, 50), (259, 50)], fill=PALETTE["emerald"])

        # "AI ENGINEER ON GUARD"
        t2 = "AI ENGINEER ON GUARD"
        t2_w = measure_text(t2, font="3x5", spacing=1, scale=1)
        t2_x = 179 + (117 - t2_w) // 2
        draw_text(d, t2, t2_x, 55, PALETTE["emerald"], font="3x5", spacing=1)

        # Tagline (two crisp centered lines)
        t3 = "BUILDING INTELLIGENT"
        t4 = "SYSTEMS. ENGINEERING"
        t5 = "WITH PURPOSE."
        for text_line, ty, col in [
            (t3, 66, PALETTE["text_muted"]),
            (t4, 73, PALETTE["text_muted"]),
            (t5, 80, PALETTE["amber"]),
        ]:
            tw = measure_text(text_line, font="3x5", spacing=1, scale=1)
            tx = 179 + (117 - tw) // 2
            draw_text(d, text_line, tx, ty, col, font="3x5", spacing=1)

        # Bottom micro status bar
        d.rectangle([180, 90, 295, 98], fill=PALETTE["bg_deep"])
        dot_col = PALETTE["emerald"] if fi % 8 < 5 else PALETTE["emerald_dim"]
        d.rectangle([184, 93, 185, 94], fill=dot_col)
        draw_text(d, "SYS:ONLINE", 189, 92, PALETTE["teal"], font="3x5", spacing=1)
        draw_text(d, "GUARD:ON", 256, 92, PALETTE["text_muted"], font="3x5", spacing=1)

        # ---- Restrained scanlines on scene area ONLY (never obscure text) ----
        arr = np.array(img, dtype=np.uint8)
        # Apply gentle darkening to every 3rd row in left lab scene (x < 176)
        arr[2:102:3, 0:176] = (arr[2:102:3, 0:176].astype(np.float32) * 0.88).astype(np.uint8)
        img = Image.fromarray(arr, mode="RGB")

        frames.append(upscale_nearest(img, 4))

    return frames


# ---------------------------------------------------------------------------
# Asset 2: Compact Animated Pixel Engineer Avatar (48x48 -> 144x144 @ 3x)
# ---------------------------------------------------------------------------
def build_pixel_engineer_frames(num_frames: int = 24) -> List[Image.Image]:
    N = 48
    frames: List[Image.Image] = []
    for fi in range(num_frames):
        ang = 2 * math.pi * (fi / num_frames)
        bob = 1 if math.sin(ang) > 0.5 else 0

        img = Image.new("RGB", (N, N), PALETTE["bg_deep"])
        d = ImageDraw.Draw(img)

        # Outer frame
        d.rectangle([1, 1, N - 2, N - 2], fill=PALETTE["bg_sec"], outline=PALETTE["slate_mid"])
        # Emerald corner ticks
        for cx, cy, dx, dy in [(1, 1, 1, 1), (N - 2, 1, -1, 1), (1, N - 2, 1, -1), (N - 2, N - 2, -1, -1)]:
            d.line([(cx, cy), (cx + dx * 4, cy)], fill=PALETTE["emerald"])
            d.line([(cx, cy), (cx, cy + dy * 4)], fill=PALETTE["emerald"])

        # Background monitor glow
        d.rectangle([6, 6, 41, 24], fill=PALETTE["panel_dark"], outline=PALETTE["teal_dark"])
        # Code lines on screen
        for row in range(4):
            y = 9 + row * 3
            length = [16, 24, 12, 20][(row + fi // 6) % 4]
            c = PALETTE["emerald"] if row == 0 else (PALETTE["amber"] if row == 2 else PALETTE["teal"])
            d.line([(9, y), (9 + length, y)], fill=c)
        # Blinking cursor
        if fi % 6 < 3:
            d.rectangle([9, 21, 12, 22], fill=PALETTE["emerald"])

        # Radar LED top-right
        led = PALETTE["emerald"] if fi % 8 < 4 else PALETTE["amber"]
        d.point((39, 8), fill=led)

        # Desk
        d.rectangle([3, 36, 44, 40], fill=PALETTE["slate_mid"])
        d.line([(4, 39), (43, 39)], fill=PALETTE["emerald_dim"])
        # Small mug
        d.rectangle([37, 32, 41, 35], fill=PALETTE["text_muted"])
        d.point((39, 30 - (fi // 6) % 2), fill=PALETTE["text_dim"])

        # Engineer silhouette (3/4 front-ish shoulders & headphones)
        ey = 18 + bob
        # Hoodie body
        d.rectangle([13, ey + 11, 34, 37], fill=PALETTE["hoodie"])
        d.rectangle([15, ey + 10, 32, ey + 12], fill=PALETTE["hoodie_hi"])
        # Emerald zipper/trim
        d.line([(23, ey + 12), (24, ey + 18)], fill=PALETTE["emerald"])
        # Head
        d.rectangle([16, ey + 1, 31, ey + 10], fill=PALETTE["hair"])
        d.rectangle([18, ey, 29, ey + 1], fill=PALETTE["hair"])
        # Visor / subtle glowing eyes reflection
        d.rectangle([18, ey + 5, 22, ey + 6], fill=PALETTE["emerald"])
        d.rectangle([25, ey + 5, 29, ey + 6], fill=PALETTE["emerald"])
        # Headphones
        d.rectangle([14, ey + 3, 15, ey + 8], fill=PALETTE["slate_hi"])
        d.rectangle([32, ey + 3, 33, ey + 8], fill=PALETTE["slate_hi"])
        d.point((14, ey + 5), fill=PALETTE["emerald"])
        d.point((33, ey + 5), fill=PALETTE["emerald"])

        # Subtle status text bar
        draw_text(d, "ONLINE", 13, 41, PALETTE["teal"], font="3x5", spacing=1)

        frames.append(upscale_nearest(img, 3))
    return frames


# ---------------------------------------------------------------------------
# Project Icons (48x48 native -> 192x192 @ 4x)
# ---------------------------------------------------------------------------
def _icon_frame(title: str) -> Tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (48, 48), PALETTE["bg_deep"])
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 46, 46], fill=PALETTE["bg_sec"], outline=PALETTE["slate_mid"])
    # Emerald corner accents
    d.line([(1, 1), (6, 1)], fill=PALETTE["emerald"])
    d.line([(1, 1), (1, 6)], fill=PALETTE["emerald"])
    d.line([(41, 46), (46, 46)], fill=PALETTE["amber"])
    d.line([(46, 41), (46, 46)], fill=PALETTE["amber"])
    # Micro header
    d.rectangle([2, 2, 45, 7], fill=PALETTE["slate"])
    draw_text(d, title, 5, 3, PALETTE["text_muted"], font="3x5", spacing=1)
    d.point((43, 4), fill=PALETTE["emerald"])
    return img, d


def build_project_nlp() -> Image.Image:
    """Pixel-art research terminal with multilingual token blocks & neural net."""
    img, d = _icon_frame("NLP-01")
    # Terminal screen
    d.rectangle([4, 10, 43, 39], fill=PALETTE["panel_dark"], outline=PALETTE["slate_mid"])
    # Multilingual token blocks on left
    tokens = [
        (7, 14, 10, PALETTE["amber"]),
        (7, 20, 12, PALETTE["emerald"]),
        (7, 26, 9, PALETTE["teal"]),
        (7, 32, 11, PALETTE["amber"]),
    ]
    for tx, ty, tw, col in tokens:
        d.rectangle([tx, ty, tx + tw, ty + 3], fill=col)
        d.point((tx + 2, ty + 1), fill=PALETTE["bg_deep"])
        d.point((tx + 5, ty + 1), fill=PALETTE["bg_deep"])

    # Neural net on right
    l1 = [(26, 15), (26, 23), (26, 31)]
    l2 = [(33, 18), (33, 28)]
    l3 = [(40, 23)]
    for a in l1:
        for b in l2:
            d.line([a, b], fill=PALETTE["emerald_dim"])
    for a in l2:
        for b in l3:
            d.line([a, b], fill=PALETTE["teal_dark"])
    # Flow arrows from tokens to input layer
    for y in (15, 22, 28, 33):
        d.line([(20, y), (23, y)], fill=PALETTE["text_dim"])
    for nx, ny in l1:
        d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=PALETTE["teal"])
    for nx, ny in l2:
        d.rectangle([nx - 1, ny - 1, nx + 1, ny + 1], fill=PALETTE["emerald"])
    d.rectangle([39, 22, 41, 24], fill=PALETTE["amber"])

    draw_text(d, "TOKENS>DNN", 4, 41, PALETTE["emerald"], font="3x5", spacing=1)
    return upscale_nearest(img, 4)


def build_project_backend() -> Image.Image:
    """Pixel-art server rack + esports bracket monitor."""
    img, d = _icon_frame("SYS-02")
    # Server rack left
    d.rectangle([5, 11, 17, 38], fill=PALETTE["bg_deep"], outline=PALETTE["slate_mid"])
    for ry in (13, 19, 25, 31):
        d.rectangle([7, ry, 15, ry + 4], fill=PALETTE["slate"])
        d.line([(8, ry + 2), (12, ry + 2)], fill=PALETTE["slate_hi"])
        d.point((14, ry + 2), fill=PALETTE["emerald"] if ry != 25 else PALETTE["amber"])

    # Esports monitor right
    d.rectangle([20, 12, 43, 31], fill=PALETTE["panel_dark"], outline=PALETTE["teal_dark"])
    d.rectangle([30, 31, 33, 35], fill=PALETTE["slate_hi"])
    d.rectangle([26, 35, 37, 37], fill=PALETTE["slate_mid"])

    # Tournament bracket lines
    d.line([(23, 16), (27, 16)], fill=PALETTE["emerald"])
    d.line([(23, 21), (27, 21)], fill=PALETTE["teal"])
    d.line([(27, 16), (27, 21)], fill=PALETTE["emerald"])
    d.line([(27, 18), (32, 18)], fill=PALETTE["emerald"])

    d.line([(23, 25), (27, 25)], fill=PALETTE["amber"])
    d.line([(23, 29), (27, 29)], fill=PALETTE["text_muted"])
    d.line([(27, 25), (27, 29)], fill=PALETTE["amber"])
    d.line([(27, 27), (32, 27)], fill=PALETTE["amber"])

    d.line([(32, 18), (32, 27)], fill=PALETTE["emerald"])
    d.line([(32, 22), (37, 22)], fill=PALETTE["emerald"])
    # Winner badge
    d.rectangle([37, 20, 41, 24], fill=PALETTE["amber"])
    d.point((39, 22), fill=PALETTE["bg_deep"])

    draw_text(d, "ARENA RBAC", 6, 41, PALETTE["teal"], font="3x5", spacing=1)
    return upscale_nearest(img, 4)


def build_project_genai() -> Image.Image:
    """Pixel-art document scanner with emerald laser & small AI assistant."""
    img, d = _icon_frame("AI-03")
    # Document sheet
    d.rectangle([6, 12, 26, 38], fill=PALETTE["text"], outline=PALETTE["slate_mid"])
    # Folded corner
    d.rectangle([22, 12, 26, 16], fill=PALETTE["text_muted"])
    # Text lines on resume
    for y, w in [(16, 12), (20, 16), (24, 14), (28, 10), (32, 15)]:
        d.line([(9, y), (9 + w, y)], fill=PALETTE["slate_mid"])
    # Emerald scanner laser beam across document
    d.line([(4, 22), (28, 22)], fill=PALETTE["emerald"])
    d.line([(5, 21), (27, 21)], fill=PALETTE["emerald_dim"])
    d.line([(5, 23), (27, 23)], fill=PALETTE["emerald_dim"])

    # Small AI assistant bot on right
    d.rectangle([31, 17, 42, 27], fill=PALETTE["slate"], outline=PALETTE["teal"])
    # Antenna
    d.line([(36, 13), (36, 16)], fill=PALETTE["emerald"])
    d.point((36, 12), fill=PALETTE["amber"])
    # Glowing eyes
    d.rectangle([33, 20, 35, 22], fill=PALETTE["emerald"])
    d.rectangle([38, 20, 40, 22], fill=PALETTE["emerald"])
    # Bot body & panel
    d.rectangle([33, 28, 40, 37], fill=PALETTE["hoodie"], outline=PALETTE["slate_mid"])
    d.rectangle([35, 31, 38, 33], fill=PALETTE["amber"])
    # Match link beam
    d.line([(28, 22), (31, 22)], fill=PALETTE["amber"])

    draw_text(d, "SCAN+MATCH", 5, 41, PALETTE["amber"], font="3x5", spacing=1)
    return upscale_nearest(img, 4)


def build_project_fintech() -> Image.Image:
    """Pixel-art digital wallet / card vault & financial dashboard."""
    img, d = _icon_frame("FIN-04")
    # Background card slightly protruding
    d.rectangle([10, 12, 34, 22], fill=PALETTE["teal_dark"], outline=PALETTE["emerald"])
    d.rectangle([13, 15, 17, 18], fill=PALETTE["amber"])
    # Wallet body
    d.rectangle([6, 17, 32, 36], fill=PALETTE["slate"], outline=PALETTE["slate_hi"])
    d.rectangle([6, 17, 32, 21], fill=PALETTE["hoodie_hi"])
    # Clasp
    d.rectangle([25, 24, 33, 29], fill=PALETTE["amber"], outline=PALETTE["amber_dark"])
    d.point((28, 26), fill=PALETTE["bg_deep"])
    # Card slot lines
    d.line([(10, 26), (21, 26)], fill=PALETTE["text_muted"])
    d.line([(10, 29), (18, 29)], fill=PALETTE["emerald"])

    # Mini dashboard chart on right
    d.rectangle([34, 15, 43, 36], fill=PALETTE["panel_dark"], outline=PALETTE["slate_mid"])
    d.rectangle([36, 30, 37, 34], fill=PALETTE["teal"])
    d.rectangle([38, 25, 39, 34], fill=PALETTE["emerald"])
    d.rectangle([40, 20, 41, 34], fill=PALETTE["amber"])

    draw_text(d, "FIN VAULT", 6, 41, PALETTE["emerald"], font="3x5", spacing=1)
    return upscale_nearest(img, 4)


# ---------------------------------------------------------------------------
# Asset 3: Animated Footer Bar (300x30 -> 900x90 @ 3x)
# ---------------------------------------------------------------------------
def build_footer_frames(num_frames: int = 32) -> List[Image.Image]:
    W, H = 300, 30
    frames: List[Image.Image] = []
    for fi in range(num_frames):
        ang = 2 * math.pi * (fi / num_frames)
        pulse = 0.5 + 0.5 * math.sin(ang)

        img = Image.new("RGB", (W, H), PALETTE["bg_deep"])
        d = ImageDraw.Draw(img)

        d.rectangle([0, 0, W - 1, H - 1], fill=PALETTE["bg_sec"], outline=PALETTE["slate_mid"])
        # Top emerald telemetry rail
        d.line([(1, 0), (W - 2, 0)], fill=PALETTE["emerald_dim"])
        sweep_x = int((fi / num_frames) * (W - 24))
        d.line([(sweep_x, 0), (sweep_x + 22, 0)], fill=PALETTE["emerald"])

        # Small guard shield on left
        draw_guard_shield(d, 8, 6, pulse=pulse)

        # Status text
        text = "GUARD STATUS: ACTIVE // OPEN TO INTERNSHIPS"
        tw = measure_text(text, font="3x5", spacing=1)
        tx = 32 + (240 - tw) // 2
        draw_text(d, text, tx, 12, PALETTE["text"], font="3x5", spacing=1)

        # Subtle blinking terminal cursor after text
        if fi % 6 < 3:
            d.rectangle([tx + tw + 3, 12, tx + tw + 5, 16], fill=PALETTE["emerald"])

        # Right status LEDs
        d.rectangle([W - 18, 13, W - 16, 15], fill=PALETTE["emerald"] if fi % 8 < 5 else PALETTE["emerald_dim"])
        d.rectangle([W - 12, 13, W - 10, 15], fill=PALETTE["amber"] if fi % 12 < 4 else PALETTE["amber_dim"])

        frames.append(upscale_nearest(img, 3))
    return frames


# ---------------------------------------------------------------------------
# Static Fallback SVGs for GitHub Activity Section (Zero Fabricated Metrics)
# ---------------------------------------------------------------------------
def write_activity_fallback_svgs() -> None:
    dark_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 112" width="840" height="112" role="img" aria-label="GitHub contribution telemetry awaiting workflow run">
  <rect x="0" y="0" width="840" height="112" rx="6" fill="#0B1120" stroke="#334155" stroke-width="2"/>
  <rect x="12" y="12" width="816" height="88" rx="4" fill="#111827" stroke="#1E293B" stroke-width="1"/>
  <rect x="28" y="34" width="10" height="10" fill="#00E5A0"/>
  <rect x="44" y="34" width="10" height="10" fill="#14B8A6"/>
  <rect x="60" y="34" width="10" height="10" fill="#FFB454"/>
  <text x="84" y="43" fill="#E6EDF3" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1.2">ACTIVITY TELEMETRY // CONTRIBUTION GRAPH</text>
  <text x="28" y="68" fill="#8B949E" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12">Live pixel contribution animation is generated by GitHub Actions from public activity only.</text>
  <text x="28" y="86" fill="#00E5A0" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11">$ gh workflow run contribution-animation.yml  # syncs dark + light SVGs</text>
</svg>
"""
    light_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 112" width="840" height="112" role="img" aria-label="GitHub contribution telemetry awaiting workflow run">
  <rect x="0" y="0" width="840" height="112" rx="6" fill="#F6F8FA" stroke="#D0D7DE" stroke-width="2"/>
  <rect x="12" y="12" width="816" height="88" rx="4" fill="#FFFFFF" stroke="#D8DEE4" stroke-width="1"/>
  <rect x="28" y="34" width="10" height="10" fill="#008A60"/>
  <rect x="44" y="34" width="10" height="10" fill="#14B8A6"/>
  <rect x="60" y="34" width="10" height="10" fill="#D97706"/>
  <text x="84" y="43" fill="#1F2328" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1.2">ACTIVITY TELEMETRY // CONTRIBUTION GRAPH</text>
  <text x="28" y="68" fill="#57606A" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12">Live pixel contribution animation is generated by GitHub Actions from public activity only.</text>
  <text x="28" y="86" fill="#008A60" font-family="ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="11">$ gh workflow run contribution-animation.yml  # syncs dark + light SVGs</text>
</svg>
"""
    (ASSETS_DIR / "github-contribution-snake-dark.svg").write_text(dark_svg, encoding="utf-8")
    (ASSETS_DIR / "github-contribution-snake-light.svg").write_text(light_svg, encoding="utf-8")


# ---------------------------------------------------------------------------
# Unified Animated SVG Modules (Pure CSS @keyframes, Zero <script>, GFM-safe)
# ---------------------------------------------------------------------------
SVG_FONT = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, 'Liberation Mono', monospace"


def _svg_brackets(w: int, h: int, color: str = "#00E5A0", size: int = 12) -> str:
    return (
        f'<path d="M 8 {8+size} V 8 H {8+size} '
        f'M {w-8-size} 8 H {w-8} V {8+size} '
        f'M 8 {h-8-size} V {h-8} H {8+size} '
        f'M {w-8-size} {h-8} H {w-8} V {h-8-size}" '
        f'fill="none" stroke="{color}" stroke-width="2" shape-rendering="crispEdges"/>'
    )


def _svg_frame_bg(w: int, h: int, title: str, accent: str = "#00E5A0") -> str:
    return f"""
  <rect x="0" y="0" width="{w}" height="{h}" fill="#0B1120" shape-rendering="crispEdges"/>
  <rect x="8" y="8" width="{w-16}" height="{h-16}" fill="#111827" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="10" y="10" width="{w-20}" height="28" fill="#1E293B" shape-rendering="crispEdges"/>
  <line x1="10" y1="38" x2="{w-10}" y2="38" stroke="#334155" stroke-width="1"/>
  <rect x="20" y="20" width="8" height="8" fill="{accent}" class="pulse" shape-rendering="crispEdges"/>
  <rect x="33" y="20" width="8" height="8" fill="#FFB454" shape-rendering="crispEdges"/>
  <rect x="46" y="20" width="8" height="8" fill="#14B8A6" shape-rendering="crispEdges"/>
  <text x="64" y="28" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="12" font-weight="700" letter-spacing="1.4">{title}</text>
  <line x1="10" y1="9" x2="{w-10}" y2="9" stroke="#064E3B" stroke-width="2"/>
  <line x1="10" y1="9" x2="180" y2="9" stroke="{accent}" stroke-width="2" class="rail-sweep"/>
  {_svg_brackets(w, h, accent, 12)}"""


def _svg_chip_row(items: Sequence[str], x: int, y: int, max_x: int, fg: str, bg: str, border: str) -> str:
    """Render compact monospace pill chips wrapping cleanly within [x, max_x]."""
    out: List[str] = []
    cx, cy = x, y
    h = 22
    pad_x = 9
    for label in items:
        w = int(round(len(label) * 7.1 + pad_x * 2))
        if cx + w > max_x and cx > x:
            cx = x
            cy += h + 7
        out.append(
            f'<rect x="{cx}" y="{cy}" width="{w}" height="{h}" fill="{bg}" stroke="{border}" stroke-width="1" shape-rendering="crispEdges"/>'
            f'<text x="{cx + w/2:.1f}" y="{cy + 15}" text-anchor="middle" fill="{fg}" font-family="{SVG_FONT}" font-size="11" font-weight="600">{label}</text>'
        )
        cx += w + 7
    return "\n  ".join(out)


def write_terminal_typing_svg() -> None:
    """1000x74 animated typing/cycling status readout inspired by GitSkins."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 74" width="1000" height="74" role="img" aria-label="Animated terminal readout for Tanay Bewtra, AI Engineer on Guard">
  <defs>
    <style>
      .cursor {{ animation: blink 1s steps(1, end) infinite; }}
      .line1 {{ animation: show1 12s steps(1, end) infinite; }}
      .line2 {{ animation: show2 12s steps(1, end) infinite; }}
      .line3 {{ animation: show3 12s steps(1, end) infinite; }}
      .scan {{ animation: sweep 4.5s linear infinite; }}
      @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
      @keyframes show1 {{ 0%, 33% {{ opacity: 1; }} 33.1%, 100% {{ opacity: 0; }} }}
      @keyframes show2 {{ 0%, 33% {{ opacity: 0; }} 33.1%, 66% {{ opacity: 1; }} 66.1%, 100% {{ opacity: 0; }} }}
      @keyframes show3 {{ 0%, 66% {{ opacity: 0; }} 66.1%, 100% {{ opacity: 1; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(840px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .cursor, .line1, .line2, .line3, .scan {{ animation: none; }}
        .line2, .line3 {{ opacity: 0; }}
        .line1 {{ opacity: 1; }}
      }}
    </style>
  </defs>
  <rect x="0" y="0" width="1000" height="74" fill="#0B1120" shape-rendering="crispEdges"/>
  <rect x="8" y="8" width="984" height="58" fill="#111827" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <line x1="10" y1="9" x2="990" y2="9" stroke="#064E3B" stroke-width="2"/>
  <line x1="10" y1="9" x2="150" y2="9" stroke="#00E5A0" stroke-width="2" class="scan"/>
  {_svg_brackets(1000, 74, "#00E5A0", 10)}

  <rect x="24" y="29" width="10" height="16" fill="#00E5A0" shape-rendering="crispEdges"/>
  <text x="44" y="42" fill="#00E5A0" font-family="{SVG_FONT}" font-size="14" font-weight="700">&gt;</text>

  <g class="line1">
    <text x="62" y="42" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="14" font-weight="700" letter-spacing="0.6">INITIALIZING STATION 01 // TANAY BEWTRA — AI ENGINEER ON GUARD</text>
    <rect x="606" y="29" width="10" height="16" fill="#00E5A0" class="cursor" shape-rendering="crispEdges"/>
  </g>
  <g class="line2">
    <text x="62" y="42" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="14" font-weight="700" letter-spacing="0.6">FOCUS: ARTIFICIAL INTELLIGENCE · APPLIED ML · SOFTWARE ENGINEERING</text>
    <rect x="668" y="29" width="10" height="16" fill="#14B8A6" class="cursor" shape-rendering="crispEdges"/>
  </g>
  <g class="line3">
    <text x="62" y="42" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="14" font-weight="700" letter-spacing="0.6">STATUS: B.E. CSE @ THAPAR (CLASS OF 2028) // OPEN TO INTERNSHIPS</text>
    <rect x="660" y="29" width="10" height="16" fill="#FFB454" class="cursor" shape-rendering="crispEdges"/>
  </g>

  <rect x="862" y="25" width="114" height="24" fill="#0F172A" stroke="#00E5A0" stroke-width="1" shape-rendering="crispEdges"/>
  <text x="919" y="41" text-anchor="middle" fill="#00E5A0" font-family="{SVG_FONT}" font-size="11" font-weight="700">SYS: ACTIVE</text>
</svg>
"""
    (ASSETS_DIR / "terminal-typing.svg").write_text(svg, encoding="utf-8")


def write_philosophy_diagram_svg() -> None:
    """1000x218 animated engineering philosophy pipeline diagram."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 218" width="1000" height="218" role="img" aria-label="Engineering philosophy: Understand, Experiment, Validate, Engineer">
  <defs>
    <style>
      .pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
      .flow {{ stroke-dasharray: 8 10; animation: flow 1.8s linear infinite; }}
      .node-glow {{ animation: nglow 4s ease-in-out infinite; }}
      .d1 {{ animation-delay: 0s; }}
      .d2 {{ animation-delay: 1s; }}
      .d3 {{ animation-delay: 2s; }}
      .d4 {{ animation-delay: 3s; }}
      .rail-sweep {{ animation: sweep 5s linear infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
      @keyframes flow {{ from {{ stroke-dashoffset: 36; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes nglow {{ 0%, 100% {{ stroke: #334155; }} 25% {{ stroke: #00E5A0; }} 50% {{ stroke: #14B8A6; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(800px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .flow, .node-glow, .rail-sweep {{ animation: none; }}
      }}
    </style>
  </defs>
  {_svg_frame_bg(1000, 218, "STATION PROTOCOL // ENGINEERING PHILOSOPHY", "#00E5A0")}

  <!-- Statement -->
  <text x="28" y="64" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="12.5">I build intelligent software by combining machine learning research, reliable engineering and curiosity</text>
  <text x="28" y="82" fill="#8B949E" font-family="{SVG_FONT}" font-size="12.5">about how systems work — understanding fundamentals, experimenting systematically and building for constraints.</text>

  <!-- Connecting circuit rails -->
  <line x1="214" y1="145" x2="270" y2="145" stroke="#064E3B" stroke-width="6" shape-rendering="crispEdges"/>
  <line x1="214" y1="145" x2="270" y2="145" stroke="#00E5A0" stroke-width="2" class="flow"/>
  <polygon points="268,139 278,145 268,151" fill="#00E5A0"/>

  <line x1="464" y1="145" x2="520" y2="145" stroke="#064E3B" stroke-width="6" shape-rendering="crispEdges"/>
  <line x1="464" y1="145" x2="520" y2="145" stroke="#14B8A6" stroke-width="2" class="flow"/>
  <polygon points="518,139 528,145 518,151" fill="#14B8A6"/>

  <line x1="714" y1="145" x2="770" y2="145" stroke="#064E3B" stroke-width="6" shape-rendering="crispEdges"/>
  <line x1="714" y1="145" x2="770" y2="145" stroke="#FFB454" stroke-width="2" class="flow"/>
  <polygon points="768,139 778,145 768,151" fill="#FFB454"/>

  <!-- Node 01: UNDERSTAND -->
  <g>
    <rect x="28" y="106" width="186" height="78" fill="#0F172A" stroke="#00E5A0" stroke-width="2" class="node-glow d1" shape-rendering="crispEdges"/>
    <rect x="30" y="108" width="182" height="20" fill="#1E293B" shape-rendering="crispEdges"/>
    <rect x="38" y="114" width="8" height="8" fill="#00E5A0" class="pulse d1" shape-rendering="crispEdges"/>
    <text x="54" y="122" fill="#00E5A0" font-family="{SVG_FONT}" font-size="10.5" font-weight="700">STAGE 01</text>
    <text x="121" y="151" text-anchor="middle" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="15" font-weight="700" letter-spacing="1">UNDERSTAND</text>
    <text x="121" y="170" text-anchor="middle" fill="#8B949E" font-family="{SVG_FONT}" font-size="11">first principles</text>
  </g>

  <!-- Node 02: EXPERIMENT -->
  <g>
    <rect x="278" y="106" width="186" height="78" fill="#0F172A" stroke="#14B8A6" stroke-width="2" class="node-glow d2" shape-rendering="crispEdges"/>
    <rect x="280" y="108" width="182" height="20" fill="#1E293B" shape-rendering="crispEdges"/>
    <rect x="288" y="114" width="8" height="8" fill="#14B8A6" class="pulse d2" shape-rendering="crispEdges"/>
    <text x="304" y="122" fill="#14B8A6" font-family="{SVG_FONT}" font-size="10.5" font-weight="700">STAGE 02</text>
    <text x="371" y="151" text-anchor="middle" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="15" font-weight="700" letter-spacing="1">EXPERIMENT</text>
    <text x="371" y="170" text-anchor="middle" fill="#8B949E" font-family="{SVG_FONT}" font-size="11">controlled runs</text>
  </g>

  <!-- Node 03: VALIDATE -->
  <g>
    <rect x="528" y="106" width="186" height="78" fill="#0F172A" stroke="#FFB454" stroke-width="2" class="node-glow d3" shape-rendering="crispEdges"/>
    <rect x="530" y="108" width="182" height="20" fill="#1E293B" shape-rendering="crispEdges"/>
    <rect x="538" y="114" width="8" height="8" fill="#FFB454" class="pulse d3" shape-rendering="crispEdges"/>
    <text x="554" y="122" fill="#FFB454" font-family="{SVG_FONT}" font-size="10.5" font-weight="700">STAGE 03</text>
    <text x="621" y="151" text-anchor="middle" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="15" font-weight="700" letter-spacing="1">VALIDATE</text>
    <text x="621" y="170" text-anchor="middle" fill="#8B949E" font-family="{SVG_FONT}" font-size="11">sealed testing</text>
  </g>

  <!-- Node 04: ENGINEER -->
  <g>
    <rect x="778" y="106" width="186" height="78" fill="#0F172A" stroke="#00E5A0" stroke-width="2" class="node-glow d4" shape-rendering="crispEdges"/>
    <rect x="780" y="108" width="182" height="20" fill="#1E293B" shape-rendering="crispEdges"/>
    <rect x="788" y="114" width="8" height="8" fill="#00E5A0" class="pulse d4" shape-rendering="crispEdges"/>
    <text x="804" y="122" fill="#00E5A0" font-family="{SVG_FONT}" font-size="10.5" font-weight="700">STAGE 04</text>
    <text x="871" y="151" text-anchor="middle" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="15" font-weight="700" letter-spacing="1">ENGINEER</text>
    <text x="871" y="170" text-anchor="middle" fill="#8B949E" font-family="{SVG_FONT}" font-size="11">reliable systems</text>
  </g>
</svg>
"""
    (ASSETS_DIR / "philosophy-diagram.svg").write_text(svg, encoding="utf-8")


def write_projects_tree_svg() -> None:
    """1000x576 animated Featured Projects Tree Diagram."""
    projects = [
        (
            "01",
            "PUNJABI CONVERSATIONAL AI",
            "NLP RESEARCH / ML",
            "#00E5A0",
            "450 utterances (150 groups) across 3 linguistic representations; 6 ML classifiers",
            "+ pure-NumPy scratch DNN, controlled experiments, sealed group-aware eval &amp; pytest.",
            ["Python", "NumPy", "Scikit-learn", "Jupyter", "pytest"],
            # Mini inline pixel icon (NLP tokens -> NN)
            lambda ix, iy: (
                f'<rect x="{ix}" y="{iy}" width="38" height="38" fill="#0B1120" stroke="#334155" stroke-width="1"/>'
                f'<rect x="{ix+5}" y="{iy+7}" width="10" height="4" fill="#FFB454"/>'
                f'<rect x="{ix+5}" y="{iy+16}" width="12" height="4" fill="#00E5A0"/>'
                f'<rect x="{ix+5}" y="{iy+25}" width="9" height="4" fill="#14B8A6"/>'
                f'<line x1="{ix+17}" y1="{iy+9}" x2="{ix+24}" y2="{iy+13}" stroke="#059669" stroke-width="1"/>'
                f'<line x1="{ix+17}" y1="{iy+18}" x2="{ix+24}" y2="{iy+13}" stroke="#059669" stroke-width="1"/>'
                f'<line x1="{ix+17}" y1="{iy+18}" x2="{ix+24}" y2="{iy+24}" stroke="#059669" stroke-width="1"/>'
                f'<line x1="{ix+17}" y1="{iy+27}" x2="{ix+24}" y2="{iy+24}" stroke="#059669" stroke-width="1"/>'
                f'<rect x="{ix+23}" y="{iy+11}" width="5" height="5" fill="#14B8A6"/>'
                f'<rect x="{ix+23}" y="{iy+22}" width="5" height="5" fill="#00E5A0"/>'
                f'<rect x="{ix+30}" y="{iy+16}" width="5" height="5" fill="#FFB454"/>'
            ),
        ),
        (
            "02",
            "ARENAHUB",
            "FULL-STACK SWE",
            "#14B8A6",
            "Gaming lounge &amp; esports platform: reservations, dynamic pricing, waitlists,",
            "tournament brackets, ELO rankings, QR check-ins &amp; layered RBAC architecture.",
            ["Java", "Spring Boot", "Spring Security", "MySQL", "Flyway", "Thymeleaf"],
            # Mini inline pixel icon (server + bracket)
            lambda ix, iy: (
                f'<rect x="{ix}" y="{iy}" width="38" height="38" fill="#0B1120" stroke="#334155" stroke-width="1"/>'
                f'<rect x="{ix+5}" y="{iy+6}" width="9" height="26" fill="#1E293B" stroke="#475569" stroke-width="1"/>'
                f'<rect x="{ix+10}" y="{iy+10}" width="2" height="2" fill="#00E5A0"/>'
                f'<rect x="{ix+10}" y="{iy+18}" width="2" height="2" fill="#FFB454"/>'
                f'<rect x="{ix+10}" y="{iy+26}" width="2" height="2" fill="#00E5A0"/>'
                f'<path d="M {ix+18} {iy+11} H {ix+23} V {iy+21} H {ix+28} M {ix+18} {iy+21} H {ix+23} M {ix+18} {iy+27} H {ix+23} V {iy+21}" fill="none" stroke="#14B8A6" stroke-width="2"/>'
                f'<rect x="{ix+28}" y="{iy+18}" width="6" height="6" fill="#FFB454"/>'
            ),
        ),
        (
            "03",
            "AI RESUME ANALYSER",
            "APPLIED AI / GENAI",
            "#FFB454",
            "Automated PDF resume parsing &amp; job-description alignment with semantic similarity,",
            "keyword/skills gap analysis, Google Gemini API insights &amp; downloadable reports.",
            ["Python", "Streamlit", "Google Gemini API", "Sentence Transformers"],
            # Mini inline pixel icon (doc scanner)
            lambda ix, iy: (
                f'<rect x="{ix}" y="{iy}" width="38" height="38" fill="#0B1120" stroke="#334155" stroke-width="1"/>'
                f'<rect x="{ix+6}" y="{iy+6}" width="16" height="26" fill="#E6EDF3"/>'
                f'<line x1="{ix+9}" y1="{iy+11}" x2="{ix+19}" y2="{iy+11}" stroke="#334155" stroke-width="2"/>'
                f'<line x1="{ix+9}" y1="{iy+17}" x2="{ix+19}" y2="{iy+17}" stroke="#334155" stroke-width="2"/>'
                f'<line x1="{ix+9}" y1="{iy+25}" x2="{ix+17}" y2="{iy+25}" stroke="#334155" stroke-width="2"/>'
                f'<line x1="{ix+4}" y1="{iy+21}" x2="{ix+26}" y2="{iy+21}" stroke="#00E5A0" stroke-width="2"/>'
                f'<rect x="{ix+26}" y="{iy+13}" width="8" height="12" fill="#1E293B" stroke="#00E5A0" stroke-width="1"/>'
                f'<rect x="{ix+28}" y="{iy+17}" width="4" height="4" fill="#FFB454"/>'
            ),
        ),
        (
            "04",
            "SMARTWALLET",
            "FINTECH / COLLABORATIVE",
            "#00E5A0",
            "Collaborative fintech monorepo (NestJS backend + Expo/React Native mobile app)",
            "covering card vault, payments &amp; budgeting. TypeScript/NestJS/React Native exposure.",
            ["TypeScript", "NestJS", "React Native"],
            # Mini inline pixel icon (wallet + bars)
            lambda ix, iy: (
                f'<rect x="{ix}" y="{iy}" width="38" height="38" fill="#0B1120" stroke="#334155" stroke-width="1"/>'
                f'<rect x="{ix+7}" y="{iy+8}" width="18" height="8" fill="#0F766E" stroke="#00E5A0" stroke-width="1"/>'
                f'<rect x="{ix+5}" y="{iy+13}" width="21" height="17" fill="#1E293B" stroke="#475569" stroke-width="1"/>'
                f'<rect x="{ix+20}" y="{iy+19}" width="6" height="5" fill="#FFB454"/>'
                f'<rect x="{ix+29}" y="{iy+22}" width="2" height="8" fill="#14B8A6"/>'
                f'<rect x="{ix+32}" y="{iy+16}" width="2" height="14" fill="#00E5A0"/>'
            ),
        ),
    ]

    nodes_xml: List[str] = []
    branch_y_list: List[int] = []
    start_y = 92
    step_y = 118
    card_h = 102

    for idx, (num, title, cat, accent, d1, d2, stack, icon_tpl) in enumerate(projects):
        ny = start_y + idx * step_y
        mid_y = ny + card_h // 2
        branch_y_list.append(mid_y)
        icon_svg = icon_tpl(116, ny + 32)
        chips = _svg_chip_row(stack, 168, ny + 72, 956, "#E6EDF3", "#111827", "#334155")

        nodes_xml.append(
            f"""
  <!-- Branch {num} -->
  <line x1="56" y1="{mid_y}" x2="96" y2="{mid_y}" stroke="#064E3B" stroke-width="5" shape-rendering="crispEdges"/>
  <line x1="56" y1="{mid_y}" x2="96" y2="{mid_y}" stroke="{accent}" stroke-width="2" class="flow"/>
  <rect x="52" y="{mid_y-4}" width="8" height="8" fill="{accent}" shape-rendering="crispEdges"/>
  <polygon points="94,{mid_y-5} 102,{mid_y} 94,{mid_y+5}" fill="{accent}"/>

  <!-- Card {num} -->
  <rect x="102" y="{ny}" width="868" height="{card_h}" fill="#0F172A" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="102" y="{ny}" width="6" height="{card_h}" fill="{accent}" shape-rendering="crispEdges"/>
  <rect x="108" y="{ny+2}" width="860" height="22" fill="#1E293B" shape-rendering="crispEdges"/>
  <text x="118" y="{ny+17}" fill="{accent}" font-family="{SVG_FONT}" font-size="11.5" font-weight="700">NODE {num}</text>
  <text x="174" y="{ny+17}" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="12.5" font-weight="700" letter-spacing="0.6">{title}</text>
  <rect x="786" y="{ny+5}" width="174" height="16" fill="#0B1120" stroke="{accent}" stroke-width="1" shape-rendering="crispEdges"/>
  <text x="873" y="{ny+17}" text-anchor="middle" fill="{accent}" font-family="{SVG_FONT}" font-size="9.5" font-weight="700">{cat}</text>
  {icon_svg}
  <text x="168" y="{ny+44}" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="11.8">{d1}</text>
  <text x="168" y="{ny+61}" fill="#8B949E" font-family="{SVG_FONT}" font-size="11.5">{d2}</text>
  {chips}
  <rect x="946" y="{ny+42}" width="8" height="8" fill="{accent}" class="pulse d{idx+1}" shape-rendering="crispEdges"/>"""
        )

    trunk_end_y = branch_y_list[-1]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 576" width="1000" height="576" role="img" aria-label="Featured projects tree diagram: Punjabi Conversational AI, ArenaHub, AI Resume Analyser, SmartWallet">
  <defs>
    <style>
      .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
      .flow {{ stroke-dasharray: 8 10; animation: flow 1.8s linear infinite; }}
      .trunk-flow {{ stroke-dasharray: 12 14; animation: tflow 2.4s linear infinite; }}
      .d1 {{ animation-delay: 0s; }}
      .d2 {{ animation-delay: 0.5s; }}
      .d3 {{ animation-delay: 1s; }}
      .d4 {{ animation-delay: 1.5s; }}
      .rail-sweep {{ animation: sweep 5.5s linear infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
      @keyframes flow {{ from {{ stroke-dashoffset: 36; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes tflow {{ from {{ stroke-dashoffset: 52; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(800px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .flow, .trunk-flow, .rail-sweep {{ animation: none; }}
      }}
    </style>
  </defs>
  {_svg_frame_bg(1000, 576, "PROJECT TREE // FEATURED_REPOSITORIES (4 PUBLIC)", "#00E5A0")}

  <!-- Root node -->
  <rect x="28" y="48" width="248" height="30" fill="#0F172A" stroke="#00E5A0" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="38" y="59" width="8" height="8" fill="#00E5A0" class="pulse" shape-rendering="crispEdges"/>
  <text x="54" y="67" fill="#00E5A0" font-family="{SVG_FONT}" font-size="11.5" font-weight="700">ROOT // tanay-cse/projects</text>

  <!-- Vertical tree trunk -->
  <line x1="56" y1="78" x2="56" y2="{trunk_end_y}" stroke="#064E3B" stroke-width="5" shape-rendering="crispEdges"/>
  <line x1="56" y1="78" x2="56" y2="{trunk_end_y}" stroke="#00E5A0" stroke-width="2" class="trunk-flow"/>

  {"".join(nodes_xml)}
</svg>
"""
    (ASSETS_DIR / "projects-tree.svg").write_text(svg, encoding="utf-8")


def write_missions_tree_svg() -> None:
    """1000x382 animated Current Missions Tree Diagram (unlinked, accurately scoped)."""
    missions = [
        (
            "M-01",
            "NOCTURNUM",
            "ONGOING RESEARCH",
            "#00E5A0",
            "Video-based aimbot detection using computer vision, optical flow, behavioural feature engineering &amp; anomaly detection.",
        ),
        (
            "M-02",
            "FORENPATH AI",
            "RESEARCH &amp; PREP",
            "#14B8A6",
            "Multimodal forensic evidence intelligence and neuro-symbolic reasoning.",
        ),
        (
            "M-03",
            "SEMANTIC ACTION VERIFICATION FIREWALL",
            "PROPOSED CAPSTONE",
            "#FFB454",
            "Effect-bound semantic authorization for AI agents, ensuring tool actions remain aligned with intended outcomes.",
        ),
        (
            "M-04",
            "VILLION",
            "IN DEVELOPMENT",
            "#00E5A0",
            "Mobile-first browser game with server-authoritative gameplay, structured knowledge systems &amp; original interactive visuals.",
        ),
    ]

    nodes_xml: List[str] = []
    branch_y_list: List[int] = []
    start_y = 92
    step_y = 66
    card_h = 54

    for idx, (code, name, status, accent, desc) in enumerate(missions):
        ny = start_y + idx * step_y
        mid_y = ny + card_h // 2
        branch_y_list.append(mid_y)
        nodes_xml.append(
            f"""
  <!-- Mission Branch {code} -->
  <line x1="56" y1="{mid_y}" x2="96" y2="{mid_y}" stroke="#334155" stroke-width="5" shape-rendering="crispEdges"/>
  <line x1="56" y1="{mid_y}" x2="96" y2="{mid_y}" stroke="{accent}" stroke-width="2" class="flow"/>
  <rect x="52" y="{mid_y-4}" width="8" height="8" fill="{accent}" shape-rendering="crispEdges"/>
  <polygon points="94,{mid_y-5} 102,{mid_y} 94,{mid_y+5}" fill="{accent}"/>

  <!-- Mission Node {code} -->
  <rect x="102" y="{ny}" width="868" height="{card_h}" fill="#0F172A" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="102" y="{ny}" width="6" height="{card_h}" fill="{accent}" shape-rendering="crispEdges"/>
  <rect x="120" y="{ny+11}" width="8" height="8" fill="{accent}" class="pulse d{idx+1}" shape-rendering="crispEdges"/>
  <text x="136" y="{ny+20}" fill="#8B949E" font-family="{SVG_FONT}" font-size="11" font-weight="700">{code}</text>
  <text x="176" y="{ny+20}" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="12.5" font-weight="700" letter-spacing="0.5">{name}</text>
  <rect x="786" y="{ny+8}" width="170" height="18" fill="#0B1120" stroke="{accent}" stroke-width="1" shape-rendering="crispEdges"/>
  <text x="871" y="{ny+21}" text-anchor="middle" fill="{accent}" font-family="{SVG_FONT}" font-size="10" font-weight="700">{status}</text>
  <text x="120" y="{ny+41}" fill="#8B949E" font-family="{SVG_FONT}" font-size="11.3">{desc}</text>"""
        )

    trunk_end_y = branch_y_list[-1]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 382" width="1000" height="382" role="img" aria-label="Current missions tree diagram: Nocturnum, ForenPath AI, Semantic Action Verification Firewall, Villion">
  <defs>
    <style>
      .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
      .flow {{ stroke-dasharray: 7 9; animation: flow 1.9s linear infinite; }}
      .trunk-flow {{ stroke-dasharray: 10 12; animation: tflow 2.5s linear infinite; }}
      .d1 {{ animation-delay: 0s; }}
      .d2 {{ animation-delay: 0.6s; }}
      .d3 {{ animation-delay: 1.2s; }}
      .d4 {{ animation-delay: 1.8s; }}
      .rail-sweep {{ animation: sweep 5.5s linear infinite; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      @keyframes flow {{ from {{ stroke-dashoffset: 32; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes tflow {{ from {{ stroke-dashoffset: 44; }} to {{ stroke-dashoffset: 0; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(800px); }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .flow, .trunk-flow, .rail-sweep {{ animation: none; }}
      }}
    </style>
  </defs>
  {_svg_frame_bg(1000, 382, "MISSION TREE // ACTIVE_RESEARCH_QUEUE (UNLINKED)", "#FFB454")}

  <!-- Root node -->
  <rect x="28" y="48" width="248" height="30" fill="#0F172A" stroke="#FFB454" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="38" y="59" width="8" height="8" fill="#FFB454" class="pulse" shape-rendering="crispEdges"/>
  <text x="54" y="67" fill="#FFB454" font-family="{SVG_FONT}" font-size="11.5" font-weight="700">ROOT // missions/queue</text>

  <!-- Trunk -->
  <line x1="56" y1="78" x2="56" y2="{trunk_end_y}" stroke="#78350F" stroke-width="5" shape-rendering="crispEdges"/>
  <line x1="56" y1="78" x2="56" y2="{trunk_end_y}" stroke="#FFB454" stroke-width="2" class="trunk-flow"/>

  {"".join(nodes_xml)}

  <text x="28" y="362" fill="#4E5B6B" font-family="{SVG_FONT}" font-size="10.5">// Entries without public repos are unlinked. Scopes reflect active research &amp; planned work, not completed deployments.</text>
</svg>
"""
    (ASSETS_DIR / "missions-tree.svg").write_text(svg, encoding="utf-8")


def write_arsenal_crate_svg() -> None:
    """1000x416 unified animated 16-bit tactical weapon crate."""
    ai_ml = [
        "Python", "NumPy", "PyTorch", "Scikit-learn", "XGBoost", "OpenCV",
        "NLP", "Computer Vision", "Sentence Transformers", "Gemini API", "NLTK", "spaCy",
    ]
    swe = [
        "Java", "Spring Boot", "Spring Security", "REST APIs",
        "Hibernate", "JPA", "MySQL", "Flyway",
    ]
    app_tools = [
        "Streamlit", "TypeScript", "Thymeleaf", "Bootstrap",
        "Git", "GitHub", "Software Testing", "Debugging", "Technical Docs",
    ]
    exploring = [
        "RAG", "AI Agents", "MLOps", "Rust Systems Engineering",
        "Modern Full-Stack", "Reliable AI Deployment",
    ]

    ai_chips = _svg_chip_row(ai_ml, 48, 126, 482, "#00E5A0", "#0C2D2B", "#059669")
    swe_chips = _svg_chip_row(swe, 520, 126, 952, "#E6EDF3", "#111827", "#14B8A6")
    app_chips = _svg_chip_row(app_tools, 48, 250, 952, "#E6EDF3", "#111827", "#475569")
    exp_chips = _svg_chip_row(exploring, 48, 344, 952, "#FFB454", "#261B0A", "#D97706")

    # Hazard stripe pattern along the R&D bay divider
    stripes = "".join(
        f'<polygon points="{x},308 {x+12},308 {x+4},318 {x-8},318" fill="#78350F" opacity="0.65"/>'
        for x in range(36, 972, 24)
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 416" width="1000" height="416" role="img" aria-label="Unified Engineering Arsenal formatted as a futuristic tactical weapon crate">
  <defs>
    <clipPath id="crate-clip">
      <rect x="28" y="88" width="944" height="304"/>
    </clipPath>
    <style>
      .pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
      .clasp {{ animation: clasp 3s ease-in-out infinite; }}
      .scanline {{ animation: scan 5s linear infinite; }}
      .rail-sweep {{ animation: sweep 5.5s linear infinite; }}
      .bar1 {{ animation: bar 3.2s ease-in-out infinite; }}
      .bar2 {{ animation: bar 2.6s ease-in-out infinite 0.5s; }}
      .bar3 {{ animation: bar 3.8s ease-in-out infinite 1s; }}
      @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.4; }} }}
      @keyframes clasp {{ 0%, 100% {{ fill: #00E5A0; }} 50% {{ fill: #14B8A6; }} }}
      @keyframes scan {{ 0% {{ transform: translateY(0px); opacity: 0.16; }} 50% {{ opacity: 0.30; }} 100% {{ transform: translateY(300px); opacity: 0.10; }} }}
      @keyframes sweep {{ 0% {{ transform: translateX(0px); }} 100% {{ transform: translateX(800px); }} }}
      @keyframes bar {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.55; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .pulse, .clasp, .scanline, .rail-sweep, .bar1, .bar2, .bar3 {{ animation: none; }}
      }}
    </style>
  </defs>
  {_svg_frame_bg(1000, 416, "SUPPLY CRATE // ENGINEERING_ARSENAL [MARK IV]", "#00E5A0")}

  <!-- Heavy Crate Lid & Handle Bar -->
  <rect x="28" y="52" width="944" height="36" fill="#1E293B" stroke="#475569" stroke-width="2" shape-rendering="crispEdges"/>
  <!-- Reinforced bolts on lid -->
  <rect x="40" y="62" width="6" height="6" fill="#475569" shape-rendering="crispEdges"/>
  <rect x="40" y="72" width="6" height="6" fill="#475569" shape-rendering="crispEdges"/>
  <rect x="954" y="62" width="6" height="6" fill="#475569" shape-rendering="crispEdges"/>
  <rect x="954" y="72" width="6" height="6" fill="#475569" shape-rendering="crispEdges"/>
  <!-- Center handle (clear of text labels) -->
  <rect x="444" y="60" width="112" height="10" fill="#0B1120" stroke="#475569" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="458" y="64" width="84" height="2" fill="#00E5A0" shape-rendering="crispEdges"/>
  <!-- Glowing Locking Clasps -->
  <rect x="330" y="74" width="40" height="18" fill="#0F172A" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="338" y="80" width="24" height="6" fill="#00E5A0" class="clasp" shape-rendering="crispEdges"/>
  <rect x="630" y="74" width="40" height="18" fill="#0F172A" stroke="#334155" stroke-width="2" shape-rendering="crispEdges"/>
  <rect x="638" y="80" width="24" height="6" fill="#00E5A0" class="clasp" shape-rendering="crispEdges"/>
  <!-- Lid labels -->
  <text x="64" y="74" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="11.5" font-weight="700" letter-spacing="1">ARMORY_UNIT // VERIFIED LOADOUT</text>
  <text x="808" y="74" fill="#00E5A0" font-family="{SVG_FONT}" font-size="10.5" font-weight="700">STATUS: UNLOCKED</text>

  <!-- Main Crate Interior -->
  <rect x="28" y="88" width="944" height="304" fill="#0B1120" stroke="#475569" stroke-width="2" shape-rendering="crispEdges"/>

  <!-- Subtle animated scanline inside crate -->
  <g clip-path="url(#crate-clip)">
    <rect x="28" y="88" width="944" height="3" fill="#00E5A0" class="scanline"/>
  </g>

  <!-- Reinforced Inner Corner Rivets -->
  <rect x="34" y="94" width="10" height="3" fill="#00E5A0" shape-rendering="crispEdges"/>
  <rect x="34" y="94" width="3" height="10" fill="#00E5A0" shape-rendering="crispEdges"/>
  <rect x="956" y="94" width="10" height="3" fill="#00E5A0" shape-rendering="crispEdges"/>
  <rect x="963" y="94" width="3" height="10" fill="#00E5A0" shape-rendering="crispEdges"/>

  <!-- SLOT A: AI & ML -->
  <rect x="38" y="100" width="454" height="114" fill="#0F172A" stroke="#059669" stroke-width="1.5" shape-rendering="crispEdges"/>
  <rect x="38" y="100" width="454" height="20" fill="#064E3B" shape-rendering="crispEdges"/>
  <text x="48" y="114" fill="#00E5A0" font-family="{SVG_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8">SLOT A // AI &amp; MACHINE LEARNING</text>
  <rect x="444" y="106" width="10" height="8" fill="#00E5A0" class="bar1" shape-rendering="crispEdges"/>
  <rect x="458" y="106" width="10" height="8" fill="#00E5A0" class="bar2" shape-rendering="crispEdges"/>
  <rect x="472" y="106" width="10" height="8" fill="#14B8A6" class="bar3" shape-rendering="crispEdges"/>
  {ai_chips}

  <!-- SLOT B: SOFTWARE ENGINEERING -->
  <rect x="508" y="100" width="454" height="114" fill="#0F172A" stroke="#0F766E" stroke-width="1.5" shape-rendering="crispEdges"/>
  <rect x="508" y="100" width="454" height="20" fill="#134E4A" shape-rendering="crispEdges"/>
  <text x="520" y="114" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8">SLOT B // SOFTWARE ENGINEERING</text>
  <rect x="914" y="106" width="10" height="8" fill="#14B8A6" class="bar2" shape-rendering="crispEdges"/>
  <rect x="928" y="106" width="10" height="8" fill="#00E5A0" class="bar3" shape-rendering="crispEdges"/>
  <rect x="942" y="106" width="10" height="8" fill="#14B8A6" class="bar1" shape-rendering="crispEdges"/>
  {swe_chips}

  <!-- SLOT C: APP DEV & ENGINEERING TOOLS -->
  <rect x="38" y="224" width="924" height="76" fill="#0F172A" stroke="#334155" stroke-width="1.5" shape-rendering="crispEdges"/>
  <rect x="38" y="224" width="924" height="20" fill="#1E293B" shape-rendering="crispEdges"/>
  <text x="48" y="238" fill="#E6EDF3" font-family="{SVG_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8">SLOT C // APPLICATION DEVELOPMENT &amp; ENGINEERING TOOLS</text>
  <text x="950" y="238" text-anchor="end" fill="#8B949E" font-family="{SVG_FONT}" font-size="9.5" font-weight="700">DEMONSTRATED</text>
  {app_chips}

  <!-- Hazard divider strip -->
  <g clip-path="url(#crate-clip)">
    <rect x="28" y="308" width="944" height="10" fill="#1E293B"/>
    {stripes}
  </g>

  <!-- R&D COMPARTMENT: CURRENTLY EXPLORING -->
  <rect x="38" y="320" width="924" height="62" fill="#14110B" stroke="#D97706" stroke-width="1.5" stroke-dasharray="6 3" shape-rendering="crispEdges"/>
  <rect x="38" y="320" width="924" height="19" fill="#451A03" shape-rendering="crispEdges"/>
  <rect x="48" y="326" width="7" height="7" fill="#FFB454" class="pulse" shape-rendering="crispEdges"/>
  <text x="62" y="333" fill="#FFB454" font-family="{SVG_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8">R&amp;D BAY // CURRENTLY EXPLORING (LEARNING INTERESTS)</text>
  <text x="950" y="333" text-anchor="end" fill="#FFB454" font-family="{SVG_FONT}" font-size="9.5" font-weight="700">ACTIVE UPGRADE</text>
  {exp_chips}

  <!-- Bottom Crate Corner Brackets -->
  <rect x="34" y="383" width="10" height="3" fill="#FFB454" shape-rendering="crispEdges"/>
  <rect x="956" y="383" width="10" height="3" fill="#FFB454" shape-rendering="crispEdges"/>
</svg>
"""
    (ASSETS_DIR / "arsenal-crate.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------
def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating hero banner (1200x420, 40 frames @ 180ms = 7.20s)...")
    hero_frames = build_hero_frames(40)
    save_gif(hero_frames, ASSETS_DIR / "hero-animation.gif", duration_ms=180)
    hero_frames[10].save(ASSETS_DIR / "hero-static.png", optimize=True)

    print("Generating pixel engineer avatar (144x144, 24 frames @ 180ms = 4.32s)...")
    eng_frames = build_pixel_engineer_frames(24)
    save_gif(eng_frames, ASSETS_DIR / "pixel-engineer.gif", duration_ms=180)

    print("Generating project icons (192x192)...")
    build_project_nlp().save(ASSETS_DIR / "project-nlp.png", optimize=True)
    build_project_backend().save(ASSETS_DIR / "project-backend.png", optimize=True)
    build_project_genai().save(ASSETS_DIR / "project-genai.png", optimize=True)
    build_project_fintech().save(ASSETS_DIR / "project-fintech.png", optimize=True)

    print("Generating footer bar (900x90, 32 frames @ 180ms = 5.76s)...")
    footer_frames = build_footer_frames(32)
    save_gif(footer_frames, ASSETS_DIR / "footer-animation.gif", duration_ms=180)

    print("Generating unified animated SVG modules...")
    write_terminal_typing_svg()
    write_philosophy_diagram_svg()
    write_projects_tree_svg()
    write_missions_tree_svg()
    write_arsenal_crate_svg()

    print("Generating static fallback contribution SVGs...")
    write_activity_fallback_svgs()

    print("\nGenerated assets:")
    for p in sorted(ASSETS_DIR.iterdir()):
        if p.is_file():
            kb = p.stat().st_size / 1024.0
            print(f"  - {p.name:38s} {kb:7.1f} KB")


if __name__ == "__main__":
    main()
