#!/usr/bin/env python3
"""EV6 GT home widget frames (Design 1). Builds 798x318 RGBA frames like the stock home_etc_battery_* WebPs.
Car: gen_d1_try3.jpg matted to alpha. Battery slab drawn in code. Range box copied from the matching stock frame."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE=os.environ.get('EV6_ART',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))  # folder with gen_d1_try3.jpg
STOCK=os.environ.get('EV6_LAUNCHER_RES','work/launcher_res/')  # only for the Home screen frame() (not used by the EV pipeline)
W,H=1024,576
S=0.8; TX=0; TY=0; K=1.25
GB=np.array([20,23,30],float)        # generator background
def P(x,y): return ((x*K)*S+TX,(y*K)*S+TY)
RH=(422.4,385.3); FH=(871.8,310.4)            # near-side wheel hub centres (display coords)
_E=lambda k,d: float(os.environ.get(k,d))
LM=((FH[0]-RH[0])/2.9,(FH[1]-RH[1])/2.9)       # px per metre along the wheelbase
WM=(_E('EV6_WMX',-135),_E('EV6_WMY',-40))      # px per metre across the car (towards the far/left side)
A0,A1=_E('EV6_A0',0.6),_E('EV6_A1',2.5)       # slab start/end behind/ahead of the rear axle (m)
W0,W1=_E('EV6_W0',0.05),_E('EV6_W1',1.4)      # slab near/far edge from the near-side wheel plane (m)
DZ=_E('EV6_DZ',16); TH=_E('EV6_TH',12); CONV=_E('EV6_CONV',0.93)  # drop below hub, thickness, far-end convergence
def _pt(a,w,cv=1.0): return (RH[0]+a*LM[0]+w*WM[0]*cv, RH[1]+a*LM[1]+w*WM[1]*cv+DZ)
# v1.2.0 floor-pan = preview_floorpan_v4 canvas corners
# N0 (318,193) near-rear, N1 (482,165.6612) near-front, WR=80
N0=(525.096525, 369.111969)
N1=(778.378378, 326.889884)
F0=(401.544402, 343.993822)
F1=(654.826255, 301.771737)
TH=16.98841698841699  # 11 canvas px
GZ=_E('EV6_GZ',0.35)
WS=float(os.environ.get('EV6_WS','1.0'))
WHEELS=[(422.4,385.3,71.8,79.5),(871.8,310.4,58,69.5)]
def lerp(a,b,t): return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
def add(a,b): return (a[0]+b[0],a[1]+b[1])

def car_canvas():
    car=Image.open(HERE+'/gen_d1_try3.jpg').convert('RGB').resize((round(1280*S),round(720*S)),Image.LANCZOS)
    c=Image.new('RGB',(W,H),tuple(int(v) for v in GB)); c.paste(car,(TX,TY))
    a=np.array(c).astype(float)
    # clean the tiny tailgate badge and wheel centre-cap emblems: median-patch them
    def patch(cx,cy,r):
        x0,y0,x1,y1=int(cx-r),int(cy-r),int(cx+r+1),int(cy+r+1)
        reg=Image.fromarray(a[y0-6:y1+6,x0-6:x1+6].astype(np.uint8)).filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(1.2))
        rr=np.array(reg).astype(float)[6:-6,6:-6]
        yy,xx=np.mgrid[y0:y1,x0:x1]; m=np.clip(1.3-np.hypot(xx-cx,yy-cy)/r,0,1)[...,None]
        a[y0:y1,x0:x1]=a[y0:y1,x0:x1]*(1-m)+rr*m
    patch(98.1,274.1,8.5)
    for (wx,wy,rx,ry) in WHEELS:
        x,y=P(wx,wy); patch(x,y,7)
    # nothing may reach the Range box column
    xx=np.arange(W)[None,:,None]; keep=np.clip((598-xx)/4,0,1)
    pass
    return a
def wheel_mask(scale=1.0):
    ss=4; m=Image.new('L',(W*ss,H*ss),0); d=ImageDraw.Draw(m)
    for (cx,cy,rx,ry) in WHEELS:
        x,y=P(cx,cy); rxs=rx*K*S*scale; rys=ry*K*S*scale
        d.ellipse([(x-rxs)*ss,(y-rys)*ss,(x+rxs)*ss,(y+rys)*ss],fill=255)
    return np.array(m.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.6))).astype(float)/255
def matte(a):
    """C = alpha*F + (1-alpha)*GB. Brighter-than-background -> coloured translucent shell; darker -> black shadow."""
    d=a-GB; dist=np.abs(d).max(2)
    bright=(a.mean(2)>=GB.mean())
    al_b=np.clip((dist-5)/95,0,1)**0.9
    al_s=np.clip((GB.mean()-a.mean(2)-2)/GB.mean()*1.15,0,0.85)
    al=np.where(bright,al_b,al_s)
    F=np.where(bright[...,None],GB+d/np.maximum(al,1e-3)[...,None],0.0)
    F=np.clip(F,0,255)
    # wheels (dark tyres) are solid
    lum0=a.mean(2)
    wm=np.maximum(wheel_mask(0.9),wheel_mask(1.12)*np.clip((42-lum0)/14,0,1))
    wm=np.array(Image.fromarray((wm*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(float)/255
    F=F*(1-wm[...,None])+a*wm[...,None]; al=al*(1-wm)+wm
    al[al<0.02]=0
    return F,al
def recolor(F,al,mode,warm):
    """Re-tint low-saturation shell/line pixels; keep saturated pixels (tail-light, calipers) and wheels."""
    sat=(F.max(2)-F.min(2)); lum=F.mean(2)
    wm=wheel_mask(WS)
    wt=wheel_mask(0.88); zone=wheel_mask(1.18)
    shell=np.clip((90-sat)/40,0,1)*(lum>6)*(1-wt)*(1-zone*(1-np.clip((lum-35)/25,0,1)))
    shell=np.array(Image.fromarray((shell*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(float)/255*(lum>6)
    shadow=(lum<=6)&(wm<0.5)
    t=np.clip((lum-40)/180,0,1)[...,None]
    if mode=='night' and not warm: return F,al
    if mode=='night':   lo,hi,ak=np.array([150,85,60]),np.array([252,212,160]),0.85
    elif not warm:      lo,hi,ak=np.array([96,148,164]),np.array([220,242,248]),1.2
    else:               lo,hi,ak=np.array([176,100,70]),np.array([250,224,196]),1.12
    G=lo+(hi-lo)*t
    F2=F*(1-shell[...,None])+G*shell[...,None]
    al2=al*(1-shell)+al*ak*shell
    if mode=='day':
        al2=np.where(shadow,al2*0.55,al2)
        # soft darker rim just inside the silhouette (the stock day art has a defined edge on the light background)
        A=Image.fromarray((np.clip(al2,0,1)*255).astype(np.uint8)); Ab=np.array(A.filter(ImageFilter.GaussianBlur(2.2))).astype(float)/255
        rim=np.clip((al2-Ab)*3.0,0,1)*(1-wheel_mask(1.1))*(al2>0.15)
        rimc=np.array([92,140,156]) if not warm else np.array([170,100,76])
        F2=F2*(1-rim[...,None]*0.55)+rimc*rim[...,None]*0.55
        al2=np.clip(np.maximum(al2,rim*0.75),0,1)
    return F2,al2
PAL={ # (fill top a, fill top b, fill side, empty top, side grey)
 ('night','c'):((56,199,206),(91,222,222),(60,143,143),(176,184,185),(140,140,140)),
 ('night','y'):((232,170,36),(244,188,52),(170,118,24),(186,182,177),(140,140,140)),
 ('night','r'):((214,42,27),(230,56,36),(150,30,20),(182,175,175),(140,140,140)),
 ('day','c'):((62,205,214),(96,226,230),(70,160,164),(206,216,218),(150,152,152)),
 ('day','y'):((240,178,42),(248,194,60),(186,130,34),(216,212,205),(150,150,150)),
 ('day','r'):((222,48,30),(236,62,42),(166,38,24),(214,206,206),(150,150,150)),
}
def slab(f,mode,col,ss=4):
    fa,fb,fs,et,sg=PAL[(mode,col)]
    L=Image.new('RGBA',(W*ss,H*ss),(0,0,0,0)); d=ImageDraw.Draw(L)
    def poly(pts,c): d.polygon([(P(*p)[0]*ss,P(*p)[1]*ss) for p in pts],fill=tuple(int(v) for v in c)+(255,))
    dn=(0,TH); n=120
    for i in range(n):
        a,b=i/n,(i+1)/n
        for (s0,s1,filled) in ((a,min(b,f),True),(max(a,f),b,False)):
            if s1<=s0: continue
            if filled:
                k=(s0+s1)/2/max(f,1e-6); top=[fa[j]+(fb[j]-fa[j])*k for j in range(3)]; side=fs
            else: top=et; side=sg
            poly([lerp(N0,N1,s0),lerp(N0,N1,s1),add(lerp(N0,N1,s1),dn),add(lerp(N0,N1,s0),dn)],side)
            poly([lerp(N0,N1,s0),lerp(N0,N1,s1),lerp(F0,F1,s1),lerp(F0,F1,s0)],top)
    return L.resize((W,H),Image.LANCZOS)
def slab_top_mask():
    m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon([P(*p) for p in (N0,N1,F1,F0)],fill=255); return m
_cache={}
def car_layer(mode,warm):
    key=(mode,warm)
    if key not in _cache:
        if 'base' not in _cache: _cache['base']=matte(car_canvas())
        F,al=_cache['base']; F2,al2=recolor(F,al,mode,warm)
        _cache[key]=Image.fromarray(np.dstack([F2,al2*255]).round().clip(0,255).astype(np.uint8),'RGBA')
    return _cache[key]

OCC_ON=os.environ.get('EV6_OCC','1')=='1'
OCC_ELL=[(252,193,57,66),(541,150,48,56)]     # rear, front wheel+arch ellipses (canvas px)
def occlusion_mask():
    ss=4; m=Image.new('L',(W*ss,H*ss),0); d=ImageDraw.Draw(m)
    for (cx,cy,rx,ry) in OCC_ELL:
        d.ellipse([(cx-rx)*ss,(cy-ry)*ss,(cx+rx)*ss,(cy+ry)*ss],fill=255)
    # v4: no slanted ground-band clip
    return np.array(m.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))).astype(float)/255

def frame(i,mode,col):
    f=(20-i)/20.0
    car=car_layer(mode,col!='c')
    img=Image.new('RGBA',(W,H),(0,0,0,0)); img.alpha_composite(car)
    occ=occlusion_mask() if OCC_ON else None
    under=img.copy()
    gcol={'c':(60,220,225),'y':(245,185,50),'r':(235,60,40)}[col]
    if f>0:
        g=slab_top_mask().filter(ImageFilter.GaussianBlur(7)).point(lambda v:int(v*(0.35 if mode=='night' else 0.22)*min(1,f*3)))
        glow=Image.new('RGBA',(W,H),gcol+(0,)); glow.putalpha(g); img.alpha_composite(glow)
    sl=slab(f,mode,col); img.alpha_composite(sl)
    sm=np.array(sl.getchannel('A')).astype(float)/255
    ca=np.array(car).astype(float)
    tint=ca.copy(); tint[...,3]*=sm*(GZ if mode=='night' else GZ*0.5); img.alpha_composite(Image.fromarray(tint.round().astype(np.uint8),'RGBA'))
    dil=np.array(sl.getchannel('A').filter(ImageFilter.MaxFilter(9))).astype(float)/255
    wl=ca.copy(); wl[...,3]*=wheel_mask(1.0)*dil; img.alpha_composite(Image.fromarray(wl.round().astype(np.uint8),'RGBA'))
    if occ is not None:
        a_=np.array(img).astype(float); u_=np.array(under).astype(float); a_=a_*(1-occ[...,None])+u_*occ[...,None]
        img=Image.fromarray(a_.round().clip(0,255).astype(np.uint8),'RGBA')
    # Range box (+ its shadow) from the matching stock frame
    pre={'c':'','y':'y_','r':'r_'}[col]
    st=Image.open(STOCK+('drawable-night-hdpi' if mode=='night' else 'drawable-hdpi')+'/home_etc_battery_%s%02d.webp'%(pre,i)).convert('RGBA')
    box=st.crop((577,196,W,H)); img.alpha_composite(box,(577,196))
    return img
def bolt_shift():
    return 48, 8, (329+48, 161+8)
