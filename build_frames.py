#!/usr/bin/env python3
import sys, os, time
sys.path.insert(0,'/workspace/nemesis/ev6_art')
from multiprocessing import Pool
from PIL import Image
import frames
PKG='/workspace/nemesis/ev6_art/ev6-gt-graphic/files'
DX,DY,_c=frames.bolt_shift()   # bolt shift so it sits on the visible centre of the new floor-pan slab
def job(a):
    mode,col,i=a
    pre={'c':'','y':'y_','r':'r_'}[col]
    p='%s/%s/home_etc_battery_%s%02d.webp'%(PKG,mode,pre,i)
    frames.frame(i,mode,col).save(p,'WEBP',lossless=True,method=6,quality=100)
    return p
if __name__=='__main__':
    for m in ('day','night'): os.makedirs(PKG+'/'+m,exist_ok=True)
    jobs=[(m,c,i) for m in ('night','day') for c in ('c','y','r') for i in range(21)]
    t=time.time()
    with Pool(int(sys.argv[1]) if len(sys.argv)>1 else 4) as pl: out=pl.map(job,jobs)
    for m,d in (('day','drawable-hdpi'),('night','drawable-night-hdpi')):
        c=Image.open(frames.STOCK+d+'/ev_etc_battery_s_charging.png').convert('RGBA')
        n=Image.new('RGBA',c.size,(0,0,0,0)); n.alpha_composite(c.crop((0,0,c.size[0]-DX,c.size[1]-DY)),(DX,DY))
        assert n.getbbox()[2]<=c.size[0] and c.getchannel('A').getbbox() is not None
        n.save(PKG+'/'+m+'/ev_etc_battery_s_charging.png',optimize=True)
    print(len(out),'frames',round(time.time()-t,1),'s','bolt shift',DX,DY,'centre',_c)
