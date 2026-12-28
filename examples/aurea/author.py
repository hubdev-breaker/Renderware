import sys,os
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from sculpt import *
gold=finish('Aurum',(.773,.584,.324),.32,.754)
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
plush=finish('Mocha',(.219,.141,.097),.76)
linen=finish('Taupe',(.331,.237,.18),.68)
cream=finish('Bisque',(.519,.382,.269),.67)
thread=finish('Cordon',(.5,.335,.2),.5)
opal=finish('Opal',(.962,.846,.675),.43)
lightcloth=finish('Linen',(.977,.877,.782),.67)
white=finish('Daylight',(1,.956,.897),emission=.5)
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
            pos=[v,j*2.19,.006] if a else [j*2.19,v,.006]
            oval(dark if i%2 else bronze,pos,(.107,.054,.003),.67,(0,0,pi*.25 if i%2 else -pi*.25),14,6,.4)
group('Boiserie')
for c,d in [((3.43,0,1.79),(.14,7.4,3.58)),((-3.43,0,1.79),(.14,7.4,3.58)),((0,-3.54,1.79),(6.8,.12,3.58)),((0,0,3.62),(6.8,7.3,.16)),((-2.9,3.54,1.78),(1.1,.12,3.56)),((3.02,3.54,1.78),(.72,.12,3.56)),((.16,3.54,3.36),(5.1,.12,.38)),((.16,3.54,.12),(5.1,.12,.24))]:box(ivory,c,d,1.15)
def molding(y,z,w,h,depth,mat,width=.014,x=3.31):
    for sign in (-1,1):
        box(mat,(x,y+sign*w/2,z),(depth,width,h+width),.75)
        box(mat,(x,y,z+sign*h/2),(depth,w,width),.75)
for y,w in [(2.05,1.58),(.80,.38),(-.48,1.60),(-1.82,.41),(-2.82,.87)]:
    for z,h in [(2.21,2.03),(.536,.7)]:
        box(ivory,(3.344,y,z),(.024,w-.1,h-.1))
        for delta,d,mt,t,x in [(0,.064,ivory,.05,3.326),(.064,.052,bone,.017,3.3),(.10,.044,ivory,.028,3.311),(.156,.03,gold,.007,3.307)]:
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
            molding(y,z,1.216,h-.119,.04,gold,.008,3.325)
            molding(y,z,1.274,h-.061,.024,bone,.018,3.309)
