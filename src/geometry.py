"""Millimetre solids, Z up. Annotations in the same world coordinates."""
import numpy as np
from math import *
from manifold3d import Manifold as M, CrossSection as CS, Mesh, OpType
steel,teal,amber,ink,red,blue,white=range(7)
palette=['#e5e8eb','#507fc1','#dba561','#566170','#ce414e','#a6b0bd','#fcf8f2']
def at(s,x=0,y=0,z=0): return s.translate((x,y,z))
def B(w,d,h,x=0,y=0,z=0): return at(M.cube((w,d,h),True),x,y,z+h/2)
def C(r,h,x=0,y=0,z=0,n=80,r2=-1): return at(M.cylinder(h,r,r2,n),x,y,z)
def X(s,x=0,y=0,z=0): return at(s.rotate((0,90,0)),x,y,z)
def Y(s,x=0,y=0,z=0): return at(s.rotate((-90,0,0)),x,y,z)
def Z(s,a): return s.rotate((0,0,a))
def ball(r,x,y,z,n=24):return at(M.sphere(r,n),x,y,z)
def ring(r,b,h,z=0):return C(r,h,z=z)-C(b,h+2,z=z-1)
def section(p):
    p=np.asarray(p)
    return CS(p if np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))>0 else p[::-1])
def extr(p,h,z=0):return at(section(p).extrude(h),z=z)
def profile(p,d,y=0):return at(extr(p,d).rotate((90,0,0)),y=y+d/2)
def lathe(p):return section(p).revolve(96)
def arc(x,y,r,a,b,n=20):return [(x+r*cos(t),y+r*sin(t)) for t in np.linspace(radians(a),radians(b),n+1)]
def rounded(w,d,h,r=3,z=0):
    return at(CS.square((w-2*r,d-2*r),True).offset(r, quality=48).extrude(h),z=z)
def plus(ss):return M.batch_hull(ss)
def cut(s):return s ^ B(200,100,200,0,50,-100)
def thread(r,h,p=4,depth=1.5):
    # radial samples around a single-start screw, swept with constant lead
    t=np.linspace(0,2*pi,24,endpoint=False)
    a=r-depth*np.clip((np.abs(t/pi-1)-.14)/.72,0,1)
    return section(np.c_[a*np.cos(t),a*np.sin(t)]).extrude(h,ceil(24*h/p)-1,360*h/p)
def screw(r,h,p=4,depth=1.5,both=True):
    # A bare helix ends in an off-centre outline. Chamfers leave a round, centred end.
    e=r-depth-.3; c=.8*(r-e)
    return thread(r,h,p,depth) ^ lathe([(0,0),(e,0),(r,c)]+([(r,h-c),(e,h)] if both else [(r,h)])+[(0,h)])
def gear(z,m=2,h=9,twist=0,bevel=1):
    R=z*m/2; base=R*cos(radians(20))
    def inv(r):
        t=sqrt(max(0,(r/base)**2-1))
        return t-atan(t)
    rr=max(R-1.22*m,.1)
    flank=[(r,pi*.475/z+inv(R)-inv(r)) for r in np.linspace(max(rr,base),R+m,10)]
    p=[]
    for i in range(z):
        for r,a in [(rr,-pi/z),(rr,-flank[0][1])]+[(r,-a) for r,a in flank]+flank[::-1]+[(rr,flank[0][1])]:
            u=2*pi*i/z+a
            p.append((r*cos(u),r*sin(u)))
    return section(p).extrude(h,8 if twist else 0,twist,(bevel,bevel))-C(R*.32,h+2,z=-1)
def grid(x,y,z,base=0,loop=False):
    a=np.stack(np.broadcast_arrays(x,y,z),axis=-1)
    h,w,_=a.shape
    b=a.copy();b[:,:,2]=base if not loop else b[:,:,2]
    if loop:b[:,:,:2]*=8/np.linalg.norm(b[:,:,:2],axis=2,keepdims=True)
    ids=np.arange(w*h).reshape(h,w)
    if loop:ids=np.c_[ids,ids[:,0]]
    def quads(a,b,c,d):
        return np.vstack([np.stack(t,-1).reshape(-1,3) for t in [(a,b,c),(a,c,d)]])
    f=quads(ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1])
    faces=[f,f[:,::-1]+w*h]
    for r in [ids[0],ids[-1,::-1]]+([] if loop else [ids[:,-1],ids[::-1,0]]):
        faces.append(quads(r[1:],r[:-1],r[:-1]+w*h,r[1:]+w*h))
    return M(Mesh(np.vstack([a,b]).reshape(-1,3).astype('f'),np.vstack(faces).astype('uint32')))
def plate(nx,ny,fn,w=52,d=36):
    x,y=np.meshgrid(np.linspace(-w/2,w/2,nx),np.linspace(-d/2,d/2,ny))
    return grid(x,y,fn(x,y))
