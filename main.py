#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

Draws one original 1024x1024 mission patch for an autonomous night-shift
AI operator and writes it to $OUTPUT_DIR/entry.png (default /output).

Pure standard library: a small supersampling rasteriser (2x) with polygon,
circle, ring and thick-stroke primitives, plus a hand-built stroke font for
the curved patch lettering. No third-party packages, no network.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for anti-aliasing
W = 1024 * SS
H = 1024 * SS

# --- palette: mid-century screen-print inks over midnight navy -----------
NAVY = (11, 17, 40)
NAVY2 = (18, 27, 58)
CREAM = (244, 233, 208)
ORANGE = (232, 106, 44)
MUSTARD = (242, 177, 52)
TEAL = (31, 182, 166)
TEAL_D = (16, 110, 104)
RED = (214, 64, 52)
INK = (8, 12, 28)

buf = bytearray(W * H * 3)


def put(x, y, col):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(col)


def fill_rect(x0, y0, x1, y1, col):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W, int(x1)), min(H, int(y1))
    row = bytes(col) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def fill_circle(cx, cy, r, col):
    cx, cy, r = cx * SS, cy * SS, r * SS
    y0, y1 = int(cy - r), int(cy + r) + 1
    for y in range(max(0, y0), min(H, y1)):
        dy = y - cy
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        x0, x1 = max(0, int(cx - dx)), min(W, int(cx + dx) + 1)
        i = (y * W + x0) * 3
        buf[i:i + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def ring(cx, cy, r, width, col, a0=0.0, a1=math.tau):
    """Annulus (optionally an arc) centred at cx, cy."""
    cx, cy, r, width = cx * SS, cy * SS, r * SS, width * SS
    ro, ri = r + width / 2, r - width / 2
    for y in range(max(0, int(cy - ro)), min(H, int(cy + ro) + 1)):
        dy = y - cy
        if abs(dy) > ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        dxi = math.sqrt(ri * ri - dy * dy) if abs(dy) < ri else 0.0
        spans = [(cx - dxo, cx - dxi), (cx + dxi, cx + dxo)] if dxi else [(cx - dxo, cx + dxo)]
        for sx0, sx1 in spans:
            for x in range(max(0, int(sx0)), min(W, int(sx1) + 1)):
                if a1 - a0 < math.tau:
                    ang = math.atan2(y - cy, x - cx)
                    rel = (ang - a0) % math.tau
                    if rel > (a1 - a0) % math.tau:
                        continue
                put(x, y, col)


def polygon(points, col):
    """Scanline polygon fill; points in output-pixel coordinates."""
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)
            j = (y * W + x0) * 3
            buf[j:j + (x1 - x0) * 3] = bytes(col) * (x1 - x0)


def thick_line(x0, y0, x1, y1, width, col):
    """Capsule stroke between two points (output-pixel coordinates)."""
    x0, y0, x1, y1, width = x0 * SS, y0 * SS, x1 * SS, y1 * SS, width * SS
    r = width / 2
    minx, maxx = int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)
    miny, maxy = int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, miny), min(H, maxy)):
        for x in range(max(0, minx), min(W, maxx)):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            px, py = x0 + t * dx - x, y0 + t * dy - y
            if px * px + py * py <= r * r:
                put(x, y, col)


def polyline(points, width, col):
    for a, b in zip(points, points[1:]):
        thick_line(a[0], a[1], b[0], b[1], width, col)
    for x, y in points:
        fill_circle(x, y, width / 2, col)


def rounded_rect(x0, y0, x1, y1, r, col):
    fill_rect(x0 * SS, (y0 + r) * SS, x1 * SS, (y1 - r) * SS, col)
    fill_rect((x0 + r) * SS, y0 * SS, (x1 - r) * SS, y1 * SS, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, col)


def star(cx, cy, r, col, points=4):
    pts = []
    for i in range(points * 2):
        ang = -math.pi / 2 + i * math.pi / points
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, col)


