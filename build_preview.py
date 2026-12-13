
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
BASE=os.environ.get('EV6_WORK','work').rstrip('/')+'/'
ST=BASE+'stock_layers/res/'; NEW=BASE+'ev6_layers/'
CW,CH=600,330
import slab_adjust as SA
def L(p): return Image.open(p).convert('RGBA')
def LS(p,adj): return SA.adjust(L(p)) if adj else L(p)
fonts={}
def font(sz,b=False):
    k=(sz,b)
    if k not in fonts: fonts[k]=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'%('-Bold' if b else ''),sz)
    return fonts[k]
def cell(mode,pct,col='c',style='new',war=False,bolt=False,label='',notext=False):
    d='drawable-night-nodpi' if mode=='night' else 'drawable-nodpi'
    road=L(ST+d+'/ev_etc_main_case2_08.webp'); road=road.resize((1200,int(road.height*0.625)))
    bgc=(16,21,31,255) if mode=='night' else (226,230,236,255)
    c=Image.new('RGBA',(CW,CH),bgc); c.alpha_composite(road,(-300,CH-road.height-30+40))
    ox,oy=(CW-450)//2,(CH-255)//2-8
    lay=Image.new('RGBA',(450,255),(0,0,0,0))
    src=ST+d if style=='stock' else NEW+mode
    lay.alpha_composite(L(src+'/ev_ic_battery_bg_hatch_%s.webp'%('war' if war else 'nor')))
    idx=int(round(20-pct/5)); pre={'c':'','y':'y_','r':'r_'}[col]
    lay.alpha_composite(LS(ST+d+'/ev_etc_battery_%s%02d.webp'%(pre,idx),style=='new'),(105,108))
    if bolt: lay.alpha_composite(LS(ST+d+'/ev_etc_battery_charging.webp',style=='new'),(105,108))
    lay.alpha_composite(L(src+'/ev_ic_battery_cover_hatch.webp'))
    c.alpha_composite(lay,(ox,oy))
    dr=ImageDraw.Draw(c); tc=(200,205,215) if mode=='night' else (90,95,105); nc=(255,255,255) if mode=='night' else (30,34,40)
    if not notext: dr.text((ox+225,oy+56),'Battery',font=font(11),fill=tc,anchor='mm')
    if not notext: dr.text((ox+225,oy+80),str(pct),font=font(18,True),fill=nc,anchor='mm')
    dr.text((8,6),label,font=font(14,True),fill=(255,255,255) if mode=='night' else (20,20,20))
    return c,lay,(ox,oy)
cells=[]
cells.append(cell('night',20,style='stock',label='Stock - night 20%')[0])
cells.append(cell('night',20,label='NEW EV6 GT - night 20%')[0])
cells.append(cell('night',60,label='NEW night 60%')[0])
cells.append(cell('night',40,bolt=True,label='NEW night 40% + charging bolt')[0])
cells.append(cell('night',15,col='y',war=True,label='NEW night 15% warning (_war + yellow)')[0])
cells.append(cell('night',5,col='r',war=True,label='NEW night 5% red (_war + red)')[0])
cells.append(cell('day',60,style='stock',label='Stock - day 60%')[0])
cells.append(cell('day',60,label='NEW EV6 GT - day 60%')[0])
# zooms (2x of widget area incl. wheels + slab)
def zoom(mode,pct,label):
    c,lay,(ox,oy)=cell(mode,pct,notext=True)
    z=c.crop((ox+60,oy+70,ox+400,oy+232)).resize((CW,int(162*CW/340)),Image.LANCZOS)
    z=z.crop((0,0,CW,CH)) if z.height>=CH else z; dr=ImageDraw.Draw(z); dr.text((8,6),label,font=font(14,True),fill=(255,255,255) if mode=='night' else (20,20,20)); return z
cells.append(zoom('night',60,'1.76x zoom night 60%: floor, wheel arches, sill'))
cells.append(zoom('day',60,'1.76x zoom day 60%'))
rows=(len(cells)+1)//2
sheet=Image.new('RGB',(CW*2+30,rows*(CH+10)+10),(8,9,12))
for i,c in enumerate(cells):
    sheet.paste(c.convert('RGB'),(10+(i%2)*(CW+10),10+(i//2)*(CH+10)))
sheet.save(BASE+'ev6_ev_screen_preview.png')
print(sheet.size)
