"""Casa • geometry in metres, right-handed Z up. One parametric chart per patch."""
import math, random, numpy as np, json
from math import sin, cos, pi
from pathlib import Path
random.seed(527)
rnd=random.uniform
out=Path('out')
out.mkdir(exist_ok=True)
atlas=4096
charts=[]
origin=np.zeros(3)
rot=np.eye(3)
def frame(x=0,y=0,a=0):
    global origin,rot
    origin=np.array([x,y,0])
    rot=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def mat(hexcode,k=0):
    return tuple(bytes.fromhex(hexcode))+(k,)
# material indices: lime, oak, flags, leather, rug, brass, art, garden, leaves, glaze
lime=mat('d9c3a6'); ivory=mat('e7d7bd'); oak=mat('75482d',1); dark=mat('50301f',1)
trim=mat('875739',1); brass=mat('c9964e',5); gold=mat('aa763e',5)
skin=mat('864426',3); seam=mat('63341c',3); clay=mat('c5a786',9)
def vary(m,f):
    return tuple(min(255,int(v*f)) for v in m[:3])+(m[3],)
def patch(points,m,flip=False,density=100,uv=None):
    p=np.array(points)@rot.T+origin
    h,w,_=p.shape
    dy,dx=[np.linalg.norm(np.diff(p,axis=i),axis=2).sum(axis=i).max() for i in range(2)]
    if uv is None:
        u,v=np.meshgrid(np.linspace(0,dx,w),np.linspace(0,dy,h))
        if m[3]==1 and dy>dx:u,v=v,u
        if m[3] in (6,7):u,v=u/dx,1-v/dy
        else:u,v=u+rnd(0,4),v+rnd(0,4)
        uv=np.stack((u,v),axis=2)
    charts.append((max(2,round(dx*density)),max(2,round(dy*density)),p,uv,m,flip))
def box(x,y,z,a,b,c,m=oak,d=79):
    mid=np.array([x,y,z]); ext=np.diag([a,b,c])*.5
    for i in range(3):
        u,v=ext[(i+1)%3],ext[(i+2)%3]
        if i==0:u,v=ext[1],ext[2]
        for s in [-1,1]:
            p=mid+ext[i]*s
            patch([[p-u-v,p+u-v],[p-u+v,p+u+v]],m,s<0,d)
def rod(a,b,r,m,n=8):
    a,b=np.array(a),np.array(b)
    axis=b-a; axis=axis/np.linalg.norm(axis)
    u=np.cross(axis,[0,0,1] if abs(axis[2])<.95 else [0,1,0])
    u/=np.linalg.norm(u)
    v=np.cross(axis,u)
    ring=[r*(cos(t)*u+sin(t)*v) for t in np.linspace(0,2*pi,n+1)]
    patch([a+ring,b+ring],m,density=60)
def lathe(x,y,z,profile,m,n=28):
    patch([[(x+r*cos(t),y+r*sin(t),z+h) for t in np.linspace(0,2*pi,n+1)] for h,r in profile],m,density=104)
def cushion(x,y,z,w,l,h,m,k=.4,tilt=0):
    def pw(x):return math.copysign(abs(x)**k,x)
    def point(a,t):
        X=w*.5*pw(cos(a))*pw(cos(t))
        Y=l*.5*pw(sin(a))*pw(cos(t))
        Z=h*.5*pw(sin(t))
        return (x+X,y+Y*cos(tilt)-Z*sin(tilt),z+Z*cos(tilt)+Y*sin(tilt))
    patch([[point(a,t) for a in np.linspace(0,2*pi,33)] for t in np.linspace(-pi/2,pi/2,19)],m,density=115)
