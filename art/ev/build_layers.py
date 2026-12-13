
import sys, os, numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import f2
BASE=os.environ.get('EV6_WORK','work').rstrip('/')+'/'
ST=BASE+'stock_layers/res/'
OUT=BASE+'ev6_layers/'
W,H=450,255
E=lambda k,d: float(os.environ.get(k,d))
# --- placement: art(1024 display coords) -> 450x255 canvas
SC=E('SC',0.46)
XD=E('XD',407.0)          # art x where the slab near-rear corner sits
OY=E('OY',6.0)            # canvas px the slab near top edge sits above the line through the hubs-level slab line
SLOPE_ART=-42.2/253.3     # v4 near edge slope in art
SLOPE_DST=-0.1245         # stock slab near edge slope
import math
phi=math.atan(SLOPE_DST)-math.atan(SLOPE_ART)   # rotation (y down, positive = clockwise)
cp,sp=math.cos(phi),math.sin(phi)
Dpt=(160.0,167.5)         # stock slab top-face near-rear corner (canvas)
yN=369.1+(525.1-XD)*(-SLOPE_ART)  # art y of v4 near edge at x=XD
def fwd(x,y):
    dx,dy=(x-XD)*SC,(y-yN)*SC
    return (Dpt[0]+cp*dx-sp*dy, Dpt[1]-OY+sp*dx+cp*dy)
KR=E('KR',1.0); XA,XB=E('XA',250),E('XB',360)
_xs=np.arange(0,1024.001,0.25)
def _sm(t): t=np.clip(t,0,1); return t*t*(3-2*t)
_dp=KR+(1-KR)*_sm((_xs-XA)/(XB-XA))
_cum=np.concatenate([[0],np.cumsum((_dp[1:]+_dp[:-1])/2*0.25)])
_X=XB+_cum-np.interp(XB,_xs,_cum)   # X(x)=XB+int_XB^x X'
def remapx(arr):
    u=np.arange(1024.0); xs=np.interp(u,_X,_xs)   # source x for each output column
    i0=np.clip(np.floor(xs).astype(int),0,1022); fr=(xs-i0)[None,:,None]
    return arr[:,i0,:]*(1-fr)+arr[:,i0+1,:]*fr
def warp(arr,ss=2):
    arr=remapx(arr)
    """arr (576,1024,C) float -> (255,450,C) using the similarity above, supersampled"""
    # inverse: src = XD + R^-1*(dst-D')/SC
    Wd,Hd=W*ss,H*ss
    out=[]
    for c in range(arr.shape[2]):
        im=Image.fromarray(arr[...,c].astype(np.float32),'F')
        # dst(canvas)=fwd(src); src=inv. in ss-space: canvas=(xd/ss)
        # src_x = XD + ( cp*(X-Dx) + sp*(Y-Dy') )/SC ; src_y = yN + ( -sp*(X-Dx) + cp*(Y-Dy') )/SC
        Dx,Dy=Dpt[0],Dpt[1]-OY
        a=cp/(SC*ss); b=sp/(SC*ss); c0=XD+(-cp*Dx-sp*Dy)/SC
        d=-sp/(SC*ss); e=cp/(SC*ss); f0=yN+(sp*Dx-cp*Dy)/SC
        t=im.transform((Wd,Hd),Image.AFFINE,(a,b,c0,d,e,f0),Image.BICUBIC)
        t=t.resize((W,H),Image.BOX)
        out.append(np.array(t))
    return np.dstack(out)
def gblur(a,r):
    k=int(r*3)+1; x=np.arange(-k,k+1); g=np.exp(-x*x/(2*r*r)); g/=g.sum()
    p=np.pad(a.astype(np.float64),k,mode='edge')
    p=np.apply_along_axis(lambda v:np.convolve(v,g,'valid'),0,p)
    p=np.apply_along_axis(lambda v:np.convolve(v,g,'valid'),1,p)
    return p
