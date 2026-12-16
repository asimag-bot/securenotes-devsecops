#!/usr/bin/env python3
"""Render terminal output (with ANSI colours) as a terminal-window PNG for the report.

Usage:
  term2png.py --out docs/screenshots/NN-name.png --command "the command shown" < output.txt

Only standard SGR colour codes are interpreted; other escape sequences are removed.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

BG = (13, 17, 23)
TITLE_BG = (33, 38, 45)
FG = (230, 237, 243)
PROMPT = (126, 231, 135)
MUTED = (139, 148, 158)
# Normal and bright ANSI colours (GitHub dark-like palette).
PALETTE = [
    (72, 79, 88),
    (255, 123, 114),
    (63, 185, 80),
    (210, 153, 34),
    (88, 166, 255),
    (188, 140, 255),
    (57, 197, 207),
    (177, 186, 196),
    (110, 118, 129),
    (255, 161, 152),
    (86, 211, 100),
    (227, 179, 65),
    (121, 192, 255),
    (210, 168, 255),
    (86, 212, 221),
    (240, 246, 252),
]

SGR = re.compile(r"\x1b\[([0-9;]*)m")
OTHER_ESC = re.compile(r"\x1b\[[0-9;?]*[A-Za-ln-z]|\x1b\][^\x07]*(\x07|\x1b\\)|\x1b[()][A-Z0-9]")


def xterm256(n: int) -> tuple[int, int, int]:
    if n < 16:
        return PALETTE[n]
    if n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        return steps[n // 36], steps[(n // 6) % 6], steps[n % 6]
    v = 8 + (n - 232) * 10
    return v, v, v


def parse(text: str) -> list[list[tuple[str, tuple[int, int, int], bool]]]:
    """Split into lines of (text, colour, bold) runs."""
    lines: list[list[tuple[str, tuple[int, int, int], bool]]] = []
    color, bold = FG, False
    for raw_line in text.replace("\r\n", "\n").split("\n"):
        # Trailing CRs are just line endings (a container behind a PTY can emit "\r\r\n").
        raw_line = OTHER_ESC.sub("", raw_line).rstrip("\r")
        if "\r" in raw_line:  # progress bars: keep what was drawn last
            raw_line = raw_line.rsplit("\r", 1)[-1]
        runs: list[tuple[str, tuple[int, int, int], bool]] = []
        pos = 0
        for match in SGR.finditer(raw_line):
            if match.start() > pos:
                runs.append((raw_line[pos : match.start()], color, bold))
            codes = [int(c) for c in match.group(1).split(";") if c] or [0]
            i = 0
            while i < len(codes):
                c = codes[i]
                if c == 0:
                    color, bold = FG, False
                elif c == 1:
                    bold = True
                elif c == 22:
                    bold = False
                elif 30 <= c <= 37:
                    color = PALETTE[c - 30 + (8 if bold else 0)]
                elif 90 <= c <= 97:
                    color = PALETTE[c - 90 + 8]
                elif c == 39:
                    color = FG
                elif c == 38 and i + 2 < len(codes) and codes[i + 1] == 5:
                    color = xterm256(codes[i + 2])
                    i += 2
                elif c == 38 and i + 4 < len(codes) and codes[i + 1] == 2:
                    color = (codes[i + 2], codes[i + 3], codes[i + 4])
                    i += 4
                i += 1
            pos = match.end()
        if pos < len(raw_line):
            runs.append((raw_line[pos:], color, bold))
        lines.append(runs)
    while lines and not "".join(t for t, _, _ in lines[-1]).strip():
        lines.pop()
    return lines


def wrap(lines, cols):
    out = []
    for runs in lines:
        current, width = [], 0
        for text, color, bold in runs:
            text = text.expandtabs(8)
            while text:
                room = cols - width
                piece, text = text[:room], text[room:]
                current.append((piece, color, bold))
                width += len(piece)
                if width >= cols and text:
                    out.append(current)
                    current, width = [], 0
        out.append(current)
    return out


def render(lines, command: str, title: str, out: Path, cols: int, scale: int) -> None:
    size = 14 * scale
    regular = ImageFont.truetype(FONT_REGULAR, size)
    bold = ImageFont.truetype(FONT_BOLD, size)
    char_w = regular.getlength("M")
    line_h = int(size * 1.4)
    pad = 16 * scale
    title_h = 30 * scale

    body = []
    if command:
        body.append([("$ ", PROMPT, True), (command, FG, True)])
    body += wrap(lines, cols)
    longest = max((sum(len(t) for t, _, _ in r) for r in body), default=40)
    width = int(pad * 2 + char_w * max(min(longest, cols), 60))
    height = title_h + pad * 2 + line_h * len(body)

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, title_h], fill=TITLE_BG)
    for i, dot in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx, cy, r = pad + i * 20 * scale, title_h // 2, 6 * scale
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=dot)
    title_font = ImageFont.truetype(FONT_REGULAR, 12 * scale)
    tw = draw.textlength(title, font=title_font)
    draw.text(((width - tw) / 2, title_h / 2), title, fill=MUTED, font=title_font, anchor="lm")

    y = title_h + pad
    for runs in body:
        x = pad
        for text, color, is_bold in runs:
            draw.text((x, y), text, fill=color, font=bold if is_bold else regular)
            x += char_w * len(text)
        y += line_h
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--command", default="")
    ap.add_argument("--title", default="kali@securenotes: ~/securenotes")
    ap.add_argument("--cols", type=int, default=120)
    ap.add_argument("--scale", type=int, default=2)
    args = ap.parse_args()
    text = sys.stdin.read()
    render(parse(text), args.command, args.title, args.out, args.cols, args.scale)
    print(f"saved {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
