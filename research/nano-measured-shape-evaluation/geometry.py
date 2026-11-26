"""Deterministic outline geometry. Accepts pixels/points, never reference labels."""
import numpy as np
from PIL import Image, ImageDraw

def category(ratio):
    return 'ROUND' if ratio < 1.25 else 'OVAL' if ratio < 1.8 else 'ELONGATED'

def measure(mask):
    yx = np.argwhere(mask)
    if len(yx) < 15: raise ValueError('Fewer than 15 outline pixels')
    centered = yx - yx.mean(axis=0)
    _, axes = np.linalg.eigh(np.cov(centered.T))
    lengths = np.ptp(centered @ axes, axis=0) + 1
    major = int(np.argmax(lengths))
    ratio = float(lengths[major] / lengths[1-major])
    vector = axes[:, major]
    angle = float(np.degrees(np.arctan2(vector[0], vector[1])) % 180)
    return {'lengthPx':float(lengths[major]), 'widthPx':float(lengths[1-major]),
            'ratio':ratio, 'angleDegreesClockwiseFromRight':angle,
            'pixels':len(yx), 'codeCategory':category(ratio)}

def polygon_mask(points, width, height):
    if len(points) < 3: raise ValueError('At least three trace points required')
    p = np.asarray(points, dtype=float)
    if p.shape != (len(points), 2) or not np.isfinite(p).all():
        raise ValueError('Invalid points')
    if (p < 0).any() or (p[:,0] >= width).any() or (p[:,1] >= height).any():
        raise ValueError('Trace points outside image')
    # Reject crossing/touching non-neighbour segments, including collinear overlap.
    def cross(a,b,c):
        u,v=b-a,c-a
        return float(u[0]*v[1]-u[1]*v[0])
    def intersects(a,b,c,d):
        if np.any(np.maximum(np.minimum(a,b),np.minimum(c,d)) > np.minimum(np.maximum(a,b),np.maximum(c,d)) + 1e-9): return False
        return cross(a,b,c)*cross(a,b,d) <= 1e-9 and cross(c,d,a)*cross(c,d,b) <= 1e-9
    n=len(p)
    for i in range(n):
        if np.linalg.norm(p[i]-p[(i+1)%n]) < .01: raise ValueError('Repeated adjacent points')
        for j in range(i+1,n):
            if j==i+1 or (i==0 and j==n-1): continue
            if intersects(p[i],p[(i+1)%n],p[j],p[(j+1)%n]): raise ValueError('Trace crosses itself')
    im=Image.new('L',(width,height));ImageDraw.Draw(im).polygon([tuple(x) for x in p],fill=255)
    mask=np.asarray(im)>0
    if mask.mean() > .5: raise ValueError('Trace covers more than half the photo')
    measure(mask)
    return mask

def supplied(measurement):
    # Fixed precision, with category decided from full precision before formatting.
    return ('Computed outline measurements (image pixels, not physical size): '
            f'length={measurement["lengthPx"]:.3f} px; width={measurement["widthPx"]:.3f} px; '
            f'length/width={measurement["ratio"]:.6f}; '
            f'axis angle={measurement["angleDegreesClockwiseFromRight"]:.3f} degrees clockwise from image right, modulo 180. '
            f'CODE CATEGORY: {measurement["codeCategory"]}.')