# --- hand-built stroke font (unit box: x 0..0.72, y 0..1, y down) ---------
GLYPHS = {
    "A": [[(0, 1), (0.36, 0), (0.72, 1)], [(0.17, 0.66), (0.55, 0.66)]],
    "C": [[(0.66, 0.18), (0.42, 0.02), (0.16, 0.14), (0.04, 0.5), (0.16, 0.86), (0.42, 0.98), (0.66, 0.82)]],
    "E": [[(0.62, 0), (0.06, 0), (0.06, 1), (0.62, 1)], [(0.06, 0.5), (0.5, 0.5)]],
    "F": [[(0.62, 0), (0.06, 0), (0.06, 1)], [(0.06, 0.48), (0.48, 0.48)]],
    "G": [[(0.66, 0.2), (0.42, 0.02), (0.16, 0.14), (0.04, 0.5), (0.16, 0.86), (0.42, 0.98), (0.68, 0.84), (0.68, 0.58), (0.42, 0.58)]],
    "H": [[(0.06, 0), (0.06, 1)], [(0.66, 0), (0.66, 1)], [(0.06, 0.5), (0.66, 0.5)]],
    "I": [[(0.36, 0), (0.36, 1)], [(0.12, 0), (0.6, 0)], [(0.12, 1), (0.6, 1)]],
    "L": [[(0.08, 0), (0.08, 1), (0.62, 1)]],
    "N": [[(0.06, 1), (0.06, 0), (0.66, 1), (0.66, 0)]],
    "O": [[(0.2, 0.06), (0.52, 0.06), (0.68, 0.3), (0.68, 0.7), (0.52, 0.94), (0.2, 0.94), (0.04, 0.7), (0.04, 0.3), (0.2, 0.06)]],
    "P": [[(0.08, 1), (0.08, 0), (0.5, 0), (0.68, 0.16), (0.68, 0.38), (0.5, 0.54), (0.08, 0.54)]],
    "R": [[(0.08, 1), (0.08, 0), (0.5, 0), (0.68, 0.16), (0.68, 0.38), (0.5, 0.54), (0.08, 0.54)], [(0.42, 0.54), (0.7, 1)]],
    "S": [[(0.64, 0.16), (0.44, 0.02), (0.18, 0.08), (0.08, 0.3), (0.2, 0.48), (0.52, 0.56), (0.64, 0.72), (0.54, 0.94), (0.28, 1.0), (0.08, 0.86)]],
    "T": [[(0.02, 0), (0.7, 0)], [(0.36, 0), (0.36, 1)]],
    "0": [[(0.2, 0.06), (0.52, 0.06), (0.68, 0.3), (0.68, 0.7), (0.52, 0.94), (0.2, 0.94), (0.04, 0.7), (0.04, 0.3), (0.2, 0.06)]],
    "3": [[(0.12, 0.1), (0.44, 0.02), (0.62, 0.2), (0.48, 0.44), (0.3, 0.5)], [(0.3, 0.5), (0.52, 0.56), (0.62, 0.78), (0.44, 0.98), (0.12, 0.9)]],
    "7": [[(0.04, 0), (0.68, 0), (0.34, 1)]],
    ":": [],
    ".": [],
    " ": [],
}


def draw_glyph(ch, origin, right, down, size, width, col):
    """Draw one glyph; origin is its top-left, right/down are unit vectors."""
    if ch == ":":
        for fy in (0.28, 0.72):
            cx = origin[0] + right[0] * 0.36 * size + down[0] * fy * size
            cy = origin[1] + right[1] * 0.36 * size + down[1] * fy * size
            fill_circle(cx, cy, width * 0.62, col)
        return
    if ch == ".":
        cx = origin[0] + right[0] * 0.36 * size + down[0] * 0.94 * size
        cy = origin[1] + right[1] * 0.36 * size + down[1] * 0.94 * size
        fill_circle(cx, cy, width * 0.62, col)
        return
    for stroke in GLYPHS.get(ch, []):
        pts = [(origin[0] + (right[0] * gx + down[0] * gy) * size,
                origin[1] + (right[1] * gx + down[1] * gy) * size) for gx, gy in stroke]
        polyline(pts, width, col)


