#!/usr/bin/env python3
"""Verify a patched HKMC_TAppEV3.apk against stock and the package's files/ev (EV6 GT 1.4.1).
usage: verify_ev_apk.py <stock apk> <patched apk> <package dir>"""
import zipfile, struct, hashlib, base64, io, sys, os
from PIL import Image
S,P,PKG=sys.argv[1:4]
zs=zipfile.ZipFile(S); zp=zipfile.ZipFile(P)
print('testzip (CRC of every entry):', zp.testzip() or 'OK')
print('entries', len(zs.infolist()), len(zp.infolist()))
assert [i.filename for i in zs.infolist()]==[i.filename for i in zp.infolist()], 'order differs'
changed=[i.filename for i in zs.infolist() if zs.read(i.filename)!=zp.read(i.filename)]
exp={}
CAR=('ev_ic_battery_bg_hatch_nor','ev_ic_battery_bg_hatch_war','ev_ic_battery_cover_hatch')
for m,d in (('day','drawable-nodpi'),('night','drawable-night-nodpi')):
    nm=[c+'.webp' for c in CAR]+['ev_etc_battery_charging.webp','ev_etc_battery_s_charging.webp']
    for p in ('','y_','r_','s_','s_r_'): nm+=['ev_etc_battery_%s%02d.webp'%(p,i) for i in range(21)]
    for n in nm: exp['res/%s/%s'%(d,n)]=os.path.join(PKG,'files/ev',m,n)
# 1.4.1: optional car-body layers, same art (day-only entries use the day art, night entries the night art)
EXTRA={}
for (nm,src) in [('ev_ic_battery_bg_nor','ev_ic_battery_bg_hatch_nor'),('ev_ic_battery_bg_war','ev_ic_battery_bg_hatch_war'),('ev_ic_battery_cover','ev_ic_battery_cover_hatch')]:
    EXTRA['res/drawable-nodpi/%s.webp'%nm]=os.path.join(PKG,'files/ev/day/%s.webp'%src)
for b in ('suv','ce_sedan','sedan','1ttruck'):
    for (nm,src) in [('ev_ic_battery_bg_%s_nor'%b,'ev_ic_battery_bg_hatch_nor'),('ev_ic_battery_bg_%s_war'%b,'ev_ic_battery_bg_hatch_war'),('ev_ic_battery_cover_%s'%b,'ev_ic_battery_cover_hatch')]:
        EXTRA['res/drawable-nodpi/%s.webp'%nm]=os.path.join(PKG,'files/ev/day/%s.webp'%src)
        if b in ('suv','ce_sedan'): EXTRA['res/drawable-night-nodpi/%s.webp'%nm]=os.path.join(PKG,'files/ev/night/%s.webp'%src)
core=len(exp)
for n,f in EXTRA.items():
    if n in zs.namelist(): exp[n]=f
print('core entries',core,'| optional body entries in this apk',len(exp)-core,'of',len(EXTRA))
print('changed entries', len(changed), '/ expected', len(exp), ': same set =', sorted(changed)==sorted(exp))
print('replaced bytes == package files (byte-for-byte):', all(zp.read(n)==open(f,'rb').read() for n,f in exp.items()))
for n in ['AndroidManifest.xml','resources.arsc','META-INF/MANIFEST.MF','META-INF/CERT.SF','META-INF/CERT.RSA']:
    print(' ',n,'identical to stock' if zs.read(n)==zp.read(n) else 'DIFFERENT')
unchanged_other=all(zs.read(i.filename)==zp.read(i.filename) for i in zs.infolist() if i.filename not in exp)
print('all other', len(zs.infolist())-len(exp), 'entries byte-identical:', unchanged_other)
# local header / central dir consistency for STORED entries + alignment
d=open(P,'rb').read(); bad=0; stored=0; defl=0; meth_ok=True
for i in zp.infolist():
    off=i.header_offset; assert d[off:off+4]==b'PK\x03\x04'
    meth=struct.unpack('<H',d[off+8:off+10])[0]; nl,el=struct.unpack('<HH',d[off+26:off+30]); st=off+30+nl+el
    if i.compress_type==0:
        stored+=1; bad+=(st%4!=0)
    else: defl+=1
    if i.filename in exp: meth_ok&= (i.compress_type==0 and meth==0)
