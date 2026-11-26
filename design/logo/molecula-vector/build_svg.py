"""Rebuild ../molecula-logo.svg, ../molecula-mark.svg and ../molecula-favicon.svg from params.json (fit.py refits it to the original)."""
import json
import numpy as np
from PIL import Image
from geom import svg_d, fmt, poly_d
from letters import part

BLUE, INK = '#2F68B5', '#2B1C15'
params = json.load(open('params.json'))
src = np.array(Image.open('../molecula-logo-original.png').convert('RGBA')).astype(int)
op = src[..., 3] > 250
for name, sel in (('original mark', op & (src[..., 0] > 110)), ('original wordmark', op & (src[..., 0] <= 110))):
    print(name, '#%02X%02X%02X' % tuple(int(v) for v in np.median(src[sel][:, :3], 0)))

WORD = ['m', 'o', 'l1', 'e', 'c', 'u', 'l2', 'a']
IDS = {'l1': 'l-1', 'l2': 'l-2'}


def mark_elems(ox, oy, indent='  '):
    paths, dots, w = part('M', params['M'])
    (c, r), *patches = dots
    names = ['m-inner-left', 'm-inner-v', 'm-inner-right']
    return [f'{indent}<path id="m-stroke" d="{svg_d(paths[0], ox, oy)}" stroke-width="{fmt(w)}"/>',
            *[f'{indent}<path id="{n}" d="{poly_d(pp[1], ox, oy)}" stroke="none" fill="{BLUE}"/>' for n, pp in zip(names, patches)],
            f'{indent}<circle id="m-dot" cx="{fmt(c[0] - ox)}" cy="{fmt(c[1] - oy)}" r="{fmt(r)}" stroke="none" fill="{BLUE}"/>']


def word_elems(ox, oy, indent='  '):
    out = []
    for n in WORD:
        paths, _, w = part(n, params[n])
        for i, p in enumerate(paths):
            segs, pw = p if isinstance(p, tuple) else (p, w)
            pid = f'{IDS.get(n, n)}-{i + 1}' if len(paths) > 1 else IDS.get(n, n)
            sw = '' if abs(pw - 34.6) < 0.01 else f' stroke-width="{fmt(pw)}"'
            out.append(f'{indent}<path id="{pid}" d="{svg_d(segs, ox, oy)}"{sw}/>')
    return out


STROKE = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'

# lockup: visible ink spans x 190..1824, y 186..450 in source pixels
ox, oy, vw, vh = 182, 178, 1650, 280
lockup = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" width="{vw // 5}" height="{vh // 5}" role="img" aria-labelledby="title">',
          '<title id="title">molecula</title>',
          f'<g id="mark" {STROKE} stroke="{BLUE}">', *mark_elems(ox, oy), '</g>',
          f'<g id="wordmark" {STROKE} stroke="{INK}" stroke-width="34.6">', *word_elems(ox, oy), '</g>',
          '</svg>']
open('../molecula-logo.svg', 'w').write('\n'.join(lockup) + '\n')

# mark only: visible 190..540 x 186..450 -> square 360, centred
side = 360
mx, my = 190 + 350 / 2 - side / 2, 186 + 264 / 2 - side / 2
mark = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}" width="64" height="64" role="img" aria-labelledby="title">',
        '<title id="title">molecula</title>',
        f'<g id="mark" {STROKE} stroke="{BLUE}">', *mark_elems(mx, my), '</g>', '</svg>']
open('../molecula-mark.svg', 'w').write('\n'.join(mark) + '\n')

# favicon: same mark, a little more air so it survives 16px
side_f = 400
fx, fy = 190 + 350 / 2 - side_f / 2, 186 + 264 / 2 - side_f / 2
fav = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side_f} {side_f}" width="32" height="32">',
       f'<g {STROKE} stroke="{BLUE}">', *mark_elems(fx, fy), '</g>', '</svg>']
open('../molecula-favicon.svg', 'w').write('\n'.join(fav) + '\n')
for f in ('../molecula-logo.svg', '../molecula-mark.svg', '../molecula-favicon.svg'):
    print(f, len(open(f).read()), 'bytes')
