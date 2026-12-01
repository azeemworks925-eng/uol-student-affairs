"""Generates the three home-hero campus scenes. Every grid is computed, so spacing is even.

Run: python docs/design/campus_scenes.py templates/includes/doodles

viewBox 0 0 480 300, preserveAspectRatio xMaxYMax meet (r9): the whole drawing always shows, anchored
to the hero's bottom-right corner; the ground's top is GY and the ground runs far past both edges
(the svg overflows, the hero's own edges crop it). Anything left of x = 0 shows under the greeting,
so only the ground goes there.
"""
import math
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
GY = 276


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def rect(cls, x, y, w, h, rx=None):
    r = f' rx="{n(rx)}"' if rx else ""
    c = f'class="{cls}" ' if cls else ""
    return f'<rect {c}x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{r}/>'


def rr(x, y, w, h, rx=1.5):  # a bare rect inside a classed <g>
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}"/>'


def path(cls, d):
    fill = ' fill="none"' if cls == "wl" else ""  # a bare outline is a line, never a filled shape
    return f'<path class="{cls}"{fill} d="{d}"/>'


def i0(v):  # whole units for organic and perspective shapes (under 0.6px at the hero's scale)
    return str(round(v))


def poly(pts):
    return "M" + "L".join(f"{i0(x)} {i0(y)}" for x, y in pts) + "Z"


def group(cls, items):
    return f'<g class="{cls}">' + "".join(items) + "</g>"


def brick(cls, x, y, w, h):  # a brick wall: the fill, then the texture on top
    return rect(f"wl {cls}", x, y, w, h) + rect("wq", x, y, w, h)


def ground(cls="wn"):
    return rect(f"wl {cls}", -1600, GY, 3600, 60)


def arch_d(cx, hw, yb, ys, apex):  # a pointed arch: straight jambs, two curves meeting at the apex
    h = ys - apex
    return (f"M{n(cx - hw)} {n(yb)}V{n(ys)}Q{n(cx - hw)} {n(ys - h * .62)} {n(cx)} {n(apex)}"
            f"Q{n(cx + hw)} {n(ys - h * .62)} {n(cx + hw)} {n(ys)}V{n(yb)}Z")


def pointed_window(cx, yb=258, top=206, hw=8, frame=4):
    """A pointed-arch window framed in turquoise tile."""
    return (path("wl wtq", arch_d(cx, hw + frame, yb + 2, top + 14, top - frame))
            + path("wl ww", arch_d(cx, hw, yb, top + 14 + frame * .4, top + 2)))


def crescent(cx, cy, r=4.2):
    a = (cx - r * .88, cy - r * .45)
    b = (cx + r * .88, cy - r * .45)
    return path("wl wy", f"M{n(a[0])} {n(a[1])}A{n(r)} {n(r)} 0 1 0 {n(b[0])} {n(b[1])}"
                         f"A{n(r * 1.25)} {n(r * 1.25)} 0 0 1 {n(a[0])} {n(a[1])}Z")


