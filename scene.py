"""Casa • geometry in metres, right-handed Z up. One parametric chart per patch."""
import math, random, numpy as np, json
from math import sin, cos, pi
from pathlib import Path
random.seed(527)
rnd=random.uniform
out=Path('out')
out.mkdir(exist_ok=True)
atlas=4096
charts=[];groups={};group='Estrutura'
origin=np.zeros(3)
rot=np.eye(3)
def frame(x=0,y=0,a=0):
    global origin,rot
    origin=np.array([x,y,0])
    rot=np.array([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def mat(hexcode,k=0):
    return tuple(bytes.fromhex(hexcode))+(k,)
# material indices: lime, oak, flags, leather, rug, brass, art, garden, leaves, glaze
lime=mat('c7ad8d'); ivory=mat('dbc3a5'); oak=mat('58402e',1); dark=mat('452d1e',1)
trim=mat('6b4d36',1); brass=mat('785a32',5); gold=mat('714a24',5)
skin=mat('825034',3); seam=mat('472619',3); clay=mat('b8a384',9)
def vary(m,f):
    return tuple(min(255,int(v*f)) for v in m[:3])+(m[3],)
def patch(points,m,flip=False,density=100,uv=None):
    p=np.array(points)@rot.T+origin
    h,w,_=p.shape
    dy,dx=[np.linalg.norm(np.diff(p,axis=i),axis=2).sum(axis=i).max() for i in range(2)]
    if uv is None:
        u,v=np.meshgrid(np.linspace(0,dx,w),np.linspace(0,dy,h))
        if m[3]==1 and dy>dx:u,v=v,u
        if m[3] in (6,7):u,v=u/dx,v/dy
        else:u,v=u+rnd(0,4),v+rnd(0,4)
        uv=np.stack((u,v),axis=2)
    groups[id(p)]=group
    charts.append((max(2,round(dx*density)),max(2,round(dy*density)),p,uv,m,flip))
def box(x,y,z,a,b,c,m=oak,d=79,edge=0):
    # Continuous rounded edges with a common core for all six faces
    if edge:
        half=np.array([a,b,c])*.5
        core=half-min(edge,half.min()*.77)
        def steps(i):
            A,B=half[i],core[i]
            return [-A,-(A+B)*.5,-B,B,(A+B)*.5,A]
        for i in range(3):
            j,k=(i+1)%3,(i+2)%3
            for sign in [-1,1]:
                pts=np.zeros((6,6,3))
                pts[:,:,i]=sign*half[i]
                pts[:,:,j],pts[:,:,k]=np.meshgrid(steps(j),steps(k))
                inset=np.clip(pts,-core,core)
                n=pts-inset
                pts=inset+n*(half[0]-core[0])/np.linalg.norm(n,axis=2,keepdims=True)
                st=pts[:,:,[j,k] if half[j]>half[k] else [k,j]]+rnd(0,3)
                patch(pts+[x,y,z],m,sign<0,d,st)
        return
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
def contour(half_a,half_b,k,count,lo=0,hi=2*pi):
    # Arc length sampling prevents a single triangle from spanning the seat centre.
    t=np.linspace(lo,hi,2049)
    def power(x):return np.sign(x)*abs(x)**k
    coords=np.stack((half_a*power(np.cos(t)),half_b*power(np.sin(t))))
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(coords),axis=0))]
    return np.stack([np.interp(np.linspace(0,arc[-1],count),arc,c) for c in coords],axis=1)
