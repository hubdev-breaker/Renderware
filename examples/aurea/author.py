import sys,os
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from sculpt import *
gold=finish('Aurum',(.82,.632,.362),.305,.68)
edge=finish('Filigree',(.856,.687,.401),.275,.813)
bronze=finish('Bronze',(.368,.261,.136),.365,.72)
ivory=finish('Ivoire',(.742,.675,.615),.59)
bone=finish('Enamel',(.83,.725,.595),.33,.07,coat=.27)
stone=finish('Marble',(1,1,1),.118,texture=0,coat=.39)
intarsia=finish('Pietra dura',(1,1,1),.14,texture=2,coat=.36)
damask=finish('Damask',(1,1,1),.64,texture=1)
canvas=finish('Ink',(1,1,1),.76,texture=3)
dark=finish('Onyx',(.105,.048,.022),.21,.14)
silk=finish('Satin',(.455,.35,.238),.86)
plush=finish('Mocha',(.231,.138,.094),.69)
linen=finish('Taupe',(.331,.237,.18),.68)
cream=finish('Bisque',(.519,.382,.269),.67)
thread=finish('Cordon',(.5,.335,.2),.5)
opal=finish('Opal',(.829,.753,.666),.76)
lightcloth=finish('Linen',(.977,.877,.782),.67)
white=finish('Daylight',(1,.959,.909),emission=13.0)
bulb=finish('Light',(1,.755,.44),emission=2.1)
rose=finish('Quince',(.951,.512,.486),.52)
bud=finish('Petal',(.995,.729,.699),.56)
green=finish('Celadon',(.15,.27,.12),.24,.18,coat=.4)
leaf=finish('Laurel',(.176,.225,.065),.48)
glass=finish('Murano',(.062,.17,.131),.16,.45,coat=.65)
# Carrara floor with flush roundel and a double outer border.
group('Pavimento')
patch(stone,(0,0,0),(7,0,0),(0,7.4,0),1.45)
u,v=axes(160,14)
mx=.466*v*cos(2*pi*u);my=.466*v*sin(2*pi*u)
grid(intarsia,xyz(-.177+mx*2.36,-.156+my*2.36,.002),True,reverse=True,detail=xyz(mx+.5,my+.5),weight=1.2)
group('Cercadura',(.318,-.52,0),-.143)
for j in [-1,1]:
    for k,mat in [(0,dark),(.045,gold),(.24,bronze)]:
        for axis in range(2):
            if (axis==1 and j<0) or (axis==0 and j>0):continue
            p=[0.,0.,.002];p[axis]=j*(2.05+k)
            dim=[4.1+2*k]*2+[.003];dim[axis]=.024 if k==0 else .013
            box(mat,p,dim,.32)
    for i in range(29):
        v=-2.08+i*.148
        for a in range(2):
            if (a==1 and j<0) or (a==0 and j>0):continue
            pos=[v,j*2.19,.0015] if a else [j*2.19,v,.0015]
            oval(dark if i%2 else bronze,pos,(.107,.054,.003),.67,(0,0,pi*.25 if i%2 else -pi*.25),14,6,.4)
group('Boiserie')
for c,d in [((3.43,0,1.79),(.14,7.4,3.58)),((-3.43,0,1.79),(.14,7.4,3.58)),((0,-3.54,1.79),(6.8,.12,3.58)),((0,0,3.62),(6.8,7.3,.16)),((-2.9,3.54,1.78),(1.1,.12,3.56)),((3.02,3.54,1.78),(.72,.12,3.56)),((.16,3.54,3.36),(5.1,.12,.38)),((.16,3.54,.12),(5.1,.12,.24))]:box(ivory,c,d,1.15)
def molding(y,z,w,h,depth,mat,width=.014,x=3.31):
    for sign in (-1,1):
        box(mat,(x,y+sign*w/2,z),(depth,width,h+width),.75)
        box(mat,(x,y,z+sign*h/2),(depth,w,width),.75)
for y,w in [(2.05,1.58),(.80,.38),(-.48,1.60),(-1.82,.41),(-2.82,.87)]:
    for z,h in [(2.21,2.03),(.536,.7)]:
        box(ivory,(3.348,y,z),(.033,w-.1,h-.1))
        for delta,d,mt,t,x in [(0,.064,ivory,.05,3.33),(.064,.052,bone,.017,3.3),(.10,.044,ivory,.028,3.311),(.156,.044,gold,.007,3.313)]:
            molding(y,z,w-delta,h-delta,d,mt,t,x)