def palm(x, top, lean=0, size=1.0, base=GY):
    """A palm: a tapered, ringed trunk and drooping fronds."""
    cx, cy = x + lean, top
    tw0, tw1 = 3.6 * size, 2.4 * size
    trunk = path("wl wtr", f"M{i0(x - tw0)} {i0(base)}Q{i0(x - tw0 + lean * .3)} {i0((base + top) / 2)} {i0(cx - tw1)} {i0(cy)}"
                           f"H{i0(cx + tw1)}Q{i0(x + tw0 + lean * .3)} {i0((base + top) / 2)} {i0(x + tw0)} {i0(base)}Z")
    rings = []
    for i in range(1, 9):
        t = i / 9
        yy = base + (top - base) * t
        xx = x + lean * (t ** 2) * .9 + lean * .1 * t
        w = tw0 + (tw1 - tw0) * t
        rings.append(f"M{i0(xx - w)} {i0(yy)}h{i0(2 * w)}")
    out = [trunk, path("wx", "".join(rings))]
    L = 30 * size
    for i, a in enumerate((-168, -140, -112, -68, -40, -12, 150, 30)):
        r = math.radians(a)
        dx, dy = math.cos(r), math.sin(r)
        droop = abs(dx) * L * .42
        tip = (cx + dx * L, cy + dy * L * .7 + droop)
        mid = (cx + dx * L * .55, cy + dy * L * .55 - 2)
        px, py = -dy * 5 * size, dx * 5 * size
        d = (f"M{i0(cx)} {i0(cy)}Q{i0(mid[0] + px)} {i0(mid[1] + py)} {i0(tip[0])} {i0(tip[1])}"
             f"Q{i0(mid[0] - px)} {i0(mid[1] - py)} {i0(cx)} {i0(cy)}Z")
        out.append(path("wl " + ("wp" if i % 2 else "wp2"), d))
    out.append(f'<circle class="wl wtr" cx="{i0(cx)}" cy="{i0(cy)}" r="{i0(2.6 * size)}"/>')
    return "".join(out)


def tree(x, crown_y, r=18, base=GY):
    """A broadleaf tree with a visible trunk."""
    return (path("wl wtr", f"M{n(x - 3)} {i0(base) if base != GY else GY}L{n(x - 2)} {n(crown_y + r * .6)}H{n(x + 2)}L{n(x + 3)} {i0(base) if base != GY else GY}Z")
            + f'<circle class="wl wp" cx="{n(x - r * .6)}" cy="{n(crown_y + r * .15)}" r="{n(r * .8)}"/>'
            + f'<circle class="wl wp" cx="{n(x + r * .6)}" cy="{n(crown_y + r * .1)}" r="{n(r * .85)}"/>'
            + f'<circle class="wl wp2" cx="{n(x)}" cy="{n(crown_y - r * .3)}" r="{n(r * .8)}"/>')


