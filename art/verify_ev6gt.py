import zipfile, struct, hashlib, base64, io, sys, os
import numpy as np
from PIL import Image
S=sys.argv[1]; P=sys.argv[2]; PKG=sys.argv[3]
zs=zipfile.ZipFile(S); zp=zipfile.ZipFile(P)
print('testzip', zp.testzip())
print('entries', len(zs.infolist()), len(zp.infolist()))
assert [i.filename for i in zs.infolist()]==[i.filename for i in zp.infolist()], 'order differs'
changed=[i.filename for i in zs.infolist() if zs.read(i.filename)!=zp.read(i.filename)]
exp={}
for m,d in (('day','drawable-hdpi'),('night','drawable-night-hdpi')):
    exp['res/%s/ev_etc_battery_s_charging.png'%d]=PKG+'/files/%s/ev_etc_battery_s_charging.png'%m
    for p in ('','y_','r_'):
        for n in range(21): exp['res/%s/home_etc_battery_%s%02d.webp'%(d,p,n)]=PKG+'/files/%s/home_etc_battery_%s%02d.webp'%(m,p,n)
print('changed entries', len(changed), 'matches expected', len(exp), ':', sorted(changed)==sorted(exp))
print('replaced bytes equal package files:', all(zp.read(n)==open(f,'rb').read() for n,f in exp.items()))
for n in ['AndroidManifest.xml','resources.arsc','META-INF/MANIFEST.MF','META-INF/CERT.SF','META-INF/CERT.RSA']:
    print(n,'identical' if zs.read(n)==zp.read(n) else 'DIFFERENT')
mf=zp.read('META-INF/MANIFEST.MF').decode()
for b in mf.replace('\r\n ','').split('\r\n\r\n'):
    if b.startswith('Name: AndroidManifest.xml'):
        dg=[l for l in b.split('\r\n') if l.startswith('SHA1-Digest:')][0].split(': ')[1]
        print('AndroidManifest digest ok:', base64.b64encode(hashlib.sha1(zp.read('AndroidManifest.xml')).digest()).decode()==dg)
d=open(P,'rb').read(); bad=0; stored=0; defl=0
for i in zp.infolist():
    off=i.header_offset; nl,el=struct.unpack('<HH',d[off+26:off+30]); st=off+30+nl+el
    if i.compress_type==0:
        stored+=1; bad+= (st%4!=0)
    else: defl+=1
print('stored',stored,'deflated',defl,'misaligned stored',bad)
okw=True
for n in exp:
    i=zp.getinfo(n); assert i.compress_type==0, n
    raw=zp.read(n)
    if n.endswith('.webp'):
        okw&= raw[:4]==b'RIFF' and raw[8:12]==b'WEBP' and raw[12:16]==b'VP8L'
        im=Image.open(io.BytesIO(raw)); okw&= im.size==(798,318) and im.mode=='RGBA'
print('all 126 webp: RIFF/VP8L lossless, 798x318 RGBA:', okw)
# Range box pixels identical to stock in every frame
rb=True
for n in exp:
    if not n.endswith('.webp'): continue
    a=np.array(Image.open(io.BytesIO(zp.read(n))).convert('RGBA'))[205:290,604:772]; o=np.array(Image.open(io.BytesIO(zs.read(n))).convert('RGBA'))[205:290,604:772]
    rb&= (a==o).all()
print('Range box pixels identical to stock in all frames:', rb)
print('patched md5', hashlib.md5(d).hexdigest(), 'size', len(d))