for z,d,h in [(.065,.12,.13),(.15,.08,.03),(1.04,.04,.036),(1.075,.024,.012),(3.36,.075,.04),(3.409,.113,.064),(3.46,.16,.05),(3.50,.24,.06),(3.53,.32,.03)]:
    for k in [-1,1]:
        box(bone,(k*(3.36-d/2),0,z),(d,7.15,h))
        if z>3 or z<.2:box(bone,(0,k*(3.48-d/2),z),(6.72,d,h))
for i in range(99):
    box(bone,(3.27,-3.42+i*.069,3.397),(.039,.031,.05),.28)
    box(bone,(-3.32+i*.068,3.39,3.397),(.032,.04,.05),.28)
# Companion panelling on the return walls.
for j,(name,pos,a) in enumerate([('Poente',(0,0,0),pi),('Enfilade',(0,-.12,0),-pi/2)]):
    group(name,pos,a)
    for y in [-2.31,-.77,.77,2.31]:
        for z,h in [(.586,.742),(2.159,2.043)]:
            molding(y,z,1.335,h,.059,bone,.043,3.333)
            molding(y,z,1.216,h-.119,.054,gold,.008,3.338)
            molding(y,z,1.274,h-.061,.048,bone,.018,3.32)
group('Cavalo · tinta sobre papel')
box(bronze,(3.297,-.49,2.25),(.069,.86,1.226))
patch(canvas,(3.261,-.49,2.25),(0,-.87,0),(0,0,1.24))
molding(-.49,2.25,.88,1.25,.041,edge,.022,3.255)
molding(-.49,2.25,.847,1.217,.024,dark,.008,3.25)
# Glazed opening, full-depth jambs and reveal. Each muntin meets the outer frame.
group('Verrière')
patch(white,(.15,3.52,1.7),(5.12,0,0),(0,0,3.03))
for i in range(11):
    box(ivory,(-2.35+.5*i,3.414,1.7),(.055 if i%2==0 else .027,.144,3.01),.65)
for z in [.228,.958,1.704,2.46,3.167]:
    box(bone,(.15,3.415,z),(5.08,.151,.06 if z in [.228,3.167] else .031),.6)
for z in (.221,3.167):box(bone,(.15,3.354,z),(5.22,.305,.068))
for x in (-2.37,2.67):box(ivory,(x,3.389,1.7),(.097,.238,3.13))
# Double recessed track and full-height, free hanging drapes. The lower
# edges relax and widen. Both lightweight and heavy layers are sewn to the rail.
group('Rideaux')
box(ivory,(.03,3.081,3.446),(6.05,.459,.202))
for y in (3.000,3.216):box(bronze,(.03,y,3.338),(5.98,.062,.051))
for z in (3.37,3.475):box(edge,(.03,2.844,z),(6.05,.018,.009))
drape=finish('Velours',(.354,.258,.168),.78)
hem=finish('Passepoil',(.493,.375,.231),.7)
# Frequency, contrast, relief and fibre sheen.
for name,values in {
    ivory:(0,.63,.33,0),opal:(335,.93,.26,.23),drape:(249,1.12,.49,.31),
    plush:(227,1.14,.42,.21),linen:(286,1.06,.42,.18),cream:(315,.96,.36,.18),
    silk:(378,.81,.28,.29),damask:(263,.6,.24,.13),lightcloth:(307,.77,.25,.11)
}.items():lib[name]['surfaceDetail']=values
for sign in [-1,1]:
    for thin in (False,True):
        u,v=axes(200 if thin else 160,44)
        offset=.25 if sign==1 else -.12
        width=(1.678 if thin else 1.164)+(.137 if sign==-1 else 0)+.151*(1-v)**2
        # Folds start in pairs and change amplitude toward the floor.
        t=2*pi*(u*(13 if thin else 8)+.052*sin(13*u+sign)+.046*sin(v*4+u*7+sign)*(1-v))
        a=(.049 if thin else .077)*(1+.15*cos(u*16+v*3+sign)+.05*sin(v*8-u*5))*(1-.84*v**21)
        y=(3.216 if thin else 3.0)+a*(cos(t)+.22*sin(2*t+.32)+.095*cos(t*.5))
        x=sign*(2.904-width*u)+.026*sin(v*5+sign)*(1-v)
        z=.006+3.328*v+.012*(1+cos(t+.34))*(1-v)**9
        grid(opal if thin else drape,xyz(x,y,z),reverse=sign==1,weight=1.6)
        if thin:
            for k in (-1,-3):tube(opal,xyz(x[:,k],y[:,k]-.001,z[:,k]),.003,8)
            for k in (1,42):tube(opal,xyz(x[k],y[k]-.001,z[k]),.002,6)
        if not thin:
            for k in [-1,-2,-6]:tube(hem,xyz(x[:,k],y[:,k]-.002,z[:,k]),.004 if k==-1 else .0025,8)
            for k in (0,1):tube(hem,xyz(x[k],y[k]-.002,z[k]),.003,6)