def cushion(x,y,z,w,l,h,m,k=.4,tilt=0,arm=False):
    if group=='Poltrona' and m[3]==3:
        ring=contour(w/2,l/2,k,65)
        section=contour(max(w,l)/2,h/2,k,33,-pi/2,pi/2)
        ring[-1]=ring[0]
        section[[0,-1],0]=0
        X,Y=np.moveaxis(ring[None,:,:]*(section[:,None,:1]*2/max(w,l)),-1,0)
        Z=section[:,1:2]
        points=np.stack([x+X,y+Y*cos(tilt)-Z*sin(tilt),z+Z*cos(tilt)+Y*sin(tilt)],-1)
        if arm:
            # One uninterrupted upholstered flank, rolling softly into the back.
            t=np.clip(Y/l+.5,0,1)
            rise=np.clip(Z/h+.5,0,1)
            points[:,:,2]+=rise*(.115*t**4-.026*np.sin(pi*t))
            points[:,:,0]+=(x/abs(x))*.012*rise**2+X*.08*np.sin(pi*rise)
            points[:,:,1]-=.012*(1-t)**4*np.sin(pi*rise)
        # Soft leather gathers around the seams, not a rigid lathed pad.
        X,Y,Z=np.moveaxis(points-[x,y,z],-1,0)
        if w>.6 and z>.3:
            if z>.6:
                mask=np.exp(-np.maximum(Y+.105,0)*30)
                points[:,:,1]+=mask*(.017*np.exp(-(X/.015)**2)+.014*np.exp(-((Z+.19)/.09)**2)+.005*np.cos(X*53+Z*3)*np.exp(-((Z+.23)/.125)**2))
            else:
                points[:,:,2]-=.021*np.exp(-19*(X**2+Y**2))*np.clip(Z*20,0,1)
                fold=np.exp(-((Y+.292)/.052)**2)*np.clip(Z*28,0,1)
                points[:,:,2]+=fold*(.0035*np.sin(66*X+.9*np.sin(Y*28))+.0018*np.sin(118*X+18*Y))
            points[:,:,0]+=.002*np.sin(90*Y+61*Z)*np.sin(28*Y+43*X)
        # A local planar UV basis per face prevents pinching at the seat poles.
        patch(points,m,density=148)
    else:
        def pw(x):return math.copysign(abs(x)**k,x)
        def point(a,t):
            X=w*.5*pw(cos(a))*pw(cos(t))
            Y=l*.5*pw(sin(a))*pw(cos(t))
            Z=h*.5*pw(sin(t))
            return (x+X,y+Y*cos(tilt)-Z*sin(tilt),z+Z*cos(tilt)+Y*sin(tilt))
        points=np.array([[point(a,t) for a in np.linspace(0,2*pi,65)] for t in np.linspace(-pi/2,pi/2,33)])
        patch(points,m,density=115)
