#!/usr/bin/env python3
"""EV6 GT 1.4.0: build the 220 EV app screen files (files/ev/{day,night}/) from the stock HKMC_TAppEV3.apk + the 6 car layers.
Car layers (450x255): ev_ic_battery_bg_hatch_nor/_war, ev_ic_battery_cover_hatch (art/ev/build_layers.py).
Slab + bolt overlays: every stock ev_etc_battery_{,y_,r_}NN, _charging (240x75) and _s_NN, _s_r_NN, _s_charging (348x99,
shown in the same 160x50 dp box on the Electricity Use screen) get the SAME uniform transform in display space:
0.83x about the slab's near-rear top corner (55,59.5 of the 240x75 box) and a 34 px shift along the -7.1 deg sill.
usage: build_ev_files.py <HKMC_TAppEV3.apk> <car layer dir with day/ night/> <out files/ev dir>"""
import sys, os, io, re, zipfile
from PIL import Image
K=0.83; DX=34.0; SLOPE=-0.1245
D0=(55.0,59.5); Dn=(D0[0]+DX, D0[1]+SLOPE*DX)      # in the 240x75 display box
BOX=(240.0,75.0)
def adjust(im,ss=4):
    im=im.convert('RGBA'); W,H=im.size
    sx,sy=BOX[0]/W,BOX[1]/H                           # image px -> display px (348x99 -> 240x75 is not uniform)
    # display: p' = Dn + K (p - D0); image q = p/s  ->  q' = Dn/s + K (q - D0/s)
    # inverse (out q' -> in q): q = D0/s + (q' - Dn/s)/K
    big=im.resize((W*ss,H*ss),Image.LANCZOS).convert('RGBa')
    a=1/K; c=(D0[0]/sx-(Dn[0]/sx)/K)*ss; f=(D0[1]/sy-(Dn[1]/sy)/K)*ss
    t=big.transform((W*ss,H*ss),Image.AFFINE,(a,0,c,0,a,f),Image.BICUBIC)
    return t.convert('RGBA').resize((W,H),Image.LANCZOS)
CAR=('ev_ic_battery_bg_hatch_nor','ev_ic_battery_bg_hatch_war','ev_ic_battery_cover_hatch')
SLAB=re.compile(r'ev_etc_battery_((y_|r_|s_|s_r_)?\d\d|charging|s_charging)\.webp$')
def names():
    out=['%s.webp'%c for c in CAR]+['ev_etc_battery_charging.webp','ev_etc_battery_s_charging.webp']
    for p in ('','y_','r_','s_','s_r_'): out+=['ev_etc_battery_%s%02d.webp'%(p,i) for i in range(21)]
    return out
def main(apk,cars,out):
    z=zipfile.ZipFile(apk); n=0
    for mode,d in (('day','drawable-nodpi'),('night','drawable-night-nodpi')):
        os.makedirs(os.path.join(out,mode),exist_ok=True)
        for nm in names():
            src=z.read('res/%s/%s'%(d,nm)); st=Image.open(io.BytesIO(src))
            if nm[:-5] in CAR:
                im=Image.open(os.path.join(cars,mode,nm)).convert('RGBA')
            else:
                im=adjust(st)
            assert im.size==st.size and im.mode=='RGBA', (nm, im.size, st.size)
            im.save(os.path.join(out,mode,nm),lossless=True,quality=100,method=6,exact=False)
            n+=1
    print('built',n,'files')
if __name__=='__main__': main(*sys.argv[1:4])
