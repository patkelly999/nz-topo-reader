"""Makes maps.dat: fonts, sheet list, place list and the drawn index pages, for the map screens."""
import sys,struct,unicodedata,re
sys.path.insert(0,'/home/claude/tools')
import numpy as np
from ui import *
exec(open('/tmp/bad.py').read().split('B=[]')[0].split('import cairocffi as c')[1]) if 0 else None
import cairocffi as cr, json
out={}
wx=lambda e:round((e-1000000)/5);wy=lambda n:round((6300000-n)/5)
# ---- fonts: 1 bit
SIZES=[(12,0),(13,1),(16,0),(17,1),(18,0),(22,0),(22,1),(26,1),(30,1)]
chars=[c for c in list(range(0x20,0x7f))+list(range(0xa0,0x180))+[0x2013,0x2014,0x2018,0x2019,0x201c,0x201d,0x2026,0x2022,0x1e00]]
blob=b'';tabs=[]
for s,b in SIZES:
    f=F(s,b);asc,desc=f.getmetrics();recs=[]
    for c in chars:
        ch=chr(c)
        if f.getmask(ch).getbbox() is None and c not in(0x20,0xa0):continue
        l,t,r,bt=f.getbbox(ch,anchor='ls');w,h=max(r-l,0)+2,max(bt-t,0)+2
        im=Image.new('L',(w,h),0);ImageDraw.Draw(im).text((1-l,1-t),ch,font=f,fill=255,anchor='ls')
        a=np.asarray(im)>(108 if b else 100)
        ys,xs=np.where(a)
        if len(xs):x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1;a=a[y0:y1,x0:x1]
        else:x0=y0=0;a=np.zeros((0,0),bool)
        bits=np.packbits(a,axis=1).tobytes() if a.size else b''
        recs.append(struct.pack('<IIBBbbBxxx',c,len(blob),a.shape[1],a.shape[0],int(x0+l-1),int(y0+t-1),round(f.getlength(ch))));blob+=bits
    tabs.append((s,b,asc,desc,recs))
hdr=struct.pack('<I',len(tabs));pos=4+16*len(tabs);body=b''
for s,b,asc,desc,recs in tabs:hdr+=struct.pack('<HHHHII',s,b,asc,desc,len(recs),pos+len(body));body+=b''.join(recs)
fo=hdr+body;base=len(fo);out['FONTS']=struct.pack('<I',base)+fo+blob   # offsets count from byte 4
# ---- strings
class Str:
    def __init__(s):s.b=b'\0';s.d={'':0}
    def __call__(s,t):
        if t not in s.d:s.d[t]=len(s.b);s.b+=t.encode()+b'\0'
        return s.d[t]
KIND={'HUT':0,'TOWN':1,'USAT':1,'POPL':1,'METR':1,'HILL':2,'PASS':3,'LAKE':4,'WWAY':5}
fold=lambda t:''.join(c for c in unicodedata.normalize('NFD',t) if not unicodedata.combining(c)).lower()
# ---- sheets
st=Str();rec=b'';codes=set()
SL=sorted(S.items(),key=lambda k:(len(k[0])==4,k[0]))      # shifted sheets first: the regular ones are drawn over them
for k,(b,name) in SL:
    code=k[:4];assert code in Z and code not in codes,(k,code);codes.add(code)
    big=[p for p in GN if b[0]<=p[0][0]<b[2] and b[1]<=p[0][1]<b[3] and p[1]['desc_code'] in('TOWN','USAT','POPL','METR','HILL','MPLA','LAKE')]
    big.sort(key=lambda p:-p[1]['size']);s=[];t='';f=F(16)
    for p in big:
        n=p[1]['name']
        if n not in s and n!=name:s.append(n)
    for v in s:
        q=t+(',  ' if t else '')+v
        if f.getlength(q)>400:break
        t=q
    rec+=struct.pack('<8siiII',code.encode(),wx(b[0]),wy(b[3]),st(name.split(' (')[0]),st(t))
out['SHEETS']=struct.pack('<II',len(SL),8+len(rec))+rec+st.b
# ---- places
st=Str();L=[]
for p in GN:
    q=p[1]
    if q['desc_code'] not in KIND or q['name'].startswith('Trig'):continue
    f=fold(q['name']);key=re.sub(r'^(the|mount|mt|lake|lakes|lac|loch)\s+(?=\S)','',f)
    L.append((key,f,q['name'],KIND[q['desc_code']],p[0]))
L.sort();rec=b'';seen=set();n=0
for key,f,name,k,(e,no) in L:
    if (name,k,round(e/300),round(no/300)) in seen:continue
    seen.add((name,k,round(e/300),round(no/300)));a=re.sub('[^a-z]','',key)+'  ';n+=1
    rec+=struct.pack('<iiI2sBx',wx(e),wy(no),st(name),a[:2].encode(),k)
out['PLACES']=struct.pack('<II',n,8+len(rec))+rec+st.b
# ---- drawn pages, 1 bit, in the screen's own layout: column by column from the right, top bit first
def plane(im):
    a=np.asarray(im)<128;return np.packbits(a.T[::-1],axis=1).tobytes()
yy,xx=np.mgrid[0:H,0:W];DOT=((xx%2==0)&(yy%2==0));
def stipple(mask,dot=DOT):return Image.fromarray(np.where(mask&dot,0,255).astype(np.uint8))
def bold(d,xy,t,f,**k):d.text(xy,t,font=f,fill=0,**k)
def mode1(im):
    d=ImageDraw.Draw(im);d.fontmode='1';return d