def arc_text(text, cx, cy, radius, size, width, col, flip=False):
    """Lettering along a circular arc, centred at the top (or bottom)."""
    advance = 0.92 * size
    total = advance * len(text) - 0.2 * size
    span = total / radius
    for i, ch in enumerate(text):
        offset = -span / 2 + (i * advance + 0.36 * size) / radius
        if flip:
            ang = math.pi / 2 - offset          # bottom arc, reading left to right
            radial = (math.cos(ang), math.sin(ang))
            right = (math.sin(ang), -math.cos(ang))   # tangent, reversed sense
            # glyph top points toward centre so letters stand upright
            down = radial
            base_r = radius - size
        else:
            ang = -math.pi / 2 + offset         # top arc
            radial = (math.cos(ang), math.sin(ang))
            right = (-math.sin(ang), math.cos(ang))
            down = (-radial[0], -radial[1])
            base_r = radius
        # top-left corner of the glyph box on the arc
        gx = cx + radial[0] * base_r - right[0] * 0.36 * size
        gy = cy + radial[1] * base_r - right[1] * 0.36 * size
        if flip:
            gx = cx + radial[0] * base_r - right[0] * 0.36 * size
            gy = cy + radial[1] * base_r - right[1] * 0.36 * size
        draw_glyph(ch, (gx, gy), right, down, size, width, col)


def flat_text(text, cx, cy, size, width, col):
    advance = 0.92 * size
    x = cx - (advance * len(text) - 0.2 * size) / 2
    for ch in text:
        draw_glyph(ch, (x, cy - size / 2), (1, 0), (0, 1), size, width, col)
        x += advance


