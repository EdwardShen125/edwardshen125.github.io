"""Compose the 1200x630 social cover: hand-resolved merge rate by month.

Numbers are article claims (the essay's Numbers section and the per-merge
record the article's command block produces); regenerate when they change.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
OUT = Path(__file__).resolve().parents[2] / "source" / "_drafts" / \
    "a-year-of-merge-conflicts-in-a-million-line-go-monolith" / "cover.png"

# window Dec 2025 .. Nov 2026 (Nov 2025 is partial and left out), conflicted / merges
MONTHS = [
    ("Dec 25", 271, 613), ("Jan 26", 335, 753), ("Feb 26", 107, 240), ("Mar 26", 213, 384),
    ("Apr 26", 250, 507), ("May 26", 110, 198), ("Jun 26", 121, 243), ("Jul 26", 131, 254),
    ("Aug 26", 85, 214), ("Sep 26", 103, 233), ("Oct 26", 92, 186), ("Nov 26", 64, 150),
]
TOTAL_MERGES, TOTAL_CONFLICTED = 4036, 1912
YEAR_RATE = TOTAL_CONFLICTED / TOTAL_MERGES * 100  # 47.4
SPLIT_FROM = 10  # Oct 26: first month after the file split

BG = (33, 33, 33)
WHITE = (232, 234, 237)
GREY = (154, 160, 166)
DIM = (96, 101, 108)
ACCENT = (138, 180, 248)
VAR = HERE / "fonts" / "Roboto-VF.ttf"

L, R = 80, 1120


def font(size, weight):
    f = ImageFont.truetype(str(VAR), size=size)
    try:
        f.set_variation_by_axes([100, weight])  # wdth, wght
    except Exception:
        pass
    return f


def dashed_v(d, x, y0, y1, color, dash=6, gap=6, width=2):
    y = y0
    while y < y1:
        d.line([(x, y), (x, min(y + dash, y1))], fill=color, width=width)
        y += dash + gap


def dashed_h(d, x0, x1, y, color, dash=6, gap=6, width=2):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dash, x1), y)], fill=color, width=width)
        x += dash + gap


def main():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)

    d.text((L, 56), f"GIT HISTORY  ·  TWELVE MONTHS  ·  {TOTAL_MERGES:,} MERGES",
           font=font(17, 500), fill=GREY)

    base = 172
    big = font(80, 700)
    d.text((L, base), f"{TOTAL_CONFLICTED:,}", font=big, fill=WHITE, anchor="ls")
    x = L + big.getlength(f"{TOTAL_CONFLICTED:,}") + 24
    d.text((x, base), "merges with a hand-resolved conflict", font=font(28, 400), fill=GREY, anchor="ls")
    d.text((R, base), f"{YEAR_RATE:.1f}%", font=font(44, 500), fill=ACCENT, anchor="rs")

    # chart: 0..60% over 220px
    top, bottom = 250, 470
    scale = (bottom - top) / 60.0
    slot = (R - L) / len(MONTHS)
    bar_w = 54
    ref_y = bottom - YEAR_RATE * scale
    dashed_h(d, L, R, ref_y, ACCENT, dash=4, gap=6, width=1)
    d.text((R, ref_y - 34), f"year {YEAR_RATE:.1f}%", font=font(14, 500), fill=ACCENT, anchor="rs")

    def label(xy, text, f, fill, anchor):
        # knock out the dashed reference line behind the text so it never reads as struck through
        x, y = xy
        l, t, r, b = d.textbbox((x, y), text, font=f, anchor=anchor)
        d.rectangle([l - 4, t - 3, r + 4, b + 3], fill=BG)
        d.text((x, y), text, font=f, fill=fill, anchor=anchor)

    for i, (label_, c, n) in enumerate(MONTHS):
        rate = c / n * 100
        cx = L + slot * (i + 0.5)
        x0, x1 = cx - bar_w / 2, cx + bar_w / 2
        color = WHITE if i >= SPLIT_FROM else DIM
        d.rectangle([x0, bottom - rate * scale, x1, bottom], fill=color)
        ly = bottom - rate * scale - 8
        # a label centred on the reference line reads as struck through even with the
        # knockout; lift it above the line instead
        if ly - 12 <= ref_y <= ly + 2:
            ly = ref_y - 12
        label((cx, ly), f"{rate:.0f}%", font(13, 500), GREY if i < SPLIT_FROM else WHITE, "ms")
        label((cx, bottom + 10), label_, font(13, 400), GREY, "ma")

    split_x = L + slot * SPLIT_FROM  # centre of the gap between Sep and Oct bars
    dashed_v(d, split_x, top - 10, bottom, ACCENT, dash=4, gap=6, width=1)
    label((split_x - 10, top - 24), "file split, Oct 19", font(14, 500), ACCENT, "rs")
    d.line([(L, bottom), (R, bottom)], fill=DIM, width=1)

    d.text((L, 584), "A million-line Go monolith, and a release flow that absorbs the cost",
           font=font(22, 400), fill=GREY, anchor="ls")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    im.save(OUT)
    print("saved", OUT, im.size)


if __name__ == "__main__":
    main()