print('stored',stored,'deflated',defl,'misaligned stored',bad,'| all',len(exp),'targets STORED (local+central):',meth_ok)
okw=True; dims={}
for n in exp:
    raw=zp.read(n); okw&= raw[:4]==b'RIFF' and raw[8:12]==b'WEBP' and (raw[12:16]==b'VP8L' or (raw[12:16]==b'VP8X' and b'VP8L' in raw[:200]))
    im=Image.open(io.BytesIO(raw)); st=Image.open(io.BytesIO(zs.read(n)))
    okw&= im.size==st.size and im.mode=='RGBA'; dims[im.size]=dims.get(im.size,0)+1
print('all',len(exp),'RIFF/WEBP lossless VP8L, RGBA, same size as stock:', okw, dims)
# JAR signature: per-entry SHA1 digests in MANIFEST.MF
mf=zp.read('META-INF/MANIFEST.MF').decode('utf-8','replace').replace('\r\n ','')
dig={}
names=set(zp.namelist())
for b in mf.split('\r\n\r\n'):
    ls=b.split('\r\n'); nmv=[l[6:] for l in ls if l.startswith('Name: ')]; dg=[l.split(': ',1)[1] for l in ls if 'Digest:' in l]
    if nmv and dg: dig[nmv[0]]=dg[0]
okd=sum(base64.b64encode(hashlib.sha1(zp.read(n)).digest()).decode()==v for n,v in dig.items() if n not in exp and n in names)
mis=sum(base64.b64encode(hashlib.sha1(zp.read(n)).digest()).decode()!=v for n,v in dig.items() if n in exp)
absent=[n for n in dig if n not in names]
print('MANIFEST.MF digests: %d of %d untouched entries match; %d replaced entries differ from their stock digest (same pattern as the 1.3.0 Launcher patch); listed but not in the apk (odexed system app): %s'%(okd,len([n for n in dig if n not in exp and n in names]),mis,', '.join(absent) or 'none'))
print('patched md5', hashlib.md5(d).hexdigest(), 'size', len(d))
import subprocess, tempfile
with tempfile.TemporaryDirectory() as t:
    open(t+'/sf','wb').write(zp.read('META-INF/CERT.SF')); open(t+'/rsa','wb').write(zp.read('META-INF/CERT.RSA'))
    r=subprocess.run(['openssl','cms','-verify','-noverify','-binary','-inform','DER','-in',t+'/rsa','-content',t+'/sf','-out','/dev/null'],capture_output=True,text=True)
    print('CERT.RSA signature over CERT.SF:', (r.stdout+r.stderr).strip().splitlines()[-1] if (r.stdout+r.stderr).strip() else r.returncode)
sf=zp.read('META-INF/CERT.SF').decode('utf-8','replace').replace('\r\n ','')
for l in sf.split('\r\n'):
    if l.startswith('SHA1-Digest-Manifest:'):
        print('CERT.SF SHA1-Digest-Manifest matches MANIFEST.MF:', base64.b64encode(hashlib.sha1(zp.read('META-INF/MANIFEST.MF')).digest()).decode()==l.split(': ',1)[1]); break

# resources.arsc and every XML still decode; every replaced entry decodes at its stock size
sys.path.insert(0,'/workspace/nemesis/ev_app_inspect/tools')
from arsc import load
from axml import decode
res=load(zp.read('resources.arsc')); bad=0
for n in zp.namelist():
    if n.endswith('.xml') and n.startswith('res/') or n=='AndroidManifest.xml':
        try: decode(zp.read(n))
        except Exception: bad+=1
print('resources.arsc ids',len(res),'| xml decode failures',bad)
cfgs={}
for rid,v in res.items():
    for t,n,cfg,val in v:
        if t=='drawable' and n in ('ev_ic_battery_bg_nor','ev_ic_battery_bg_war','ev_ic_battery_cover'): cfgs.setdefault(n,[]).append(val[1])
print('generic drawables in arsc (default config only, no night variant):',cfgs)