def border(cx,y,z,w,h,profile):
    # Closed, bevelled mitres for frames, raised panels and mouldings
    for (a,d,m),(b,e,_) in zip(profile,profile[1:]):
        def ring(r,t):
            return [(cx+i*(w/2+r),y+t,z+j*(h/2+r)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        A,B=ring(a,d),ring(b,e)
        for i in range(4):patch([[A[i-1],A[i]],[B[i-1],B[i]]],m,False)
def wall(x,y,angle,length,window=None,height=2.76,lining=False):
    # Local +y faces inside
    frame(x,y,angle)
    def slab(lo,hi,z0,z1):
        # Only the outside window walls have deep masonry. The partition is 170 mm.
        depth=.286 if window else .16
        if not lining and hi>lo:box((lo+hi)/2,-depth/2,(z0+z1)/2,hi-lo,depth,z1-z0,lime,77)
    if window:
        a,b=window
        slab(0,a,0,height);slab(b,length,0,height)
        slab(a,b,0,.9);slab(a,b,2.56,height)
        mid=(a+b)/2
        box(mid,-.104,.9,b-a+.05,.35,.038,mat("bead95",2),edge=.008)
        box(mid,.028,.865,b-a+.03,.066,.03,trim,edge=.004)
        for i in range(5):
            u=a+(b-a)*i/4
            width=.052 if i%2==0 else .019
            box(u,-.248,1.73,width,.052,1.66,dark,edge=.003)
            box(u,-.221,1.73,width*.63,.012,1.66,oak,edge=.002)
            if i==4:break
            v=a+(b-a)*(i+1)/4
            end=v-(.026 if i%2 else .0095)
            start=u+width*.5
            for j in range(5):
                box((start+end)/2,-.248,.9+1.66*j/4,end-start+.001,.049,.062 if j in [0,4] else .023,oak,edge=.0025)
        box(mid,-.211,1.68,.03,.016,.105,gold,edge=.006)
        rod((mid,-.21,1.69),(mid,-.164,1.69),.009,brass,20)
        cushion(mid,-.164,1.657,.019,.022,.088,brass,.74)
        # Vertical slats beyond the painted garden break up the direct beam.
        # They sit outside the camera backdrop, so only their shadows enter the room.
        for j,depth in enumerate([.23,.165,.265,.18]):
            # Slender angled silhouettes of the exterior privacy screen
            centre=a+j*(b-a)/4-.031
            rake=[.011,-.043,.046,-.021][j]
            for z1,z2 in [(.83,1.48),(1.48,1.99),(1.99,2.62)]:
                def edge(z,sign):
                    return (centre+rake*(z-1.73)+sign*.5*depth*(1+.21*sin(7*z+j)),-.37,z)
                patch([[edge(z,-1),edge(z,1)] for z in (z1,z2)],dark,density=5)
        # exterior set back to give perspective
        patch([[(u,-.298,z) for u in (mid+1.2,mid-1.2)] for z in (.76,2.69)],mat('ffffff',7),density=1)
    else:slab(0,length,0,height)
    first_panel=len(charts)
    box(length/2,.012,.445,length,.03,.89,dark)
    for z,a,b,m in [(.065,.13,.067,oak),(.142,.024,.056,trim),(.797,.084,.044,oak),(.842,.014,.065,dark),(.862,.026,.071,trim),(.883,.016,.082,dark),(.896,.01,.076,trim),(2.638,.018,.027,ivory),(2.662,.032,.046,ivory),(2.696,.056,.063,lime),(2.735,.05,.095,ivory),(2.75,.02,.146,ivory)]:
        box(length/2,b/2,z,length,b,a,m)
    n=max(1,round(length/.489));w=length/n
    for j in range(n):
        u=(j+.5)*w
        box(u,.03,.45,w-.068,.017,.59,vary(oak,rnd(.81,1.08)))
        border(u,0,.45,w-.093,.565,[(0,.037,dark),(.006,.047,trim),(.012,.051,oak),(.018,.051,trim),(.024,.043,dark),(.024,.024,dark)])
        box(u-w/2+.009,.03,.45,.032,.036,.61,oak)
    # Terminate wainscot profiles against the outer edge of the jamb.
    if y in (7.46,7.63,14.31,14.48) and angle in (0,pi):
        for _,_,p,_,_,_ in charts[first_panel:]:
            if p[:,:,2].min()>1:continue
            centre=1.55 if y>14 else 0.
            xx=p[:,:,0]-centre
            outer=length+.53
            p[:,:,0]=centre+np.sign(xx)*(.66+(abs(xx)-.53)*(outer-.66)/(outer-.53))
    frame()
for l,r,a,b,u,v in [(-1.235,1.1,-.75,7.46,4.38,6.55),(-2.69,2.33,7.63,14.31,11.43,13.64),(-2.69,2.33,14.48,19.05,16.68,18.89)]:
    if a>14:group="Quarto"
    wall(l,b,-pi/2,b-a,(b-v,b-u));wall(r,a,pi/2,b-a)
    if a<0:
        wall(l,a,0,r-l);wall(r,b,pi,r-.53);wall(-.53,b,pi,-.53-l)
    elif a<14:
        wall(r,b,pi,r-2.08);wall(1.02,b,pi,1.02-l)
        wall(l,a,0,-.53-l);wall(.53,a,0,r-.53)
    else:
        wall(r,b,pi,r-l)
        wall(l,a,0,1.02-l,lining=True);wall(2.08,a,0,r-2.08,lining=True)
    patch([[(x,y,2.76) for x in (l,r)] for y in (a,b)],ivory,True,57)
    patch([[(x,y,-.0026) for x in (l,r)] for y in (a,b+.18)],mat('85715c',2),False,44)
    count=round((b-a)/.597)
    dy=(b-a)/count
    for j in range(count):
        x=l
        while x<r-.001:
            dx=min(r-x,rnd(.53,.99))
            if r-x-dx<.28:dx=r-x
            # inset, bevelled stone
            y=a+dy*j; z=rnd(-.001,.0009);m=vary(mat('948273',2),rnd(.86,1.1))
            def ring(e,h):return [(x+e,y+e,h),(x+dx-e,y+e,h),(x+dx-e,y+dy-e,h),(x+e,y+dy-e,h)]
            p=ring(.0049,z);q=ring(.00015,-.0027)
            patch([p[:2],p[3:1:-1]],m,density=137)
            for i in range(4):patch([[q[i-1],q[i]],[p[i-1],p[i]]],m,density=75)
            x+=dx
group='Portal'
box(0,7.545,2.46,1.06,.17,.6,lime)
for y,s in [(7.46,-1),(7.63,1)]:
    for z,h,d,m in [(2.638,.018,.027,ivory),(2.662,.032,.046,ivory),(2.696,.056,.063,lime),(2.735,.05,.095,ivory),(2.75,.02,.146,ivory)]:
        box(0,y+s*d/2,z,1.06,d,h,m)
box(0,7.545,0,1.08,.18,.018,trim)
for s in [-1,1]:
    box(.529*s,7.545,1.06,.048,.182,2.12,dark)
box(0,7.545,2.14,1.106,.18,.04,dark)
# Nested profiles, cut at 45 degrees where the head meets each leg.
for side in (-1,1):
    def casing(u,h,d):return (u,7.545+side*(.084+d),h)
    profile=[(.507,0),(.507,.032),(.514,.041),(.528,.041),(.535,.028),
             (.54,.022),(.607,.022),(.615,.027),(.62,.041),(.626,.046),
             (.65,.046),(.661,.037),(.661,0)]
    for j,((a,d),(b,e)) in enumerate(zip(profile,profile[1:])):
        m=trim if j in (1,3,7,9) else dark if j in (0,4,11) else oak
        A=2.12+a-.507;B=2.12+b-.507
        for sign in (-1,1):
            patch([[casing(sign*a,0,d),casing(sign*b,0,e)],
                   [casing(sign*a,A,d),casing(sign*b,B,e)]],m,sign==side)
        patch([[casing(-a,A,d),casing(a,A,d)],[casing(-b,B,e),casing(b,B,e)]],m,side==1)
# Turn a profile about the local Y axis, including the end faces.
def boss(x,y,z,sign,profile,m,n=24):
    patch([[(x+r*cos(t),y+sign*h,z+r*sin(t)) for t in np.linspace(0,2*pi,n+1)]
           for h,r in profile],m,sign>0,100)
def sweep(path,m,n=16):
    rings=[]
    for i,(x,y,z,w,h) in enumerate(path):
        delta=np.subtract(path[min(i+1,len(path)-1)][:3],path[max(0,i-1)][:3])
        T=delta/np.linalg.norm(delta)
        U=np.cross(T,[0,0,1] if abs(T[2])<.8 else [0,1,0])
        U/=np.linalg.norm(U);V=np.cross(T,U)
        rings.append([(x,y,z)+w*cos(t)*U+h*sin(t)*V for t in np.linspace(0,2*pi,n+1)])
    patch(rings,m,density=105)
group='Porta'
frame(-.488,7.644,pi/2)
box(.506,0,1.055,1.012,.053,2.11,oak)
for s in [-1,1]:
    for x in [.068,.506,.944]:box(x,s*.03,1.06,.115,.024,2.09,trim,edge=.003)
    for z in [.085,.864,2.025]:
        for xc in [.287,.725]:box(xc,s*.03,z,.323,.024,.149,oak,edge=.003)
    for x in [.286,.726]:
        for z,h in [(.477,.58),(1.445,.951)]:
            box(x,s*.028,z,.281,.016,h,dark)
            box(x,s*.04,z,.251,.014,h-.041,oak,edge=.004)
            for a in [-1,1]:
                box(x+.151*a,s*.04,z,.02,.021,h+.025,trim)
                # Cut rail ends flush after UV allocation, retaining chart density at joints.
                box(x,s*.04,z+h*.5*a,.31,.021,.022,trim)
                for _,_,xyz,_,_,_ in charts[-6:]:
                    xyz[:,:,1]=7.644+x+(xyz[:,:,1]-7.644-x)*(.282/.31)
    x=.944
    cushion(x,s*.0445,.968,.044,.009,.209,gold,.36)
    for z in (.882,1.055):boss(x,.048*s,z,s,[(0,.003),(.002,.0025),(.003,0)],brass,12)
    boss(x,.041*s,1,s,[(0,.029),(.006,.034),(.01,.032),(.012,.027),(.013,.019),(.018,.018),(.021,.015),(.04,.014),(.043,.017),(.048,.017),(.052,.013),(.053,0)],brass,36)
    boss(x,.041*s,.916,s,[(0,.018),(.006,.021),(.01,.018),(.011,0)],gold)
    boss(x,.051*s,.921,s,[(0,.005),(.002,.005),(.002,0)],dark,16)
    box(x,.053*s,.912,.005,.002,.013,dark)
    grip=[]
    for t in np.linspace(0,pi/2,13):
        grip.append((x-.023*(1-cos(t)),s*(.086+.023*sin(t)),1,.012,.012))
    for t in np.linspace(.05,1,20):
        r=.011+.003*sin(pi*t)-.002*sin(2*pi*t)
        grip.append((x-.023-.103*t,s*(.109-.009*t*t),1+.009*sin(pi*t),r,r*.88))
    for t in np.linspace(.1,pi/2,8):
        grip.append((x-.126-.011*sin(t),s*.1,1,.011*cos(t),.0097*cos(t)))
    sweep(grip,brass,24)
frame()
for h in (.21,1.04,1.89):
    lathe(-.499,7.645,h,[(0,0),(0,.013),(.01,.015),(.105,.015),(.116,.013),(.116,0)],gold,20)
frame()
def painting(x,y,a,z,w,h):
    frame(x,y,a)
    patch([[(u,.025,v) for u in (w/2,-w/2)] for v in (z-h/2,z+h/2)],mat('ffffff',6))
    border(0,0,z,w-.084,h-.084,[(0,.022,dark),(0,.051,brass),(.007,.06,gold),(.015,.055,dark),(.018,.048,oak),(.03,.055,trim),(.035,.061,gold),(.039,.057,dark),(.049,.049,oak),(.056,.055,gold),(.067,.065,dark),(.075,.065,gold),(.08,.059,dark),(.081,.001,dark)])
    frame()
group='Quadro - corredor'
painting(1.10,2.96,pi/2,1.82,.714,.59)
group='Quadro - sala'
painting(-.012,14.31,pi,1.773,1.137,.83)
def vase(x,y,z,k):
    lathe(x,y,z,[(a*k,b*k) for a,b in [(0,.061),(.02,.068),(.112,.093),(.155,.094),(.195,.084),(.223,.057),(.253,.047),(.268,.059),(.276,.059),(.275,.044),(.249,.042),(.235,.001)]],clay,64)
    for j in range(14):
        t=2*pi*j/14
        p=np.array([x,y,z+.25*k])
        length=rnd(.124,.308)*k
        D=np.array([cos(t)*length,sin(t)*length,rnd(.125,.295)*k])
        if x<-.8:D[0]*=.42
        else:D[1]*=.59
        rod(p,p+D,.0029*k,dark,9)
        for i in range(3,12):
            a=t+(-1)**i*rnd(.42,1.34)
            A=p+D*i/12
            V=np.array([cos(a),sin(a),rnd(-.35,.94)])*k*.072
            W=np.array([-sin(a),cos(a),rnd(-1,1)])*k*.016
            leaf=[]
            for f in np.linspace(0,1,7):
                M=A+f*V+[0,0,.009*sin(pi*f)]
                R=W*(sin(pi*f)**.75)*.77
                leaf.append([M-R,M+[0,0,.002*sin(pi*f)],M+R])
            patch(leaf,vary(mat('627234',8),rnd(.62,1.27)),density=60)
group='Consola'
box(-.996,2.46,.994,.416,1.32,.04,trim,edge=.006)
box(-.996,2.46,.965,.405,1.294,.024,dark,edge=.004)
box(-.996,2.46,.867,.38,1.26,.194,oak,edge=.003)
box(-.797,2.46,.867,.022,1.128,.142,trim,edge=.005)
frame(-.785,2.46,-pi/2)
border(0,0,.867,1.07,.09,[(0,0,oak),(.007,.006,trim),(.012,0,oak)])
boss(0,0,.867,1,[(0,.018),(.006,.024),(.009,.015),(.012,.009),(.023,.009),(.027,.018),(.033,.019),(.039,.014),(.041,0)],brass,32)
frame()
for y in [1.869,3.051]:
    for x in [-1.149,-.841]:
        # Square legs with a subtle taper
        def corner(h,w,i):
            return (x+w*[-1,1,1,-1][i],y+w*[-1,-1,1,1][i],h)
        for q in range(4):
            patch([[corner(h,w,q-1),corner(h,w,q)] for h,w in [(0,.021),(.047,.022),(.71,.031),(.79,.031)]],oak)
    box(-.995,y,.112,.31,.038,.036,oak,edge=.004)
box(-1.149,2.46,.112,.036,1.18,.036,dark,edge=.004)
group='Oliveira - corredor'
vase(-1.052,2.157,1.014,.873)
group='Estante'
# Shelves
box(-.046,14.235,.57,1.915,.045,.91,dark)
for x in [-.951,.859]:
    box(x,14.037,.55,.076,.401,.966,oak)
    box(x,13.824,.568,.085,.026,.886,trim,edge=.003)
    for y in [13.89,14.19]:box(x,y,.08,.066,.066,.16,dark)
for z,d,w,h,m in [(.168,.428,1.92,.076,oak),(.557,.39,1.8,.038,trim),(.981,.44,1.932,.06,oak),(1.029,.469,2,.036,trim),(1.054,.472,2.02,.019,oak)]:
    box(-.046,14.031,z,w,d,h,m,edge=.003)
    box(-.046,14.031-d/2,z,w-.012,.009,h*.35,oak,edge=.002)
def book(x,y,z,w,d,h,m):
    box(x,y,z,w-.002,d-.006,h-.016,mat('c9ab7d'))
    for s in [-1,1]:box(x,y,z+s*(h/2-.004),w,d,.008,m,edge=.0018)
    box(x,y-d/2,z,w,.014,h,m,edge=.003)
    for s in [-1,1]:box(x,y-d/2-.008,z,w*.8,.003,h*.09,gold)
group='Livros'
for x,z,n in [(-.88,.576,9),(.264,.206,5)]:
    for i in range(n):
        w=rnd(.044,.068);h=rnd(.234,.303);m=vary(random.choice([trim,skin,dark,mat('544830',3)]),rnd(.81,1.28))
        box(x+w*.5,13.976,z+h*.5,w-.002,.202,h,m,edge=.006)
        for j in [.029,.068,h-.046,h-.025]:box(x+w*.5,13.874,z+j,w-.005,.005,.005,gold,edge=.001)
        box(x+w*.5,13.874,z+h*.64,w*.84,.004,.046,dark)
        for q in [-1,1]:box(x+w*.5,13.871,z+h*.64+.018*q,w*.74,.002,.002,gold)
        x+=w
for i in range(3):book(.582,13.98,.6055+i*.059,.31-i*.012,.185,.059,oak)
group='Oliveira - sala'
vase(-.795,14.018,1.0635,.96)
group='Tapete'
# Club chair faces local -Y
box(-1.525,11.27,.009,1.93,1.72,.012,mat('a48a6f',4),120)
for sign in (-1,1):
    for offset,width,color in [(0,.022,oak),(.026,.006,trim),(.045,.004,dark)]:
        box(-1.525+sign*(.95-offset),11.27,.015, width,1.697,.003,mat("826045",4))
        box(-1.525,11.27+sign*(.845-offset),.015,1.86-offset*2,width,.003,mat("826045",4))
group='Poltrona'
frame(-1.515,11.65,1.01)
for x in [-.376,.376]:
    for y in [-.308,.308]:
        lathe(x,y,.015,[(0,.024),(.022,.03),(.05,.045),(.085,.032),(.119,.049),(.147,.046)],dark,32)
cushion(0,0,.227,.966,.82,.207,skin,.21)
cushion(0,.308,.648,.942,.289,.822,skin,.34,-.164)
cushion(0,-.082,.409,.743,.718,.219,vary(skin,1.16),.34)
# Welt cord follows the same superellipsoid as each cushion.
def welt(x,y,z,w,l,h,k,tilt,level):
    r=(1-abs(level)**(2/k))**(k/2)
    path=[]
    for X,Y in contour(w/2*r+.001,l/2*r+.001,k,145):
        Z=h*.5*level
        path.append((x+X,y+Y*cos(tilt)-Z*sin(tilt),z+Z*cos(tilt)+Y*sin(tilt),.0038,.0038))
    sweep(path,seam,8)
# Perimeter seam on the backrest, following the reclined silhouette
path=[]
for x,z in contour(.466,.406,.34,193):
    path.append((x,.308-.091*cos(.164)+z*sin(.164),.648+.091*sin(.164)+z*cos(.164),.004,.004))
sweep(path,seam,10)
for level in [-.72,.72]:welt(0,-.082,.409,.743,.718,.219,.34,0,level)
welt(0,0,.227,.966,.82,.207,.21,0,-.7)
for s in [-1,1]:
    cushion(s*.429,-.023,.411,.201,.866,.578,skin,.37,arm=True)
frame()
group='Mesa'
frame(-1.755,10.819)
lathe(0,0,.015,[(0,0),(0,.025),(.013,.035),(.025,.031),(.044,.038),(.09,.043),
    (.112,.048),(.124,.053),(.131,.052),(.139,.041),(.15,.039),(.158,.043),(.17,.033),
    (.193,.035),(.213,.042),(.231,.043),(.246,.038),(.265,.032),(.31,.027),(.39,.02),
    (.419,.024),(.432,.032),(.443,.034),(.449,.029),(.463,.033),(.474,.052),(.489,.064),
    (.503,.083),(.511,.092),(.518,.092),(.519,.204),(.524,.213),(.53,.215),(.534,.212),
    (.54,.219),(.544,.224),(.553,.225),(.561,.22),(.562,.216)],oak,72)
# Planar grain across the entire tabletop
disk=np.array([[(r*cos(t),r*sin(t),.577) for t in np.linspace(0,2*pi,73)] for r in np.linspace(.216,0,10)])
patch(disk,trim,density=96,uv=disk[:,:,:2]+1.)
for i in range(3):
    frame(-1.755,10.819,2*pi*i/3)
    path=[]
    for t in np.linspace(0,1,41):
        r=.025+.191*t
        h=.036+.078*(1+cos(pi*t))/2+.019*sin(2*pi*t)
        w=.016+.009*cos(pi*t)**2
        path.append((r,0,h,w,.012+.013*(1-t)**2))
    sweep(path,dark,24)
    cushion(.213,0,.033,.057,.05,.036,oak,.65)
group='Livro'
frame(-1.755,10.819,.29)
book(0,0,.605,.169,.121,.055,mat("593629",3))
frame()
# Calibrate prop proportions as rigid assemblies before calculating normals.
for _,_,p,_,_,_ in charts:
    name=groups[id(p)]
    def fit(origin,dest,factors):
        p[:]=(p-origin)*factors+dest
    # Match the 170 mm jamb. Keep the same UV chart dimensions on the end grain.
    if name=='Estrutura':
        y=p[:,:,1]
        y[np.isclose(y,14.47,rtol=0,atol=1e-6)]=14.48
    if name=='Poltrona':
        fit([-1.515,11.65,.015],[-1.796,11.77,.015],[.895,.895,.934])
    if name in ('Livro','Mesa'):
        fit([-1.755,10.819,.015],[-1.866,10.905,.015],[1,1,1.06])
    if name=='Livro':p[:,:,2]-=.0016
    if name=='Tapete':
        fit([-1.525,11.27,0],[-1.393,11.60,0],[.936,1.137,1.])
    if name=='Estante' or name=='Livros':
        fit([-.046,14.031,0],[-.122,14.031,0],[.955,1,1.021])
    if name=='Oliveira - sala':
        fit([-.795,14.018,1.0635],[-.934,14.018,1.0858],[1.16,1.16,1.1])
    if name=='Consola':
        fit([-.996,2.46,0],[-1.008,2.455,0],[.916,.89,.978])
    if name=='Oliveira - corredor':
        fit([-1.052,2.157,1.014],[-1.046,2.168,.9917],[1.12,1.1,1.02])
    if name=='Porta':
        a=.047
        p[:,:,:2]=(p[:,:,:2]-[-.488,7.644])@np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])+[-.488,7.644]