# --- the patch --------------------------------------------------------------
def draw():
    fill_rect(0, 0, W, H, NAVY)
    # faint halftone dots in the corners, screen-print flavour
    for gy in range(28, 1024, 44):
        for gx in range(28, 1024, 44):
            if math.hypot(gx - 512, gy - 512) > 492:
                fill_circle(gx, gy, 3.2, NAVY2)

    cx = cy = 512
    # patch body: cream rim, stitched edge, navy field, orange pinstripe
    fill_circle(cx, cy, 478, CREAM)
    fill_circle(cx, cy, 452, NAVY2)
    for i in range(72):                       # dashed stitching on the rim
        a = i * math.tau / 72
        if i % 2 == 0:
            thick_line(cx + 464 * math.cos(a), cy + 464 * math.sin(a),
                       cx + 464 * math.cos(a + 0.045), cy + 464 * math.sin(a + 0.045),
                       5, ORANGE)
    ring(cx, cy, 440, 7, ORANGE)
    ring(cx, cy, 424, 2.5, TEAL)

    # star field inside the field
    stars = [(250, 300, 13), (770, 285, 16), (700, 205, 10), (320, 200, 10),
             (815, 430, 11), (205, 455, 11), (760, 640, 9), (255, 655, 9)]
    for sx, sy, sr in stars:
        star(sx, sy, sr, CREAM)
    for sx, sy in [(420, 235), (610, 220), (845, 545), (180, 560), (660, 720), (355, 725)]:
        fill_circle(sx, sy, 4, MUSTARD)

    # curved lettering
    arc_text("NIGHT SHIFT", cx, cy, 392, 74, 13.5, CREAM)
    arc_text("OPERATOR", cx, cy, 404, 64, 12.5, MUSTARD, flip=True)
    star(178, 512, 17, ORANGE)
    star(846, 512, 17, ORANGE)

    # crescent moon cradling the operator from behind-left
    fill_circle(392, 452, 196, MUSTARD)
    fill_circle(452, 408, 172, NAVY2)
    star(330, 330, 20, CREAM)

    # orbit ring sweeping around the head, with a small satellite
    pts = []
    for i in range(121):
        a = i * math.tau / 120
        ex, ey = 300 * math.cos(a), 108 * math.sin(a)
        rot = math.radians(-18)
        pts.append((512 + ex * math.cos(rot) - ey * math.sin(rot),
                    500 + ex * math.sin(rot) + ey * math.cos(rot)))
    polyline(pts + [pts[0]], 7, ORANGE)
    sat = pts[18]
    fill_circle(sat[0], sat[1], 17, CREAM)
    fill_circle(sat[0], sat[1], 17, CREAM)
    ring(sat[0], sat[1], 17, 5, INK)
    fill_circle(sat[0], sat[1], 6, RED)

    # --- the operator: bold robot head, cream shell, dark visor ---
    # antenna
    thick_line(512, 322, 512, 252, 11, CREAM)
    fill_circle(512, 238, 21, RED)
    ring(512, 238, 21, 5, INK)
    fill_circle(505, 231, 6, CREAM)
    # ear dials
    for ex in (372, 652):
        fill_circle(ex, 478, 40, TEAL)
        ring(ex, 478, 40, 7, INK)
        fill_circle(ex, 478, 15, MUSTARD)
        ring(ex, 478, 15, 4, INK)
    # head shell
    rounded_rect(392, 318, 632, 618, 92, CREAM)
    rounded_rect(392, 318, 632, 618, 92, CREAM)
    # shell outline via offset strokes on the straight runs
    thick_line(430, 322, 594, 322, 8, INK)
    thick_line(396, 400, 396, 540, 8, INK)
    thick_line(628, 400, 628, 540, 8, INK)
    thick_line(452, 614, 572, 614, 8, INK)
    # forehead stripe + rivets
    polygon([(430, 368), (594, 368), (606, 398), (418, 398)], ORANGE)
    for rx in (452, 512, 572):
        fill_circle(rx, 383, 7, CREAM)
    # visor
    rounded_rect(428, 420, 596, 548, 56, INK)
    # glowing eyes: calm half-lidded night-shift gaze
    for ex in (478, 546):
        fill_circle(ex, 478, 21, TEAL)
        fill_circle(ex, 478, 21, TEAL)
        fill_circle(ex - 6, 471, 6, CREAM)
    # small contented mouth arc
    mouth = [(512 + 34 * math.cos(a), 512 + 20 * math.sin(a))
             for a in [math.radians(d) for d in range(25, 156, 8)]]
    polyline(mouth, 8, TEAL)
    # cheek vents
    for vx in (452, 560):
        for k in range(3):
            thick_line(vx, 566 + k * 13, vx + 26, 566 + k * 13, 6, TEAL_D)
    # chin plate
    rounded_rect(478, 578, 546, 606, 12, MUSTARD)
    ring(512, 592, 10, 4, INK)

    # neck + collar + chest console panel
    fill_rect(478 * SS, 618 * SS, 546 * SS, 652 * SS, TEAL_D)
    polygon([(408, 716), (616, 716), (576, 648), (448, 648)], TEAL)
    polygon([(408, 716), (616, 716), (576, 648), (448, 648)], TEAL)
    polyline([(408, 716), (448, 648), (576, 648), (616, 716)], 8, INK)
    # chest gauge + indicator lamps
    fill_circle(512, 688, 24, CREAM)
    ring(512, 688, 24, 5, INK)
    thick_line(512, 688, 526, 674, 6, RED)
    fill_circle(512, 688, 5, INK)
    for lx, lc in ((452, MUSTARD), (572, RED)):
        fill_circle(lx, 688, 11, lc)
        ring(lx, 688, 11, 4, INK)

    # front sweep of the orbit ring, passing in front of the collar
    front = [p for p, i in zip(pts, range(121)) if math.sin(i * math.tau / 120) > 0.55]
    if len(front) > 2:
        polyline(front, 7, ORANGE)

    # console desk silhouette, kept clear of the curved OPERATOR lettering
    polygon([(356, 796), (668, 796), (632, 728), (392, 728)], (26, 38, 78))
    polyline([(356, 796), (392, 728)], 6, TEAL_D)
    polyline([(668, 796), (632, 728)], 6, TEAL_D)
    polyline([(392, 728), (632, 728)], 7, TEAL)
    wave = []
    for i in range(61):
        x = 408 + i * 3.4
        y = 752 + 13 * math.sin(i * 0.55) * math.exp(-abs(i - 30) / 26)
        wave.append((x, y))
    polyline(wave, 6, TEAL)
    for lx, lc in ((386, RED), (638, MUSTARD)):
        fill_circle(lx, 752, 9, lc)
        ring(lx, 752, 9, 4, INK)
    # coffee mug on the desk: essential night-shift gear
    rounded_rect(600, 692, 640, 728, 8, RED)
    ring(642, 710, 15, 7, RED, -1.35, 1.35)
    for sx in (612, 628):
        steam = [(sx + 5 * math.sin(k * 1.4), 684 - k * 9) for k in range(4)]
        polyline(steam, 5, CREAM)
    # clock readout on the console: the hour every night shift knows
    flat_text("03:00", 512, 782, 30, 6.5, MUSTARD)


def write_png(path):
    # box-downsample the supersampled buffer to 1024x1024
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072]) for y in range(1024))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    draw()
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote entry.png 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
