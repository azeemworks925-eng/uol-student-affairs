"""
Rebuilds templates/includes/doodles/climbing-wall.html with more detail from the owner's photos
(14 Dec 2026): faceted 3D wall panels, a dense spread of holds on panelled grey boards, the steel
gantry on top, the railing and green plinth at the foot, the tower's side face with its slot
windows, the neighbour block's concrete frame, paving and a planter. The official UOL logo block is
copied unchanged from the current file (DEC-357). Colours are classes only (tokens in app.css).

Run from the repository root:  python docs/design/climbing_wall.py
"""

import random
import re
from pathlib import Path

OUT = Path("templates/includes/doodles/climbing-wall.html")
src = OUT.read_text(encoding="utf-8")
start = src.index('<use class="uol-logo-shade"')
LOGO = src[start:src.index("</g>", start) + 4]

R = random.Random(7)
f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")


def poly(points):
    return "M" + "L".join(f"{f(x)} {f(y)}" for x, y in points) + "Z"


def facets(x0, top, bottom, w=88, h=118, mirror=False):
    """A column of tall orange diamonds (as on the real wall): each diamond's left face lit, its
    right face in shadow, on a cream and peach ground split the same way, so it reads as 3D."""
    tones = {"wc": [], "wf": [], "wo": [], "wo2": []}
    y = top - h / 2
    while y < bottom:
        cx, cy = x0 + w / 2, y + h / 2
        L, Rt, T, B = (x0, cy), (x0 + w, cy), (cx, y), (cx, y + h)
        faces = [("wo", [T, L, B]), ("wo2", [T, Rt, B]),
                 ("wc", [(x0, y), T, L]), ("wc", [(x0, y + h), L, B]),
                 ("wf", [(x0 + w, y), T, Rt]), ("wf", [(x0 + w, y + h), Rt, B])]
        for tone, pts in faces:
            if mirror:
                tone = {"wc": "wf", "wf": "wc", "wo": "wo2", "wo2": "wo"}[tone]
            tones[tone].append(poly(pts))
        y += h
    return "".join(f'<path class="wl1 {t}" d="{"".join(p)}"/>' for t, p in tones.items())


def holds(x0, x1, y0, y1, n, size=(2.6, 4.6)):
    """Small irregular holds: four-to-six-sided blobs, rotated at random."""
    import math
    out = []
    for _ in range(n):
        cx, cy, r = R.uniform(x0, x1), R.uniform(y0, y1), R.uniform(*size)
        k = R.choice((4, 5, 6))
        a0 = R.uniform(0, math.tau)
        pts = [(cx + math.cos(a0 + i * math.tau / k) * r * R.uniform(.75, 1.15),
                cy + math.sin(a0 + i * math.tau / k) * r * R.uniform(.75, 1.15)) for i in range(k)]
        out.append(poly(pts))
    return "".join(out)


b = []
add = b.append
add('<defs><pattern id="sa-cw-brick" width="24" height="12" patternUnits="userSpaceOnUse"><path class="wm" d="M0 12h24M12 0v6M0 6h24M0 6v6M24 6v6"/></pattern></defs>')

# --- The neighbour block: brick with a grey concrete frame (floor slabs and pilasters) ---
add('<rect class="wl wb2" x="392" y="150" width="270" height="360"/>')
add('<rect class="wq" x="392" y="164" width="270" height="346"/>')
add('<rect class="wl wk" x="392" y="150" width="270" height="12"/>')
wins = "".join(f'<rect x="{x}" y="{y}" width="24" height="36" rx="1"/>' for y in (186, 244, 302, 360, 418) for x in range(418, 650, 40))
add(f'<g class="wl ww">{wins}</g>')
bars = "".join(f"M{x + 12} {y}v36M{x} {y + 12}h24" for y in (186, 244, 302, 360, 418) for x in range(418, 650, 40))
add(f'<path class="wl1" fill="none" d="{bars}"/>')
add('<path class="wl wk" d="' + "".join(f"M392 {y}h270v6h-270Z" for y in (226, 284, 342, 400)) + '"/>')
add('<path class="wl wk" d="' + "".join(f"M{x} 162h7v300h-7Z" for x in (448, 528, 608)) + '"/>')

# --- The tower: side face with slot windows, brick front, cornice and its shadow ---
add('<path class="wl wb2" d="M64 56L40 70V516H64Z"/>')
add('<path class="wl wz" d="' + "".join(f"M{x} {y}h4v{44}h-4Z" for x in (47, 55) for y in (96, 160, 224, 288, 352)) + '"/>')
add('<rect class="wl wb" x="64" y="56" width="340" height="460"/>')
add('<rect class="wq" x="64" y="56" width="340" height="460"/>')
add('<rect class="ws" x="64" y="58" width="340" height="8"/><rect class="ws" x="392" y="58" width="12" height="458"/>')
add('<rect class="wl wb2" x="56" y="40" width="356" height="18"/><path class="wl1" fill="none" d="M56 46h356"/>')
add(LOGO)