def wall(x,y,angle,length,window=None,height=2.76):
    # Local +y faces inside
    frame(x,y,angle)
    def slab(lo,hi,z0,z1):
        if hi>lo:box((lo+hi)/2,-.072,(z0+z1)/2,hi-lo,.144,z1-z0,lime,77)
    if window:
        a,b=window
        slab(0,a,0,height);slab(b,length,0,height)
        slab(a,b,0,.9);slab(a,b,2.56,height)
        mid=(a+b)/2
        box(mid,-.04,.9,b-a+.13,.30,.055,ivory)
        for i in range(5):
            box(a+(b-a)*i/4,-.109,1.73,.046 if i%2==0 else .022,.052,1.66,dark)
        for i in range(6):
            box(mid,-.109,.9+1.66*i/5,b-a,.05,.062 if i in [0,5] else .023,oak)
        box(mid,-.073,1.68,.022,.032,.11,brass)
        # exterior set back to give perspective
        patch([[(u,-.154,z) for u in (mid+1.2,mid-1.2)] for z in (.76,2.69)],mat('ffffff',7),density=1)
    else:slab(0,length,0,height)
    box(length/2,.012,.445,length,.03,.89,dark)
    for z,a,b,m in [(.07,.14,.067,oak),(.142,.024,.056,trim),(.797,.084,.044,oak),(.842,.014,.065,dark),(.862,.026,.071,trim),(.883,.016,.082,dark),(.896,.01,.076,trim),(2.638,.018,.027,ivory),(2.662,.032,.046,ivory),(2.696,.056,.063,lime),(2.735,.05,.095,ivory),(2.75,.02,.146,ivory)]:
        box(length/2,b/2,z,length,b,a,m)
    n=max(1,round(length/.45));w=length/n
    for j in range(n):
        u=(j+.5)*w
        box(u,.03,.45,w-.068,.017,.59,vary(oak,rnd(.81,1.08)))
        for s in [-1,1]:
            box(u+s*(w/2-.031),.039,.45,.024,.028,.62,trim)
            box(u+s*(w/2-.048),.04,.45,.012,.013,.576,dark)
            box(u,.039,.45+s*.295,w-.063,.03,.022,oak)
        box(u-w/2+.009,.03,.45,.032,.036,.61,oak)
    frame()
for l,r,a,b,u,v in [(-1.235,1.1,-.75,7.46,4.15,6.32),(-2.69,2.33,7.63,14.31,11.35,13.56)]:
    wall(l,b,-pi/2,b-a,(b-v,b-u));wall(r,a,pi/2,b-a)
    if a<0:
        wall(l,a,0,r-l);wall(r,b,pi,r-.53);wall(-.53,b,pi,-.53-l)
    else:
        wall(r,b,pi,r-l);wall(l,a,0,-.53-l);wall(.53,a,0,r-.53)
    patch([[(x,y,2.76) for x in (l,r)] for y in (a,b)],ivory,True,57)
    patch([[(x,y,-.007) for x in (l,r)] for y in (a,b+.18)],mat('cabb9e'),False,44)
    count=round((b-a)/.597)
    dy=(b-a)/count
    for j in range(count):
        x=l
        while x<r-.001:
            dx=min(r-x,rnd(.53,.99))
            if r-x-dx<.28:dx=r-x
            # inset, bevelled stone
            y=a+dy*j; z=rnd(-.001,.0009);m=vary(mat('b4a08b',2),rnd(.86,1.1))
            def ring(e,h):return [(x+e,y+e,h),(x+dx-e,y+e,h),(x+dx-e,y+dy-e,h),(x+e,y+dy-e,h)]
            p=ring(.0047,z);q=ring(.0005,-.003)
            patch([p[:2],p[3:1:-1]],m,density=137)
            for i in range(4):patch([[q[i-1],q[i]],[p[i-1],p[i]]],m,density=75)
            x+=dx
box(0,7.545,2.46,1.06,.17,.6,lime)
for y,s in [(7.46,-1),(7.63,1)]:
    for z,h,d,m in [(2.638,.018,.027,ivory),(2.662,.032,.046,ivory),(2.696,.056,.063,lime),(2.735,.05,.095,ivory),(2.75,.02,.146,ivory)]:
        box(0,y+s*d/2,z,1.06,d,h,m)
box(0,7.545,0,1.08,.18,.018,trim)
for s in [-1,1]:
    box(.537*s,7.545,1.09,.058,.19,2.18,dark)
    for y in [7.44,7.65]:
        for x,w,h,b,m in [(.58,.15,2.26,.10,oak),(.524,.024,2.19,.12,trim),(.647,.023,2.27,.126,dark),(.61,.018,2.235,.12,trim)]:
            box(x*s,y,h/2,w,b,h,m)
for y in [7.44,7.65]:
    for z,h,d,m in [(2.198,.14,.10,oak),(2.139,.021,.12,trim),(2.256,.022,.126,dark)]:
        box(0,y,z,1.30,d,h,m)
