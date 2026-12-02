"""Draw an original illustration of a bridge beside its computational twin.

The left of the image is the physical bridge as a solid silhouette; across a
diagonal, the same bridge becomes a finite-element-style mesh on black, its
members coloured as if by load, over a flow field in the water.
Writes ../stored/digital_twin.svg. No labels or arrows, by design.
"""
from pathlib import Path
import math

W, H = 1200, 640
WATER = 480
DECK_Y, DECK_T = 360, 16
DECK_X0, DECK_X1 = 30, 1170
TOWERS = (330, 870)
TOWER_TOP, TOWER_W = 100, 20
SPLIT = ((660, 0), (1200, 0), (1200, H), (520, H))  # the digital region

YELLOW, TEAL, CYAN, PINK = "#ffff00", "#2ad2c9", "#75fafe", "#ff007d"


def lerp(a, b, t):
    return a + (b - a) * t


def ramp(t):
    """Load colour: teal (low) through yellow to pink (high)."""
    stops = [(0.0, (42, 210, 201)), (0.55, (255, 255, 0)), (1.0, (255, 0, 125))]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return "#%02x%02x%02x" % tuple(round(lerp(a, b, u)) for a, b in zip(c0, c1))
    return PINK


def cables():
    """(tower x, anchor y on tower, deck x) for each stay cable."""
    out = []
    for tx in TOWERS:
        for i in range(1, 8):
            for side in (-1, 1):
                dx = tx + side * (28 + i * 34)
                out.append((tx, TOWER_TOP + 20 + i * 9, dx))
    return out


def solid():
    s = []
    s.append(f'<rect x="{DECK_X0}" y="{DECK_Y}" width="{DECK_X1 - DECK_X0}" height="{DECK_T}" fill="#000"/>')
    for tx in TOWERS:
        s.append(f'<polygon points="{tx - TOWER_W/2 - 6},{WATER} {tx - TOWER_W/2},{TOWER_TOP} '
                 f'{tx + TOWER_W/2},{TOWER_TOP} {tx + TOWER_W/2 + 6},{WATER}" fill="#000"/>')
    for px in (DECK_X0 + 20, 600, DECK_X1 - 20):
        s.append(f'<rect x="{px - 7}" y="{DECK_Y}" width="14" height="{WATER - DECK_Y}" fill="#000"/>')
    for tx, ay, dx in cables():
        s.append(f'<line x1="{tx}" y1="{ay}" x2="{dx}" y2="{DECK_Y}" stroke="#000" stroke-width="2"/>')
    # water: a few calm strokes and a faint reflection
    for i, y in enumerate(range(WATER + 14, H, 22)):
        x0 = 40 + (i * 53) % 90
        s.append(f'<line x1="{x0}" y1="{y}" x2="{x0 + 260 + i * 20}" y2="{y}" stroke="#000" '
                 f'stroke-opacity="{0.55 - i * 0.07:.2f}" stroke-width="3" stroke-linecap="round"/>')
        s.append(f'<line x1="{x0 + 330}" y1="{y + 6}" x2="{x0 + 520}" y2="{y + 6}" stroke="#000" '
                 f'stroke-opacity="{0.4 - i * 0.05:.2f}" stroke-width="3" stroke-linecap="round"/>')
    return "\n".join(s)