# --- The climbing wall: a dark edge strip, faceted side panels, the panelled grey centre ---
add('<rect class="wl wsl" x="86" y="172" width="10" height="356"/>')
add('<clipPath id="sa-cw-panels"><path d="M96 176h88v352h-88ZM284 176h88v352h-88Z"/></clipPath>')
add('<g clip-path="url(#sa-cw-panels)">' + facets(96, 176, 528) + facets(284, 176, 528, mirror=True) + '</g>')
add('<rect class="wl wg" x="184" y="176" width="100" height="352"/>')
seams = "".join(f"M{x} 176v352" for x in (209, 234, 259)) + "".join(f"M184 {y}h100" for y in range(220, 528, 44))
add(f'<path class="wl1" fill="none" d="{seams}"/>')
add(f'<path class="wl1 h1" d="{holds(189, 279, 184, 522, 70, (2, 3.6))}"/>')
add(f'<path class="wl1 hd" d="{holds(189, 279, 184, 522, 22, (2, 3.2))}"/>')
add(f'<path class="h3" d="{holds(192, 276, 200, 500, 5, (2, 3))}"/><path class="h4" d="{holds(192, 276, 200, 500, 5, (2, 3))}"/>')
add(f'<path class="hd" d="{holds(100, 180, 186, 450, 14, (1.6, 2.6))}{holds(288, 368, 186, 450, 14, (1.6, 2.6))}"/>')

# --- The steel gantry on top of the wall: two rails and X bracing between posts ---
posts = list(range(88, 381, 24))
add('<path class="wl1" fill="none" d="' + "".join(f"M{x} 160L{x + 24} 170M{x + 24} 160L{x} 170" for x in posts[:-1]) + '"/>')
add('<rect class="wl wr" x="84" y="156" width="300" height="4" rx="1.5"/><rect class="wl wr" x="84" y="170" width="300" height="4" rx="1.5"/>')
add('<path class="wl" fill="none" d="' + "".join(f"M{x} 156V176" for x in (88, 184, 284, 380)) + '"/>')

# --- The foot of the wall: green plinth and a steel railing ---
add('<rect class="wl wsg" x="80" y="446" width="316" height="18"/>')
add('<path class="wl1" fill="none" d="' + "".join(f"M{x} 424V446" for x in range(84, 393, 12)) + '"/>')
add('<path class="wl" fill="none" d="M80 424H396M80 434H396"/>')

# --- A white entrance canopy at the tower's left corner ---
add('<path class="wl wv" d="M18 404H82V412H18Z"/><path class="wl" fill="none" d="M24 412V462M76 412V462"/>')

# --- Ground: pavement with joints and a kerb; a brick planter under the tree ---
add('<rect class="wl wk" x="-400" y="462" width="1440" height="60"/>')
add('<path class="wl" fill="none" d="M-400 470h1440"/>')
add('<path class="wm" d="' + "".join(f"M{x} 470v52" for x in range(-8, 660, 36)) + "M-400 492h1440M-400 508h1440" + '"/>')
add('<ellipse class="ws" cx="516" cy="466" rx="70" ry="6"/>')
add('<rect class="wl wb2" x="468" y="446" width="96" height="18"/><path class="wl1" fill="none" d="M468 452h96"/>')
add('<path class="wl wt" d="M512 450V400"/>')
add('<circle class="wl wp" cx="486" cy="374" r="44"/><circle class="wl wp" cx="538" cy="362" r="50"/><circle class="wl wp2" cx="516" cy="404" r="38"/>')
add('<path class="wl1" fill="none" d="M470 360q10-12 22-10M528 340q14-10 26-4M500 398q10-8 22-6"/>')
add('<ellipse class="wl wp2" cx="96" cy="452" rx="42" ry="20"/><ellipse class="wl wp" cx="408" cy="454" rx="40" ry="20"/><ellipse class="wl wp2" cx="616" cy="452" rx="44" ry="20"/>')

head = src[:src.index("<svg")]
svg_open = re.search(r"<svg[^>]*>", src).group(0)
OUT.write_text(head + svg_open + "\n  " + "\n  ".join(b) + "\n</svg>\n", encoding="utf-8")
print(OUT, len(OUT.read_bytes()), "bytes")