def shrubs(xs, r=7, y=None):
    y = GY - r + 1 if y is None else y
    return group("wl wp", [f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}"/>' for x in xs])


def flower_bed(x0, x1, y, cls):
    """A low planted bed on the lawn, its flowers in two even rows."""
    out = [path("wl wp", f"M{n(x0)} {n(y + 8)}L{n(x0 + 4)} {n(y)}H{n(x1 - 4)}L{n(x1)} {n(y + 8)}Z")]
    dots = []
    step = 6
    k = 0
    xx = x0 + 6
    while xx <= x1 - 6:
        dots.append(f'<circle cx="{n(xx)}" cy="{n(y + 1.5)}" r="2.4"/>')
        if xx + 3 <= x1 - 6:
            dots.append(f'<circle cx="{n(xx + 3)}" cy="{n(y + 5.5)}" r="2.4"/>')
        xx += step
        k += 1
    out.append(group(f"wl {cls}", dots))
    return "".join(out)


def lamp(x, top=222):
    return (path("wl", f"M{n(x)} {GY}V{n(top + 6)}")
            + rect("wl wr", x - 3, GY - 4, 6, 4)
            + path("wl wy", f"M{n(x - 3.5)} {n(top + 6)}h7l-1.5 -7h-4z"))


def double_door(cx, w, top, bottom=GY, cls="wz", canopy=True):
    out = []
    if canopy:
        out.append(rect("wl wv", cx - w / 2 - 5, top - 5, w + 10, 5))
    out.append(rect(f"wl {cls}", cx - w / 2, top, w, bottom - top))
    out.append(path("wl", f"M{n(cx)} {n(top)}V{n(bottom)}"))
    out.append(path("wx", f"M{n(cx - 2.5)} {n((top + bottom) / 2)}v4M{n(cx + 2.5)} {n((top + bottom) / 2)}v4"))
    return "".join(out)


def svg(name, comment, body):
    head = ('<defs><pattern id="sa-wall-brick" width="16" height="8" patternUnits="userSpaceOnUse">'
            '<path class="wm" d="M0 8h16M8 0v4M0 4h16M0 4v4M16 4v4"/></pattern></defs>')
    text = (f"{{# {comment} #}}\n"
            f'<svg data-doodle="{name}" class="sa-art sa-art--{{{{ size|default:\'hero\' }}}}" viewBox="0 0 480 300" '
            f'preserveAspectRatio="xMaxYMax meet" aria-hidden="true" focusable="false">\n  {head}\n'
            + "".join(f"  {line}\n" for line in body) + "</svg>\n")
    (OUT / f"{name}.html").write_text(text, encoding="utf-8")
    print(name, len(text.encode()))


# ---------------------------------------------------------------- 1. Super Admin: the mosque
def lattice(cx, cy, rx, ry, step=9):
    """White diagonal lattice lines clipped to the upper half-ellipse (x-cx)²/rx² + (y-cy)²/ry² <= 1, y <= cy."""
    segs = []
    for sgn in (1, -1):
        for c in range(-int(rx + ry), int(rx + ry) + 1, step):
            # line: (x - cx) = sgn * (y - cy) + c  ->  x = cx + sgn*u + c with u = y - cy, u in [-ry, 0]
            a = 1 / rx ** 2 + 1 / ry ** 2
            b = 2 * sgn * c / rx ** 2
            k = c * c / rx ** 2 - 1
            disc = b * b - 4 * a * k
            if disc <= 0:
                continue
            u1, u2 = (-b - math.sqrt(disc)) / (2 * a), (-b + math.sqrt(disc)) / (2 * a)
            u1, u2 = max(u1, -ry), min(u2, -1.5)
            if u2 - u1 < 3:
                continue
            p1 = (cx + sgn * u1 + c, cy + u1)
            p2 = (cx + sgn * u2 + c, cy + u2)
            segs.append(f"M{i0(p1[0])} {i0(p1[1])}L{i0(p2[0])} {i0(p2[1])}")
    return path("wlat", "".join(segs))


def mosque():
    b = []
    # Behind, right: the concrete-and-glass block (refs 14, 15) with its teal window grid.
    b.append(rect("wl wk", 282, 18, 240, GY - 18))
    b.append(rect("wl wv", 278, 14, 248, 8))
    seen = [(x, y) for y in range(32, 232, 26) for x in range(294, 520, 24)
            if y + 18 < 174 or 356 < x < x + 15 < 386]  # the rest stand behind the mosque and the brick block
    b.append(group("wl wtl", [rr(x, y, 15, 18) for x, y in seen]))
    b.append(path("wx", "".join(f"M{x + 7.5} {y}v18" for x, y in seen)))
    # Its ground-floor entrance, between the mosque and the brick block.
    b.append(double_door(373, 18, 242, cls="ww"))
    # Front right: the red-brick block (ref 15), a window grid and its own door.
    b.append(brick("wb", 390, 180, 140, GY - 180))
    b.append(rect("wl wc", 386, 176, 148, 8))
    cols = [398 + 24 * k for k in range(6)]
    b.append(group("wl ww", [rr(x, y, 13, 17) for y in (196, 222) for x in cols]
                   + [rr(x, 250, 13, 17) for i, x in enumerate(cols) if i != 1]))
    b.append(double_door(cols[1] + 6.5, 18, 247))
    # The minaret (ref 15, 16): a brick-red base, a tall cream shaft, a balcony ring, a turquoise cap, a crescent.
    cx = 13
    b.append(brick("wb", cx - 12, 192, 24, GY - 192))
    b.append(rect("wl wc", cx - 13, 188, 26, 6))
    b.append(path("wl wa", arch_d(cx, 4, 232, 218, 210)))
    b.append(path("wl wc", f"M{n(cx - 8)} 188L{n(cx - 6.5)} 70H{n(cx + 6.5)}L{n(cx + 8)} 188Z"))
    b.append(path("wx", "".join(f"M{n(cx - 7.6 + (y - 70) * 0)} {y}h{n(15)}" for y in (110, 150))))
    b.append(rect("wl wv", cx - 10, 64, 20, 6))
    b.append(path("wx", f"M{n(cx - 9)} 64V58H{n(cx + 9)}V64M{n(cx - 3)} 64V58M{n(cx + 3)} 64V58"))
    b.append(rect("wl wc", cx - 5.5, 40, 11, 18))
    b.append(path("wl wtq", f"M{n(cx - 6.5)} 40Q{n(cx - 6.5)} 26 {n(cx)} 20Q{n(cx + 6.5)} 26 {n(cx + 6.5)} 40Z"))
    b.append(path("wl", f"M{n(cx)} 20V12"))
    b.append(crescent(cx, 8))
    # The left and right cream wings: a white parapet and plinth, three pointed-arch windows each.
    for x0, centres in ((24, (39, 65, 91)), (262, (289, 315, 341))):
        b.append(rect("wl wc", x0, 178, 94, GY - 178))
        b.append(rect("wl wv", x0 - 2, 174, 98, 7))
        b.append(rect("wl wtq", x0, 181, 94, 4))
        b.append(rect("wl wv", x0, 264, 94, GY - 264))
        b.append("".join(pointed_window(c) for c in centres))
    # The terracotta centre block, its turquoise band, two windows and the central entrance.
    b.append(brick("wtc", 118, 146, 144, GY - 146))
    b.append(rect("wl wv", 116, 142, 148, 7))
    b.append(rect("wl wtq", 118, 149, 144, 4))
    b.append(pointed_window(150) + pointed_window(230))
    b.append(path("wl wtq", arch_d(190, 23, GY, 214, 184)))
    b.append(path("wl wz", arch_d(190, 16, GY, 218, 194)))
    b.append(path("wl", f"M190 205V{GY}"))
    b.append(path("wx", "M186 244v6M194 244v6"))
    # The dome on its drum: turquoise with a white lattice, the crescent finial.
    b.append(rect("wl wv", 150, 128, 80, 14))
    b.append(path("wl wtq", "M150 128h80v3h-80z"))
    b.append(path("wl wdm", "M146 128A44 54 0 0 1 234 128Z"))
    b.append(lattice(190, 128, 44, 54))
    b.append(path("wl", "M146 128A44 54 0 0 1 234 128Z"))
    b.append(path("wl", "M190 74V62"))
    b.append(crescent(190, 58))
    # The turquoise-tiled cylindrical tower at the front corner.
    b.append(rect("wl wtq", 252, 160, 26, GY - 160))
    b.append(path("wx", "".join(f"M252 {y}h26" for y in range(172, GY, 12)) + "M259 160V276M271 160V276"))
    b.append(f'<ellipse class="wl wtq" cx="265" cy="160" rx="13" ry="4"/>')
    b.append(path("wl wtq", "M255 159Q255 146 265 142Q275 146 275 159Z"))
    # Front: lawn, a paved path to the door, round clipped shrubs, flower beds, palms.
    b.append(ground())
    b.append(path("wl wpv", f"M170 {GY}H210L228 340H152Z"))
    b.append(path("wx", "M168 284h44M165 292h50"))
    b.append(shrubs((52, 78, 302, 328, 122, 258)))
    b.append(flower_bed(34, 146, 284, "wmg"))
    b.append(flower_bed(234, 346, 284, "wrd"))
    b.append(palm(117, 132, lean=-4, size=1.05))  # its fronds stay above the wing's parapet, clear of the arch windows
    b.append(palm(462, 172, lean=5, size=1.0))
    svg("campus", "Super Admin home hero (r8, refs 14 to 17, 03, 04): the mosque with its terracotta centre block, turquoise lattice dome and crescent, cream wings with turquoise-framed pointed arches, the tiled cylinder tower and the arched double door; the minaret; the concrete-and-glass block and a brick block behind; lawn, path, shrubs, flower beds and palms. Generated: every grid is computed. No logo.", b)


# ---------------------------------------------------------------- 2. Batch Advisor: the EE building
def curved():
    """The EE building (refs 20 to 23), close to front-on and big: it rises past the art's top edge
    and runs past its right edge, so the hero's own edges crop it. Its left corner is the scene's left
    edge: a brick-clad side panel with a shaded return face and a palm in front, a real corner.

    Front to back along the facade: the side panel, the recessed entrance bay (coffered soffit,
    glass doors) under the tilted steel-and-glass canopy on two curved arches, then the grey
    concrete frame with tall brick piers between columns of glass windows (one even grid).
    """
    G = 262                       # the paving's top edge (the building's base)
    TOP = -260                    # far above the art: the hero's top edge crops the building
    b = []
    # The return face (turned away: one step darker) and the brick side panel with its grey edges.
    b.append(path("wl wb2", f"M0 {TOP}H14V{G}H0Z") + path("wq", f"M0 {TOP}H14V{G}H0Z"))
    b.append(brick("wb", 14, TOP, 78, G - TOP))
    b.append(rect("wl wk", 14, TOP, 6, G - TOP) + rect("wl wk", 86, TOP, 6, G - TOP))
    # The concrete body behind everything to the right.
    b.append(rect("wl wk", 92, TOP, 640, G - TOP))
    # The window grid: bays of [brick pier | a column of windows], one pitch, one row height.
    x0, pitch, ww, row_h = 196, 44, 22, 38
    rows = [G - 68 - row_h * i for i in range(12)]  # from the first floor up, past the top edge
    cols = 8                                         # enough to run past the art's right edge
    piers, wins = [], []
    for j in range(cols):
        bx = x0 + pitch * j
        piers.append(f"M{n(bx + 4)} {TOP}h{n(pitch - ww - 8)}V{G - 34}h-{n(pitch - ww - 8)}Z")
        wins += [rr(bx + pitch - ww - 4, y, ww, 30, 1) for y in rows]
    b.append(path("wl wb", "".join(piers)) + path("wq", "".join(piers)))
    b.append(group("wl ww", wins))
    b.append(path("wx", "".join(f"M{n(bx + pitch - ww - 4 + ww / 2)} {TOP}V{G - 40}" for bx in (x0 + pitch * j for j in range(cols)))))
    # The ground floor of the grid: a glazed base with even mullions and a door.
    b.append(rect("wl ww", 196, G - 30, 520, 30))
    b.append(path("wx", "".join(f"M{n(196 + 21 * k)} {G - 30}V{G}" for k in range(1, 25))))
    b.append(double_door(196 + pitch * 4 + 21, 24, G - 26, bottom=G, canopy=False))
    # Upper floors over the entrance bay: the same window rows, set in concrete.
    over = [rr(104 + 30 * j, y, 22, 30, 1) for y in rows if y + 30 < 112 for j in range(3)]
    b.append(group("wl ww", over))
    # The recessed entrance bay: a dark recess, a coffered soffit in perspective, glass doors.
    rx0, rx1, rtop = 96, 192, 118
    b.append(rect("wl wus", rx0, rtop, rx1 - rx0, G - rtop))
    soff = [(rx0, rtop), (rx1, rtop), (rx1 - 14, rtop + 26), (rx0 + 14, rtop + 26)]
    b.append(path("wl wv2", poly(soff)))
    cof = []
    for k in range(1, 4):  # the coffers: lines converging to the recess's back edge
        t = k / 4
        cof.append(f"M{n(rx0 + (rx1 - rx0) * t)} {rtop}L{n(rx0 + 14 + (rx1 - rx0 - 28) * t)} {rtop + 26}")
    for t in (1 / 3, 2 / 3):
        y = rtop + 26 * t
        cof.append(f"M{n(rx0 + 14 * t)} {n(y)}H{n(rx1 - 14 * t)}")
    b.append(path("wx", "".join(cof)))
    b.append(rect("wl ww", rx0 + 14, rtop + 26, rx1 - rx0 - 28, G - rtop - 26))
    b.append(path("wx", "".join(f"M{n(rx0 + 14 + (rx1 - rx0 - 28) * k / 4)} {rtop + 26}V{G}" for k in (1, 3))))
    b.append(double_door((rx0 + rx1) / 2, 30, G - 38, bottom=G, canopy=False))
    # The tilted steel-and-glass canopy on two curved arches, in front of the entrance.
    for ax, lean in ((70, 1), (176, 1)):
        b.append(path("wl wk", f"M{ax - 3} {G}Q{ax + 8 * lean} 206 {ax + 30} 186L{ax + 34} 190Q{ax + 13 * lean} 208 {ax + 4} {G}Z"))
    cp = [(34, 188), (228, 164), (242, 180), (46, 212)]  # higher at the back, lower at the front
    b.append(path("wl ww2", poly(cp)))
    ribs = "".join(f"M{n(34 + 194 * t)} {n(188 - 24 * t)}L{n(46 + 196 * t)} {n(212 - 32 * t)}" for t in (k / 8 for k in range(1, 8)))
    b.append(path("wx", ribs + "M40 200L235 172"))
    b.append(path("wl wk", poly([(46, 212), (242, 180), (242, 185), (46, 217)])))  # the steel fascia
    # The paving: brick, with circles in perspective, running off the bottom and both edges.
    b.append(rect("wl wpv", -1600, G, 3600, 80))
    rings = [("wtc", 150, 300, 250, 36), ("wpv", 150, 300, 236, 32), ("wtc", 150, 300, 158, 22), ("wc", 150, 300, 142, 19),
             ("wtc", 150, 300, 70, 10), ("wc", 150, 300, 52, 7)]
    b.append("".join(f'<ellipse class="wl {c}" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/>' for c, cx, cy, rx, ry in rings))
    b.append(path("wl", f"M-1600 {G}H2000"))
    # Round potted shrubs along the front, palms, and the palm at the corner.
    pots = []
    for x in (110, 182, 252, 330, 410):
        pots.append(rect("wl wk", x - 7, G - 10, 14, 12, 2))
        pots.append(f'<circle class="wl wp" cx="{x}" cy="{G - 20}" r="11"/>')
    b.append("".join(pots))
    b.append(palm(292, 168, lean=-4, size=1.25, base=G))
    b.append(palm(452, 160, lean=5, size=1.3, base=G))
    b.append(palm(24, 150, lean=6, size=1.4, base=G))
    svg("campus-curved", "Batch Advisor home hero (refs 20 to 23): the EE building close to front-on, rising past the top edge and running past the right edge. Its left corner is a real corner: the brick-clad side panel with a shaded return face and a palm in front. The grey concrete frame with tall brick piers between columns of glass windows (one even grid), the recessed entrance bay with a coffered soffit and glass doors, the tilted steel-and-glass canopy on two curved arches, palms and round potted shrubs, and brick paving with circles in perspective that runs off the bottom and both edges. Generated: every grid is computed. No logo.", b)


# ---------------------------------------------------------------- 3. Student: the blocks and lawn
def pakistan_flag(x, y, w):
    """The flag of Pakistan at the top of a pole at x: 3:2, a white vertical stripe at the hoist (a quarter of
    the width), a dark green field, and on the green a white crescent and a five-point star facing the upper fly."""
    h = w * 2 / 3
    gx = x + w / 4
    out = [rect("wsg", x, y, w, h), rect("wv", x, y, w / 4, h)]  # flat, one outline round the whole flag
    cx, cy = gx + w * 3 / 8, y + h / 2  # the green field's centre
    R, r = h * .3, h * .25
    ux, uy = .74, -.67  # towards the upper fly: the crescent opens this way, the star sits in the opening
    c2 = (cx + ux * h * .1, cy + uy * h * .1)
    # The crescent: the outer circle minus the inner one, sampled as points (exact enough at this size).
    out_pts = [(cx + R * math.cos(t), cy + R * math.sin(t)) for t in (math.radians(d) for d in range(0, 361, 15))]
    in_pts = [(c2[0] + r * math.cos(t), c2[1] + r * math.sin(t)) for t in (math.radians(d) for d in range(0, 361, 15))]
    inside = lambda p, c, rr: math.dist(p, c) < rr
    ring = [p for p in out_pts if not inside(p, c2, r)]
    hole = [p for p in reversed(in_pts) if inside(p, (cx, cy), R)]
    # order the outer points as one arc starting next to the opening
    ang = lambda p, c: math.atan2(p[1] - c[1], p[0] - c[0])
    base = math.atan2(uy, ux)
    ring.sort(key=lambda p: (ang(p, (cx, cy)) - base) % (2 * math.pi))
    hole.sort(key=lambda p: -((ang(p, c2) - base) % (2 * math.pi)))
    out.append(path("wv", "M" + "L".join(f"{n(px)} {n(py)}" for px, py in ring + hole) + "Z"))
    sx, sy, so, si = cx + ux * h * .23, cy + uy * h * .23, h * .085, h * .035
    pts = []
    for i in range(10):
        ang = math.radians(-90 + 36 * i + 20)
        rad = so if i % 2 == 0 else si
        pts.append(f"{n(sx + rad * math.cos(ang))} {n(sy + rad * math.sin(ang))}")
    out.append(path("wv", "M" + "L".join(pts) + "Z"))
    out.append(path("wl", f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h-{n(w)}Z"))
    return "".join(out)


def blocks():
    b = []
    # The right block: brick with white bands, behind the flagpole.
    x0, top = 236, 106
    fh = (GY - top - 8) / 5
    b.append(brick("wb2", x0, top, 200, GY - top))
    b.append(rect("wl wv", x0 - 2, top - 4, 204, 8))
    for k in range(1, 5):
        b.append(rect("wl wv", x0, top + 4 + fh * k - 2.5, 200, 5))
    cols = [x0 + 12 + 26 * j for j in range(8)]
    wins = []
    for k in range(5):
        for j, x in enumerate(cols):
            if k == 4 and j == 1:
                continue
            wins.append(rr(x, top + 4 + fh * k + 8, 14, fh - 16))
    b.append(group("wl ww", wins))
    b.append(double_door(cols[1] + 7, 20, GY - fh + 8))
    # Roof railing on the right block.
    b.append(path("wl", f"M{x0} {top - 4}V{top - 12}H{x0 + 200}" + "".join(f"M{x} {top - 4}v-8" for x in range(x0 + 12, x0 + 200, 14))))
    # The grey glass-and-concrete block on the left: concrete bands, glazed ribbons, mullions.
    gx, gw, gt = 4, 96, 76
    b.append(rect("wl wk", gx, gt, gw, GY - gt))
    b.append(rect("wl wv", gx - 2, gt - 4, gw + 4, 8))
    floors = 7
    gh = (GY - gt - 4) / floors
    ribbons, mull = [], []
    for k in range(floors - 1):
        ry = gt + 4 + gh * k + 5
        ribbons.append(rr(gx + 6, ry, gw - 12, gh - 10, 1))
        mull.append("".join(f"M{n(gx + 6 + (gw - 12) * m / 6)} {n(ry)}v{n(gh - 10)}" for m in range(1, 6)))
    b.append(group("wl wtl", ribbons))
    b.append(path("wl", "".join(mull)))
    for k in range(1, floors):
        b.append(path("wl", f"M{gx} {n(gt + 4 + gh * k)}h{gw}"))
    # Its glazed ground-floor lobby and doors.
    b.append(rect("wl wtl", gx + 6, GY - gh + 5, gw - 12, gh - 5))
    b.append(path("wx", "".join(f"M{n(gx + 6 + (gw - 12) * m / 6)} {n(GY - gh + 5)}V{GY}" for m in (1, 2, 4, 5))))
    b.append(double_door(gx + gw / 2, 18, GY - gh + 9))
    # Its roof: two water tanks on stands and a railing.
    for tx in (16, 42):
        b.append(path("wl", f"M{tx + 2} {gt - 4}v-6M{tx + 14} {gt - 4}v-6"))
        b.append(rect("wl wv", tx, gt - 22, 16, 12, 3))
    b.append(path("wl", f"M{gx + 64} {gt - 4}v-8H{gx + gw}" + "".join(f"M{x} {gt - 4}v-8" for x in range(gx + 72, gx + gw, 8))))
    # The centre brick block: a cornice, an even window grid, a plant room and railing on the roof,
    # and the entrance canopy with doors.
    cx0, cw_, ct = 100, 136, 34
    b.append(brick("wb", cx0, ct, cw_, GY - ct))
    b.append(rect("wl wv", cx0 - 3, ct - 4, cw_ + 6, 8))
    centres = [cx0 + cw_ * (2 * j + 1) / 10 for j in range(5)]
    rows = [ct + 14 + 29 * k for k in range(7)]
    wins = [rr(c - 7, yy, 14, 19) for yy in rows for c in centres]
    wins += [rr(c - 7, GY - 24, 14, 17) for j, c in enumerate(centres) if j not in (2,)]
    b.append(group("wl ww", wins))
    b.append(path("wx", "".join(f"M{n(c)} {yy}v19" for yy in rows for c in centres)))
    b.append(rect("wl wk", 146, 12, 44, 18))
    b.append(path("wx", "M150 17h36M150 21h36M150 25h36"))
    b.append(path("wl", f"M{cx0 + 4} {ct - 4}v-9H{cx0 + 40}M{cx0 + 96} {ct - 13}H{cx0 + cw_ - 4}v9"
                        + "".join(f"M{x} {ct - 4}v-9" for x in (cx0 + 16, cx0 + 28, cx0 + 108, cx0 + 120))))
    b.append(path("wl wv", f"M140 {GY - 32}H196V{GY - 27}H140Z"))
    b.append(path("wl", f"M144 {GY - 27}V{GY}M192 {GY - 27}V{GY}"))
    b.append(double_door(168, 22, GY - 25, cls="ww", canopy=False))
    # Trees with trunks, palms, lamp posts and the flagpole, on the lawn behind the hedge.
    b.append(tree(30, 226, 19))
    b.append(palm(124, 214, lean=-4, size=.95))
    b.append(palm(214, 214, lean=4, size=.95))
    b.append(lamp(104) + lamp(232))
    b.append(path("wl", f"M258 {GY}V58"))
    b.append(pakistan_flag(258, 58, 30))
    b.append(tree(372, 220, 20))
    # The lawn, a clipped hedge with gaps at the doors, flower beds along it, the path to the canopy.
    b.append(ground())
    hedge = [(-1600, 41), (59, 156), (180, 252), (274, 2000)]
    b.append(path("wl wp", "".join(poly([(a, GY - 12), (c, GY - 12), (c, GY), (a, GY)]) for a, c in hedge)))
    b.append(path("wx", "".join(f"M{x} {GY - 12}v12" for x in range(-1600, 2000, 14) if -40 < x < 520
                                if not any(a < x < c for a, c in ((41, 59), (156, 180), (252, 274))))))
    b.append(path("wl wpv", f"M156 {GY}H180L196 340H140Z"))
    b.append(flower_bed(62, 152, 280, "wmg"))
    b.append(flower_bed(184, 250, 280, "wrd"))
    b.append(flower_bed(278, 380, 280, "wy"))
    b.append(flower_bed(-60, 38, 280, "wrd"))
    svg("campus-blocks", "Student and CR/GR home hero (r8, ref 13): the grey glass-and-concrete block (bands, mullions, water tanks), the centre brick block (window grid, plant room, railing, entrance canopy with doors), the lower brick-and-white block with its door; a flagpole, lamp posts, palms and trees with trunks behind a clipped hedge, flower beds along a lawn. Generated: every grid is computed. No logo.", b)


mosque()
curved()
blocks()
