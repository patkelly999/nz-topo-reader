import gzip,json,struct,zipfile,numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H=480,800;BL,DK,LT,WH=22,80,165,238
import glob
import subprocess
def ff(b):return subprocess.run(['fc-match','-f','%{file}','Inter:bold' if b else 'Inter'],capture_output=True,text=True).stdout
FB,FR=ff(1),ff(0)
F=lambda s,b=0:ImageFont.truetype(FB if b else FR,s)
D='/home/claude/names/art/'
J=lambda n:json.load(gzip.open(D+n+'.json.gz','rt'))
SH=J('sheets');NZ=J('nz');GN=J('geonames')
ROWS="AS AT AU AV AW AX AY AZ".split()+[p+c for p in "BC" for c in "ABCDEFGHJKLMNPQRSTUVWXYZ"]
S={}
for b,p in SH:S[p['sheet_code']]=(b,p['sheet_name'])
Z={}
for n in '123':
    z=zipfile.ZipFile(f'/tmp/z/{n}.zip')
    for f in z.namelist():Z[f[7:-5]]=(z,f)
T=np.array([WH,DK,LT,BL],np.uint8)
_c={}
def sheet(k):
    if k not in _c:_c[k]=Z[k][0].read(Z[k][1])
    return _c[k]
def page(k,p):
    d=sheet(k);pt=struct.unpack_from('<Q',d,24)[0];a=struct.unpack_from('<Q',d,pt+16*p)[0]+22
    b=np.unpackbits(np.frombuffer(d,np.uint8,96000,a)).reshape(2,480,800)
    return Image.fromarray(T[(b[0]*2+b[1]).T[:,::-1]])
def new():
    im=Image.new('L',(W,H),WH);return im,ImageDraw.Draw(im)
def hints(d,l):
    """the four bottom buttons"""
    for i,t in enumerate(l):
        x=8+i*117;d.rounded_rectangle((x,764,x+113,794),8,fill=WH,outline=BL,width=2)
        d.text((x+56,779),t,font=F(16,1),fill=BL,anchor='mm')
def head(d,t,r=''):
    d.text((20,34),t,font=F(26,1),fill=BL,anchor='lm')
    if r:d.text((460,34),r,font=F(17),fill=BL,anchor='rm')
    d.line((20,60,460,60),fill=BL,width=2)
def polys(g):
    if g['type']=='Polygon':return [g['coordinates']]
    if g['type']=='MultiPolygon':return g['coordinates']
    return []
def index(half,cur,q=3):
    """North or South half with the sheet grid; cur is the chosen sheet"""
    im,d=new();head(d,'North Island' if half=='N' else 'South Island','Choose a sheet')
    c0,c1,r0,r1=(18,46,0,ROWS.index('BR')) if half=='N' else (3,31,ROWS.index('BM'),ROWS.index('CK'))
    n=c1-c0;m=r1-r0+1;cw=444/n;ch=min(cw*1.5,560/m);cw=ch/1.5;ox=30+(446-cw*n)/2;oy=88
    X=lambda e:ox+((e-1228000)/24000+10-c0)*cw;Y=lambda y:oy+((6234000-y)/36000-r0)*ch
    a=Image.new('L',(W*q,H*q),WH);ad=ImageDraw.Draw(a)
    for g in NZ['land']:
        for p in polys(g):ad.polygon([(X(x)*q,Y(y)*q) for x,y in p[0]],fill=LT)
    for g in NZ['lake']:
        for p in polys(g):ad.polygon([(X(x)*q,Y(y)*q) for x,y in p[0]],fill=WH)
    a=a.resize((W,H),Image.LANCZOS);box=(int(ox),oy,int(ox+cw*n)+1,int(oy+ch*m)+1);im.paste(a.crop(box),box[:2])
    d=ImageDraw.Draw(im)
    for k,(b,_) in S.items():
        x0,x1,y0,y1=X(b[0]),X(b[2]),Y(b[3]),Y(b[1])
        if x0>=box[0]-1 and x1<=box[2]+1 and y0>=box[1]-1 and y1<=box[3]+1:d.rectangle((round(x0),round(y0),round(x1),round(y1)),outline=BL)
    for i in range(0,n):
        if (c0+i)%2==0:d.text((ox+cw*(i+.5),oy-8),f'{c0+i:02d}',font=F(12),fill=BL,anchor='mm')
    for i in range(m):d.text((ox-14,oy+ch*(i+.5)),ROWS[r0+i],font=F(12),fill=BL,anchor='mm')
    b,name=S[cur];x0,x1,y0,y1=[round(v) for v in(X(b[0]),X(b[2]),Y(b[3]),Y(b[1]))]
    d.rectangle((x0-3,y0-3,x1+3,y1+3),fill=BL);d.rectangle((x0+3,y0+3,x1-3,y1-3),fill=WH)
    y=oy+ch*m+14
    d.rounded_rectangle((20,658,460,752),10,fill=WH,outline=BL,width=2)
    d.text((38,688),cur,font=F(30,1),fill=BL,anchor='lm');d.text((120,688),name,font=F(24),fill=BL,anchor='lm')
    b=S[cur][0];big=[p for p in GN if b[0]<=p[0][0]<b[2] and b[1]<=p[0][1]<b[3] and p[1]['desc_code'] in('TOWN','USAT','POPL','HILL','MPLA')]
    big.sort(key=lambda p:-p[1]['size']);s=[]
    for p in big:
        if p[1]['name'] not in s and p[1]['name']!=name:s.append(p[1]['name'])
    t=''
    for v in s:
        if d.textlength(t+v+',  ',font=F(16))>400:break
        t+=(',  ' if t else '')+v
    d.text((38,726),t,font=F(16),fill=BL,anchor='lm')
    hints(d,('Back','Open','Up','Down'));return im
