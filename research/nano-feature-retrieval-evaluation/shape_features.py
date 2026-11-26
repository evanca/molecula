"""Experimental pixel-only contour proposal, never a ground-truth segmentation."""
import math
import numpy as np
from PIL import Image, ImageFilter

def component(mask):
    h,w=mask.shape; seen=np.zeros_like(mask); found=[]
    for sy,sx in zip(*np.where(mask)):
        if seen[sy,sx]: continue
        todo=[(sy,sx)]; seen[sy,sx]=1; pts=[]
        while todo:
            y,x=todo.pop(); pts.append((y,x))
            for yy,xx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
                if 0<=yy<h and 0<=xx<w and mask[yy,xx] and not seen[yy,xx]:
                    seen[yy,xx]=1; todo.append((yy,xx))
        p=np.array(pts); cy,cx=p.mean(axis=0)
        if .2*h<cy<.8*h and .2*w<cx<.8*w:
            found.append((len(p)/(1+10*((cy/h-.5)**2+(cx/w-.5)**2)),p))
    out=np.zeros_like(mask)
    if found:
        p=max(found,key=lambda x:x[0])[1];out[p[:,0],p[:,1]]=1
    return out

def measure(mask):
    yx=np.argwhere(mask); h,w=mask.shape
    if len(yx)<15: return None
    centered=yx-yx.mean(axis=0); eig,axes=np.linalg.eigh(np.cov(centered.T))
    projected=centered@axes
    lengths=np.ptp(projected,axis=0)+1
    ratio=float(max(lengths)/min(lengths))
    return {'ratio':ratio,'areaFraction':float(mask.mean()),'pixels':len(yx),
            'bbox':[int(yx[:,1].min()),int(yx[:,0].min()),int(yx[:,1].max()+1),int(yx[:,0].max()+1)],
            'touchesEdge':bool(np.any(yx[:,0]<3)|np.any(yx[:,1]<3)|np.any(yx[:,0]>=h-3)|np.any(yx[:,1]>=w-3))}

def extract(path):
    im=Image.open(path).convert('RGB');a=np.array(im.filter(ImageFilter.GaussianBlur(1.2)),float)
    h,w=a.shape[:2]; y,x=np.mgrid[:h,:w];xx=x/w-.5;yy=y/h-.5
    skin=(a.mean(2)>35);ring=(np.maximum(abs(xx),abs(yy))>.32)&skin
    design=np.stack([np.ones_like(xx),xx,yy],axis=2)
    # Green-channel background plane: no target annotation or metadata.
    coef=np.linalg.lstsq(design[ring],a[:,:,1][ring],rcond=None)[0]
    contrast=design@coef-a[:,:,1];central=(abs(xx)<.24)&(abs(yy)<.24)&skin
    peak=float(np.percentile(contrast[central],95)); masks=[];stats=[]
    for fraction in [.35,.45,.55]:
        m=component((contrast>max(5,peak*fraction))&skin)
        masks.append(m);stats.append(measure(m))
    mid=stats[1]; reasons=[]
    if peak<12: reasons.append('weak contrast')
    if any(s is None for s in stats): reasons.append('tiny/missing component')
    else:
        ratios=[s['ratio'] for s in stats];areas=[s['pixels'] for s in stats]
        if max(ratios)/min(ratios)>1.25: reasons.append('unstable axis ratio')
        if max(areas)/min(areas)>2: reasons.append('unstable area')
        if any(s['touchesEdge'] for s in stats): reasons.append('boundary touches frame')
        if not .006<mid['areaFraction']<.35: reasons.append('implausible area')
    return {'algorithm':'green-plane-v1','peakContrast':peak,'thresholdMeasurements':stats,
            'measurement':mid,'automaticUsable':not reasons,'automaticRejectReasons':reasons},masks[1]
