#!/usr/bin/env python3
"""Figure for the merge-conflicts essay: five business modules, each a vertical slice
through the same three layers; each layer funnels into one shared file (with the
table's conflict counts); every module's repository writes the same stores, which cron
jobs, scripts and two sibling services also write. Writes architecture.svg next to this
script. Rasterize with headless Chrome: --window-size must equal the viewBox, plus
--force-device-scale-factor=2 (a first-run Bus error is transient; retry)."""
from pathlib import Path

W, H = 1200, 480
BG, BAND, TEXT, MUTED, GRID = "#212121", "#2a3a52", "#ffffff", "#9aa0a6", "#3c3c3c"
ACCENT, RED, ORANGE = "#8ab4f8", "#f28b82", "#fdd663"
FONT = "'JetBrains Mono','Menlo',monospace"

out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
       '<defs>',
       f'<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="{GRID}" stroke-width="0.5"/></pattern>',
       *[f'<marker id="a{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{c}"/></marker>' for c in (MUTED, ACCENT, ORANGE, RED)],
       '</defs>',
       f'<rect width="{W}" height="{H}" fill="{BG}"/>',
       f'<rect width="{W}" height="{H}" fill="url(#grid)"/>']

def arrow(x1, y1, x2, y2, color=MUTED, marker=True):
    m = f' marker-end="url(#a{color})"' if marker else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{m}/>')

def box(x, y, w, h, stroke=MUTED, fill=BG, rx=6, sw=1.5):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{BG}"/>')
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def text(x, y, s, size=12, fill=TEXT, anchor="start", weight="normal"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

# geometry
LX, LW = 40, 680                 # layer region: x 40..720
COLS = [(150, "models", "catalog"), (268, "tasks", "generation"), (386, "assets", "artwork"),
        (504, "payments", "accounts"), (622, "training", "")]
CW = 98
BANDS = [(110, "controller", "route table, one file", "1,500-odd routes · 282 conflicted merges"),
         (180, "service", "constants · singletons", "306 · 226 conflicted merges"),
         (250, "repository", "Redis keys · SDK versions", "103 · 258 conflicted merges")]
BH = 50
SX, SW = 790, 370                 # shared-file column: x 790..1160
STORE_Y, STORE_H = 340, 100

# arrows first; nothing they connect is drawn before them, and none runs under a box
for y, _, _, _ in BANDS:
    arrow(LX + LW, y + BH / 2, SX, y + BH / 2, RED)                        # layer -> its shared file
for x, _, _ in COLS:
    arrow(x + CW / 2, 300, x + CW / 2, STORE_Y, ACCENT)                    # module -> stores
arrow(SX, STORE_Y + STORE_H / 2, LX + LW, STORE_Y + STORE_H / 2, ORANGE)  # sibling services -> stores

# module labels above the slices
text(LX, 64, "five business modules, each a vertical slice", 13, TEXT, weight="bold")
for x, name, sub in COLS:
    text(x + CW / 2, 84, name, 12, TEXT, "middle", "bold")
    if sub:
        text(x + CW / 2, 98, sub, 10, MUTED, "middle")

# the three layers, then the slices through them
for y, name, _, _ in BANDS:
    box(LX, y, LW, BH, MUTED, BAND)
    text(LX + 12, y + 30, name, 12, TEXT, weight="bold")
for x, _, _ in COLS:
    out.append(f'<rect x="{x}" y="110" width="{CW}" height="190" rx="6" fill="{ACCENT}" fill-opacity="0.10" stroke="{ACCENT}" stroke-width="1.5"/>')

# the shared file in each layer
text(SX, 64, "the shared file in each layer", 13, TEXT, weight="bold")
text(SX, 84, "every module appends to it (counts from the table below)", 11, MUTED)
for y, _, files, counts in BANDS:
    box(SX, y, SW, BH, RED, "#3a2626")
    text(SX + 12, y + 22, files, 12, TEXT, weight="bold")
    text(SX + 12, y + 42, counts, 11, RED)

# stores
box(LX, STORE_Y, LW, STORE_H, MUTED, "#3a2f4a")
text(LX + 12, STORE_Y + 24, "stores", 13, TEXT, weight="bold")
text(LX + 12, STORE_Y + 44, "Firestore · Elasticsearch · Redis · object storage", 12, TEXT)
text(LX + 12, STORE_Y + 66, "the same collections read and written by every module's repository,", 11, MUTED)
text(LX + 12, STORE_Y + 84, "by the 98 cron jobs and the scripts, through the same code", 11, MUTED)

# sibling services
box(SX, STORE_Y, SW, STORE_H, MUTED)
text(SX + 12, STORE_Y + 24, "two sibling services", 13, TEXT, weight="bold")
text(SX + 12, STORE_Y + 44, "same SDK · 3 of the same Firestore collections", 11, MUTED)

out.append("</svg>")
Path(__file__).with_suffix(".svg").write_text("\n".join(out) + "\n")

# geometry check: monospace glyph ~0.6 * size; every text must fit its box's inner width
rows = [("route table, one file", 12, SW - 24), ("1,500-odd routes · 282 conflicted merges", 11, SW - 24),
        ("constants · singletons", 12, SW - 24), ("306 · 226 conflicted merges", 11, SW - 24),
        ("Redis keys · SDK versions", 12, SW - 24), ("103 · 258 conflicted merges", 11, SW - 24),
        ("Firestore · Elasticsearch · Redis · object storage", 12, LW - 24),
        ("the same collections read and written by every module's repository,", 11, LW - 24),
        ("by the 98 cron jobs and the scripts, through the same code", 11, LW - 24),
        ("same SDK · 3 of the same Firestore collections", 11, SW - 24),
        ("every module appends to it (counts from the table below)", 11, SW),
        ("payments", 12, CW), ("generation", 10, CW)]
bad = [(t, int(len(t) * s * 0.6), lim) for t, s, lim in rows if len(t) * s * 0.6 > lim]
print("ok", Path(__file__).with_suffix(".svg"), "| text overflow:", bad or "none")