frame(-.488,7.644,pi/2)
box(.506,0,1.055,1.012,.053,2.11,oak)
for s in [-1,1]:
    for x in [.068,.506,.944]:box(x,s*.03,1.06,.115,.024,2.09,trim)
    for z in [.085,.864,2.025]:box(.506,s*.03,z,.99,.028,.149,oak)
    for x in [.286,.726]:
        for z,h in [(.477,.58),(1.445,.951)]:
            box(x,s*.028,z,.281,.016,h,dark)
            box(x,s*.04,z,.251,.014,h-.041,oak)
            for a in [-1,1]:
                box(x+.151*a,s*.04,z,.02,.021,h+.025,trim)
                box(x,s*.04,z+h*.5*a,.31,.021,.022,trim)
    box(.947,.049*s,.96,.041,.017,.224,brass)
    rod((.947,.05*s,1),(.947,.112*s,1),.019,brass)
    rod((.947,.11*s,1),(.831,.11*s,1),.016,brass)
frame()
def painting(x,y,a,z,w,h):
    frame(x,y,a)
    patch([[(u,.025,v) for u in (w/2,-w/2)] for v in (z-h/2,z+h/2)],mat('ffffff',6))
    for e,b,d,m in [(0,.068,.052,dark),(-.032,.009,.063,brass),(.029,.012,.075,gold),(.005,.015,.066,trim),(-.019,.007,.056,gold)]:
        for s in [-1,1]:
            box(s*(w/2+e),.026,z,b,d,h+2*e+b,m)
            box(0,.026,z+s*(h/2+e),w+2*e,d,b,m)
    frame()
painting(1.10,2.86,pi/2,1.93,.82,.57)
painting(-.046,14.31,pi,1.75,1.13,.8)
def vase(x,y,z,k):
    lathe(x,y,z,[(a*k,b*k) for a,b in [(0,.061),(.02,.068),(.112,.093),(.155,.094),(.195,.084),(.223,.057),(.253,.047),(.268,.059),(.276,.059),(.275,.044),(.249,.042),(.235,.001)]],clay)
    for j in range(10):
        t=2*pi*j/10
        p=np.array([x,y,z+.25*k])
        length=rnd(.14,.3)*k
        D=np.array([cos(t)*length,sin(t)*length,rnd(.17,.4)*k])
        if x<-.8:D[0]*=.47
        rod(p,p+D,.0029*k,dark,5)
        for i in range(3,12):
            a=t+(-1)**i*rnd(.42,1.34)
            A=p+D*i/12
            V=np.array([cos(a),sin(a),rnd(-.35,.94)])*k*.072
            W=np.array([-sin(a),cos(a),rnd(-1,1)])*k*.016
            patch([[A,A],[A+.44*V-W,A+.44*V+W],[A+V,A+V]],vary(mat('667134',8),rnd(.55,1.21)),density=36)
box(-.996,2.57,.994,.416,1.32,.04,trim)
box(-.996,2.57,.871,.38,1.26,.204,oak)
box(-.797,2.57,.873,.022,1.147,.149,trim)
rod((-.797,2.57,.87),(-.746,2.57,.87),.018,brass,12)
for y in [1.979,3.161]:
    for x in [-1.149,-.841]:box(x,y,.395,.051,.058,.79,dark)
    box(-.995,y,.112,.31,.047,.045,oak)
vase(-1.052,2.23,1.015,.96)
# Shelves
box(-.046,14.235,.57,1.915,.045,.91,dark)
for x in [-.951,.859]:
    box(x,14.037,.55,.076,.401,.966,oak)
    box(x,13.824,.568,.085,.026,.886,trim)
    for y in [13.89,14.19]:box(x,y,.08,.066,.066,.16,dark)
for z,d,w,h,m in [(.168,.428,1.92,.076,oak),(.557,.39,1.8,.038,trim),(.981,.44,1.932,.06,oak),(1.029,.469,2,.036,trim),(1.054,.472,2.02,.019,oak)]:
    box(-.046,14.031,z,w,d,h,m)
def book(x,y,z,w,d,h,m):
    box(x,y,z,w-.002,d-.006,h-.016,mat('c9ab7d'))
    for s in [-1,1]:box(x,y,z+s*(h/2-.004),w,d,.008,m)
    box(x,y-d/2,z,w,.012,h,m)
    for s in [-1,1]:box(x,y-d/2-.007,z,w*.8,.003,h*.09,gold)
