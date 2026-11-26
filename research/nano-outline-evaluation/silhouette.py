"""Pixel-only proposal. No labels or archive measurements are accepted here."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from common import load, PRIOR
sys.path.insert(0, str(PRIOR))
from shape_features import component, measure

def neighbors(a, fill=False):
    p=np.pad(a,1,constant_values=fill)
    return [a,p[:-2,1:-1],p[2:,1:-1],p[1:-1,:-2],p[1:-1,2:]]

def clean(mask):
    eroded=np.logical_and.reduce(neighbors(mask))
    opened=np.logical_or.reduce(neighbors(eroded))
    main=component(opened)
    # Flood background from the frame; only enclosed holes are filled.
    h,w=main.shape; outside=np.zeros_like(main); todo=[]
    for y,x in [(0,x) for x in range(w)]+[(h-1,x) for x in range(w)]+[(y,0) for y in range(h)]+[(y,w-1) for y in range(h)]:
        if not main[y,x] and not outside[y,x]: outside[y,x]=True;todo.append((y,x))
    while todo:
        y,x=todo.pop()
        for yy,xx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
            if 0<=yy<h and 0<=xx<w and not main[yy,xx] and not outside[yy,xx]:
                outside[yy,xx]=True;todo.append((yy,xx))
    return ~outside

def extract(path):
    p=load('parameters.json')
    im=Image.open(path).convert('RGB')
    a=np.array(im.filter(ImageFilter.GaussianBlur(p['gaussianSigma'])),float)
    h,w=a.shape[:2]; y,x=np.mgrid[:h,:w];xx=x/w-.5;yy=y/h-.5
    skin=a.mean(2)>35;ring=(np.maximum(abs(xx),abs(yy))>.32)&skin
    design=np.stack([np.ones_like(xx),xx,yy],axis=2)
    coef=np.linalg.lstsq(design[ring],a[:,:,1][ring],rcond=None)[0]
    contrast=design@coef-a[:,:,1];central=(abs(xx)<.24)&(abs(yy)<.24)&skin
    peak=float(np.percentile(contrast[central],95))
    masks=[clean((contrast>max(p['minimumThreshold'],peak*f))&skin) for f in p['fractions']]
    stats=[measure(m) for m in masks];mid=stats[p['selectedIndex']];reasons=[]
    if peak<p['minimumPeakContrast']:reasons.append('weak contrast')
    if any(s is None for s in stats):reasons.append('tiny/missing component')
    else:
        if max(s['ratio'] for s in stats)/min(s['ratio'] for s in stats)>p['maximumRatioSpread']:reasons.append('unstable axis ratio')
        if max(s['pixels'] for s in stats)/min(s['pixels'] for s in stats)>p['maximumAreaSpread']:reasons.append('unstable area')
        if any(s['touchesEdge'] for s in stats):reasons.append('boundary touches frame')
        lo,hi=p['areaFractionRange']
        if not lo<mid['areaFraction']<hi:reasons.append('implausible area')
    return {'algorithm':p['algorithm'],'peakContrast':peak,'thresholdMeasurements':stats,
            'automaticUsable':not reasons,'automaticRejectReasons':reasons},masks[p['selectedIndex']]
