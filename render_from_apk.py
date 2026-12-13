#!/usr/bin/env python3
"""Sanity composite rendered ONLY from the entries inside a patched HKMC_TAppEV3.apk (EV6 GT 1.4.0).
usage: render_from_apk.py <patched apk> <out png>"""
import sys, io, zipfile
from PIL import Image, ImageDraw, ImageFont
z=zipfile.ZipFile(sys.argv[1])
def E(d,n): return Image.open(io.BytesIO(z.read('res/%s/%s.webp'%(d,n)))).convert('RGBA')
F=lambda s,b=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),s)
def widget(mode,pct,col='c',war=False,bolt=False,small=False):
    d='drawable-night-nodpi' if mode=='night' else 'drawable-nodpi'
    w=Image.new('RGBA',(450,255),(0,0,0,0)); w.alpha_composite(E(d,'ev_ic_battery_bg_hatch_%s'%('war' if war else 'nor')))
    i=int(round(20-pct/5)); pre={'c':'','y':'y_','r':'r_'}[col]
    if small: pre={'c':'s_','y':'s_','r':'s_r_'}[col]
    sl=E(d,'ev_etc_battery_%s%02d'%(pre,i)); sl=sl.resize((240,75),Image.LANCZOS) if sl.size!=(240,75) else sl
    w.alpha_composite(sl,(105,108))
    if bolt: w.alpha_composite(E(d,'ev_etc_battery_charging'),(105,108))
    w.alpha_composite(E(d,'ev_ic_battery_cover_hatch'))
    return w
def cell(mode,pct,label,**k):
    d='drawable-night-nodpi' if mode=='night' else 'drawable-nodpi'
    road=E(d,'ev_etc_main_case2_08'); road=road.resize((1200,int(road.height*0.625)))
    c=Image.new('RGBA',(600,330),(16,21,31,255) if mode=='night' else (226,230,236,255)); c.alpha_composite(road,(-300,330-road.height+10))
    c.alpha_composite(widget(mode,pct,**k),(75,29))
    dr=ImageDraw.Draw(c); fg=(255,255,255) if mode=='night' else (20,20,20)
    dr.text((300,85),'Battery',font=F(11),fill=(200,205,215) if mode=='night' else (90,95,105),anchor='mm'); dr.text((300,109),str(pct),font=F(18,True),fill=fg,anchor='mm')
    dr.text((8,6),label,font=F(14,True),fill=fg); return c
cells=[cell('night',60,'APK night 60%'),cell('night',40,'APK night 40% + charging bolt',bolt=True),
       cell('night',15,'APK night 15% warning (_war + y_17)',col='y',war=True),cell('day',60,'APK day 60%'),
       cell('night',5,'APK night 5% critical (_war + r_19)',col='r',war=True),cell('night',100,'APK Electricity Use night (s_00 + bolt)',small=True,bolt=True),
       cell('day',40,'APK Electricity Use day (s_12)',small=True),cell('night',10,'APK Electricity Use night 10% (s_r_18)',small=True,col='r',war=True)]
sh=Image.new('RGB',(1230,4*340+10),(8,9,12))
for i,c in enumerate(cells): sh.paste(c.convert('RGB'),(10+(i%2)*610,10+(i//2)*340))
sh.save(sys.argv[2]); print('ok')
