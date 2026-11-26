"""molecula logo parts as parameterised stroke geometry (source-image coordinates)."""
from geom import line, arc, cubic, fillet_poly, crotch_patch

W = 34.6   # wordmark stroke
TOP, BASE = 302.3, 427.9  # wordmark stroke-centre x-height and baseline

# name: (initial params, window box)
INIT = {
    'M': dict(w=53.5, xl=217.5, xr=455.5, yb=421.3, yt=236.0, xv=337.0, yv=362.0, rt=18.0, rv=10.0, ri=8.0, riv=8.0,
              dx=510.5, dy=214.5, dr=27.5),
    'm': dict(x1=614.1, x2=712.9, x3=811.2, yt=304.4, yb=428.5, ya=372.0, v1=75.0, h2=55.0, yj=360.0),
    'o': dict(cx=930.5, cy=365.6, r=65.0),
    'l1': dict(x=1051.0, y0=244.8, y1=BASE),
    'e': dict(cx=1170.9, cy=367.5, r=65.6, a1=-315.3, by=366.3, bw=28.0, bl=1112.8),
    'c': dict(cx=1349.0, cy=366.0, r=65.0, a0=-38.0, a1=-322.0),
    'u': dict(x1=1447.9, x2=1558.1, yt=303.8, yb=429.5, ya=362.0, v1=75.0, h2=55.0, yj=372.0),
    'l2': dict(x=1619.0, y0=244.8, y1=BASE),
    'a': dict(cx=1739.8, cy=366.0, r=65.2, xs=1804.8, yt=TOP, yb=BASE),
}

BOX = {
    'M': (176, 172, 556, 462), 'm': (586, 270, 840, 458), 'o': (838, 272, 1024, 458),
    'l1': (1024, 216, 1078, 456), 'e': (1080, 272, 1258, 458), 'c': (1256, 272, 1418, 460),
    'u': (1420, 274, 1586, 458), 'l2': (1592, 216, 1646, 456), 'a': (1647, 272, 1832, 458),
}


def part(name, p):
    """-> (paths, dots, stroke width)"""
    if name == 'M':
        poly = [(p['xl'], p['yb']), (p['xl'], p['yt']), (p['xv'], p['yv']), (p['xr'], p['yt']), (p['xr'], p['yb'])]
        patches = [('poly', crotch_patch(poly[i - 1], poly[i], poly[i + 1], p['w'], r))
                   for i, r in ((1, p['ri']), (2, p['riv']), (3, p['ri']))]
        return [fillet_poly(poly, [p['rt'], p['rv'], p['rt']])], [((p['dx'], p['dy']), p['dr'])] + patches, p['w']
    if name == 'm':
        paths = [[line((p['x1'], p['yt']), (p['x1'], p['yb']))]]
        for xa, xb in ((p['x1'], p['x2']), (p['x2'], p['x3'])):
            paths.append([cubic((xa, p['ya']), (xa, p['ya'] - p['v1']), (xb, p['yj'] - p['h2']), (xb, p['yj'])),
                          line((xb, p['yj']), (xb, p['yb']))])
        return paths, [], W
    if name == 'u':
        # an m-arch turned 180 degrees: left stem runs down into the bowl, right stem is full height
        paths = [[line((p['x1'], p['yt']), (p['x1'], p['yj'])),
                  cubic((p['x1'], p['yj']), (p['x1'], p['yj'] + p['h2']), (p['x2'], p['ya'] + p['v1']), (p['x2'], p['ya']))],
                 [line((p['x2'], p['yt']), (p['x2'], p['yb']))]]
        return paths, [], W
    if name == 'o':
        return [[arc((p['cx'], p['cy']), p['r'], 0, 360)]], [], W
    if name in ('l1', 'l2'):
        return [[line((p['x'], p['y0']), (p['x'], p['y1']))]], [], W
    if name == 'e':
        import math
        # bowl starts where the bar meets the right side; the bar is thinner than the bowl
        ys = p['by'] + p['bw'] / 2 - W / 2   # bowl end-cap bottom = bar bottom
        a0 = math.degrees(math.asin(max(-1, min(1, (ys - p['cy']) / p['r']))))
        bx_r = p['cx'] + p['r'] * math.cos(math.radians(a0))
        return [[arc((p['cx'], p['cy']), p['r'], a0, p['a1'])],
                ([line((p['bl'], p['by']), (bx_r, p['by']))], p['bw'])], [], W
    if name == 'c':
        return [[arc((p['cx'], p['cy']), p['r'], p['a0'], p['a1'])]], [], W
    if name == 'a':
        return [[arc((p['cx'], p['cy']), p['r'], 0, 360)], [line((p['xs'], p['yt']), (p['xs'], p['yb']))]], [], W
    raise KeyError(name)
