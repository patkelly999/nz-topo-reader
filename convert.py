"""Topo50 GeoTIFF -> CrossPoint XTCH map. 10 columns x 9 rows, 5 m/px."""
import sys,struct,numpy as np,cv2
import style
from PIL import Image,ImageDraw,ImageFont
Image.MAX_IMAGE_PIXELS=None
src,out,title=sys.argv[1:4]
im=Image.open(src);px=im.tag_v2[33550][0];tp=im.tag_v2[33922];E0,N0=tp[3],tp[4]
if im.mode=='RGBA':                       # outside the map is transparent: make it white
    w=Image.new('RGB',im.size,'white');w.paste(im,mask=im.getchannel('A'));im=w
a=np.array(im.convert('RGB'))
fw,fh=int(24000/px+.5),int(36000/px+.5)   # pad a short sheet, so that its scale stays right
a=np.pad(a[:fh+2],((0,max(0,fh-a.shape[0])),(0,max(0,fw-a.shape[1])),(0,0)),constant_values=255)
H,W=a.shape[:2]
CW,RH,NC,NR,MPP=480,800,10,9,5
style.PX=px
STYLE=dict(minor=.34,index=.67,stream=1,road='case',bush='dots',thin=.62,raw=1)
u=lambda m:m.astype(np.uint8)*255
km=lambda lo,hi:range(int(np.floor(lo/1000)),int(np.ceil(hi/1000))+1)
gx=[round((e*1000-E0)/MPP) for e in km(E0,E0+24000)]
gy=[round((N0-n*1000)/MPP) for n in km(N0-36000,N0)]
v=np.zeros((RH*NR,CW*NC),np.uint8)       # 0 white 2 light 1 dark 3 black
keep={k:np.zeros((H,W),np.uint8) for k in('water','bush','road','hwy','stream')}
for r in range(NR):                      # one row of pages at a time, with a margin, to save memory
    y0=r*RH*MPP/px;t0=max(int(y0)-160,0);t1=min(int(y0+RH*MPP/px)+160,H)
    L=style.layers(a[t0:t1],gx[1]*MPP/px,gy[-1]*MPP/px-t0 if 0<=gy[-1] else gy[-2]*MPP/px-t0)
    q=style.render(L,0,y0-t0,MPP,STYLE,CW*NC,RH,gx,[y-r*RH for y in gy])
    v[r*RH:(r+1)*RH]=np.array([0,2,1,3],np.uint8)[q]
    b0,b1=int(y0),min(int(y0+RH*MPP/px)+1,H)
    for k,m in keep.items():m[b0:b1]=u(L[k][b0-t0:b1-t0])
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
def tag(p,t,s=17):
    i=Image.new('L',(480,800),0);d=ImageDraw.Draw(i);w=d.textlength(t,font=F(s))
    d.text((6,3),t,font=F(s),fill=255);m=np.array(i)>120
    p[:s+9,:int(w)+13]=0;p[s+9,:int(w)+14]=3;p[:s+9,int(w)+13]=3;p[m]=3
pages=[]
for r in range(NR):
    for c in range(NC):
        p=v[r*RH:(r+1)*RH,c*CW:(c+1)*CW].copy();tag(p,f'{"ABCDEFGHIJ"[c]}{r+1}');pages.append(p)
# index page: whole sheet with lettered grid
z=np.zeros((800,480),np.uint8)
small=lambda m:cv2.resize(m,(460,690),interpolation=cv2.INTER_AREA)
sm=[(small(keep['water']|keep['bush']),128,2),(small(keep['road']),45,1),(small(cv2.dilate(keep['stream'],np.ones((3,3),np.uint8))),70,1),(small(keep['hwy']),45,3)]
o=np.zeros((690,460),np.uint8)
for m,t,q in sm:o[m>t]=q
z[80:770,10:470]=o
i=Image.new('L',(480,800),0);d=ImageDraw.Draw(i)
d.text((10,8),title,font=F(22),fill=255);d.text((10,38),'Index: match the tag on each page',font=F(14),fill=255)
for c in range(11):d.line([(10+c*46,80),(10+c*46,770)],fill=255)
for r in range(10):d.line([(10,80+int(r*690/9)),(470,80+int(r*690/9))],fill=255)
for c in range(10):d.text((27+c*46,61),"ABCDEFGHIJ"[c],font=F(14),fill=255)
z[np.array(i)>120]=3
i=Image.new('L',(480,800),0);d=ImageDraw.Draw(i)
for r in range(9):
    for c in range(10):
        x,y=13+c*46,83+int(r*690/9);z[y-1:y+14,x-1:x+21]=0
        d.text((x,y),f'{"ABCDEFGHIJ"[c]}{r+1}',font=F(11),fill=255)
d.text((10,776),'Source: LINZ Topo50, CC BY 4.0. Modified.',font=F(11),fill=255);z[np.array(i)>120]=3
pages.append(z)
def enc(p):
    t=p[:,::-1].T       # columns right-to-left
    return np.packbits(t>>1,axis=1).tobytes()+np.packbits(t&1,axis=1).tobytes()
n=len(pages);ch=[('Index map',91,91)]+[(f'Row {r+1}'+(' (north)' if r==0 else ' (south)' if r==8 else ''),r*10+1,r*10+10) for r in range(9)]
co=0x100;pt=co+96*len(ch);do=pt+16*n;pb=96000;ps=22+pb
h=struct.pack('<IBBHBBBBIQQQQII',0x48435458,1,0,n,0,1,0,1,1,0x38,pt,do,0,co,0)
b=bytearray(do);b[:56]=h;t=title.encode()[:127];b[0x38:0x38+len(t)]=t;b[0xB8:0xB8+4]=b'LINZ'
for i,(nm,s,e) in enumerate(ch):
    b[co+96*i:co+96*i+len(nm)]=nm.encode();struct.pack_into('<HH',b,co+96*i+0x50,s,e)
for i in range(n):struct.pack_into('<QIHH',b,pt+16*i,do+i*ps,ps,480,800)
with open(out,'wb') as f:
    f.write(b)
    for p in pages:f.write(struct.pack('<IHHBBIQ',0x00485458,480,800,0,0,pb,0)+enc(p))
print(n,'pages',E0,N0,px)
