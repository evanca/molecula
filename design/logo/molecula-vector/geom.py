"""Stroke geometry for the molecula logo: primitives, sampling, soft rendering, SVG output."""
import math
import numpy as np
from scipy.spatial import cKDTree


def line(p0, p1):
    return ('L', tuple(p0), tuple(p1))


def arc(c, r, a0, a1):
    """Circular arc, angles in degrees, y-down (positive = clockwise on screen)."""
    return ('A', tuple(c), r, a0, a1)


def cubic(p0, p1, p2, p3):
    return ('C', tuple(p0), tuple(p1), tuple(p2), tuple(p3))


def seg_start(s):
    if s[0] == 'A':
        c, r, a0 = s[1], s[2], math.radians(s[3])
        return (c[0] + r * math.cos(a0), c[1] + r * math.sin(a0))
    return s[1]


def seg_end(s):
    if s[0] == 'A':
        c, r, a1 = s[1], s[2], math.radians(s[4])
        return (c[0] + r * math.cos(a1), c[1] + r * math.sin(a1))
    return s[-1]


def sample(s, step=0.35):
    if s[0] == 'L':
        p0, p1 = np.array(s[1]), np.array(s[2])
        n = max(2, int(np.linalg.norm(p1 - p0) / step) + 1)
        t = np.linspace(0, 1, n)[:, None]
        return p0 + (p1 - p0) * t
    if s[0] == 'A':
        c, r, a0, a1 = s[1], s[2], math.radians(s[3]), math.radians(s[4])
        n = max(2, int(abs(a1 - a0) * r / step) + 1)
        a = np.linspace(a0, a1, n)
        return np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)], 1)
    p = [np.array(q) for q in s[1:]]
    approx = sum(np.linalg.norm(p[i + 1] - p[i]) for i in range(3))
    n = max(2, int(approx / step) + 1)
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3) * p[0] + 3 * ((1 - t) ** 2) * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]


def fillet_poly(points, radii):
    """Polyline with circular fillets at interior corners -> list of L/A segments."""
    pts = [np.array(p, float) for p in points]
    segs = []
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u1 = (a - b) / np.linalg.norm(a - b)
        u2 = (c - b) / np.linalg.norm(c - b)
        phi = math.acos(max(-1, min(1, float(u1 @ u2)))) / 2
        rad = radii[i - 1]
        t = rad / math.tan(phi)
        t1, t2 = b + u1 * t, b + u2 * t
        bis = (u1 + u2) / np.linalg.norm(u1 + u2)
        cen = b + bis * rad / math.sin(phi)
        segs.append(line(cur, t1))
        a0 = math.degrees(math.atan2(t1[1] - cen[1], t1[0] - cen[0]))
        a1 = math.degrees(math.atan2(t2[1] - cen[1], t2[0] - cen[0]))
        d = (a1 - a0 + 540) % 360 - 180  # shortest way round
        segs.append(arc(cen, rad, a0, a0 + d))
        cur = t2
    segs.append(line(cur, pts[-1]))
    return segs


def render(paths, dots, width, box):
    """Soft alpha of stroked paths (round caps/joins) plus filled dots, inside box=(x0,y0,x1,y1).
    A path may be a (segments, own_width) tuple to override the part's stroke width."""
    x0, y0, x1, y1 = box
    ys, xs = np.mgrid[y0:y1, x0:x1]
    pix = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
    out = np.zeros(len(pix))
    for p in paths:
        segs, w = p if isinstance(p, tuple) else (p, width)
        pts = np.concatenate([sample(s) for s in segs])
        d, _ = cKDTree(pts).query(pix)
        out = np.maximum(out, np.clip(w / 2 - d + 0.5, 0, 1))
    for dot in dots:
        if dot[0] == 'poly':
            out = np.maximum(out, poly_alpha(dot[1], box).ravel())
            continue
        c, r = dot
        d = np.hypot(pix[:, 0] - c[0], pix[:, 1] - c[1])
        out = np.maximum(out, np.clip(r - d + 0.5, 0, 1))
    return out.reshape(ys.shape)


def fmt(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s


def svg_d(path, ox=0.0, oy=0.0):
    out = []
    pen = None
    for s in path:
        st = seg_start(s)
        if pen is None or math.dist(pen, st) > 0.05:
            out.append(f'M{fmt(st[0] - ox)} {fmt(st[1] - oy)}')
        if s[0] == 'L':
            out.append(f'L{fmt(s[2][0] - ox)} {fmt(s[2][1] - oy)}')
        elif s[0] == 'C':
            out.append('C' + ' '.join(f'{fmt(p[0] - ox)} {fmt(p[1] - oy)}' for p in s[2:]))
        else:
            c, r, a0, a1 = s[1:]
            sweep = 1 if a1 > a0 else 0
            span = abs(a1 - a0)
            if span >= 359.9:  # full circle: two halves
                mid = (a0 + a1) / 2
                for part in (arc(c, r, a0, mid), arc(c, r, mid, a1)):
                    e = seg_end(part)
                    out.append(f'A{fmt(r)} {fmt(r)} 0 0 {sweep} {fmt(e[0] - ox)} {fmt(e[1] - oy)}')
            else:
                e = seg_end(s)
                large = 1 if span > 180 else 0
                out.append(f'A{fmt(r)} {fmt(r)} 0 {large} {sweep} {fmt(e[0] - ox)} {fmt(e[1] - oy)}')
        pen = seg_end(s)
    return ''.join(out)


def crotch_patch(a, b, c, width, ri):
    """Filled fillet of radius ri in the inner corner of a stroked corner a-b-c.
    Returns the outline as a point list (closed)."""
    a, b, c = (np.array(p, float) for p in (a, b, c))
    u1 = (a - b) / np.linalg.norm(a - b)
    u2 = (c - b) / np.linalg.norm(c - b)
    phi = math.acos(max(-1, min(1, float(u1 @ u2)))) / 2
    bis = (u1 + u2) / np.linalg.norm(u1 + u2)
    q = b + bis * (width / 2) / math.sin(phi)          # sharp inner corner of the stroke
    t = ri / math.tan(phi)
    t1, t2 = q + u1 * t, q + u2 * t
    cen = q + bis * ri / math.sin(phi)
    a0 = math.atan2(t1[1] - cen[1], t1[0] - cen[0])
    a1 = math.atan2(t2[1] - cen[1], t2[0] - cen[0])
    d = (a1 - a0 + 3 * math.pi) % (2 * math.pi) - math.pi
    ang = np.linspace(a0, a0 + d, 24)
    arcpts = np.stack([cen[0] + ri * np.cos(ang), cen[1] + ri * np.sin(ang)], 1)
    # tuck the straight edges 2px under the stroke so no anti-aliasing seam shows
    def inward(u):
        n = bis - (bis @ u) * u
        return n / np.linalg.norm(n)
    qi = q - bis * 3
    t1i, t2i = t1 - inward(u1) * 2, t2 - inward(u2) * 2
    return np.vstack([qi, t1i, arcpts, t2i, qi])


def poly_alpha(poly, box, ss=4):
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = box
    im = Image.new('L', ((x1 - x0) * ss, (y1 - y0) * ss), 0)
    ImageDraw.Draw(im).polygon([((x - x0) * ss, (y - y0) * ss) for x, y in poly], fill=255)
    im = im.resize((x1 - x0, y1 - y0), Image.BOX)
    return np.asarray(im, float) / 255


def poly_d(poly, ox=0.0, oy=0.0):
    pts = ' '.join(f'{fmt(x - ox)} {fmt(y - oy)}' for x, y in poly[:-1])
    return f'M{pts}Z'