# Duplicate the joinery, including the hinges and latch, at the new opening.
for w,h,p,uv,m,flip in charts[:]:
    name=groups[id(p)]
    if name in ('Portal','Porta'):
        q=p+[1.55,6.85,0]
        groups[id(q)]=name+' do quarto'
        charts.append((w,h,q,uv,m,flip))
group='Quarto'
frame()
box(-.27,17.4,.009,2.46,2.89,.012,mat('a19178',4),115)
for sign in [-1,1]:
    for offset,width in [(.032,.025),(.065,.008),(.087,.004)]:
        box(-.27+sign*(1.23-offset),17.4,.016,width,2.89-2*offset,.002,mat('655044',4))
        box(-.27,17.4+sign*(1.445-offset),.016,2.46-2*offset,width,.002,mat('655044',4))
    x=-.27+sign*1.285
    for a in [-.204,.204]:
        for b in [-.18,.18]:
            box(x+a,18.68+b,.178,.042,.042,.355,dark,edge=.004)
    box(x,18.68,.436,.463,.414,.167,oak,edge=.006)
    box(x,18.68,.53,.506,.46,.039,trim,edge=.008)
    box(x,18.467,.436,.427,.018,.13,trim,edge=.004)
    boss(x,18.455,.436,-1,[(0,.01),(.021,.014),(.03,.022),(.04,.018),(.043,0)],brass)
    box(x,18.68,.107,.437,.39,.023,trim,edge=.004)
