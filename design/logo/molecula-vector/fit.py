"""Fit each logo part to the owner's raster (soft-mask least squares), save params.json."""
import json
import sys
import numpy as np
from PIL import Image
from scipy.optimize import minimize
from geom import render
from letters import INIT, BOX, part

src = np.array(Image.open('../molecula-logo-original.png').convert('RGBA')).astype(float)
alpha = src[..., 3] / 255
rust = alpha * (src[..., 0] > 110)
dark = alpha * (src[..., 0] <= 110)

names = sys.argv[1:] or list(INIT)
try:
    done = json.load(open('params.json'))
except FileNotFoundError:
    done = {}

for name in names:
    keys = list(INIT[name])
    x0 = np.array([done.get(name, INIT[name])[k] for k in keys])
    bx = BOX[name]
    target = (rust if name == 'M' else dark)[bx[1]:bx[3], bx[0]:bx[2]]

    def loss(x):
        p = dict(zip(keys, x))
        try:
            paths, dots, w = part(name, p)
            img = render(paths, dots, w, bx)
        except Exception:
            return 1e9
        return float(((img - target) ** 2).sum())

    before = loss(x0)
    res = minimize(loss, x0, method='Powell', options={'xtol': 0.05, 'ftol': 1e-4, 'maxfev': 4000})
    p = dict(zip(keys, [round(float(v), 2) for v in res.x]))
    done[name] = p
    area = float(target.sum())
    print(f'{name}: loss {before:.0f} -> {res.fun:.0f}  (target area {area:.0f}, err {res.fun / area:.3%})', p)
    json.dump(done, open('params.json', 'w'), indent=1)
