
import numpy as np
from PIL import Image
K=0.83; DX=34.0; SLOPE=-0.1245
D0=(55.0,59.5)
Dn=(D0[0]+DX, D0[1]+SLOPE*DX)
def adjust(im,ss=4):
    im=im.convert('RGBA'); W,H=im.size
    big=im.resize((W*ss,H*ss),Image.LANCZOS).convert('RGBa')
    a=1/K; c=(D0[0]-Dn[0]/K)*ss; f=(D0[1]-Dn[1]/K)*ss
    t=big.transform((W*ss,H*ss),Image.AFFINE,(a,0,c,0,a,f),Image.BICUBIC)
    return t.convert('RGBA').resize((W,H),Image.LANCZOS)