painting(-.27,19.05,pi,1.737,1.242,.871)
vase(-1.555,18.665,.5495,.76)
book(.99,18.59,.5745,.293,.205,.05,oak)
book(1.02,18.606,.619,.234,.18,.039,dark)
# Keep lighting detail on the visible sides of the walls and furniture.
for i,(w,h,p,uv,m,flip) in enumerate(charts):
    name=groups[id(p)]
    factor=.73 if name.endswith('quarto') or name=='Quarto' else 1.
    if (p[:,:,2].max() < -.002 or p[:,:,2].min()>2.7599 and m==lime or
        p[:,:,0].max() < -2.97 or p[:,:,0].min()>2.48 or p[:,:,1].min()>19.2):
        factor=.13
    charts[i]=(max(2,round(w*factor)),max(2,round(h*factor)),p,uv,m,flip)
# Shelf packing with two pixels of padding per edge
def pack(scale):
    x=y=row=0; result=[]
    for w,h,p,uv,m,flip in sorted(charts,key=lambda chart:-chart[1]):
        w=max(2,round(w*scale));h=max(2,round(h*scale))
        # Reserve the upper right quadrant of the last 1024 rows for glTF UVs.
        if x+w+4>(atlas-1024 if y+max(row,h+4)>atlas-1024 else atlas):
            x=0;y+=row;row=0
        assert x+w+4<=atlas-1024 or y+h+4<=atlas-1024
        result.append((x+2,y+2,w,h,p,uv,m,flip))
        x+=w+4;row=max(row,h+4)
    return y+row,result
scale=1.39
while pack(scale)[0]>atlas:scale*=.99
height,packed=pack(scale)
print('Density',scale,'Charts',len(packed),'Height',height)
verts=[];indices=[];rect=[];tags=[]
for x,y,w,h,p,uv,m,flip in packed:
    H,W,_=p.shape
    tags.append((len(indices)//3,groups[id(p)] if m[3]!=7 else "Jardim"))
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
            st=uv[j,i]*[(.72,.72),(.93,1.74),(1.05,1.05),(1.9,1.9),(1.14,1.14),(1,1),(1,1),(1,1),(1,1),(2,2)][m[3]]
            verts.append([*p[j,i],*n[j,i],(x+.5+i*(w-1)/(W-1))/atlas,(y+.5+j*(h-1)/(H-1))/atlas,*st,*m])
np.array(verts,'<f4').tofile(out/'input.mesh')
np.array(indices,'<u4').tofile(out/'input.index')
np.array(rect,'<i4').tofile(out/'rect')
print(len(verts),len(indices)//3)

(out/'tags.json').write_text(json.dumps(tags))