group('Cavalo · tinta sobre papel')
patch(canvas,(3.261,-.49,2.25),(0,-.87,0),(0,0,1.24))
molding(-.49,2.25,.88,1.25,.041,edge,.022,3.255)
molding(-.49,2.25,.847,1.217,.024,dark,.008,3.25)
group('Voile · contraluz')
patch(white,(.15,3.552,1.70),(5.12,0,0),(0,0,3.03))
for i in range(11):box(bone,(-2.35+.5*i,3.466,1.69),(.033,.026,2.98),.48)
for i in range(5):box(bone,(.15,3.461,.26+.71*i),(5,.024,.025),.5)
# Sheer pleats are modelled as separate folds, lit through the glazing.
u,v=axes(180,26)
phase=u*42*pi+.9*sin(v*5+u*12)
grid(opal,xyz(.15+(u-.5)*(5.15-.2*sin(pi*v)**2),3.397+.042*cos(phase)+.009*sin(phase*2),.015+v*3.26+.022*cos(phase)*(1-v)),weight=1.06)
glaze=finish('Gaze',(.873,.796,.758),.83)
for i in range(6):box(glaze,(-.69+i*.535,3.312,1.641),(.017,.013,2.43),.95)
for i in range(4):box(glaze,(.598,3.287,.738+i*.584),(2.87,.014,.017),.81)
group('Draperie · champagne')
tube(bronze,[(-2.99,3.06,3.29),(3.03,3.06,3.29)],.023,16)
for sign in [-1,1]:
    u,v=axes(124,52)
    t=np.maximum(0,(v-.49)/.51)
    width=1.05+.25*(1-v)+1.627*t**1.54-.16*np.exp(-((v-.49)/.075)**2)
    phase=pi*(16*u+.31*sin(v*6+2*u)+.13*sin(16*u))+.28*cos(v*5)
    fold=.074*cos(phase)+.012*cos(phase*2)+.009*sin(7*phase/3)
    x=.12+sign*(2.815-u*width+.04*cos(v*5))
    if sign==-1:x+=1.24*(1-t**1.2)*u+.14*t*u
    y=2.97+fold*(1+.55*t)-.145*sin(t*pi)-.085*cos(v*6)
    z=.023+3.25*v-.29*u*sin(pi*t)+.032*cos(phase)*(1-v)**6
    grid(silk,xyz(x,y,z),reverse=sign==1,weight=1.23)
    tube(edge,xyz(x[:,-1],y[:,-1]-.01,z[:,-1]),.009)
    for k in range(3):
        tube(gold,[(.12+sign*(2.84-(2.13 if sign==-1 else .86)*i/20),2.8-.075*sin(pi*i/20),1.6+.023*k-.06*sin(i*pi/20)) for i in range(21)],.013)
    tx=.12+sign*(.80 if sign==-1 else 2.03)
    lathe(gold,(tx,2.772,1.25),[(.061,0),(.027,.18),(.041,.195),(.019,.22),(.032,.245),(.008,.288)],32,.065)
    tube(gold,[(tx,2.78,1.5),(tx,2.82,1.65)],.014)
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
            tube(edge,ridge[1:-1],radii[1:-1]*.079,6,weight=.21)
        swirl=np.linspace(-.4,pi*1.56,20)
        ring=(.046-.036*(swirl+.4)/(pi*1.56+.4))
        curl=np.array([a,b,.049])+ring[:,None]*(main*cos(swirl[:,None])+np.array([0,0,1])*sin(swirl[:,None]))
        tube(gold,curl,.014,9)

    for r,l in [(1,.018),(.82,.035),(.72,.047)]:
        lathe(bronze,(x,y,h-l),[(.095*r*scale,0),(.109*r*scale,.005),(.095*r*scale,.012)],20)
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
def seam(c,rx,ry,powr,r,mat,axis=1):
    a=np.linspace(0,2*pi,65)
    x=rx*signed(cos(a),powr);z=ry*signed(sin(a),powr)
    p=xyz(x,0,z) if axis==1 else xyz(x,z,0)
    tube(mat,c+p@matrix(r).T,.006,6,.0,.27)
def cushion(x,y,z,w,h,mat,roll,tilt,depth=.124):
    r=(-.173,tilt,roll)
    c=(x,y,z)
    oval(mat,c,(w,depth,h),.355,r,48,30,1.42,1)
    seam(c,w*1.003,h*1.006,.355,r,thread)
    if mat in [cream,linen]:
        for sign in [-1,1]:
            t=np.linspace(-.936,.936,48)
            tube(thread,c+xyz(w*t,-depth*(1-abs(t)**5.63-.42**5.63)**.178-.003,.42*h*sign+.013*cos(t*3))@matrix(r).T,.0045,8)