# Carved frame and upholstered rolls.
def foot(x,y,h,dx,dy,scale=1):
    path=cubic([(x,y,h),(x+dx*.85,y+dy*.85,h*.72),(x-dx*.48,y-dy*.48,.102),(x+dx*.46,y+dy*.46,.039)],17)
    radii=scale*np.interp(np.linspace(0,1,len(path)),[0,.09,.24,.64,.9,1],[.139,.106,.078,.032,.026,.04])
    tube(gold,path,radii,40,.114)
    a,b,z=path[-1]
    oval(edge,(a,b,.034),(.046,.047,.038),n=24,m=12)
    lathe(bronze,(a,b,0),[(0,-.001),(.044,-.001),(.047,.006),(.043,.012),(.038,.016)],28)
    if scale>.7:
        # Separate raised splines catch light at grazing angles along the curved profile.
        slope=np.gradient(path,axis=0)
        slope/=np.linalg.norm(slope,axis=1,keepdims=True)
        main=np.array([dx,dy,0]);main/=np.linalg.norm(main)
        across=np.cross(main,[0,0,1])
        outward=np.cross(slope,across)
        for angle in np.arange(10)*pi/5:
            ridge=path+(outward*cos(angle)+across*sin(angle))*radii[:,None]*1.061
            ridge[0]=path[0]
            ridge[1]=path[1]+.87*(ridge[1]-path[1])
            ridge[-1]=path[-1]
            tube(edge,ridge,radii*.074,8,weight=.28)
        swirl=np.linspace(-.4,pi*1.56,20)
        ring=(.046-.036*(swirl+.4)/(pi*1.56+.4))
        curl=np.array([a,b,.049])+ring[:,None]*(main*cos(swirl[:,None])+np.array([0,0,1])*sin(swirl[:,None]))
        tube(gold,curl,.014,9)

    # A solid mounting block fits under the tabletop. Do not pass ornamental
    # rings through the oblique ribs of a curved leg.
    if scale>.7:
        box(bronze,(x,y,h+.021),(.176*scale,.176*scale,.069),.65)
    else:
        lathe(bronze,(x,y,h-.026),[(.043,0),(.067,.012),(.065,.023),(.074,.033)],28)
def curved_frame(sign,w,y):
    def sweep(nodes):
        p=cubic([(sign*(w+x),y,z) for x,z in nodes],12)
        return p
    curve=np.vstack([sweep([(-.34,.217),(-.04,.217),(.013,.298),(.015,.483)]),sweep([(.015,.483),(.018,.67),(-.02,.805),(.145,.829)])[1:],sweep([(.145,.829),(.237,.851),(.213,.738),(.159,.774)])[1:]])
    tube(bronze,curve,.052,14)
    t=np.gradient(curve,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)
    for j in [-2,-1,0,1,2]:
        tube(edge if abs(j)==2 else gold,curve+np.cross(t,[0,1,0])*.018*j+[0,-.048+.003*j*j,0],.0097 if j else .014,8)
    oval(gold,curve[-1],(.021,.065,.021),n=16,m=8)
def welt(c,d,ex,r,vertical=False,puff=0):
    # Follow the deformed midsection of the cover.
    a=np.linspace(0,2*pi,97)
    x=signed(cos(a),ex);v=signed(sin(a),ex)
    z=v if vertical else np.zeros_like(x)
    y=np.zeros_like(x) if vertical else v
    maxZ=np.maximum(z,0)
    if puff:z=z+.055*sin(3*x+1+c[0]*4)*maxZ**3+.012*sin(17*x)*maxZ**7
    tube(thread,c+(xyz(x,y,z)*d)@matrix(r).T,.0042,8,.0,.37)