def mesh():
    s = [f'<rect width="{W}" height="{H}" fill="#000"/>']
    # faint computational grid
    for x in range(0, W, 40):
        s.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}" stroke="#fff" stroke-opacity="0.07"/>')
    for y in range(0, H, 40):
        s.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#fff" stroke-opacity="0.07"/>')
    # flow field in the water, deflected around the piers
    for j, y0 in enumerate(range(WATER + 12, H, 16)):
        pts = []
        for x in range(0, W + 1, 12):
            bump = sum(10 * math.exp(-((x - px) / 45) ** 2) for px in (600, TOWERS[1], DECK_X1 - 20))
            pts.append(f"{x},{y0 + 3 * math.sin(x / 70 + j) - bump * math.exp(-j / 3):.1f}")
        s.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{CYAN}" '
                 f'stroke-opacity="{0.75 - j * 0.07:.2f}" stroke-width="1.3"/>')
    # deck as a truss, members coloured by distance from the nearest support
    supports = [DECK_X0 + 20, TOWERS[0], 600, TOWERS[1], DECK_X1 - 20]
    step = 20
    xs = list(range(DECK_X0, DECK_X1 + 1, step))
    top, bot = DECK_Y, DECK_Y + DECK_T
    for a, b in zip(xs, xs[1:]):
        m = (a + b) / 2
        load = min(1.0, min(abs(m - p) for p in supports) / 150)
        c = ramp(load)
        s.append(f'<line x1="{a}" y1="{top}" x2="{b}" y2="{top}" stroke="{c}" stroke-width="2"/>')
        s.append(f'<line x1="{a}" y1="{bot}" x2="{b}" y2="{bot}" stroke="{c}" stroke-width="2"/>')
        s.append(f'<line x1="{a}" y1="{top}" x2="{b}" y2="{bot}" stroke="{c}" stroke-width="1"/>')
        s.append(f'<line x1="{a}" y1="{top}" x2="{a}" y2="{bot}" stroke="{c}" stroke-width="1"/>')
    # towers and piers as lattices
    for tx in TOWERS:
        ys = list(range(TOWER_TOP, WATER + 1, 20))
        for a, b in zip(ys, ys[1:]):
            load = (b - TOWER_TOP) / (WATER - TOWER_TOP)
            c = ramp(0.3 + 0.7 * load)
            l, r = tx - TOWER_W / 2, tx + TOWER_W / 2
            s.append(f'<line x1="{l}" y1="{a}" x2="{l}" y2="{b}" stroke="{c}" stroke-width="2"/>')
            s.append(f'<line x1="{r}" y1="{a}" x2="{r}" y2="{b}" stroke="{c}" stroke-width="2"/>')
            s.append(f'<line x1="{l}" y1="{a}" x2="{r}" y2="{b}" stroke="{c}" stroke-width="1"/>')
            s.append(f'<line x1="{l}" y1="{b}" x2="{r}" y2="{b}" stroke="{c}" stroke-width="1"/>')
    for px in (600, DECK_X1 - 20):
        for a in range(DECK_Y + DECK_T, WATER, 16):
            s.append(f'<rect x="{px - 7}" y="{a}" width="14" height="16" fill="none" stroke="{TEAL}" stroke-width="1"/>')
    # stay cables, coloured by length as a stand-in for tension
    for tx, ay, dx in cables():
        length = math.hypot(dx - tx, DECK_Y - ay)
        c = ramp(min(1.0, (length - 250) / 140))
        s.append(f'<line x1="{tx}" y1="{ay}" x2="{dx}" y2="{DECK_Y}" stroke="{c}" stroke-width="1.4"/>')
    # nodes
    for x in xs:
        s.append(f'<circle cx="{x}" cy="{top}" r="2.2" fill="#fff"/>')
    for tx, ay, dx in cables():
        s.append(f'<circle cx="{tx}" cy="{ay}" r="2" fill="#fff"/>')
    return "\n".join(s)


split = " ".join(f"{x},{y}" for x, y in SPLIT)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img"
  aria-label="A cable-stayed bridge drawn as a solid silhouette on the left, becoming a colour-coded computational mesh on black on the right">
<defs><clipPath id="digital"><polygon points="{split}"/></clipPath></defs>
<rect width="{W}" height="{H}" fill="#fff"/>
<g>{solid()}</g>
<g clip-path="url(#digital)">{mesh()}</g>
<polygon points="{split}" fill="none" stroke="{YELLOW}" stroke-width="0"/>
</svg>
'''
out = Path(__file__).resolve().parent.parent / "stored" / "digital_twin.svg"
out.write_text(svg)
print(out)