idx=b'';par=b''
for half in 'NS':
    c0,c1,r0,r1=(18,46,0,ROWS.index('BR')) if half=='N' else (3,31,ROWS.index('BM'),ROWS.index('CK'))
    nn=c1-c0;m=r1-r0+1;cw=444/nn;ch=min(cw*1.5,560/m);cw=ch/1.5;ox=30+(446-cw*nn)/2;oy=88;q=4
    X=lambda e:ox+((e-1228000)/24000+10-c0)*cw;Y=lambda y:oy+((6234000-y)/36000-r0)*ch
    a=Image.new('L',(W*q,H*q),0);ad=ImageDraw.Draw(a)
    for key,v in(('land',255),('lake',0)):
        for g in NZ[key]:
            for p in polys(g):ad.polygon([(X(x)*q,Y(y)*q) for x,y in p[0]],fill=v)
    mask=np.asarray(a.resize((W,H),Image.BOX))>127;box=(int(ox),oy,int(ox+cw*nn)+1,int(oy+ch*m)+1)
    clip=np.zeros_like(mask);clip[box[1]:box[3],box[0]:box[2]]=1
    im=stipple(mask&clip);d=mode1(im);bold(d,(20,34),'North Island' if half=='N' else 'South Island',F(26,1),anchor='lm');bold(d,(460,34),'Choose a sheet',F(16),anchor='rm');d.line((20,60,460,60),fill=0,width=2)
    for k,(b,_) in S.items():
        x0,x1,y0,y1=X(b[0]),X(b[2]),Y(b[3]),Y(b[1])
        if x0>=box[0]-1 and x1<=box[2]+1 and y0>=box[1]-1 and y1<=box[3]+1:d.rectangle((round(x0),round(y0),round(x1),round(y1)),outline=0)
    for i in range(nn):
        if (c0+i)%2==0:bold(d,(ox+cw*(i+.5),oy-8),f'{c0+i:02d}',F(12),anchor='mm')
    for i in range(m):bold(d,(ox-14,oy+ch*(i+.5)),ROWS[r0+i],F(12),anchor='mm')
    im.save(f'/tmp/idx{half}.png');idx+=plane(im)
    bx=cw/4800;by=ch/7200;par+=struct.pack('<4f4f',X(1000000),bx,Y(6300000),by,*box)
out['INDEX']=par+idx
# ---- world and regions
src=open('/tmp/bad.py').read();a=src.index("w=json.load");b=src.index("B=[]");exec(src[a:b])
import math
R=[('World',(-128,186,-50,72),(10,72,470,330)),('Europe',(-11,36,34,66),0),('Asia',(34,146,-11,56),0),('Africa',(-19,53,-36,38),0),
   ('North America',(-128,-58,6,56),0),('South America',(-84,-32,-57,14),0),('Australia and New Zealand',(110,180,-49,-8),0)]
wb=struct.pack('<I',len(R));pl=b''
for name,(l0,l1,b0,b1),box in R:
    x0,y0,x1,y1=box or (10,72,470,636);q=3
    if not box:  # keep shapes true near the middle of the region
        k=math.cos(math.radians((b0+b1)/2));sx=(x1-x0)/((l1-l0)*k);sy=(y1-y0)/(b1-b0);s=min(sx,sy);w2=(l1-l0)*k*s/2;h2=(b1-b0)*s/2;cx,cy=(x0+x1)/2,(y0+y1)/2
        # fill the box: widen the shorter span
        if sx<sy:e=((y1-y0)/s-(b1-b0))/2;b0-=e;b1+=e
        else:e=((x1-x0)/s/k-(l1-l0))/2;l0-=e;l1+=e
    s=cr.ImageSurface(cr.FORMAT_A8,W*q,H*q);g=cr.Context(s);g.scale(q,q);g.rectangle(x0,y0,x1-x0,y1-y0);g.clip()
    X=lambda o:x0+(o-l0)/(l1-l0)*(x1-x0);Y=lambda a:y0+(b1-a)/(b1-b0)*(y1-y0);g.set_fill_rule(cr.FILL_RULE_EVEN_ODD)
    def path(poly,k):
        for r in poly:
            for i,(a,b) in enumerate(r):(g.line_to if i else g.move_to)(X(a+k),Y(b))
            g.close_path()
    for poly in land:
        if min(p[1] for p in poly[0])<-62:continue
        for k in(-360,0,360):path(poly,k);g.fill()
    if not box:
        g.set_operator(cr.OPERATOR_CLEAR);g.set_line_width(2)
        for poly in cty:
            if min(p[1] for p in poly[0])<-62:continue
            for k in(-360,0,360):path(poly,k);g.stroke()
    m=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(H*q,-1)[:,:W*q];mask=np.asarray(Image.fromarray(m).resize((W,H),Image.BOX))>127
    im=stipple(mask);d=mode1(im);bold(d,(20,34),'Building a Day' if box else name,F(26 if len(name)<20 else 22,1),anchor='lm');d.line((20,60,460,60),fill=0,width=2)
    im.save(f'/tmp/w_{name[:6]}.png');pl+=plane(im)
    wb+=struct.pack('<28s4f4f',name.encode(),l0,l1,b0,b1,x0,y0,x1,y1)
out['WORLD']=wb+pl
names=list(out);pos=12+16*len(names);h=b'KMAP'+struct.pack('<II',1,len(names));b=b''
for k in names:h+=struct.pack('<8sII',k.encode(),pos+len(b),len(out[k]));b+=out[k];b+=b'\0'*(-len(b)%4)
open('/home/claude/fw/sd/Maps/maps.dat','wb').write(h+b)
print({k:len(v) for k,v in out.items()},len(h+b),n,'places')
