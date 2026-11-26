"""Prepare outline evidence for reference candidates and development targets only."""
from PIL import Image, ImageDraw
from common import *
from shape_features import extract
split=load('data/split.json'); records={}
for role,ids in [('reference',split['candidateIds']),('development',split['developmentIds'])]:
    for page in range((len(ids)+7)//8):
        canvas=Image.new('RGB',(1440,760),'#f5f5f2');d=ImageDraw.Draw(canvas)
        for n,id in enumerate(ids[page*8:(page+1)*8]):
            record,mask=extract(image_path(id)); records[id]=record
            im=Image.open(image_path(id)).convert('RGB'); overlay=im.copy();pix=overlay.load()
            h,w=mask.shape
            for y in range(1,h-1):
                for x in range(1,w-1):
                    if mask[y,x] and not (mask[y-1,x] and mask[y+1,x] and mask[y,x-1] and mask[y,x+1]):pix[x,y]=(0,255,150)
            x=n%4*360;y=n//4*380
            canvas.paste(im.resize((170,260)),(x+5,y+35)) if False else None
            canvas.paste(im.resize((170,170)),(x+5,y+35));canvas.paste(overlay.resize((170,170)),(x+185,y+35))
            m=record['measurement']; ratio=round(m['ratio'],2) if m else None
            d.text((x+5,y+5),f'{role[0].upper()}{page*8+n+1:02d} {id}',fill='black')
            d.text((x+5,y+220),f'Ratio {ratio} | auto {record["automaticUsable"]}',fill='black')
            for j,r in enumerate(record['automaticRejectReasons']):d.text((x+5,y+245+j*20),r,fill='black')
        canvas.save(ROOT/'figures'/f'{role}-outlines-{page+1}.png')
save('data/features.json',{'createdAt':now(),'implementationSha256':sha((ROOT/'shape_features.py').read_bytes()),'images':records})
print('Saved 48 reference and 24 development proposals; holdout pixels not opened.')
