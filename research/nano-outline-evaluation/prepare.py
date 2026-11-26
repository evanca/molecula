"""Prepare development only; all masks retained before any model answer."""
import platform
import numpy as np
import PIL
from PIL import Image, ImageDraw
from common import *
from silhouette import extract, neighbors

if (ROOT/'prepared.json').exists():raise SystemExit('Refusing to overwrite prepared evidence')
(ROOT/'masks').mkdir(exist_ok=True);(ROOT/'figures').mkdir(exist_ok=True)
split=load('data/split.json',PRIOR);rows={r['isic_id']:r for r in load('data/sample.json',BASE)['images']}
records={};tiles=[]
for n,id in enumerate(split['developmentIds'],1):
    path=image_path(id);assert sha(path.read_bytes())==rows[id]['sha256']
    stats,mask=extract(path);im=Image.open(path).convert('RGB')
    silhouette=Image.fromarray(np.where(mask,0,255).astype('uint8'))
    dest=ROOT/'masks'/f'{id}.png';silhouette.save(dest)
    edge=mask&~np.logical_and.reduce(neighbors(mask));overlay=np.array(im);overlay[edge]=[0,255,150]
    tile=Image.new('RGB',(690,270),'white');d=ImageDraw.Draw(tile)
    d.text((8,8),f'T{n:02} {id} | auto: {stats["automaticUsable"]}',fill='black')
    for j,img in enumerate([im,Image.fromarray(overlay),silhouette.convert('RGB')]):
        img.thumbnail((218,218),Image.Resampling.NEAREST);tile.paste(img,(j*230+6,36))
    d.text((8,252),', '.join(stats['automaticRejectReasons']) or 'Automatic checks pass',fill='black');tiles.append(tile)
    records[id]={**stats,'sourceFile':str(path.relative_to(ROOT.parent.parent)),
      'sourceSha256':sha(path.read_bytes()),'width':im.width,'height':im.height,
      'sourceRGBSha256':sha(im.tobytes()),'maskFile':f'masks/{id}.png','maskSha256':sha(dest.read_bytes()),
      'binaryMaskSha256':sha(mask.tobytes()),'maskPixels':int(mask.sum())}
for start in range(0,24,8):
    sheet=Image.new('RGB',(1380,1080),'#ddd')
    for j,t in enumerate(tiles[start:start+8]):sheet.paste(t,((j%2)*690,(j//2)*270))
    sheet.save(ROOT/'figures'/f'qc-{start//8+1}.png')
save('prepared.json',{'createdAt':now(),'developmentOnly':True,'reservedPixelsOpened':0,
 'versions':{'python':platform.python_version(),'numpy':np.__version__,'pillow':PIL.__version__},
 'implementationHashes':{str(f):sha((ROOT/f).read_bytes()) for f in ['evaluation-plan.md','parameters.json','silhouette.py','prepare.py','../nano-feature-retrieval-evaluation/shape_features.py']},
 'splitSha256':sha((PRIOR/'data/split.json').read_bytes()),'images':records})
print({'prepared':len(records),'automaticPass':sum(r['automaticUsable'] for r in records.values())})
