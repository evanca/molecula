"""Calculate visual pixel ratios and render reference figures; never alter inputs."""
import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DIRECTORY = Path(__file__).resolve().parent
BASELINE = json.loads((DIRECTORY.parent / 'responses.json').read_text())
SOURCE = Path(BASELINE['sourceDirectory'])
RECORD_PATH = DIRECTORY / 'measurements.json'
RECORD = json.loads(RECORD_PATH.read_text())
FONT_PATH = '/System/Library/Fonts/Supplemental/Arial.ttf'
FONT = ImageFont.truetype(FONT_PATH, 22)
COLORS = {'spot': '#c90052', 'ruler': '#005bb5'}


def reference_figure(item, photo):
    left, top, right, bottom = item['roiPx']
    figure = photo.crop((left, top, right, bottom)).convert('RGB')
    draw = ImageDraw.Draw(figure)
    for kind in ['spot', 'ruler']:
        points = [(x-left, y-top) for x, y in item[kind + 'EndpointsPx']]
        color = COLORS[kind]
        draw.line(points, fill='white', width=8)
        draw.line(points, fill=color, width=4)
        for point in points:
            x, y = point
            draw.ellipse((x-6,y-6,x+6,y+6), fill=color, outline='white', width=2)
    figure.thumbnail((720,720), Image.Resampling.LANCZOS)
    canvas = Image.new('RGB',(max(figure.width,540),figure.height+86),'white')
    canvas.paste(figure,((canvas.width-figure.width)//2,0))
    draw=ImageDraw.Draw(canvas)
    data=item['computed']
    draw.text((12,figure.height+8),f"Spot: {data['spotSpanPx']:.1f} px",font=FONT,fill=COLORS['spot'])
    draw.text((12,figure.height+36),f"Reference: {item['rulerDistanceMm']} mm = {data['rulerSpanPx']:.1f} px",font=FONT,fill=COLORS['ruler'])
    canvas.save(DIRECTORY / item['referenceFigure'],format='WEBP',quality=86)


for item in RECORD['images']:
    raw=(SOURCE/item['file']).read_bytes()
    expected=next(i for i in BASELINE['images'] if i['file']==item['file'])
    item['sourceSha256']=hashlib.sha256(raw).hexdigest()
    assert item['sourceSha256']==expected['sha256']
    spot=math.dist(*item['spotEndpointsPx'])
    ruler=math.dist(*item['rulerEndpointsPx'])
    diameter=spot/ruler*item['rulerDistanceMm']
    item['computed']={'spotSpanPx':round(spot,4),'rulerSpanPx':round(ruler,4),
                      'pixelsPerMm':round(ruler/item['rulerDistanceMm'],4),
                      'diameterMm':round(diameter,4)}
    assert item['rangeMm'][0] <= diameter <= item['rangeMm'][1]
    assert abs(item['estimateMm']-diameter)<=0.5
    item['referenceFigure']=item['file'].split('-')[0]+'-reference.webp'
    with Image.open(SOURCE/item['file']) as photo:
        assert photo.size==(expected['width'],expected['height'])
        reference_figure(item,photo)
    print(item['file'],f"{spot:.1f} / {ruler:.1f} × {item['rulerDistanceMm']} = {diameter:.2f} mm; estimate {item['estimateMm']} mm")

RECORD_PATH.write_text(json.dumps(RECORD,ensure_ascii=False,indent=2)+'\n')