def seat(label,pos,angle,w,count):
    group(label,pos,angle)
    oval(plush,(0,.01,.292),(w,.516,.131),.29,n=44,m=20,weight=1)
    oval(plush,(0,.413,.677),(w+.011,.15,.472),.34,(-.095,0,0),36,20,1)
    for i in [-1,1]:
        for j in [-1,1]:foot(i*(w-.16),j*.4,.221,.21*i,.12*j,.65)
        oval(plush,(i*(w-.04),.01,.531),(.153,.522,.325),.39,(-.096,0,0),32,17,1)
        oval(linen,(i*(w-.023),-.008,.786),(.128,.506,.064),.49,n=28,m=14)
        curved_frame(i,w-.04,-.495)
        path=cubic([(i*(w+.105),-.495,.83),(i*(w+.073),.293,.73),(i*(w+.065),.28,.941),(i*(w+.098),.447,1.093)])
        tube(gold,path,.047,20,.09)
        tube(gold,cubic([(i*(w+.10),.447,1.093),(i*(w+.212),.447,1.193),(i*(w+.011),.447,1.216),(i*(w-.24),.447,1.156)]),.044,20,.11)
    for z in [.187,.202,.217,.232,.247]:
        tube(edge,[(-w+.275,-.536,z),(w-.275,-.536,z)],.011,8)
    for i in [-1,1]:
        for j in range(-2,3):
            x=(w-.29+j*.011)*i
            tube(gold,[(x,-.547,.17),(x,-.551,.268)],.007)
    for i in range(count):
        sw=(w-.146)/count
        x=(2*i+1-count)*sw
        c=(x,-.087,.391)
        oval(linen,c,(sw,.46,.107),.295,n=40,m=18,weight=1.35)
        seam(c,sw*1.004,.462,.295,(0,0,0),silk,2)
        cushion(x,.258+.009*cos(i*3),.815+.018*cos(i*4),sw,.373+.013*sin(i*2),cream if i%2 else linen,(i-1)*.036,.081*sin(i*4+.7))
    for i in [-1,1]:
        if count==1 and i==1:continue
        cushion(i*(w-.366),-.123,.761,.237,.268,damask,-i*.32,i*.16)
        if count>1:cushion(i*(w-.716),-.05,.714+i*.016,.201,.21+i*.02,cream if i>0 else silk,i*.07,-i*.13)
    if count==1:
        tube(gold,cubic([(-w+.21,.438,1.155),(-.2,.438,1.19),(.2,.438,1.19),(w-.21,.438,1.155)]),.02,12,.073)
    if count>1:
        for j in [-1,1]:
            tube(gold,cubic([(j*.51,.4,1.14),(j*.278,.4,1.173),(j*.194,.4,1.303),(0,.4,1.292)]),.036,20,.124)
            for i in range(7):
                oval(edge,(j*(.033+.041*i),.37,1.24-.012*i),(.028,.031,.084-.004*i),.85,(0,j*(.18+.116*i),0),12,7)
seat('Bergère',(-.678,1.769,0),.087,.685,1)
seat('Fauteuil',(.823,2.287,0),-.19,.637,1)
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
    box(dark,(0,0,h+.007),(w*2-.018,d*2-.018,.017))
    patch(stone,(0,0,h+.017),(2*w-.041,0,0),(0,2*d-.041,0),1.28)
    for i in [-1,1]:
        tube(edge,[(-w,i*d,h),(w,i*d,h)],.014,12)
        tube(edge,[(i*w,-d,h),(i*w,d,h)],.014,12)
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
    light(name+' · retorno',(x+.27,y,1.09),(3.4,y,1.024),12,(1,.703,.427),.36,.21)
    light(name+' · baixo',(x,y,1.036),(x,y,.55),7,(1,.744,.473),.28,.28)
    light(name+' · halo',(x,y,1.57),(x+.54,y,1.63),38,(1,.669,.383),.36,.28)
lamp('Leste',2.667,-1.337)
lamp('Norte',2.527,2.719)
group('Applique')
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
group('Vaso · flor de marmeleiro',(-.17,.008,.54))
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
        oval(leaf,c+[.022,0,-.02],(.039,.013,.006),.88,(a,a*.37,a),8,5,.45)
        for k in range(5):
            t=k*2*pi/5+a
            oval(rose if (k+j)%3 else bud,c+[.018*cos(t),.018*sin(t),.006],(.022,.017,.008),.98,(.32*sin(j*4+i),.54+.3*cos(k*4+j),t),12,7,.57)
        oval(gold,c,(.007,.007,.009),n=9,m=6)
group('Taça de peras',(-.622,.131,.54))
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
        oval(leaf,pos+[.031,0,.085],(.034,.012,.004),.93,(-.32,.14,.49),14,8)
group('Porcelana',(.224,.117,.54))
lathe(bone,(0,0,0),[(0,0),(.096,0),(.125,.015),(.121,.021),(.07,.012),(.012,.008)],32)
lathe(bone,(0,0,0),[(.04,.012),(.052,.042),(.063,.104),(.056,.104),(.045,.037),(.025,.02)],32)
circle(edge,(0,0,.103),.06,.003)
tube(bone,cubic([(.054,0,.078),(.116,0,.121),(.109,0,.027),(.045,0,.036)]),.007)
light('Baie',(.54,2.735,1.86),(1.97,-.66,.89),175,(1,.962,.916),2.36,1.89)
light('Voilage',(.58,3.154,1.588),(.58,3.46,1.588),113,(1,.977,.962),1.97,1.36)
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
camera([-2.4,-2.7,.74,.796,0,1030,768,515])
b.ops.wm.save_as_mainfile(filepath=str(Path('salon.blend').resolve()),compress=True)