def cushion(x,y,z,w,h,mat,roll=0,tilt=0,depth=.124):
    r=(-.155,tilt,roll)
    c=(x,y,z)
    d=(w,depth,h)
    oval(mat,c,d,.39,r,64,52 if w>.35 else 36,1.65,1)
    welt(c,d,.39,r,True,1)
def seat(label,pos,angle,w,count):
    group(label,pos,angle)
    oval(plush,(0,-.012,.259),(w,.497,.096),.29,n=44,m=20,weight=1)
    oval(plush,(0,.464,.751),(w+.011,.123,.403),.34,(-.095,0,0),36,20,1)
    for i in [-1,1]:
        for j in [-1,1]:foot(i*(w-.16),j*.4,.221,.21*i,.12*j,.65)
        oval(plush,(i*(w-.04),-.077,.565),(.141,.41,.217),.38,(-.012,0,0),52,36,1.45)
        pad=(i*(w-.04),-.082,.843)
        oval(linen,pad,(.134,.401,.066),.41,(-.012,0,0),64,28,1.77)
        welt(pad,(.134,.401,.066),.41,(-.012,0,0))
        curved_frame(i,w-.04,-.507)
        shoulder=cubic([(i*(w+.112),-.505,.824),(i*(w+.116),.178,.852),(i*(w+.105),.357,.869),(i*(w+.089),.411,1.049)],24)
        crown=cubic([(i*(w+.089),.411,1.049),(i*(w+.08),.438,1.175),(i*(w-.071),.438,1.159),(i*(w-.235),.438,1.141)],18)
        rail=np.vstack([shoulder,crown[1:]])
        tube(gold,rail,.034,24,.05)
        tube(edge,rail+[.029*i,0,.015],.006,8)
        tube(edge,rail+[-.018*i,0,.027],.006,8)
    for z in [.187,.202,.217,.232,.247]:
        tube(edge,[(-w+.275,-.536,z),(w-.275,-.536,z)],.011,8)
    for i in [-1,1]:
        for j in range(-2,3):
            x=(w-.29+j*.011)*i
            tube(gold,[(x,-.547,.17),(x,-.551,.268)],.007)
    for i in range(count):
        sw=(w-.181)/count
        x=(2*i+1-count)*sw
        c=(x,-.103,.435)
        d=(sw-.003,.415,.085)
        oval(linen,c,d,.32,n=64,m=30,weight=1.55)
        welt(c,d,.32,(0,0,0))
        cushion(x,.184,.847,sw-.007,.329,cream if i%2 else linen,depth=.125)
    for i in [-1,1]:
        if count==1 and i==1:continue
        cushion(i*(w-.443),-.143,.772,.213,.245,damask,-i*.116,i*.108,.102)
        if count>1:cushion(i*(w-.875),-.173,.717,.177,.194,cream if i>0 else silk,i*.037,-i*.065,.094)
    if count==1:
        tube(gold,cubic([(-w+.21,.438,1.155),(-.2,.438,1.19),(.2,.438,1.19),(w-.21,.438,1.155)]),.02,12,.073)
    if count>1:
        for j in [-1,1]:
            tube(gold,cubic([(j*.51,.4,1.14),(j*.278,.4,1.173),(j*.194,.4,1.303),(0,.4,1.292)]),.036,20,.124)
            for i in range(7):
                oval(edge,(j*(.033+.041*i),.37,1.24-.012*i),(.028,.031,.084-.004*i),.85,(0,j*(.18+.116*i),0),12,7)
