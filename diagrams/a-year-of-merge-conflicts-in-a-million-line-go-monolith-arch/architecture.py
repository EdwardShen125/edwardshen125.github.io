#!/usr/bin/env python3
"""Architecture figure for the merge-conflicts essay: one binary, many roles, the same
three layers in every role, the stores, and the one file per layer a feature appends to.
Writes architecture.svg next to this script. Rasterize with headless Chrome (see README
in the skill): --window-size must equal the viewBox, plus --force-device-scale-factor=2.
"""
from pathlib import Path

W, H = 1200, 680
BG, BOX, TEXT, MUTED, GRID = "#212121", "#303030", "#ffffff", "#9aa0a6", "#3c3c3c"
ACCENT, RED, ORANGE = "#8ab4f8", "#f28b82", "#fdd663"
FONT = "'JetBrains Mono','Menlo',monospace"

out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
       '<defs>',
       f'<pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="{GRID}" stroke-width="0.5"/></pattern>',
       *[f'<marker id="a{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{c}"/></marker>' for c in (MUTED, ACCENT, ORANGE)],
       '</defs>',
       f'<rect width="{W}" height="{H}" fill="{BG}"/>',
       f'<rect width="{W}" height="{H}" fill="url(#grid)"/>']

# arrows first, so boxes draw over them (z-order rule)
def arrow(x1, y1, x2, y2, color=MUTED, dash=None, marker=True):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = f' marker-end="url(#a{color})"' if marker else ""
    out.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{d}{m}/>')

arrow(182, 300, 254, 300)                 # clients -> binary
arrow(796, 300, 892, 300)                 # repository -> stores
arrow(1034, 100, 1034, 150, ORANGE)       # sibling services -> Firestore
arrow(529, 540, 529, 566, RED, "3,4", False)  # outside both boxes, fine to draw early  # binary -> append points (dotted stem)

def box(x, y, w, h, stroke=MUTED, fill=BOX, dash=None, rx=6):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{BG}"/>')
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>')

def text(x, y, s, size=12, fill=TEXT, anchor="start", weight="normal"):
    out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>')

# clients
box(32, 265, 150, 70); text(107, 296, "clients", 13, TEXT, "middle", "bold"); text(107, 316, "web · app · tools", 11, MUTED, "middle")

# the binary
box(262, 120, 534, 420, ACCENT)
text(282, 148, "one binary · one Go module · about 15 roles", 13, TEXT, weight="bold")
for i, line in enumerate(["API servers (public · open · internal) · websocket",
                          "task center · event bus · queue consumers · payment",
                          "admin · cron jobs · script runner"]):
    text(282, 178 + i * 19, line, 12, MUTED)
out.append(f'<line x1="282" y1="240" x2="776" y2="240" stroke="{GRID}" stroke-width="1"/>')
# drawn after the container (its opaque fill would cover them), before the layer boxes
arrow(422, 300, 459, 300, ACCENT)         # controller -> service
arrow(599, 300, 636, 300, ACCENT)         # service -> repository
for x, name, sub in ((282, "controller", "takes the request"), (459, "service", "holds the logic"), (636, "repository", "talks to the stores")):
    box(x, 272, 140, 56, ACCENT, "#2a3a52"); text(x + 70, 296, name, 13, TEXT, "middle", "bold"); text(x + 70, 316, sub, 10, MUTED, "middle")
text(529, 366, "the same three layers in every role, wired by singleton.go", 11, MUTED, "middle")
text(529, 386, "cron jobs and scripts go through them too", 11, MUTED, "middle")
text(529, 426, "a feature is vertical:", 12, TEXT, "middle", "bold")
text(529, 446, "it adds a route, constants, singletons, a service method,", 12, TEXT, "middle")
text(529, 466, "a repository method, maybe a cron job or a script", 12, TEXT, "middle")
text(529, 506, "every role is built from this one tree", 11, MUTED, "middle")

# sibling services
box(900, 40, 268, 60, MUTED); text(1034, 66, "two sibling services", 13, TEXT, "middle", "bold"); text(1034, 86, "same SDK, same data", 11, MUTED, "middle")
text(1044, 130, "3 shared collections", 10, ORANGE)

# stores
box(900, 150, 268, 390, MUTED); text(920, 178, "stores", 13, TEXT, weight="bold")
for y, name, sub in ((196, "Firestore", "operational records"), (284, "Elasticsearch", "search indexes"),
                     (372, "Redis", "task queue · shared state"), (460, "object storage", "files")):
    box(918, y, 232, 64, MUTED, "#3a2f4a"); text(930, y + 27, name, 13, TEXT, weight="bold"); text(930, y + 47, sub, 10, MUTED)

# append points: where conflicts come from
box(262, 566, 906, 90, RED, "#3a2626", "6,4")
text(282, 592, "and every layer has one file where a feature adds itself:", 12, RED, weight="bold")
text(282, 616, "route table · constants · singleton accessors · Redis keys · script commands", 12, TEXT)
text(282, 640, "these five files are the registries in the next section", 10, MUTED)

out.append("</svg>")
Path(__file__).with_suffix(".svg").write_text("\n".join(out) + "\n")
print("ok", Path(__file__).with_suffix(".svg"))
