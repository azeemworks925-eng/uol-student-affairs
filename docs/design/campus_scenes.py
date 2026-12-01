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


# ---------------------------------------------------------------- 2. Batch Advisor: the courtyard
def curved():
    """The courtyard (refs 18, 19; style from 02) in one-point perspective, looking down its axis.

    World units: X across (0 on the axis), Y up, Z away from the camera. The camera stands CAM_Y up,
    looking along +Z; a point projects to (CX + F*X/Z, HZ - F*(Y - CAM_Y)/Z), so verticals stay
    vertical and every horizontal line along the wings meets at (CX, HZ). The wings' courtyard faces
    are the planes X = -W and X = +W, from their near ends to the far building's facade at ZF.
    """
    F, CX, HZ, CAM_Y = 300.0, 240.0, 120.0, 13.0
    W, ZF, Z0 = 20.0, 64.0, 25.0       # Z0: the left wing's near end meets the art's left edge
    N, FH = 6, 3.4                     # floors and floor height
    SLAB, UNDER, PARA = .55, .4, 1.05  # balcony slab, its dark underside strip, the brick parapet
    COL = .9                           # column width

    def P(X, Y, Z):
        return (CX + F * X / Z, HZ - F * (Y - CAM_Y) / Z)

    def side(X, y0, y1, z0, z1):  # a rectangle on a wing face, in perspective
        return poly([P(X, y1, z0), P(X, y1, z1), P(X, y0, z1), P(X, y0, z0)])

    def front(x0, x1, y0, y1):  # a rectangle on the far facade (Z = ZF), which faces the camera
        (a, top), (c, bot) = P(x0, y1, ZF), P(x1, y0, ZF)
        return poly([(a, top), (c, top), (c, bot), (a, bot)])

    def ground_ellipse(cls, zc, r):  # a circle on the ground centred on the axis projects to this ellipse
        a = zc * zc - r * r
        v0 = F * CAM_Y * zc / a
        return (f'<ellipse class="{cls}" cx="{n(CX)}" cy="{n(HZ + v0)}" '
                f'rx="{n(F * r / math.sqrt(a))}" ry="{n(F * CAM_Y * r / a)}"/>')

    top_y = N * FH
    levels = [k * FH for k in range(N + 1)]
    b = []

    # The far building: white frame, brick parapets, balcony slabs on every floor, the entrance doors.
    bays = 7
    bw = 2 * W / bays
    xs = [-W + bw * i for i in range(bays + 1)]
    para, opens, slabs, under = [], [], [], []
    for k in range(N):  # each floor as one band; the columns drawn on top divide it into even bays
        y0 = levels[k] + (SLAB / 2 if k else 0)
        y1 = levels[k + 1] - SLAB / 2 - UNDER
        if k:
            para.append(front(-W, W, y0, y0 + PARA))
        opens.append(front(-W, W, y0 + (PARA if k else 0), y1))
    for k in range(1, N + 1):
        t = SLAB * (1.8 if k == N else 1)
        slabs.append(front(-W, W, levels[k] - t / 2, levels[k] + t / 2))
        under.append(front(-W, W, levels[k] - t / 2 - UNDER, levels[k] - t / 2))
    cols = [front(x - COL / 2, x + COL / 2, 0, top_y) for x in xs]
    b.append(path("wl wb", "".join(para)) + path("wq", "".join(para)))
    b.append(path("wl ww", "".join(opens)))
    b.append(path("wl wv", "".join(cols)))
    b.append(path("wus", "".join(under)))
    b.append(path("wl wv", "".join(slabs)))
    dx0, dx1 = xs[bays // 2] + COL / 2, xs[bays // 2 + 1] - COL / 2
    (dl, dt), (dr, db) = P(dx0 + .5, 2.6, ZF), P(dx1 - .5, 0, ZF)
    b.append(double_door((dl + dr) / 2, dr - dl, dt, bottom=db, canopy=False))

    # The wings: the same frame, one step darker (their faces turn away from the light).
    S = (ZF - Z0) / 7  # seven even bays on the left wing, ending on a column at the art's edge
    DOORS = []  # each wing's door bay (near, far), so the planters leave it open

    def wing(X, z_near, door_bay):
        zs = [ZF - S * i for i in range(round((ZF - z_near) / S) + 1)]
        zs.reverse()  # near to far
        para, opens, slabs, under = [], [], [], []
        for k in range(N):  # one band per floor; the columns on top divide it into even bays
            y0 = levels[k] + (SLAB / 2 if k else 0)
            y1 = levels[k + 1] - SLAB / 2 - UNDER
            if k:
                para.append(side(X, y0, y0 + PARA, zs[0], ZF))
            opens.append(side(X, y0 + (PARA if k else 0), y1, zs[0], ZF))
        for k in range(1, N + 1):
            t = SLAB * (1.8 if k == N else 1)
            slabs.append(side(X, levels[k] - t / 2, levels[k] + t / 2, zs[0], ZF))
            under.append(side(X, levels[k] - t / 2 - UNDER, levels[k] - t / 2, zs[0], ZF))
        cols = [side(X, 0, top_y, z - COL / 2, z + COL / 2) for z in zs[1:]]
        cols.append(side(X, 0, top_y + SLAB * .9, zs[0], zs[0] + COL))  # the end column at the near edge
        out = [path("wl wb2", "".join(para)) + path("wq", "".join(para)), path("wl ww2", "".join(opens)),
               path("wl wv2", "".join(cols)), path("wus", "".join(under)), path("wl wv2", "".join(slabs))]
        z0, z1 = zs[door_bay] + COL / 2, zs[door_bay + 1] - COL / 2
        DOORS.append((z0, z1))
        out.append(path("wl wz", side(X, 0, 2.7, z0 + .9, z1 - .9)))
        zm = (z0 + z1) / 2
        (ax, ay), (bx, by) = P(X, 0, zm), P(X, 2.7, zm)
        out.append(path("wl", f"M{i0(ax)} {i0(ay)}L{i0(bx)} {i0(by)}"))
        return "".join(out)

    b.append(wing(-W, Z0, 2))
    b.append(wing(W, ZF - 8 * S, 3))  # one bay longer: it runs off the art's right edge

    # The paving: a beige floor with terracotta and cream concentric circles and curved bands; it
    # runs off the bottom and both sides as a flat strip at the near ground line.
    gy = P(0, 0, Z0)[1]
    (fl, fy), (fr, _) = P(-W, 0, ZF), P(W, 0, ZF)
    b.append(path("wl wpv", poly([(-1600, gy), (0, gy), (fl, fy), (fr, fy), (2000, fy), (2000, 400), (-1600, 400)])))
    rings = [("wc", 22, 16.6), ("wtc", 22, 15.2), ("wpv", 22, 13.6), ("wtc", 22, 12), ("wc", 22, 10.6), ("wpv", 22, 9.2),
             ("wtc", 43, 5.4), ("wc", 43, 4), ("wtc", 43, 2.6), ("wc", 43, 1.3),
             ("wtc", 56, 3.4), ("wc", 56, 2.3), ("wtc", 56, 1.2)]  # two curved bands in front, two medallions
    b.append("".join(ground_ellipse(f"wl {c}", zc, r) for c, zc, r in rings))

    # Planters with clipped hedges along both wings, open at the doors.
    def planter(X, inward, z0, z1):
        xi = X + inward * 2.2
        return (path("wl wp", poly([P(xi, .9, z0), P(xi, .9, z1), P(xi, 0, z1), P(xi, 0, z0)]))
                + path("wl wp2", poly([P(X, .9, z0), P(X, .9, z1), P(xi, .9, z1), P(xi, .9, z0)])))

    b.append(planter(-W, 1, Z0, DOORS[0][0]) + planter(-W, 1, DOORS[0][1], ZF))
    b.append(planter(W, -1, ZF - 8 * S, DOORS[1][0]) + planter(W, -1, DOORS[1][1], ZF))

    # Palms and trees along both sides, drawn far to near, each scaled by its distance.
    items = []
    for X, Z, kind in ((-W + 1.1, 58, "t"), (W - 1.1, 55, "p"), (-W + 1.1, 46, "p"), (W - 1.1, 43, "t"),
                       (-W + 1.1, 29, "p"), (W - 1.1, 25.6, "p")):
        (x, base), s = P(X, 0, Z), 26 / Z
        if kind == "p":
            items.append((Z, palm(x, P(X, 8.2, Z)[1], lean=(-3 if X < 0 else 3) * s, size=1.25 * s, base=base)))
        else:
            items.append((Z, tree(x, P(X, 5.4, Z)[1], r=20 * s, base=base)))
    b.extend(t for _, t in sorted(items, key=lambda it: -it[0]))
    svg("campus-curved", "Batch Advisor home hero (refs 18, 19; style from 02): the courtyard in one-point perspective, looking down its axis. The two white-and-brick balcony wings converge on the far building (white frame, brick parapets, a balcony slab with a dark underside strip on every floor, columns evenly spaced and narrowing with distance, doors on the ground floor); the wings are one step darker than the far facade. Palms, trees and hedged planters along both sides; terracotta and cream concentric circles and curved bands on the paving, which runs off the bottom and both sides. Generated: every grid is computed. No logo.", b)


# ---------------------------------------------------------------- 3. Student: the blocks and lawn
def pakistan_flag(x, y, w):
    """The flag of Pakistan at the top of a pole at x: 3:2, a white vertical stripe at the hoist (a quarter of
    the width), a dark green field, and on the green a white crescent and a five-point star facing the upper fly."""
    h = w * 2 / 3
    gx = x + w / 4
    out = [rect("wl wsg", x, y, w, h), rect("wl wv", x, y, w / 4, h)]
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
    sx, sy, so, si = cx + ux * h * .24, cy + uy * h * .24, h * .1, h * .04
    pts = []
    for i in range(10):
        ang = math.radians(-90 + 36 * i + 20)
        rad = so if i % 2 == 0 else si
        pts.append(f"{n(sx + rad * math.cos(ang))} {n(sy + rad * math.sin(ang))}")
    out.append(path("wv", "M" + "L".join(pts) + "Z"))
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
