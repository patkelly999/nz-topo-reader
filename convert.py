"""Topo50 GeoTIFF -> CrossPoint XTCH map. 10 columns x 9 rows, 5 m/px."""
import sys,struct,numpy as np,cv2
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
R,G,B=[a[...,i].astype(np.int16) for i in range(3)]
mx=a.max(2);mn=a.min(2)
u=lambda m:m.astype(np.uint8)*255
teal=(R<70)&(G-R>30)     # blue ink over bush, contours or the green forest pattern
black=(mx<105)&~teal
blue=((B-R>70)&(B>G)|teal)&~black
orange=(R-B>70)&(R>G+25)&~black
green=(G>=R)&(G-B>14)&~black
wfill=(B-R>14)&(B>=G)&~blue&~black
k5=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
road=cv2.dilate(cv2.morphologyEx(u(orange),cv2.MORPH_OPEN,k5),k5)&u(orange)
hwy=cv2.morphologyEx(road&u(R-G>120),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
cont=u(orange)&~road
# 1 km grid lines are printed in the same blue as streams: soften thin runs on them
grid=np.zeros((H,W),bool)
ky=np.ones((1,13),np.uint8);kx=np.ones((13,1),np.uint8)
ub=u(blue)
hrun=cv2.morphologyEx(cv2.morphologyEx(ub,cv2.MORPH_CLOSE,np.ones((1,15),np.uint8)),cv2.MORPH_OPEN,ky)>0;vrun=cv2.morphologyEx(cv2.morphologyEx(ub,cv2.MORPH_CLOSE,np.ones((15,1),np.uint8)),cv2.MORPH_OPEN,kx)>0
def thick(band,ax):   # numbers and crossing streams are much thicker than a grid line
    t=(band.sum(ax)>7).astype(np.uint8)
    t=cv2.morphologyEx(t.reshape(1,-1),cv2.MORPH_CLOSE,np.ones((1,17),np.uint8))
    return cv2.dilate(t,np.ones((1,7),np.uint8)).ravel()>0
for e in range(int(np.ceil(E0/1000)),int((E0+W*px)//1000)+1):
    c=round((e*1000-E0)/px)
    if c>=W:continue
    lo,hi=max(c-6,0),c+7;m=vrun[:,lo:hi].copy();m[:,max(c-2,0)-lo:c+3-lo]|=blue[:,max(c-2,0):c+3]
    grid[:,lo:hi]|=m&~thick(blue[:,max(c-14,0):c+15],1)[:,None]
for n in range(int(np.ceil((N0-H*px)/1000)),int(N0//1000)+1):
    r=round((N0-n*1000)/px)
    if r>=H:continue
    lo,hi=max(r-6,0),r+7;m=hrun[lo:hi].copy();m[max(r-2,0)-lo:r+3-lo]|=blue[max(r-2,0):r+3]
    grid[lo:hi]|=m&~thick(blue[max(r-14,0):r+15],0)[None,:]
stream=cv2.dilate(u(blue&~grid),np.ones((2,2),np.uint8))
k9=np.ones((13,13),np.uint8)
cl=lambda m:cv2.morphologyEx(cv2.morphologyEx(u(m),cv2.MORPH_OPEN,k5),cv2.MORPH_CLOSE,k9)
bush=cl(green);water=cl(wfill);fill=bush|water
gline=u((green)&(R-B>60))
CW,RH,NC,NR=480,800,10,9
M=np.float32([[5/px,0,(5/px-1)/2],[0,5/px,(5/px-1)/2]])
def cov(m):
    m=cv2.blur(m,(2,2)) if 0 else m
    big=cv2.resize(m[:int(36000/px+.5),:int(24000/px+.5)],(CW*NC,RH*NR),interpolation=cv2.INTER_AREA)
    return big
v=np.zeros((RH*NR,CW*NC),np.uint8)       # 0 white 2 light 1 dark 3 black
def sharp(c):
    f=c.astype(np.float32);return np.clip(f+1.2*(f-cv2.GaussianBlur(f,(0,0),1.0)),0,255)
style=sys.argv[4] if len(sys.argv)>4 else 'strong'
yy,xx=np.mgrid[:RH*NR,:CW*NC]
cb,cw,cg,cr,cc,ch_,cs,ck,cl_=[cov(m) for m in(bush,water,u(grid),road,cont,hwy,stream,u(black),gline)]
ck=sharp(ck);cc=sharp(cc)
edge=cv2.morphologyEx(u(cw>128),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
dots=(yy%6==0)&((xx+(yy//6%2)*3)%6==0)
if style=='soft':
    v[(cb>128)&((xx+yy)%2==0)]=2;v[cw>128]=2;v[cl_>115]=2;v[cg>90]=2;v[cr>120]=2;v[cc>85]=1;v[ch_>120]=1;v[cs>85]=1;v[ck>100]=3
elif style=='strong':
    v[(cb>128)&dots]=1;v[cw>128]=2;v[edge]=3;v[cl_>115]=2;v[cg>90]=2;v[cc>100]=1
    v[cr>120]=2;v[cs>85]=3;v[ch_>120]=3;v[ck>105]=3
else:                                     # bw: pure black and white
    v[(cb>128)&dots]=3;v[(cw>128)&(yy%4==0)]=3;v[edge]=3
    v[(cl_>115)&((xx+yy)%2==0)]=3;v[(cg>90)&((xx+yy)%4==0)]=3;v[cc>110]=3
    v[cr>120]=0;v[cs>85]=3;v[ch_>120]=3;v[ck>105]=3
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
z=np.zeros((800,480),np.uint8);sm=[(cv2.resize(u(m),(460,690),interpolation=cv2.INTER_AREA),t,q) for m,t,q in((fill>0,128,2),(road>0,45,1),(hwy>0,45,3),((cov(stream)>85),70,1))]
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
if style=='bw':z=np.where((z==3)|((z==1))|((z==2)&(np.add.outer(np.arange(800),np.arange(480))%2==0)),3,0).astype(np.uint8)
pages.append(z)
one=style=='bw'
def enc(p):
    if one:return np.packbits(p==0,axis=1).tobytes()
    t=p[:,::-1].T       # columns right-to-left
    return np.packbits(t>>1,axis=1).tobytes()+np.packbits(t&1,axis=1).tobytes()
n=len(pages);ch=[('Index map',91,91)]+[(f'Row {r+1}'+(' (north)' if r==0 else ' (south)' if r==8 else ''),r*10+1,r*10+10) for r in range(9)]
co=0x100;pt=co+96*len(ch);do=pt+16*n;pb=48000 if one else 96000;ps=22+pb
h=struct.pack('<IBBHBBBBIQQQQII',0x00435458 if one else 0x48435458,1,0,n,0,1,0,1,1,0x38,pt,do,0,co,0)
b=bytearray(do);b[:56]=h;t=title.encode()[:127];b[0x38:0x38+len(t)]=t;b[0xB8:0xB8+4]=b'LINZ'
for i,(nm,s,e) in enumerate(ch):
    b[co+96*i:co+96*i+len(nm)]=nm.encode();struct.pack_into('<HH',b,co+96*i+0x50,s,e)
for i in range(n):struct.pack_into('<QIHH',b,pt+16*i,do+i*ps,ps,480,800)
with open(out,'wb') as f:
    f.write(b)
    for p in pages:f.write(struct.pack('<IHHBBIQ',0x00475458 if one else 0x00485458,480,800,0,0,pb,0)+enc(p))
print(n,'pages',E0,N0,px)