seat('Bergère',(-1.034,1.761,0),.087,.685,1)
seat('Fauteuil',(.856,2.115,0),-.19,.637,1)
seat('Canapé',(2.454,.679,0),-pi/2,1.57,3)
def table(name,pos,w,d,h,angle):
    group(name,pos,angle)
    for i in [-1,1]:
        for j in [-1,1]:foot(i*(w-.108),j*(d-.105),h-.079,i*.179,j*.179,.91 if w>.5 else .76)
    for i in [-1,1]:
        for j in range(5):
            for k in [0,1]:
                x,y=(w-.058,d-.052)
                z=h-.104+j*.018
                path=[(-x,i*y,z),(x,i*y,z)] if k==0 else [(i*x,-y,z),(i*x,y,z)]
                tube(gold if j%2 else bronze,path,.012,10)
        for k in range(-2,3):
            box(gold,(i*(w-.24+k*.012),-d+.034,h-.065),(.011,.029,.105))
    box(gold,(0,0,h-.012),(w*2,d*2,.031))
    box(dark,(0,0,h+.0075),(w*2-.018,d*2-.018,.0175))
    patch(stone,(0,0,h+.017),(2*w-.041,0,0),(0,2*d-.041,0),1.28)
    for i in [-1,1]:
        tube(edge,[(-w,i*d,h),(w,i*d,h)],.014,12)
        tube(edge,[(i*w,-d,h),(i*w,d,h)],.014,12)
        for j in [-1,1]:oval(edge,(i*w,j*d,h),(.0147,.0147,.0147),n=16,m=8)
table('Guéridon',(-.13,-.04,0),.81,.588,.521,0)
def lamp(name,x,y):
    table(name+' · mesa',(x,y,0),.39,.361,.596,0)
    group(name,(x,y,.613))
    lathe(edge,(0,0,0),[(0,0),(.107,0),(.111,.011),(.096,.019),(.089,.024),(.03,.038)],36)
    lathe(bone,(0,0,0),[(.082,.026),(.084,.041),(.081,.106),(.062,.179),(.031,.316),(.019,.49)],44,.037)
    lathe(gold,(0,0,0),[(.014,.394),(.023,.404),(.021,.47),(.039,.481),(.029,.558)],28)
    lathe(lightcloth,(0,0,0),[(.302,.528),(.287,.885)],80,.002,1.4)
    for z,r in [(.528,.302),(.885,.287)]:
        circle(edge,(0,0,z),r,.007,56)
        circle(silk,(0,0,z+(.012 if z<.6 else -.012)),r,.0025,56)
    oval(bulb,(0,0,.566),(.043,.043,.067))
    for i in range(3):tube(edge,[(0,0,.48),(.296*cos(i*2*pi/3),.296*sin(i*2*pi/3),.528)],.0025,5)
    light(name+' · retorno',(x+.27,y,1.09),(3.4*np.sign(x),y,1.024),17,(1,.703,.427),.36,.21)
    light(name+' · baixo',(x,y,1.036),(x,y,.55),7,(1,.744,.473),.28,.28)
    light(name+' · halo',(x,y,1.57),(x+.54,y,1.63),38,(1,.669,.383),.36,.28)
lamp('Leste',2.667,-1.563)
lamp('Norte',-2.51,1.922)
group('Applique')
lathe(bronze,(3,.822,1.968),[(.015,0),(.041,.042),(.042,.061),(.021,.064)],32)
box(bronze,(3.297,.822,1.97),(.084,.103,.164))
oval(gold,(3.24,.822,1.97),(.044,.081,.11))
tube(edge,cubic([(3.22,.822,1.97),(3.04,.822,1.89),(3,.822,1.937),(3,.822,2.047)]),.018)
lathe(bone,(3,.822,2),[(.023,0),(.041,.04),(.06,.115),(.097,.166),(.09,.17),(.065,.143)],32,.035)
for z in [2.018,2.038,2.05]:circle(gold,(3,.822,z),.041,.007)
group('Suspension')
for r,z in [(.45,3.22),(.599,3.352)]:
    circle(gold,(.31,.872,z),r,.026,96)
    circle(bulb,(.31,.872,z-.021),r,.012,96)
    for i in range(4):tube(bronze,[(.31+.135*cos(i*pi/2),.872+.135*sin(i*pi/2),3.56),(.31+r*cos(i*pi/2),.872+r*sin(i*pi/2),z)],.004)
    for i in range(48):oval(bone,(.31+r*cos(i*pi/24),.872+r*sin(i*pi/24),z+.05),(.011,.011,.045),.7,n=6,m=4,weight=.2)
