import sys,json,glob;sys.path.insert(0,'/home/claude/tools')
from ui import *
import cairocffi as c
w=json.load(open('/tmp/wa/package/countries-50m.json'));sc,tr=w['transform']['scale'],w['transform']['translate'];arcs=[]
for a in w['arcs']:
    x=y=0;o=[]
    for p in a:x+=p[0];y+=p[1];o.append((x*sc[0]+tr[0],y*sc[1]+tr[1]))
    arcs.append(o)
def ring(r):
    o=[]
    for i in r:
        a=arcs[i] if i>=0 else arcs[~i][::-1];o+=a[1 if o else 0:]
    u=[o[0]]
    for a,b in o[1:]:
        while a-u[-1][0]>180:a-=360
        while a-u[-1][0]<-180:a+=360
        u.append((a,b))
    return u
def geo(g):
    return [g['arcs']] if g['type']=='Polygon' else g['arcs'] if g['type']=='MultiPolygon' else []
land=[[ring(r) for r in p] for g in w['objects']['land']['geometries'] for p in geo(g)]
cty=[[ring(r) for r in p] for g in w['objects']['countries']['geometries'] for p in geo(g)]
B=[]
for l in open(glob.glob('/tmp/claude-tool-results/*/mcp-claude-artifacts-blob-1798320647297*.txt')[0]):
    try:o=json.loads(l[l.index('{'):])['data']
    except Exception:continue
    if 'lat' in o:B.append(o)
B.sort(key=lambda b:float(b['day']));print(len(B))
def chart(box,area,cur,num,borders=0):
    x0,y0,x1,y1=box;l0,l1,b0,b1=area;s=c.ImageSurface(c.FORMAT_ARGB32,W,H);g=c.Context(s);v=lambda k:k/255
    g.set_source_rgb(*[v(WH)]*3);g.paint();g.rectangle(x0,y0,x1-x0,y1-y0);g.clip()
    X=lambda o:x0+(o-l0)/(l1-l0)*(x1-x0);Y=lambda a:y0+(b1-a)/(b1-b0)*(y1-y0)
    g.set_fill_rule(c.FILL_RULE_EVEN_ODD);g.set_source_rgb(*[v(LT)]*3)
    for poly in land:
        if min(p[1] for p in poly[0])<-62:continue
        for k in(-360,0,360):
            for r in poly:
                for i,(a,b) in enumerate(r):(g.line_to if i else g.move_to)(X(a+k),Y(b))
                g.close_path()
            g.fill()
    if borders:
        for poly in cty:
            for r in poly:
                for i,(a,b) in enumerate(r):(g.line_to if i else g.move_to)(X(a),Y(b))
                g.close_path()
        g.set_source_rgb(*[v(WH)]*3);g.set_line_width(1.5);g.stroke()
    im=Image.frombuffer('RGBA',(W,H),bytes(s.get_data()),'raw','BGRA',0,1).convert('L');d=ImageDraw.Draw(im);pts=[]
    for b in B:
        x,y=X(b['lng']),Y(b['lat'])
        if x0<x<x1 and y0<y<y1:pts.append([x,y,b])
    r=11 if num else 5
    for _ in range(200 if num else 0):   # numbers that would cover each other move apart
        for i,p in enumerate(pts):
            for q in pts[:i]:
                dx,dy=p[0]-q[0],p[1]-q[1];e=(dx*dx+dy*dy)**.5 or .1
                if e<24:
                    k=(24-e)/2/e;dx=dx or .1;p[0]+=dx*k;p[1]+=dy*k;q[0]-=dx*k;q[1]-=dy*k
        for p in pts:p[0]=min(max(p[0],x0+12),x1-12);p[1]=min(max(p[1],y0+12),y1-12)
    pts.sort(key=lambda p:p[2]['name'].startswith(cur))
    for x,y,b in pts:
        s=b['name'].startswith(cur)
        if s:d.ellipse((x-r-6,y-r-6,x+r+6,y+r+6),fill=WH,outline=BL,width=3)
        d.ellipse((x-r-1,y-r-1,x+r+1,y+r+1),fill=BL,outline=WH)
        if num:d.text((x,y),str(int(float(b['day']))),font=F(12,1),fill=WH,anchor='mm')
    return im,d
def card(d,cur,y):
    b=[b for b in B if b['name'].startswith(cur)][0];d.rounded_rectangle((20,y,460,y+104),10,fill=WH,outline=BL,width=2)
    d.text((38,y+28),b['name'],font=F(23,1),fill=BL,anchor='lm');d.text((38,y+56),f"{b['city']}, {b['year']}",font=F(17),fill=BL,anchor='lm')
    d.text((38,y+82),f"Day {int(float(b['day']))}.  {b['word']}",font=F(16),fill=BL,anchor='lm')
O='/home/claude/out/preview/ui/'
im,d=chart((10,72,470,330),(-128,186,-50,72),'Futuna',0);head(d,'Building a Day','42 buildings')
card(d,'Futuna',346)
for i,(a,b) in enumerate((("Read today's building",''),('Zoom to a region','Pacific'),('List by day',''),('List by word','42 words'))):
    yy=466+i*58;f=WH if i==1 else BL
    if i==1:d.rounded_rectangle((12,yy,468,yy+50),10,fill=BL)
    d.text((30,yy+25),a,font=F(21,i==1),fill=f,anchor='lm');d.text((450,yy+25),b,font=F(17),fill=f,anchor='rm')
hints(d,('Back','Open','Up','Down'));im.save(O+'b1.png')
im,d=chart((10,72,470,636),(-11,34,34,66),'Säynätsalo',1,1);head(d,'Europe','Choose a building');card(d,'Säynätsalo',648);hints(d,('Back','Open','Up','Down'));im.save(O+'b2.png')
o=Image.new('L',(1020,866),215);d=ImageDraw.Draw(o)
for i,t in enumerate(('1  All your buildings','2  A region, closer in')):
    x=20+i*500;d.text((x,26),t,font=F(22,1),fill=20,anchor='lm');o.paste(Image.open(O+f'b{i+1}.png'),(x,46))
o.save('/home/claude/out/preview/Building a Day map.png')
