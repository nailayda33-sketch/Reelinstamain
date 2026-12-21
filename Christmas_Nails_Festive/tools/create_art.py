from PIL import Image,ImageDraw,ImageFont,ImageFilter
from pathlib import Path
import math,random,arabic_reshaper
from bidi.algorithm import get_display
P=Path(__file__).resolve().parents[1]/'graphics'; W,H=720,1280
# editorial stripe border, garlands and hanging ornaments
im=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(im)
for x in (0,700):
 d.rectangle((x,0,x+19,H), fill=(245,240,226,240))
 for y in range(-50,H+50,64): d.polygon([(x,y),(x+20,y+18),(x+20,y+42),(x,y+24)],fill=(173,12,44,240))
d.arc((-60,-90,780,192),0,180, fill=(213,174,91,255),width=4)
for x,y,r,c in [(115,132,20,(191,20,55,245)),(595,130,22,(191,20,55,245)),(215,174,10,(242,210,150,230)),(507,174,10,(242,210,150,230))]:
 d.line((x,y-47,x,y-r),fill=(222,189,123,230),width=2);d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=(249,220,165,255),width=2);d.ellipse((x-r//2,y-r//2,x-r//3,y-r//3),fill=(255,255,255,200))
im.save(P/'frame.png')
# snowfall transparent overlay, made twice as high so there is no hard reset
im=Image.new('RGBA',(W,2560));d=ImageDraw.Draw(im);rng=random.Random(2512)
for _ in range(180):
 x=rng.randrange(30,690); y=rng.randrange(0,2560);r=rng.choice([1,2,2,3,4]); d.ellipse((x-r,y-r,x+r,y+r),fill=(255,248,232,rng.randrange(90,185)))
im.save(P/'snow.png')
# diagonal candy reveal curtain
im=Image.new('RGBA',(W,H),(252,243,232,255));d=ImageDraw.Draw(im)
for x in range(-H,W+H,145):d.polygon([(x,0),(x+65,0),(x+65+H,H),(x+H,H)],fill=(171,10,45,255))
im.save(P/'candy.png')
# large gift bow at the bottom (overlay moves away to reveal the shot)
im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
d.rounded_rectangle((0,1045,720,1280),radius=20,fill=(143,6,32,235),outline=(245,205,132,255),width=5)
d.rectangle((325,1045,395,1280),fill=(230,184,104,245));d.polygon([(360,1084),(208,975),(187,995),(223,1072)],fill=(179,15,49,255),outline=(250,217,160,255));d.polygon([(360,1084),(512,975),(533,995),(497,1072)],fill=(179,15,49,255),outline=(250,217,160,255));d.ellipse((334,1059,386,1111),fill=(235,187,100,255));im.save(P/'gift.png')
# star bursts separate transparent canvases
for n,(x,y) in enumerate([(165,470),(505,560),(350,610)]):
 im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im); r=44; pts=[]
 for k in range(8):
  a=math.pi*k/4; rad=r if k%2==0 else 5;pts.append((x+math.cos(a)*rad,y+math.sin(a)*rad))
 d.polygon(pts,fill=(255,245,207,235));d.ellipse((x-5,y-5,x+5,y+5),fill=(255,255,255,255));im.save(P/f'star{n}.png')
# bespoke Persian title cards; shaped ahead of render, no phone font dependency
font=ImageFont.truetype(str(P/'Vazirmatn.ttf'),50)
for name,text in [('hook','جادوی کریسمس روی ناخنات'),('detail','جزئیات خوشگلِ کریسمسی'),('end','تو کدوم طرحو دوست داری؟')]:
 im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im);s=get_display(arabic_reshaper.reshape(text)); box=d.textbbox((0,0),s,font=font); w=box[2]-box[0];x=(W-w)//2;y=244
 d.rounded_rectangle((x-25,y-10,x+w+25,y+76),radius=30,fill=(99,3,27,218),outline=(242,201,131,255),width=3);d.text((x,y),s,font=font,fill=(255,250,242,255)); im.save(P/(name+'.png'))
