"""Splits a Topo50 image into its parts (names, tracks, rivers, contours, roads...) and draws them in 4 greys."""
import cv2,numpy as np
PX=4.2333333
FAT=.62
E=lambda n:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
U=lambda m:m.astype(np.uint8)*255
def comps(m,maxside):
    n,l,s,_=cv2.connectedComponentsWithStats(U(m),connectivity=8)
    ok=(s[:,2]<=maxside)&(s[:,3]<=maxside)&(s[:,4]>=12);ok[0]=False
    return ok[l]
def gridmask(blue,ox,oy):
    """1 km lines. ox,oy: pixel position of one line crossing."""
    H,W=blue.shape;g=np.zeros((H,W),bool);step=1000/PX
    for ax,o,n in((1,ox,W),(0,oy,H)):
        for k in range(int(-o//step)-1,int((n-o)//step)+2):
            c=int(round(o+k*step))
            if not 3<=c<n-4:continue
            if ax==1:g[:,c-2:c+3]=True
            else:g[c-2:c+3]=True
    return g
def layers(a,ox,oy):
    R,G,B=[a[...,i].astype(np.int16) for i in range(3)];mx=a.max(2).astype(np.int16)
    teal=(R<70)&(G-R>30)
    dark=np.clip((150-mx)/80.,0,1)*(~teal);black=(mx<105)&~teal
    blue=((B-R>70)&(B>G)|teal)&~black
    orange=(R-B>70)&(R>G+25)&~black
    flat=(abs(R-0xf1)<4)&(abs(G-0x91)<5)&(B<8)
    hwy=cv2.morphologyEx(U((R>200)&(G<125)&(G>70)&(B<40)&(R-G>110)),cv2.MORPH_OPEN,E(3))
    road=cv2.morphologyEx(U(flat|(hwy>0)),cv2.MORPH_OPEN,E(5))
    n,l,s,_=cv2.connectedComponentsWithStats(road);keep=s[:,4]>260;keep[0]=False
    road=cv2.dilate(U(keep[l]),E(3))&U(orange|(hwy>0))
    cont=orange&~(road>0)
    g=gridmask(blue,ox,oy)
    cross=cv2.dilate(U(blue&~g),E(5))>0
    b=blue&(~g|cross)
    fat=cv2.morphologyEx(U(b),cv2.MORPH_OPEN,E(3))>0
    dens=cv2.blur((blue&~g).astype(np.float32),(121,121))
    # names in blue: strokes at least 4 px thick, small pieces, with other pieces close by
    core=comps(cv2.morphologyEx(U(b),cv2.MORPH_OPEN,np.ones((4,4),np.uint8))>0,60)
    whole=comps(cv2.morphologyEx(U(b),cv2.MORPH_OPEN,np.ones((2,2),np.uint8))>0,60)
    n,l,s,_=cv2.connectedComponentsWithStats(U(whole),connectivity=8)
    hit=np.bincount(l.ravel(),weights=core.ravel(),minlength=n);icy=np.bincount(l.ravel(),weights=(dens>.11).ravel(),minlength=n)>.5*s[:,4];gz=np.bincount(l.ravel(),weights=(cv2.dilate(U(g),E(3))>0).ravel(),minlength=n)>.35*s[:,4];good=((hit>np.where(icy,.22,.04)*s[:,4]))&~(gz&(s[:,3]<9))&(np.maximum(s[:,2],s[:,3])>=9);good[0]=False
    # on ice, contours look like letters: keep only pieces close to at least two real letter shapes
    md=np.maximum(s[:,2],s[:,3]);nd=np.minimum(s[:,2],s[:,3]);ar=s[:,4]
    bd=cv2.blur(((b|orange)&~g).astype(np.float32),(31,31));crowd=np.bincount(l.ravel(),weights=bd.ravel(),minlength=n)/np.maximum(ar,1)
    seed=good&(ar/np.maximum(md,1)>=6.2)&(nd>=9)&(md>=12)&(md<=40)&((crowd<.45)|~icy)
    pt=np.zeros(b.shape,np.float32);cx=(s[:,0]+s[:,2]//2);cy=(s[:,1]+s[:,3]//2);pt[cy[seed],cx[seed]]=1
    around=cv2.boxFilter(pt,-1,(121,121),normalize=False,borderType=cv2.BORDER_CONSTANT)
    cnt=around[cy,cx]
    good&=np.where(icy,(cnt>=3)&(crowd<.45),cnt>=2)
    btext=cv2.dilate(U(good[l]),E(3))>0; btext&=blue
    od=cv2.blur(orange.astype(np.float32),(121,121))
    ice=(dens>.11)|((dens>.065)&(od<.6*dens))|((cv2.blur((blue&~g).astype(np.float32),(35,35))>.24)&(dens>.07))
    # glacier contours are mostly fine lines; rivers and drains are mostly thick ones
    ice&=cv2.blur((fat&~g).astype(np.float32),(121,121))<FAT*dens
    ice=cv2.dilate(U(ice),E(25))>0
    water=cv2.morphologyEx(cv2.morphologyEx(U((B-R>14)&(B>=G)&~blue&~black&(R<225)),cv2.MORPH_OPEN,E(7)),cv2.MORPH_CLOSE,np.ones((15,15),np.uint8))>0
    lim=cv2.dilate(U(water),E(9))>0
    icec=b&ice&~btext&~lim
    stream=b&~icec&~btext
    c=cont|icec
    index=cv2.morphologyEx(U(c),cv2.MORPH_OPEN,E(3))>0
    n,l,s,_=cv2.connectedComponentsWithStats(U(index),connectivity=8);k=np.maximum(s[:,2],s[:,3])>40;k[0]=False;index=k[l]
    num=cv2.dilate(U(comps(cv2.morphologyEx(U(c),cv2.MORPH_OPEN,E(2))>0,24)),E(3))>0
    cd=cv2.blur(c.astype(np.float32),(25,25));index&=cd<.60
    green=(G>=R)&(G-B>14)&~black
    bush=cv2.morphologyEx(cv2.morphologyEx(U(green),cv2.MORPH_OPEN,E(5)),cv2.MORPH_CLOSE,np.ones((13,13),np.uint8))>0
    return dict(dark=dark,black=black,btext=btext,stream=stream,cont=c,index=index,num=num&c,road=road>0,hwy=hwy>0,water=water,bush=bush,grid=g&~water,cd=cd)
def render(L,x0,y0,mpp,o,w=480,h=800,gx=(),gy=()):
    """x0,y0 source pixels; mpp metres per screen pixel; o style options"""
    k=mpp/PX;M=np.float32([[k,0,x0+(k-1)/2],[0,k,y0+(k-1)/2]])
    f=max(1,k)
    def S(m,fat=0):
        m=m.astype(np.float32)
        if fat:m=cv2.dilate(m,E(fat))
        if k>1:m=cv2.GaussianBlur(m,(0,0),.30*k)
        return cv2.warpAffine(m,M,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    t=np.zeros((h,w),np.float32)
    yy,xx=np.mgrid[:h,:w]
    up=lambda v,c:np.maximum(t,v*np.clip(c,0,1))
    wat=S(L['water'])>.5
    if o.get('bush')=='dots':t[(S(L['bush'])>.5)&(yy%8==0)&((xx+(yy//8%2)*4)%8==0)]=.4
    if o.get('bush')=='tint':t[(S(L['bush'])>.5)&~wat]=.34
    t[wat]=.34
    if o.get('thin'):t[(S(L['cd']>=o['thin'])>.5)&~wat]=.34      # cliffs: flat grey
    if o.get('minor',.34):
        m=L['cont']&~L['index']
        if o.get('thin'):m=m&(L['cd']<o['thin'])
        t=up(o['minor'],S(m)*1.9)
    t=up(o.get('index',.67),S(L['index'],o.get('ifat',0))*1.7)
    t=up(o.get('stream',.67),S(L['stream'],o.get('sfat',0))*1.7)
    edge=cv2.morphologyEx(U(wat),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
    t[edge]=1
    r=S(L['road']);R=r>.45
    if o.get('road')=='case':
        cas=(cv2.dilate(U(R),np.ones((3,3),np.uint8))>0)&~R;t[R]=0;t[cas]=.67 if o.get('soft') else 1
        t[S(L['hwy'])>.45]=.67
    else:t[R]=.34
    txt=np.clip(S(L['dark'],o.get('tfat',0))*1.5-.12,0,1);bt=np.clip(S(L['btext'],0)*1.6-.1,0,1)
    txt=np.maximum(txt,bt)
    core=U(txt>.55)
    hal=cv2.dilate(core,E(o.get('halo',5)))>0
    lines=np.zeros_like(hal)
    t=np.where(hal&(txt<.3)&~(R if o.get('road')=='case' else np.zeros_like(R)),np.where(wat&hal,0 if o.get('whalo',1) else .34,0),t)
    t=np.maximum(t,txt)
    line=np.zeros((h,w),bool);line[:,[x for x in gx if 0<=x<w]]=True;line[[y for y in gy if 0<=y<h]]=True
    t[line&~(cv2.dilate(U(txt>.4),E(3))>0)]=1
    q=np.digitize(t,[.2,.52,.84])
    return q if o.get('raw') else np.array([238,165,80,22],np.uint8)[q]