def model(i):
    parts=[]; notes=[]
    def add(s,c=steel,mask=None,hi=teal):
        assert s.num_tri()>0,(i,s.status())
        mesh=s.to_mesh()
        v=mesh.vert_properties[:,:3].copy(); f=mesh.tri_verts.copy()
        col=np.full(len(f),c,np.uint8)
        if mask:
            a,b,d=v[f].transpose(1,0,2)
            normal=np.cross(b-a,d-a)
            normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1)[:,None])
            col[mask(*((a+b+d)/3).T,*normal.T)]=hi
        parts.append((v,f,col))
    def note(a,b=None,label=False,kind='dim'):
        notes.append([a,b or a,bool(label),kind if b else 'text'])
    def dash(a,b):note(a,b,'','dash')
    def arrow(a,b):note(a,b,'','arrow')
    def holes(s,pts,r=3): 
        for x,y in pts:s-=C(r,80,x,y,-10)
        return s
    def corners(x,y):return [(a*x,b*y) for a in [-1,1] for b in [-1,1]]
    def inside(x,y,z,u,v,w):
        # The lower clearance bore is not part of either head seat.
        start={24:14.999,25:15.999}.get(i,.001)
        return (abs(x)<26)&(y<17.99)&(y>.001)&(z>start)&(z<25.999)
    if i==1:
        s=B(48,30,4)+B(48,4,30,0,13)
        for x in [-14,14]:s=s-Y(C(3,10),x,8,20)-C(3,8,x,-6,-2)
        add(s,teal)
    if i==24:
        add(cut(B(54,36,26)-C(6,30,z=-1)-C(13,14,z=15)),steel,inside)
    if i==27:add(cut(B(54,36,26)-at(thread(11,30,4.7,2.4),z=-2)),steel,inside)
    if i==132:
        add(at(gear(20),-20),teal)
        add(at(Z(gear(16),180/16),16.15),steel)
    if i in (141,142):
        add(C(23,9),steel,lambda x,y,z,u,v,w:w>.9,teal)
        note((-23 if i==141 else 0,0,9),(23,0,9),True,'dim' if i==141 else 'arrow')
    if i==2:
        add(holes(rounded(64,46,6),corners(25,16)),teal)
        add(ring(14,7,10,6.1)+ring(10,7,5,16))
    if i==3:
        add(holes(ring(26,10,6,12),[p for p in arc(0,0,20,0,315,7)],2.5),teal)
        add(ring(12,10,11.9));add(ring(12,10,3,18.1))
    if i in (4,5):
        add(B(56,32,3)+B(56,3,26,0,14.5))
        for x in ([0] if i==4 else [-16,0,16]):
            add(at(Z(profile([(-12,3.05),(12.95,3.05),(12.95,24)]+([(-12,24)] if i==5 else []),3),90),x),teal)
    if i==6:
        add(holes(rounded(56,40,4)+C(10,18,z=4),[(0,0)]+corners(20,12),4),steel,lambda x,y,z,*_:z>4.01)
    if i==7:
        for h in [0,24]:add(holes(rounded(52,34,4,z=h),corners(18,10)))
        for x,y in corners(18,10):add(at(ring(4.6,2.7,19.8,4.1),x,y),teal)
    if i==8:
        add(rounded(60,40,4));add(B(48,34,1.7,0,-1,4.1),amber);add(B(42,27,13,0,0,5.9))
    if i in (9,30):
        s=plus([C(9,5,x) for x in [-25,25]])
        if i==9:add(holes(s,[(-25,0),(25,0)],4.4),teal)
        else:add(rounded(64,36,7)-plus([C(6,10,x,z=-1) for x in [-17,17]]),steel,lambda x,y,z,u,v,w:(abs(x)<24)&(abs(y)<7)&(abs(w)<.1))
    if i==10:
        add(B(57,22,6,14,z=8));add(B(57,22,5,14,z=2.9),ink)
        add((B(32,8,5,-4,0,-2.2)+B(5,8,34,-18,0,-2.2)+B(33,8,6,-4,0,26))-C(3.2,9,6,0,25),teal)
        add(at(thread(2.9,19,2,.6),6,0,17)+C(6,2.9,6,0,14.1)+X(C(1.5,23),-5,0,34),amber)
    if i==11:add(B(52,32,10)+B(23,32,11,-14.5,0,10),steel,lambda x,y,z,u,v,w:(abs(x+3)<.01)&(u>.9))
    if i==12:add(X(C(14,12)+C(14,36,z=12,r2=7)+C(7,14,z=48)),steel,lambda x,*_:(x>12)&(x<48))
    if i in [13,14]:
        p=[(-24,0),(24,0)]+arc(14,9,10,0,90,1 if i==13 else 24)+[(-24,19)]
        add(profile(p,31),steel,lambda x,y,z,u,v,w:(u>.001)&(w>.001),amber)
    if i in [15,16]:
        p=[(-23,0),(24,0),(24,5)]+arc(-9,14,9,-90,-180)+[(-18,27),(-23,27)]
        s=profile(p,28) if i==15 else B(47,28,5)+B(8,28,27,-19.5)-B(7,31,5,-13,0,2)
        add(s,steel,lambda x,y,z,u,v,w:((u>.001)&(w>.001)) if i==15 else ((x>-17)&(x<-9)&(z>=2)&(z<7)&(abs(v)<.5)),amber)
    if i in [17,18,19]:
        s=rounded(54,38,8)
        if i==17:s-=B(18,22,12,0,-17,-1)
        if i==18:s-=rounded(38,23,10,4,3)
        if i==19:
            for x in [-12,12]:s-=at(rounded(19,28,12,4,-2),x)
        add(s,steel,lambda x,y,z,u,v,w:(abs(x)<22)&(abs(y)<18.99)&(z<7.99)&(z>.01))
    if i==20:
        # diamond peaks on a subdivided cylindrical grip
        t,z=np.meshgrid(np.arange(128)*pi/64,np.linspace(0,22,25));r=16+1.2*(np.abs(np.cos(8*t+z*3*pi/22))+np.abs(np.cos(8*t-z*3*pi/22)))
        s=grid(r*np.cos(t),r*np.sin(t),z,loop=True)
        add(s+ring(12,9,4,22),steel,lambda x,y,z,u,v,w:(x*x+y*y>200)&(z<21.99)&(z>.01))
    if i in [21,22,23,25,26,28,29]:
        tool=C(8,30,z=-1)
        if i==22:tool=C(9,20,z=9)+C(0,5,z=4,r2=9)
        if i==23:tool=C(5,30,z=-1)+C(9,21,z=9)+C(14,10,z=20)
        if i==25:tool=C(6,30,z=-1)+C(6,11,z=16,r2=17)
        if i==28:tool=C(3,30,z=-1);dash((-10,0,26),(-10,0,0));dash((10,0,26),(10,0,0))
        if i==26:add(C(4,32.1,z=-6)+(C(11,6,z=26.1)-C(5.5,5,z=28,n=6)),amber)
        if i==29:
            reamer=C(7.85,23,z=12)
            for x,y in arc(0,0,8,0,330,11):reamer-=C(1.25,18,x,y,10,n=16)
            add(reamer,ink)
        add(cut(B(54,36,26)-tool),steel,inside)
        if i==21:arrow((0,0,31),(0,0,-6))
    if i==31:
        p=arc(-15,0,31,-43,43)+arc(-15,0,21,43,-43)
        add(rounded(58,52,5)-extr(p,8,-1)-C(3.6,9,-15,z=-2),steel,lambda x,y,z,u,v,w:(x>-1)&(x<18)&(abs(y)<24)&(abs(w)<.1))
        dash((-15,0,5),(11,0,5))
    if i in [32,33,37]:
        tool={32:B(21,21,12,z=-1),33:C(13,12,z=-1)^B(25,30,14,-6,0,-2),37:ring(16,11,8,4)}[i]
        add(rounded(52,42,8)-tool,steel,lambda x,y,z,u,v,w:(x*x+y*y<280)&(z<7.99)&(z>.01))
    if i==34:add(C(17,36)-Y(C(6,40),0,-20,18),steel,lambda x,y,z,u,v,w:(abs(x)<6.01)&(abs(z-18)<6.01)&(abs(v)<.1))
    if i==35:add(cut(B(54,36,26)-C(7,30,z=-1)-X(C(5,33),0,0,12)),steel,inside)
    if i==36:add(X(C(14,55)-B(8,6,51,0,13,8)).rotate((117,0,0)),steel,lambda x,y,z,u,v,w:(abs(-.891*y-.454*z)<4.1)&(-.454*y+.891*z>9.9)&(x>7.99)&(x<54.99))
    if i>=38 and i<=40:
        p={38:[(-6,25),(-6,13),(-14,13),(-14,6),(14,6),(14,13),(6,13),(6,25)],39:[(-8,25),(-8,20),(-17,5),(17,5),(8,20),(8,25)],40:[(-18,25),(0,5),(18,25)]}[i]
        add(B(50,35,20)-profile(p,40),steel,lambda x,y,z,u,v,w:(abs(x)<18)&(abs(v)<.1)&(z<19.99)&(z>0))
    rng=np.random.default_rng(i)
    def top(x,y,z,u,v,w):return w>.01
    if i in (41,61,62,66):
        if i==41:
            from scipy.spatial import cKDTree
            seeds=rng.uniform([-28,-21],[28,21],(128,2))
            def grain(x,y):
                a,b=cKDTree(seeds).query(np.stack([x,y],-1),2)[0].transpose(2,0,1)
                return 6+1.25*np.tanh((b-a)*1.25)
            s=plate(82,60,grain)
        if i==61:s=plate(82,60,lambda x,y:6+rng.uniform(-.48,.48,x.shape))
        if i==62:s=plate(3,240,lambda x,y:6+rng.uniform(-.32,.32,(240,1)))
        if i==66:s=plate(30,3,lambda x,y:8+rng.uniform(-3.2,3.2,(1,30)));dash((-26,-18,8),(26,-18,8))
        add(s,steel,top,teal if i!=66 else amber)
    if i in (42,43,44,51,52):
        if i==42:
            add(B(52,21,29)-B(36,30,24,z=-1),steel,lambda x,y,z,u,v,w:v<-.99)
            note((-26,-11,13),(-18,-11,13))
        if i==43:
            add(B(22,24,24,-19));add(at(B(26,24,24)-B(18,30,22,z=-2),18),teal);arrow((-7,0,14),(4,0,14))
        if i==44:
            add(B(48,22,14)-B(34,30,11,z=5));add(at(B(32,20,14)-B(24,22,12,z=-2),z=18),teal)
            arrow((0,0,33),(0,0,46))
        if i==51:
            add(B(52,35,5));add(B(29,20,15,z=5.1),teal)
            add(cut(B(52,35,22,z=31)-B(34,24,19,z=30)))
        if i==52:add(B(56,40,19)-rounded(38,25,20,4,5),steel,lambda x,y,z,u,v,w:(z>4.99)&(z<18.99)&(abs(x)<20)&(abs(y)<14))
    if i==45:
        add(CS.square((50,30),True).extrude(30,scale_top=(.76,.76)),steel,lambda x,y,z,u,v,w:u>.5,amber)
        dash((25,-15,0),(25,-15,34));note((30,-15,26),label=True)
    if i==46:
        add(profile([(-23,0),(22,0),(22,8),(9,8),(9,18),(22,18),(22,26),(-23,26)],25),steel,lambda x,y,z,u,v,w:(x>8.99)&(abs(v)<.1)&(z>=8)&(z<=18),amber)
        arrow((-31,0,0),(-31,0,30))
    if i==47:
        add(rounded(50,34,11,6));add(rounded(50.6,34.6,1.3,6,11.02),amber);add(rounded(50,34,10,6,12.34))
    if i in (48,49):
        if i==48:
            add(rounded(32,36,4).translate((15,0,0)))
            add(X(C(3,28),-37,0,2),ink);add(X(C(2.8,6,r2=1),-8.95,0,2),amber)
            arrow((-6,0,15),(-6,0,4))
            add(B(1.9,2,2,-1.98,0,1),amber)
        else:
            add(X(C(2,45),-22.5)+Y(C(2,26),0,-13)+C(2,11),teal)
            for x,y in [(-24,0),(24,0),(0,14.5),(0,-14.5)]:add(B(3,3,2,x,y,-1),amber)
            for x in [-32,32]:add(at(rounded(12,21,4,z=-2),x))
            for y in [-22,22]:add(B(18,11,4,0,y,-2))
    if i==50:
        add(holes(B(52,32,6,z=10),corners(14,8)))
        add(B(45,28,4,z=-5),ink)
        for x,y in corners(14,8):add(C(2.7,23,x,y,-.9),amber)
        add(rounded(44,26,4,z=22.2),steel);arrow((29,0,2),(29,0,22))
    if i==53:
        add(plate(70,50,lambda x,y:10-3.1*np.exp(-((x/5)**2+(y/12)**2)))+B(8,36,12,z=-12),steel,lambda x,y,z,u,v,w:(abs(x)<7)&(w>.2)&(z>6)&(z<9.97),amber)
        arrow((0,0,22),(0,0,7))
    if i==54:
        add(profile([(x,.014*x*x) for x in range(-29,30)]+[(x,4+.014*x*x) for x in range(29,-30,-1)],30),steel,lambda x,y,z,u,v,w:v<-.99,amber)
        dash((-29,-15,1),(29,-15,1))
    if i==55:
        add(rounded(56,37,5)-C(9,8,-3,z=-1)-B(24,1.5,1,18,0,4.35),steel,lambda x,y,z,*_:(x>5.99)&(abs(y)<.8)&(z>4.3)&(z<5),amber)
        for a in [-1,1]:arrow((-10,13*a,6),(15,4*a,6))
    if i==56:
        p=[(-27,-17),(20,-17)]+[(22+4*sin(j*.29)+2*cos(j*.63)-.018*j*j,j) for j in range(-16,18)]+[(-27,17)]
        add(extr(p,5),steel,lambda x,y,z,u,v,w:(x>8)&(abs(v)<.999)&(z<5)&(z>0),amber)
        for a,b in [((20,-17,5),(27,-17,5)),((27,-17,5),(27,17,5)),((27,17,5),(10,17,5))]:dash(a,b)
    if i==57:
        add(B(30,19,4,-10));add(profile([(-5,4.1),(0,4.1),(0,26),(8,26),(8,29),(0,36),(-5,36)],12),teal)
        add(B(18,18,5,10,0,20.8))
    if i==58:
        for j in range(5):add(Y(ring(4.5,2.4,8.85),0,-22.5+9*j,4.5),teal if j%2 else blue)
        for a in [-1,1]:
            s=B(21,45,3,15*a)
            for j in range(5):
                if (j%2==0)==(a==1):s+=B(1.7,8.7,2,4.7*a,-18+9*j,1)^ (B(80,60,8)-Y(C(4.55,60),0,-30,4.5))
            add(holes(s,[(16*a,13),(16*a,-13)]),steel)
        add(Y(C(2.2,48),0,-24,4.5),ink)
    if i==59:
        add(cut(rounded(48,36,20)-C(11,25,z=-1)))
        add(cut(C(10.95,20)-at(thread(7,24,4,1.8),z=-2)),amber)
    if i==60:
        for z0 in [0,19]:add(rounded(50,33,6,z=z0),steel,lambda x,y,z,u,v,w: w>.9 if not z0 else w<-.9)
        arrow((29,0,20),(29,0,6))
    if i in (63,64,65):add(rounded(52,36,6),steel,top)
    if i in (67,68):
        pts=[(-25,0),(25,0),(25,12)]
        if i==67:
            pts+=[(x,12+rng.uniform(0,4)) for x in np.linspace(24.8,-25,64)]
            add(B(50,31,12,0,1)+profile(pts,1, -15),steel,lambda x,y,z,*_:z>12,amber)
            arrow((2,-15,25),(2,-15,15))
        else:
            add(profile([(-17,0),(17,0),(17,12),(-14,12),(-17,9)],52).rotate((0,0,90)),steel,lambda x,y,z,u,v,w:(v<-.1)&(w>.1),amber)
            dash((-26,-17,12),(26,-17,12))
    if i in (69,71,72):
        add(rounded(50,32,4))
        add(C(2.5,9,z=20,r2=7),ink)
        if i==69:
            add(plate(32,24,lambda x,y:4.7+rng.uniform(-.4,.4,x.shape),26,18)-B(55,39,4.03),amber)
        else:add(rounded(45,28,1,2,4.05),teal if i==71 else amber)
        if i==71:
            for a,b in arc(0,0,13,0,330,11):
                add(at(C(.36,18.45,n=10).rotate((0,141, degrees(atan2(b,a)))),a*.125,b*.125,19.64),teal)
        else:
            drops=[]
            for j in range(230):
                z=rng.uniform(6,19);x,y=rng.uniform(-1,1,2)*(20-z)*.85
                r=.52 if i==69 else .85
                if all(dist(d,(x,y,z))>2*r+.02 for d in drops) and len(drops)<65:
                    drops.append((x,y,z));add(ball(r,x,y,z,8),ink if i==69 else amber)
    if i==70:
        # Split the flat top at the edges of the wheel's swept path.
        x,y=np.meshgrid([-28,28],[-16,-7,7,16])
        add(grid(x,y,5),steel,lambda x,y,z,u,v,w:(w>.99)&(abs(y)<7),amber)
        add(Y(ring(12,4,14),0,-7,17.1),white);add(Y(C(3.9,26),0,-13,17.1),ink)
        p=arc(0,17.1,9,205,5,24)
        for j,((x,z),(u,w)) in enumerate(zip(p,p[1:])):
            note((x,-7,z),(u,-7,w),'','arrow' if j==23 else 'line')
    if i in (73,74,75,77):
        add(B(50,31,11),steel)
        if i==73:add(B(53,32.5,14,0,.75,-1.5)-B(50.1,34,11.1,0,0,-.05),teal)
        if i==74:
            add(holes(B(50,31,3,z=11.05),[(x,y) for x in range(-21,22,6) for y in range(-12,13,6)],1.65),teal);note((0,-15.5,6),label=True)
        if i==75:add(B(50,31,1.4,z=11.05),ink,lambda x,y,z,*_:z>11.05,3);note((0,-15.5,6),label=True)
        if i==77:add(B(50,31,6,z=11.05),amber);note((20,-16,14),label=True);note((28,-16,11),(28,-16,17))
    if i==76:
        add(B(52,34,6),steel)
        add(at(Z(B(11,56,.7),25),z=6.1),teal)
    if i in [78,80]:
        s=B(54,34,6)
        for p in [[(-13,-7),(-8,7),(-4,7),(1,-7),(-3,-7),(-4,-4),(-9,-4),(-10,-7)],[(4,2),(8,7),(12,7),(12,-7),(8,-7),(8,2),(6,0)]]:
            s-=extr(p,4,3.6 if i==78 else 5.85)
        s+=extr([(-8,-1),(-5,-1),(-6.5,3)],3,3)
        add(s,steel,lambda x,y,z,*_:(z>3)&(z<6)&(abs(x)<14)&(abs(y)<8),ink)
        if i==80:
            add(C(2,8,11,-6,20,r2=6),ink);add(C(.42,12.95,11,-6,7),teal);add(ball(.5,11,-6,6.48),amber)
    if i==79:
        add(B(52,35,4));add(B(26,10,.5,z=4.05),teal)
        add(B(55,36,2,z=17)-B(26,10,4,z=16))
        add(B(3,27,10,-10,0,19.1),teal);arrow((-6,0,26),(19,0,26))
    if i in (81,82,83,84,85,86,87,91,93):
        def cross(z):return B(15,3.3,9,z=z)+B(3.3,15,9,z=z)
        if i==87:
            add(X(screw(7,18)+C(5.5,26,z=18)+at(screw(7,18),z=44)),steel,lambda x,*_:(x<18)|(x>44))
        elif i==91:
            add(X(screw(10,48,8,2.7)),teal)
            for x in [16,24]:dash((x,0,10),(x,0,19))
            note((16,0,18),(24,0,18),True)
        elif i==85:
            add(X(screw(9,34)-C(4.5,10,z=26,n=6)+C(3,5,z=-5,r2=7.2)),steel,lambda x,*_:(x<0)|(x>33.99),amber)
        else:
            h=42
            bolt=thread(7,h,5.6,2.4) if i==86 else screw(7,h,4.1,1.65,False)
            if i==86:
                bolt=bolt.warp_batch(lambda v:np.c_[v[:,:2]*np.clip(.065+v[:,2:]/12,.065,1),v[:,2]])
            if i in (81,93):head=C(12,9,z=h,n=6)
            if i==82:head=C(11,13,z=h)-C(6.6,10,z=h+5,n=6)
            if i==83:head=(C(7,7,z=h,r2=14)+C(14,1,z=h+7))-cross(h+3)
            if i in (84,86):
                head=lathe([(0,h),(12,h),(12,h+3)]+arc(6,h+3,6,0,90)[1:]+[(0,h+9)])
                head-=cross(h+4) if i==84 else B(28,3.5,6,z=h+4)
            def bolt_feature(x,y,z,*_):
                axial=x*cos(radians(12))-y*sin(radians(12))
                return (axial<41.999) if i==86 else (axial>=41.999)
            add(Z(X(bolt+head),-12),steel,bolt_feature)
            if i in (82,83,84):
                vert,faces,colors=parts[-1]
                x,y,z=vert[faces].mean(1).T
                angle=radians(12)
                axial=x*cos(angle)-y*sin(angle)
                radial=np.hypot(x*sin(angle)+y*cos(angle),z)
                # Recess walls and floor in shadow, without tinting the top face.
                if i==82:
                    socket=(radial<6.61)&(axial>46.99)&(axial<54.99)
                else:
                    lateral=np.abs(x*sin(angle)+y*cos(angle))
                    socket=(radial<7.7)&(axial>44.99)&(np.minimum(lateral,abs(z))<1.501)&(axial<(49.99 if i==83 else 50.99))
                colors[socket]=ink
            if i==93:
                b=(h*cos(radians(12)),-h*sin(radians(12)),19)
                dash((0,0,6),(0,0,21));dash((*b[:2],10),(*b[:2],21));note((0,0,19),b,True)
    if i==192:add(X(screw(6,72)),teal)
    if i in [88,94]:
        add(C(22,14,n=6)-at(thread(11,18,4,2),z=-2),teal,lambda x,y,z,*_:(x*x+y*y<125)&(z>.01)&(z<13.99),ink)
        if i==94:note((0,-19.05,14),(0,19.05,14),True)
    if i==89:add(ring(23,12,4),teal)
    if i==90:
        p=arc(0,0,23,-55,280,128)+arc(0,0,13,280,-55,128)
        add(extr(p,5).refine(4).warp_batch(lambda v:np.c_[v[:,:2],v[:,2]+np.mod(np.arctan2(v[:,1],v[:,0])+1.23,2*pi)*1.6]),teal)
    if i==92:
        tool=at(thread(10,20,4.2,2.2),z=12)+C(7.8,23,z=7)+C(0,4,z=3,r2=7.8)
        add(cut(B(54,36,30)-tool),steel,lambda x,y,z,u,v,w:(x*x+y*y<104)&(y>.01)&(z>=12)&(z<29.99))
        note((0,0,12),(0,0,30))
    if i==95:
        # Back the bolt out of the half-section to expose its seating face.
        add(Z(cut(X(B(36,38,11)-C(8,15,z=-2))),-15))
        bolt=C(6.8,28.8)+C(6.8,1.2,z=28.8,r2=8)+C(16,9,z=30,n=6)
        add(Z(at(bolt.rotate((0,-90,0)),17),-15),steel,
            lambda x,y,z,u,v,w:(u>.96)&(abs(x*cos(pi/12)-y*sin(pi/12)+13)<.001),amber)
        arrow((-4,-13,23),(-15,-5,8))
    if i==96:
        add(C(11,10,n=6),ink)
        add((ring(15,7,5,3)+B(46,8,5,36,0,3))-C(11.25,8,z=2,n=6),teal)
        p=arc(0,0,21,306,24,30)
        for j,(a,b) in enumerate(zip(p,p[1:])):note((*a,8),(*b,8),'','arrow' if j==29 else 'line')
        arrow((53,19,7),(53,4,7))
    if i==97:
        add(holes(rounded(54,32,7),[(-16,0),(16,0)],3.65))
        for x in [-16,16]:add(C(3.6,18,x)+C(3.6,1,x,0,18,r2=3),teal)
    if i==98:
        for j in [0,6.1]:add(cut(B(42,34,6,z=j)-C(5,9,z=j-1)),steel if j else blue)
        add(cut(lathe([(0,-5),(6,-5),(10,-2),(10,-.1),(4.95,-.1),(4.95,12.2),(10,12.2),(10,14),(7,17),(0,17)])),amber)
    if i==99:
        s=ring(24,19,2.5)-B(10,19,5,0,-18,-1)
        for x in [-8,8]:s+=C(4.5,2.5,x,-20);s-=C(2,5,x,-20,-1)
        add(s,teal)
    if i==100:
        p=arc(0,0,8,34,326,64)+[(12,-3),(58,-3),(58,-.35),(10,-.35)]+arc(0,0,5,326,34,64)+[(10,.35),(52,.35),(52,3),(12,3)]
        add(extr(p,4),amber)
    if i==101:
        add(B(52,35,7),steel,lambda x,y,z,u,v,w:v<-.99)
        note((29,-17,0),(29,-17,7));note((21,-18,3),label=True)
    if i in (102,103,104,106):
        s=B(58,26,2)+B(36,44,2)
        if i==106:
            for x,y in corners(17,12):s-=B(2.8,7,5,x,y,-1)
        add(s,teal if i in (102,103) else steel,lambda x,y,z,u,v,w:(abs(abs(x)-17)<2)&(abs(abs(y)-12)<4)&(abs(w)<.1),amber)
        if i in (103,104,106):
            for x in [-18,18]:
                if i==104:note((x,-13,2),(x,13,2),"","line")
                else:dash((x,-13,2),(x,13,2))
            if i==103:
                for y in [-13,13]:dash((-18,y,2),(18,y,2))
            if i==106:arrow((26,-20,11),(17,-10,2))
    if i in (105,107,108,109):
        r=9 if i==105 else 3
        p=[(-24,26)]+arc(-24+r+3,r+3,r+3,180,270)
        if i==108:p+=arc(18,6,6,-90,0)+[(24,26),(21,26)]+arc(18,6,3,0,-90)
        else:p+=[(24,0),(24,3)]
        p+=arc(-21+r,3+r,r,-90,-180)+[(-21,26)]
        if i==109:
            p=[(-29,0)]+arc(-5,5,5,-90,0)+arc(2,17,2,180,90)+[(28,19),(28,22)]+arc(2,17,5,90,180)+arc(-5,5,2,0,-90)+[(-29,3)]
        add(profile(p,28),steel,lambda x,y,z,u,v,w:((w>0)&(u>0)) if i==105 else ((abs(u)>.6)&((x<20)|(i==108))))
        if i==105:arrow((-12,-14,12),(-18.36,-14,5.64))
    if i==110:
        p=[(-27,0)]+arc(19,3,3,-90,90)+[(0,6),(0,3.6)]+arc(19,3,.6,90,-90)+[(-27,2.4)]
        add(profile(p,32),steel,lambda x,y,z,u,v,w:z>3)
    if i in [111,113]:
        if i==111:s=ring(11,8,12)+lathe([(11,0),(15,0),(15,2)]+arc(15,6,4,-90,-180)[1:])
        else:s=lathe([(0,8),(9,8),(14,0),(15,0),(15,2),(11,10),(0,10)])
        add((rounded(52,38,2)-C(14.5,6,z=-1))+s,steel,lambda x,y,z,*_:z>2)
    if i==112:
        p=[(-16,0),(-6,0)]+arc(0,0,6,180,0)[1:]+[(16,0),(16,2),(8,2)]+arc(0,2,8,0,180)[1:]+[(-16,2)]
        add(Z(profile(p,52),90),steel,lambda x,y,z,*_:z>2)
    if i==114:
        add(lathe([(0,0),(15,0),(18,3),(18,20),(26,20),(26,22),(16,22),(16,4),(14,2),(0,2)]),steel,lambda x,y,z,*_:z<20)
        arrow((0,0,36),(0,0,4))
    if i==115:
        s=B(54,42,2)
        for y in [-13,0,13]:
            s-=B(40,8,4,0,y,-1)
            s+=Z(profile([(y-4,3.7),(y+4,0),(y+5,2),(y-4,5.7)],40),90)
        add(Z(s,180),steel,lambda x,y,z,*_:z>2)
    if i in (116,117,118,119,120):
        if i in (116,120):
            for a in [-1,1]:add(B(26,35,6,a*(14 if i==116 else 13.05)),steel if a==-1 else blue)
            if i==116:add(B(1.95,35,6),amber)
            else:add(Y(C(2.1,35),0,-17.5,6)^B(6,36,5,z=6.01),amber)
        if i in (117,119):
            for a in [-1,1]:
                if i==117:
                    add(B(40,31,4,10*a,0,2.04*a)+B(20,31.05,4,0,0,2.04*a),steel if a==-1 else blue,lambda x,y,z,u,v,w:abs(y)>15.52,amber)
                else:add(holes(B(40,31,4,10*a,0,2.04*a),[(0,-10),(0,0),(0,10)],3.03),steel if a==-1 else blue)
            if i==119:
                for y in [-10,0,10]:add(C(3,8.35,0,y,-2.14),teal)
        if i==118:
            add(B(48,30,4));add(B(4,30,24,z=4.05));add(profile([(2.05,4.05),(11,4.05),(2.05,13)],30),amber)
    if i in [121,122,124,125,126,129,131]:
        if i==121:
            add(X(C(7,66)+C(13,10,z=12)),teal)
        if i==122:
            add(X(C(14,32)+C(8,29,z=32)),steel,lambda x,y,z,u,v,w:(abs(x-32)<.01)&(u>.9),amber)
        if i==124:
            add(X(C(10,55)-B(6,7,44,0,10,11)).rotate((115,0,0)))
            add(X(ring(17,10.05,16,6)-B(6.1,5,20,0,10.8,4)).rotate((115,0,0)))
            add(X(B(5.9,6.6,42,0,9.85,12)).rotate((115,0,0)),teal)
        if i==125:
            shaft=C(10,50)
            add(X(shaft))
            add(X(M.batch_boolean([Z(B(3,5,39,0,11,11),a) for a in range(0,360,30)],OpType.Add)-C(10.02,52,z=-1)),teal)
        if i==126:
            for x in [-35,2]:add(X(C(6,33),x))
            for x in [-16,2]:add(X(ring(13,6.05,14),x),teal)
            add(X(ring(12,6.1,3.8),-1.9),ink)
        if i==129:
            add(X(C(7,65)));add(X(ring(14,7.15,31),17),amber)
        if i==131:
            add(X(screw(8,68,6,2)),steel)
            race=at(Z(thread(9.92,30,6,1.76),240),z=-1)
            add(cut(X((C(14,28)+C(18,4))-race,20)),blue)
            for a in np.linspace(0,2*pi,14,endpoint=False):
                for j in range(4):add(ball(1.28,22+6*j+3*a/pi,7.76*sin(a+4*pi/3),-7.76*cos(a+4*pi/3),8),amber)
    if i==123:add(ring(24,7,6)+ring(12,7,12,6),steel,lambda x,y,z,*_:(z>6)&(x*x+y*y>55))
    if i in (127,128):
        add(ring(26,21,10));add(ring(13,8,10))
        for x,y in arc(0,0,17,0,330,11):
            add(ball(3.96,x,y,5,32) if i==127 else C(3.96,10,x,y),teal if i==127 else amber)
    if i==130:
        add(holes(B(74,14,7),[(x,0) for x in [-31,-21,21,31]],2))
        add(B(28,26,13,z=1)-B(31,14.1,8),teal);note((-23,0,19),(23,0,19))
    if i==133:add(gear(18,2,17,29),teal)
    if i==134:add(gear(20,2,14,0,.52),teal)
    if i==135:
        m=2; z0=16
        p=[(-10*pi,-6)]
        for j in range(-5,5):
            x0=(2*j+1)*pi
            p.extend([(x0-2.44,-2.5),(x0-.75,2),(x0+.75,2),(x0+2.44,-2.5)])
        p.append((10*pi,-6))
        add(profile(p,12));add(Y(gear(z0),0,-5,16.3),teal)
    if i==136:add(lathe([(6,0),(23,0),(23,5),(15,9),(15,12),(23,16),(23,21),(6,21)]),steel,lambda x,y,z,*_:(z>5)&(z<16)&(x*x+y*y>100))
    if i==137:
        # synchronous belt with matching rectangular lugs and wheel pockets
        R=12; pitch=2*pi*R/12; D=pitch*6
        s=plus([C(R+2,9,x) for x in (-D/2,D/2)])-plus([C(R,12,x,z=-1) for x in (-D/2,D/2)])
        for sign in (-1,1):
            wheel=ring(R-.1,4,9)
            for j in range(12):
                wheel-=Z(B(3.4,5,12,0,R,-1),j*30)
                if (sign==1 and j>=6) or (sign==-1 and j<6):s+=at(Z(B(3,2.1,9,0,R-.9),j*30),sign*D/2)
            add(at(wheel,sign*D/2))
            for j in range(-3,4):s+=B(3,2.1,9,j*pitch,sign*(R-.9))
        add(s,teal)
    if i==138:
        s=ring(24,6,7)+ring(11,6,5,7)
        for x,y in arc(0,0,23,0,337.5,15):s-=C(3.4,10,x,y,-1,n=36)
        add(s,teal)
    def circle(r,z,x=0,y=0):
        p=arc(x,y,r,0,360,48)
        for a,b in zip(p,p[1:]):note((*a,z),(*b,z),'','line')
    if i==139:
        add(gear(18),teal);circle(18,9);note((-18,0,9),(18,0,9),True)
    if i==140:
        for j in [0,1]:
            pts=[(-26,-13),(-26,-6)]
            for a in (-16,0,16):pts+=[(a-4.9,-6),(a-1,4),(a+1,4),(a+4.9,-6)]
            pts.append((26,-13))
            s=profile(pts,8)
            add(at(s,0,0,0) if not j else at(s.rotate((180,0,0)),10.8),steel if not j else blue,lambda x,y,z,u,v,w:(abs(v)<.1)&(x>0)&(x<10)&(abs(u)>.2))
        note((2.56,-4,0),(8.24,-4,0));arrow((13,-4,14),(5.5,-4,1))
    if i in (143,145,146):
        xs=[-21,-7,7,21] if i==143 else [-18,18] if i==145 else [2]
        add(holes(B(59,30,6),[(x,0) for x in xs],4 if i==143 else 6),steel,lambda x,y,z,u,v,w:(abs(y)<7)&(abs(x)<26)&(abs(w)<.1))
        a,b=(xs[0],xs[1]) if i!=146 else (-29.5,2)
        for x in [a,b]:dash((x,-10,6),(x,10,6))
        note((a,0,6),(b,0,6),i==143)
    if i==144:
        add(holes(ring(26,7,7),arc(0,0,19,0,315,7),2.6),steel,lambda x,y,z,u,v,w:(abs(w)<.1)&(abs(np.hypot(x,y)-19)<3))
        circle(19,7);note((-19,0,7),(19,0,7),True)
    if i in (147,148):
        add(B(50,22,12))
        for x in [-25,25]:dash((x,-11,11),(x,-11,26))
        note((-25,-11,25),(25,-11,25),True)
    if i==149:
        add(B(55,31,15),steel,top);note((0,0,15),label=True)
    if i==150:
        add(profile([(-28,0),(28,0)]+[(x,12+2.9*sin(x/8)) for x in range(28,-29,-1)],22),steel,lambda x,y,z,u,v,w:(w>.1))
        p=[(x,-11,12+2.9*sin(x/8)) for x in range(-28,29)]
        for a,b in zip(p,p[1:]):note(a,b,"","line")
        dash((-28,-11,15),(28,-11,15));dash((-28,-11,9),(28,-11,9))
    if i==151:
        add(plate(48,38,lambda x,y:10+4*np.sin(x/16)*np.sin(y/10)),steel,top)
        for y in [-18,18]:dash((-26,y,14),(26,y,14))
        for x in [-26,26]:dash((x,-18,14),(x,18,14))
    if i==152:
        p=[((22+2.6*cos(3*a))*cos(a),(22+2.6*cos(3*a))*sin(a)) for a in np.arange(144)*pi/72]
        add(extr(p,9),steel,top);circle(22,9)
    if i in (153,154):
        if i==153:
            add(profile([(-26,0),(26,0),(26,19),(-26,11)],28),steel,top)
            dash((-26,-14,19),(26,-14,19))
        else:
            add(B(50,25,5)+profile([(-5,5),(1,5),(7,32),(1,32)],25),steel,lambda x,y,z,u,v,w:(z>5)&(u>.7))
            dash((-5,-13,5),(-5,-13,33))
        note((15,-13,2.5),label=True)
    if i==155:
        add(B(52,36,7)-C(7,10,7,3,-1),steel,lambda x,y,z,u,v,w:(abs(x)<15)&(abs(y)<11)&(abs(w)<.1))
        dash((0,-18,7),(0,18,7));dash((-26,0,7),(26,0,7));arrow((0,0,7),(7,3,7))
    if i in (156,157):
        for a in [-1,1]:add(B(21 if i==156 else 17.45,27,19,a*(17 if i==156 else 12.275)),steel if a==-1 else blue,lambda x,y,z,u,v,w:(i==156)&(abs(x)<7)&(abs(u)>.9))
        if i==156:note((-6.5,-13.5,10),(6.5,-13.5,10))
        else:
            add(B(7,27.15,19.1,z=-.05),red)
            for a in [-1,1]:arrow((a*18,-13.5,10),(a*4,-13.5,10))
    if i in (158,159,160):
        # sectioned bore and separated shaft, diameters shown before assembly
        r=[9,10,11][i-158]
        add(cut(X(ring(17,10,25),-29)))
        add(X(C(r,28),3),teal)
        # Carry the bore's apparent tangent lines across the shaft in the opening view.
        angle=atan2(sin(radians(29)),cos(radians(27))*cos(radians(29)))
        for a in [-1,1]:
            y,z=10*a*sin(angle),10*a*cos(angle)
            dash((-4,y,z),(32,y,z))
        note((10,0,31),label=True)
    if i==161:
        add(B(48,28,5,0,5))
        add(B(16,12,5,0,-15),teal)
    if i==162:
        body=rounded(34,30,20,4)
        add(body)
        add(plus([C(8,5,x) for x in (-26,26)])-body-C(3.4,9,-26,z=-2)-C(3.4,9,26,z=-2),teal)
    if i==163:
        add(B(24,36,14,-20))
        add(B(9,36,5,-3.5,0,4.5),teal)
        add(B(28,36,14,26)-B(10,38,5.4,16.5,0,4.3),steel,lambda x,y,z,u,v,w:(x>12.01)&(x<21.6)&(z>4)&(z<10)&(abs(v)<.5))
    # 3D printing. Layers, flares and gaps are drawn far larger than life to stay readable.
    def bead(w,d,h,z,r=4,e=.55):
        # one printed layer with a bulging edge
        return plus([rounded(w-2*e,d-2*e,h+.02,r-e,z),rounded(w,d,h*.4,r,z+h*.3)])
    def beads(w,d,h,n,z=0):return M.batch_boolean([bead(w,d,h,z+j*h) for j in range(n)],OpType.Add)
    if i==164:add(beads(48,34,3.4,9),steel,lambda x,y,z,u,v,w:abs(w)<.95)
    if i==165:
        add(B(78,44,2.5,z=-2.6),blue)
        p=[(0,0),(24,0),(24,6),(6,6),(6,26),(0,26)]
        for s in (at(profile(p,16),-32),at(extr(p,16),6,-13)):
            add(s^B(200,200,3,z=0));parts[-1][2][:]=teal
            add(s^B(200,200,60,z=3.05))
        arrow((-2,0,4),(-2,0,34))
    if i in (166,167):
        walls=rounded(54,40,18,6)-rounded(49,35,20,3.5,-1)+rounded(46.6,32.6,18,2.8)-rounded(41.6,27.6,20,1,-1)
        floor=rounded(54,40,3,6,-3)
        bars=M.batch_boolean([Z(B(1.7,90,18,x),a) for a in (45,-45) for x in range(-36,37,9)],OpType.Add)
        bars^=rounded(41.5,27.5,18,1)
        if i==166:add(at(floor,z=-.05)+at(bars,z=-.05));add(walls,teal)
        else:add(floor+walls);add(at(bars,z=.05),teal)
    if i==168:
        h=3.6;p=[(0,0)]
        for j in range(10):p+=[(17.4,j*h+.02),(18,j*h+.3*h),(18,j*h+.7*h),(17.4,j*h+h-.02)]
        s=lathe(p+[(0,10*h)])
        rng=np.random.default_rng(i)
        for j in range(10):
            a=radians(-66+rng.uniform(-3,3))
            s+=at(M.sphere(1,24).scale((1.7,1.7,1.65)),18*cos(a),18*sin(a),(j+.5)*h)
        add(s,steel,lambda x,y,z,u,v,w:np.hypot(x,y)>18.02)
    if i==169:
        lower=beads(52,32,3.4,4)
        upper=beads(52,32,3.4,4,13.6).refine_to_length(2.5).warp_batch(
            lambda v:np.c_[v[:,:2],v[:,2]+.0065*np.maximum(0,v[:,0]+14)**2])
        add(lower+upper,steel,lambda x,y,z,u,v,w:(x>-14)&(abs(w)>.8)&(z>13)&(z<14+.0065*np.maximum(0,x+14)**2))
    if i==170:
        add(B(20,26,36,-14));add(profile([(-3.95,8),(20,32),(20,36),(-3.95,36)],26),teal)
        dash((-4,-13,8),(-4,-13,36))
    if i==171:
        for x in (-22,22):add(B(14,24,28,x))
        add(B(29.9,24,5,z=23),teal)
    if i==172:
        add(B(14,24,26)+B(58,24,8,z=26))
        for a in (-1,1):
            s=B(20,22,1.2,a*18.5)
            for x in (-7,0,7):
                for y in (-8,0,8):s+=C(1.6,22,a*18.5+x,y,1)+C(1.6,2.9,a*18.5+x,y,23,r2=.7)
            add(s,teal)
    if i==173:
        tool=[(0,17+11*sqrt(2))]+arc(0,17,11,135,405,60)
        add(B(48,26,40)-profile(tool,40),steel,lambda x,y,z,u,v,w:(abs(v)<.1)&(abs(x)<11.5)&(z>5)&(z<33))
    if i==174:
        add(cut(B(54,36,30)-C(14,15,z=-1)-C(7,30,z=13)))
        add(cut(C(6.95,2,z=14)),teal)
    if i==175:
        s=rounded(74,58,1,9)
        for r in (0,3,6):s-=rounded(71-2*r,55-2*r,1,7.5-r,.6)-rounded(70-2*r,54-2*r,3,7-r,0)
        add(rounded(46,30,22,3));add(s-rounded(46.1,30.1,4,3,-1),teal)
    if i==176:
        add(B(50,32,7))
        for x,y in corners(25,16):add(C(9,1.4,x,y)-B(50.1,32.1,9,z=-1),teal)
    if i==177:
        s=plus([rounded(49,33,.1,4),rounded(52.5,36.5,1.6,5.5,1.2),rounded(50.5,34.5,.1,4.8,4),rounded(46.2,30.2,.1,3.1,6.5)])
        add(s+rounded(46,30,30,3),steel,lambda x,y,z,*_:z<6.61)
    if i==178:
        add(cut(B(52,40,5)+C(17,27,z=5)-C(8.6,30,z=11)))
        s=C(7.4,18)
        for z,t in ((1,14),(10,-14)):
            n=20;p=[((8.5 if j%2 else 7.6)*cos(pi*j/n),(8.5 if j%2 else 7.6)*sin(pi*j/n)) for j in range(2*n)]
            s+=section(p).extrude(7,4,t).translate((0,0,z))
        add(at(s-at(thread(5.4,24,3,1.1),z=-2),z=15),teal,lambda x,y,z,u,v,w:(x*x+y*y<30)&(abs(w)<.95),ink)
    if i==179:
        add(B(50,38,18)-C(15,20,z=6,n=6)-C(5,20,z=-1))
        add(at(C(14.4,9,n=6)-at(thread(7.4,14,3.4,1.5),z=-2),z=6.05),teal,lambda x,y,z,u,v,w:(x*x+y*y<56)&(abs(w)<.95),ink)
    if i==180:
        s=ring(25,17,13)
        for a in range(18,378,45):s+=C(2.6,12,18*cos(radians(a)),18*sin(radians(a)),n=40)
        add(s,steel,lambda x,y,z,u,v,w:(np.hypot(x,y)<16.9)&(z>.01))
    if i==181:
        pin=lathe([(0,-20),(3.5,-20),(8.5,-12.5),(11,-12.5),(11,12.5),(8.5,12.5),(3.5,20),(0,20)])
        void=lathe([(0,-21.8),(4.3,-21.8),(10.3,-14.3),(14,-14.3),(14,14.3),(10.3,14.3),(4.3,21.8),(0,21.8)])
        fork=X(C(12,60),-30)+B(60,24,8,z=-20)+B(60,24,13,z=-13)-B(28.6,40,40,z=-13)-X(void)
        add(cut(fork));add(X(pin)+B(25,9,30),teal)
    if i==182:
        t=radians(40)
        def bent(p):
            # turn a flat profile about the end of the hinge's bend
            ex,ez=-4+15*sin(t),15-15*cos(t)
            return [(ex+x*cos(t)-z*sin(t),ez+x*sin(t)+z*cos(t)) for x,z in p]
        add(profile([(-34,0),(-4.05,0),(-4.05,1.5),(-6,6),(-34,6)],36))
        add(profile(arc(-4,15,15,270,310,16)+arc(-4,15,13.5,310,270,16),36),teal)
        add(profile(bent([(.05,0),(28,0),(28,6),(2,6),(.05,1.5)]),36))
    if i==183:
        add(B(56,24,7));add(B(44,24,8,7,0,37))
        zs=np.linspace(7.05,36.95,25)
        bend=lambda x,t:[(x+7*(3*q*q-2*q**3)+t,z) for z in zs for q in [(z-7.05)/29.9]]
        for x in (-16,16):add(profile(bend(x,-.8)+bend(x,.8)[::-1],24),teal)
        arrow((-32,0,41),(-18,0,41))
    def strokes(lines,t,d):
        # thick lines drawn in the front plane, swept back
        return M.batch_boolean([plus([Y(C(t/2,d,n=16),p[0],-d/2,p[1]),Y(C(t/2,d,n=16),q[0],-d/2,q[1])]) for p,q in lines],OpType.Add)
    if i in (184,185,187):
        room=rounded(41.5,27.5,18,1,.05)
        if i==184:
            k=2*pi/19
            def half(c):
                # one side of the gyroid surface, moved by c
                return M.level_set(lambda x,y,z:sin(k*x)*cos(k*y)+sin(k*y)*cos(k*z)+sin(k*z)*cos(k*x)+c,(-23,-16,-3,23,16,21),1.5)
            s=((half(.3)-half(-.3))^room).simplify(.06)
        if i==185:
            s=room
            for a in range(-4,5):
                for b in range(-3,4):s-=Z(C(4.5,30,z=-2,n=6),30).translate((8.7*(a+b%2/2),7.55*b,0))
        if i==187:
            s=M()
            for r in range(0,12,4):s+=rounded(39-2*r,25-2*r,18,2.2,.05)-rounded(35.6-2*r,21.6-2*r,30,.6,-2)
        add(rounded(54,40,3,6,-3)+rounded(54,40,18,6)-rounded(49,35,20,3.5)+rounded(46.6,32.6,18,2.8)-rounded(41.6,27.6,20,1))
        add(s,teal)
    if i==186:
        add(B(66,20,40)-B(60,20,34,0,-3,3))
        tree=[((-30,8),(-17,20)),((-17,20),(-22,37)),((-17,20),(-7,37)),((-20,28),(-14,37)),((30,5),(14,19)),((14,19),(22,37)),((14,19),(6,29)),((6,29),(9,37)),((6,29),(0,37)),((18,28),(15,37))]
        add(strokes(tree,2.2,16.8).translate((0,-1.55,0))^B(59.9,16.9,33.9,0,-1.5,3.05),teal)
    if i==188:
        add(rounded(56,46,16,5)-C(17,20,z=8)-C(6.5,40,z=-2))
        add(C(16.95,2.5,z=8.05)-B(13,13,9,z=6),teal)
        add(C(16.95,2.5,z=10.6)-B(40,13,9,z=9),teal)
    if i==189:
        slab=profile([(0,0),(8,0),(44,36),(38,42),(-2,2),(-2,0)],36)
        add(slab)
        fin=[(12,0),(46,0),(46,34.4)]
        s=M()
        for y in (-14,0,14):
            f=extr(fin,1.8)
            for t in (6,14,22,30):f+=extr([(9.6+t-1,t+1),(9.6+t+1.6,t-1.6),(9.6+t+3,t-.2),(8.07+t+.9,t+.9),(8.07+t,t)],1.8)
            s+=at(f.rotate((90,0,0)),y=y+.9)
        add(s-at(slab,.06,0,-.06)-slab+B(3,30,1.6,44.5),teal)
    if i==190:
        # Short fins slanted one way, each with room behind it to bend into.
        s=rounded(56,50,14,5)-C(20.5,30,z=-1)
        for a in range(0,360,20):
            s+=plus([C(.9,13.2,r*cos(radians(b)),r*sin(radians(b)),n=20) for r,b in ((21.5,a),(16.5,a+20))])
        add(s,steel,lambda x,y,z,u,v,w:(np.hypot(x,y)<20.2)&(z>.01))
    if i==191:
        add(rounded(70,50,5,5)-rounded(58,38,9,3,-1))
        add(rounded(42,22,5,5)-C(5,9,-11,z=-1)-C(5,9,11,z=-1))
        for x in (-11,11):
            for a in (-1,1):add(B(3,7.9,2.2,x,15*a,1.4),teal)
        for a in (-1,1):add(B(7.9,3,2.2,25*a,0,1.4),teal)
    # A single accent for the named feature, gold only for a counterpart.
    if i not in (10,26,49,80):
        for _,_,colors in parts:
            colors[colors==amber]=teal
    assert parts,i
    return parts,notes
