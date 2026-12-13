#!/usr/bin/env python3
"""EV main screen preview for the generic car (ev_ic_battery_bg_nor/_war/_cover) rendered only from the bytes in the
APKs: stack bg, slab at (105,108), cover like layout_evmain_view_battery_progress. usage: render_generic_from_apk.py stock.apk patched.apk out.png"""
import zipfile, io, sys
from PIL import Image, ImageDraw, ImageFont
S,P,OUT=sys.argv[1:4]
zs=zipfile.ZipFile(S); zp=zipfile.ZipFile(P)
def L(z,d,n): return Image.open(io.BytesIO(z.read('res/%s/%s.webp'%(d,n)))).convert('RGBA')
def font(sz,b=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),sz)
CW,CH=600,330
def cell(z,mode,pct,col='',war=False,label='',bolt=False):
    d='drawable-night-nodpi' if mode=='night' else 'drawable-nodpi'   # slab + road have night variants; the generic car has none
    road=L(zs,d,'ev_etc_main_case2_08'); road=road.resize((1200,int(road.height*0.625)))
    bg=(16,21,31,255) if mode=='night' else (226,230,236,255)
    c=Image.new('RGBA',(CW,CH),bg); c.alpha_composite(road,(-300,CH-road.height-30+40))
    ox,oy=(CW-450)//2,(CH-255)//2-8
    lay=Image.new('RGBA',(450,255),(0,0,0,0))
    lay.alpha_composite(L(z,'drawable-nodpi','ev_ic_battery_bg_%s'%('war' if war else 'nor')))      # day-only entry: also used in night mode
    lay.alpha_composite(L(z,d,'ev_etc_battery_%s%02d'%(col,int(round(20-pct/5)))),(105,108))
    if bolt: lay.alpha_composite(L(z,d,'ev_etc_battery_charging'),(105,108))
    lay.alpha_composite(L(z,'drawable-nodpi','ev_ic_battery_cover'))
    c.alpha_composite(lay,(ox,oy)); dr=ImageDraw.Draw(c)
    dr.text((ox+225,oy+56),'Battery',font=font(11),fill=(200,205,215) if mode=='night' else (90,95,105),anchor='mm')
    dr.text((ox+225,oy+80),str(pct),font=font(18,True),fill=(255,255,255) if mode=='night' else (30,34,40),anchor='mm')
    dr.text((8,6),label,font=font(14,True),fill=(255,255,255) if mode=='night' else (20,20,20)); return c
cells=[cell(zs,'night',20,label='Stock - night 20% (generic car)'),cell(zp,'night',20,label='v1.4.1 EV6 GT - night 20%'),
 cell(zp,'night',60,label='v1.4.1 night 60%'),cell(zp,'night',40,bolt=True,label='v1.4.1 night 40% + charging bolt'),
 cell(zp,'night',15,col='y_',war=True,label='v1.4.1 night 15% warning (bg_war + yellow)'),cell(zp,'night',5,col='r_',war=True,label='v1.4.1 night 5% red (bg_war + red)'),
 cell(zs,'day',60,label='Stock - day 60% (generic car)'),cell(zp,'day',60,label='v1.4.1 EV6 GT - day 60%')]
sh=Image.new('RGB',(CW*2+30,((len(cells)+1)//2)*(CH+10)+10),(8,9,12))
for i,c in enumerate(cells): sh.paste(c.convert('RGB'),(10+(i%2)*(CW+10),10+(i//2)*(CH+10)))
sh.save(OUT); print(sh.size)