for x,z,n in [(-.88,.578,11),(.264,.207,5)]:
    for i in range(n):
        w=rnd(.044,.068);h=rnd(.234,.303);m=vary(random.choice([trim,skin,dark,mat('544830',3)]),rnd(.81,1.28))
        box(x+w*.5,13.976,z+h*.5,w-.002,.202,h,m)
        for j in [.029,.068,h-.046,h-.025]:box(x+w*.5,13.872,z+j,w-.005,.006,.005,gold)
        x+=w
for i in range(3):book(.582,13.98,.608+i*.06,.31-i*.012,.185,.059,oak)
vase(-.795,14.018,1.064,1.02)
# Club chair faces local -Y
box(-1.525,11.27,.009,1.93,1.72,.012,mat('ab8461',4),120)
frame(-1.56,11.685,.96)
for x in [-.376,.376]:
    for y in [-.308,.308]:
        lathe(x,y,.016,[(0,.024),(.022,.03),(.05,.045),(.085,.032),(.119,.049),(.147,.046)],dark,12)
cushion(0,0,.227,.966,.82,.207,skin,.21)
cushion(0,.308,.648,.942,.289,.822,skin,.37,-.137)
cushion(0,-.082,.409,.743,.718,.219,vary(skin,1.1),.33)
for s in [-1,1]:
    cushion(s*.424,-.03,.376,.17,.812,.508,skin,.25)
    cushion(s*.445,-.045,.604,.221,.848,.208,vary(skin,1.04),.62)
    for z in np.arange(.166,.564,.026):
        rod((s*.455,-.438,z),(s*.455,-.447,z),.005,gold,5)
    for i in range(20):
        t=i*pi*1.52/19
        x=s*(.445+.081*cos(t));z=.604+.076*sin(t)
        rod((x,-.462,z),(x,-.47,z),.005,brass,5)
    for z in [.361,.466]:
        for i in range(12):
            def rim(t):
                return (s*.362*math.copysign(abs(sin(t))**.33,sin(t)),-.082-.35*abs(cos(t))**.33,z)
            rod(rim(i*pi/24),rim((i+1)*pi/24),.0045,seam,5)
frame()
lathe(-1.778,10.875,.015,[(0,.032),(.09,.047),(.12,.062),(.142,.044),(.18,.032),(.23,.041),(.395,.02),(.445,.045),(.48,.037),(.517,.094),(.523,.21),(.53,.222),(.552,.225),(.562,.22),(.562,0)],oak,40)
for i in range(3):
    a=2*pi*i/3
    A=[(-1.778+r*cos(a),10.875+r*sin(a),h) for r,h in [(0,.114),(.092,.109),(.155,.032),(.195,.029)]]
    for p,q in zip(A,A[1:]):rod(p,q,.019,dark)
frame(-1.778,10.875,.29)
book(0,0,.605,.169,.121,.055,dark)
frame()
# Shelf packing with two pixels of padding per edge
def pack(scale):
    x=y=row=0; result=[]
    for w,h,p,uv,m,flip in sorted(charts,key=lambda chart:-chart[1]):
        w=max(2,round(w*scale));h=max(2,round(h*scale))
        if x+w+4>atlas:x=0;y+=row;row=0
        result.append((x+2,y+2,w,h,p,uv,m,flip))
        x+=w+4;row=max(row,h+4)
    return y+row,result
scale=1.36
while pack(scale)[0]>atlas:scale*=.96
height,packed=pack(scale)
print('Density',scale,'Charts',len(packed),'Height',height)
verts=[];indices=[];rect=[]
for x,y,w,h,p,uv,m,flip in packed:
    H,W,_=p.shape
    rect.append([x,y,w,h])
    def tangent(p,axis):
        g=np.gradient(p,axis=axis)
        return g/np.maximum(np.linalg.norm(g,axis=2,keepdims=True),1e-9)
    n=np.cross(tangent(p,1),tangent(p,0))*(-1 if flip else 1)
    n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),1e-9)
    for j in range(H):
        for i in range(W):
            k=len(verts)
            if i and j:
                tri=[k-W-1,k-W,k,k,k-1,k-W-1]
                indices.extend(tri[::-1] if flip else tri)
            verts.append([*p[j,i],*n[j,i],(x+.5+i*(w-1)/(W-1))/atlas,(y+.5+j*(h-1)/(H-1))/atlas,*uv[j,i],*m])
np.array(verts,'<f4').tofile(out/'mesh')
np.array(indices,'<u4').tofile(out/'index')
np.array(rect,'<i4').tofile(out/'rect')
print(len(verts),len(indices)//3)
