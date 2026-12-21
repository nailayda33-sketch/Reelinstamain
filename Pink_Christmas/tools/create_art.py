from PIL import Image,ImageDraw,ImageFont,ImageFilter
from fontTools.ttLib import TTFont
from bidi.algorithm import get_display
import arabic_reshaper, random
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'graphics'; W,H=1080,1920
font=TTFont(p/'font.woff2');font.flavor=None;font.save(p/'font.ttf')
im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im); f=ImageFont.truetype(str(p/'font.ttf'),80); small=ImageFont.load_default(size=34)
s=get_display(arabic_reshaper.reshape('زمستونِ صورتی')); b=d.textbbox((0,0),s,font=f,stroke_width=1);x=(W-(b[2]-b[0]))//2
for off in [(2,3),(0,0)]:
 d.text((x+off[0],1200+off[1]),s,font=f,fill=(60,27,47,190) if off!=(0,0) else (255,235,244,255),stroke_width=1,stroke_fill=(70,32,52,150))
a='@ayda.nailroom';w=d.textlength(a,font=small);d.text(((W-w)/2,1320),a,font=small,fill=(248,220,230,240)); im.save(p/'title.png')
# Layers are restricted to frame edges/top to avoid covering the nails; no fake masking.
rng=random.Random(1221)
for kind,count,rad,blur in [('snow_far',200,(1,3),0),('snow_mid',70,(3,5),0),('snow_near',20,(6,12),5)]:
 im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
 for i in range(count):
  x=rng.choice([rng.randrange(0,120),rng.randrange(960,1080)]);y=rng.randrange(60,1800);r=rng.randrange(rad[0],rad[1]+1);d.ellipse((x-r,y-r,x+r,y+r),fill=(255,239,247,rng.randrange(80,220)))
 if blur:im=im.filter(ImageFilter.GaussianBlur(blur))
 im.save(p/(kind+'.png'))
# Cinematic bokeh confined to curtain edges
im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
for i in range(24):
 x=rng.choice([rng.randint(0,90),rng.randint(990,1080)]);y=rng.randint(80,1840);r=rng.randint(10,28);d.ellipse((x-r,y-r,x+r,y+r),fill=(255,194,178,rng.randint(35,90)))
im=im.filter(ImageFilter.GaussianBlur(15));im.save(p/'bokeh.png')