group('Vaso · flor de marmeleiro',(-.17,.008,.538))
lathe(glass,(0,0,0),[(.048,0),(.069,.006),(.074,.017),(.081,.044),(.086,.076),(.082,.108),(.073,.133),(.059,.15),(.044,.162),(.043,.176),(.049,.193),(.04,.196),(.034,.163),(.055,.082),(.03,.01)],84,.037)
circle(edge,(0,0,.19),.047,.004)
for j in range(17):
    a=j*2.4
    p=np.array([.245*cos(a),.196*sin(a),random.uniform(.314,.482)])
    stem=cubic([(0,0,.09),(0,0,.249),p*[.8,.8,1],p])
    tube(dark,stem,np.linspace(.005,.002,len(stem)),6)
    for i in [6,9,12]:
        c=stem[i]+np.array([random.uniform(-.028,.028),random.uniform(-.024,.024),random.uniform(0,.03)])
        tube(dark,[stem[i-2],c],.002,5)
        leafRot=(a,a*.37,a)
        oval(leaf,c+np.array([.025,0,0])@matrix(leafRot).T,(.039,.013,.006),.88,leafRot,14,7,.45)
        for k in range(5):
            t=k*2*pi/5+a
            oval(rose if (k+j)%3 else bud,c+[.018*cos(t),.018*sin(t),.006],(.022,.017,.008),.98,(.32*sin(j*4+i),.54+.3*cos(k*4+j),t),14,8,.57)
        oval(gold,c,(.007,.007,.009),n=9,m=6)
group('Taça de peras',(-.622,.131,.538))
lathe(bronze,(0,0,0),[(.08,0),(.09,.008),(.026,.024),(.019,.051),(.092,.069),(.173,.108),(.169,.116),(.084,.076),(.02,.071)],36)
pear=finish('Pera',(.369,.382,.067),.43)
for i in range(6):
    a=i*1.257
    pos=np.array([.092*cos(a),.092*sin(a),.146]) if i<5 else np.array([.006,0,.213])
    u,v=axes(28,18)
    t=pi*(v-.5)
    size=.058*cos(t)*(1-.241*sin(t))*(1+.043*cos(u*10*pi)*sin(t)**3)
    transform=matrix((.31*sin(i),.308*cos(i*3),a))
    grid([leaf,green,pear][i%3],pos+xyz(size*cos(2*pi*u),size*sin(2*pi*u),.069*sin(t)-.007*v**18)@transform.T,True,weight=.9)
    tube(dark,pos+np.array([(0,0,.057),(.003,0,.081),(.014,.003,.093)])@transform.T,.0033,7)
    if i in (2,5):
        tip=pos+np.array([.01,.001,.088])@transform.T
        oval(leaf,tip+np.array([.021,0,0])@matrix((-.32,.14,.49)).T,(.034,.012,.004),.93,(-.32,.14,.49),16,10)
group('Porcelana',(.224,.117,.538))
lathe(bone,(0,0,0),[(0,0),(.096,0),(.125,.015),(.121,.021),(.07,.012),(.012,.008)],32)
lathe(bone,(0,0,0),[(.04,.008),(.04,.012),(.052,.042),(.063,.104),(.056,.104),(.045,.037),(.025,.02)],32)
circle(edge,(0,0,.103),.06,.003)
tube(bone,cubic([(.054,0,.078),(.116,0,.121),(.109,0,.027),(.045,0,.036)]),.007)
light('Baie',(.54,2.735,1.86),(1.97,-.66,.89),145,(1,.962,.916),2.36,1.89)
light('Voilage',(.08,2.82,1.64),(.08,3.5,1.68),54,(1,.94,.839),3.31,2.34)
light('Rebond',(-2.48,-2.83,2.79),(.8,.9,.96),95,(.686,.794,1),3.01,2.72)
light('Lueur',(-1.36,-.83,1.623),(-.19,.726,.53),21,(.92,.921,1),1.66,.71)
light('Bouquet',(-.96,-.17,1.34),(-.17,.018,.879),6,(1,.773,.625),.45,.47)
light('Velours',(1.33,1.74,2.05),(2.36,.3,.74),72,(1,.856,.683),1.06,.52)
light('Abat-jour',(1.78,-1.87,1.42),(2.73,-1.25,1.24),31,(1,.86,.69),.53,.42)
scene.cycles.caustics_reflective=False
scene.cycles.caustics_refractive=False
scene.cycles.sample_clamp_indirect=2.5
scene.view_settings.exposure=-2.23
scene.view_settings.look='None'
assemble()
camera([-2.4,-2.7,.74,.766,0,1030,768,515])
b.ops.wm.save_as_mainfile(filepath=str(Path('salon.blend').resolve()),compress=True)