# --- source art
F0,A0=f2.matte(f2.car_canvas())
WM1=f2.wheel_mask(1.0); WM2=f2.wheel_mask(1.1); WM3=f2.wheel_mask(1.0)
# slab silhouette (union of stock slab alphas) in canvas
sl=np.zeros((H,W))
for n in ('06','16','00','20'):
    a=np.array(Image.open(ST+'drawable-night-nodpi/ev_etc_battery_%s.webp'%n).convert('RGBA'))[...,3].astype(float)/255
    sl[108:108+75,105:105+240]=np.maximum(sl[108:108+75,105:105+240],a)
SLM=np.clip(sl*1.5,0,1)

_yy,_xx=np.mgrid[0:576,0:1024]
_t=np.clip(1-(_xx-200)/150.0,0,1); _t=_t*_t*(3-2*_t)
GROUND=((_yy>(369.1+(525.1-_xx)*(-SLOPE_ART)+E('GSH',8)-70*_t))&(F0.mean(2)<=6)).astype(float)
def split(mode,warm):
    F,al=f2.recolor(F0,A0,mode,warm)
    if mode=='day':
        g=GROUND*(1-np.clip(WM2*1.3,0,1)); al=al*(1-g)
    lum=F.mean(2); sat=F.max(2)-F.min(2)
    lumb=gblur(lum*al,3.0)/np.maximum(gblur(al,3.0),1e-3)
    dl=lum-lumb
    if mode=='night':
        Lm=np.clip((dl-10)/45,0,1)
    else:
        Lm=np.clip((np.abs(dl)-8)/40,0,1)
    Lm=np.maximum(Lm,np.clip((sat-70)/40,0,1)*(1-WM2))     # tail lights
    Lm=Lm*(al>0.1)*(1-WM2)
    # silhouette ring (outline)
    ab=gblur(al,2.5); ring=np.clip((al-ab)*3,0,1)*(al>0.2)*(1-WM2)
    Lm=np.clip(np.maximum(Lm,ring*0.8),0,1)
    kb=E('KB',0.65)
    al_bg=al*(1-kb*Lm)
    # warp premultiplied
    def wp(F,a): 
        P=np.dstack([F*a[...,None],a]); w=warp(P); 
        ad=w[...,3]; Fd=w[...,:3]/np.maximum(ad[...,None],1e-4); return Fd,ad
    Fbg,abg=wp(F,al_bg)
    Fl,alL=wp(F,Lm*al*0.95*(1-0.0*Lm))
    Fw,aw=wp(F,WM2*1.0)   # wheels incl. arch ring from the car pixels, opaque
    Fc,ac=wp(F,al)                              # car for glaze
    return Fbg,abg,Fl,alL,Fw,aw,Fc,ac
def over(Fa,aa,Fb,ab):
    ao=aa+ab*(1-aa); Fo=(Fa*aa[...,None]+Fb*(ab*(1-aa))[...,None])/np.maximum(ao,1e-4)[...,None]; return Fo,ao
def mk(fc,ac): 
    return np.dstack([np.clip(fc,0,255),np.clip(ac*255,0,255)]).round().astype(np.uint8)
res={}
for mode in ('night','day'):
    for warm in (False,True):
        Fbg,abg,Fl,alL,Fw,aw,Fc,ac=split(mode,warm)
        res[(mode,warm)]=(Fbg,abg,Fl,alL,Fw,aw,Fc,ac)
        name='ev_ic_battery_bg_hatch_%s.webp'%('war' if warm else 'nor')
        os.makedirs(OUT+mode,exist_ok=True)
        Image.fromarray(mk(Fbg,abg),'RGBA').save(OUT+mode+'/'+name,lossless=True,quality=100,method=6)
# cover (shared nor/war): built from the normal tint
mode_cover={}
for mode in ('night','day'):
    Fbg,abg,Fl,alL,Fw,aw,Fc,ac=res[(mode,False)]
    gz=E('GZ',0.35 if mode=='night' else 0.22)
    ga=ac*SLM*gz
    Fo,ao=over(Fl,alL*(1-0.8*SLM),Fc,ga)                 # lines over glaze
    # wheels fully opaque on top
    wa=np.clip(aw,0,1)
    Fo,ao=over(Fw,wa,Fo,ao)
    Image.fromarray(mk(Fo,ao),'RGBA').save(OUT+mode+'/ev_ic_battery_cover_hatch.webp',lossless=True,quality=100,method=6)
print('ok',phi*57.3)
