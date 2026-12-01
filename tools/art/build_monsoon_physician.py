"""The infirmary physician and two measured poses of his sampling hand, in metres."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageFont, ImageDraw, ImageFilter
from gltf_mesh import Geometry, export_mesh, normalized
from build_roman_secretary import curve, sections
from build_council_witnesses import ellipsoid, digit, ring_rows, uv, SKIN, NAIL

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
ENV=MODELS/"environment"
TAU=2*np.pi
FLAX="Ash flax";TEAL="Indigo facing";LINEN="Rolled linen";TIE="Faded sash"
FACE="Physician portrait";WRAP="Indigo head cloth";KNOT="Bound hair"
POT="Fired clay";WATER="Collected water";RIM="Unglazed foot";WOOD="Dipper handle"
MATS={
    "Overlapping robe":([.91,.92,.91],"environment/monsoon_crossed_robe.jpg",.91,"materials/council_weave_n.jpg"),
    "Bench wood":([.55,.47,.39],"environment/grain_elm.jpg",.78,None),
    "Register ink":([.84,.78,.65],"environment/monsoon_fever_register.jpg",.83,None),
    "Split bamboo":([.66,.58,.40],"environment/grain_elm.jpg",.77,None),
    FLAX:([.97,.96,.94],"environment/monsoon_hemp.jpg",.91,"materials/council_weave_n.jpg"),
    LINEN:([.92,.90,.81],"environment/monsoon_lining.jpg",.94,"materials/council_weave_n.jpg"),
    TEAL:([.90,.96,.95],"environment/monsoon_collar.jpg",.90,None),
    TIE:([.47,.43,.35],"environment/monsoon_hemp.jpg",.86,None),
    SKIN:([1.,.96,.91],"environment/monsoon_palm.jpg",.80,None),
    NAIL:([.66,.43,.34],None,.73,None),
    FACE:([1.,.98,.97],"environment/monsoon_physician_face.jpg",.83,None),
    WRAP:([.84,.83,.83],"environment/monsoon_wrap.jpg",.86,"materials/council_weave_n.jpg"),
    KNOT:([.24,.21,.19],"materials/combed_hair.jpg",.77,None),
    POT:([.82,.70,.55],"environment/monsoon_clay.jpg",.40,None),
    RIM:([.68,.49,.31],"environment/monsoon_clay.jpg",.80,None),
    WATER:([.081,.082,.052],None,.39,None),
    WOOD:([.72,.61,.43],"environment/grain_elm.jpg",.65,None),
}
JAR=np.array([-.18,.685,.71])
LOW=np.array([-.18,.878,.71])
HIGH=np.array([-.209,1.178,.648])


def tile(study,box,name):
    patch=study.crop(box).resize((158,164),Image.Resampling.LANCZOS)
    canvas=Image.new("RGB",(316,328));canvas.paste(patch);canvas.paste(ImageOps.mirror(patch),(158,0))
    canvas.paste(ImageOps.flip(canvas.crop((0,0,316,164))),(0,164))
    if name=="palm":
        g=np.asarray(canvas.convert("L"),float)
        detail=(g-np.mean(g))*.23
        canvas=Image.fromarray(np.uint8(np.clip(np.array([154,113,92])+detail[:,:,None],0,255)))
    if name in ["hemp","collar","lining","clay"]:
        grey=canvas.convert("L")
        fibres=np.asarray(grey,float)-np.asarray(grey.filter(ImageFilter.GaussianBlur(3.5)),float)
        yy,xx=np.indices(fibres.shape)
        fibres=.69*fibres+1.8*np.sin(xx*1.72+yy*.14)+1.2*np.cos(yy*2.31)
        base={"hemp":[110,106,103],"collar":[76,82,76],"lining":[159,146,129],"clay":[137,111,80]}[name]
        if name=="clay":
            rng=np.random.default_rng(284)
            pores=rng.uniform(size=fibres.shape)
            fibres=.77*fibres-15.*(pores>.985)+3.7*np.sin(.035*yy+np.sin(xx*.011))+1.3*np.sin(yy*.77)
        canvas=Image.fromarray(np.uint8(np.clip(np.array(base)+fibres[:,:,None],0,255)))
    canvas.save(ENV/("monsoon_"+name+".jpg"),quality=94)


def portrait(study):
    rows=np.array([[92,89,1665,1351],[139,107,1669,1346],[167,113,1684,1340],
                   [205,118,1693,1342],[230,120,1700,1349],[248,119,1691,1353],
                   [265,116,1706,1358],[290,117,1721,1362],[307,114,1729,1370],
                   [319,114,1710,1375],[338,112,1704,1379],[354,106,1707,1387],
                   [367,102,1707,1395],[380,96,1697,1409],[404,86,1697,1425],
                   [427,66,1690,1453],[443,49,1684,1500],[456,30,1661,1556]])
    def sample(a,y):
        width,tip,back=[np.interp(y,rows[:,0],rows[:,k]) for k in [1,2,3]]
        sn,cs=np.sin(a),np.cos(a)
        x=width*sn;center=(tip+back)*.5
        cheek=np.interp(y,[92,167,230,248,290,307,319,354,404,456],[1648,1660,1674,1667,1666,1665,1661,1669,1671,1648])
        nose=np.exp(-(x/(20+8*np.exp(-((y-308)/13)**2)))**2)
        face=cheek+(tip-cheek)*nose
        z=np.where(cs>0,center+(face-center)*np.maximum(0,cs)**.61,center-(center-back)*np.maximum(0,-cs)**.85)
        z-=6*np.exp(-((abs(x)-48)/21)**2-((y-251)/14)**2)*np.maximum(0,cs)
        ear=((z-1514)/30)**2+((y-272)/43)**2
        x+=np.sign(x)*6.*np.exp(-((np.sqrt(ear)-.80)/.28)**2)*abs(sn)**2
        return x,z
    m=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,125),np.linspace(92,456,78))
    x,z=sample(a,y)
    p=np.stack([x*.00072,1.493+(456-y)*.00072,(z-1522)*.00072],-1)
    m.grid(FACE,p,uv((a+np.pi)/TAU,(y-92)/364),reverse=True)
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,1024),np.linspace(92,456,520))
    x,z=sample(a,y);rgb=np.asarray(study,float)
    def px(xx,yy):
        xx=np.clip(xx,0,study.width-1.01);yy=np.clip(yy,0,study.height-1.01)
        i=xx.astype(int);j=yy.astype(int);u=(xx-i)[:,:,None];v=(yy-j)[:,:,None]
        return (rgb[j,i]*(1-u)+rgb[j,i+1]*u)*(1-v)+(rgb[j+1,i]*(1-u)+rgb[j+1,i+1]*u)*v
    front=px(279+x,y)
    profile=px(z,y)
    rear=px(np.maximum(z,1410),np.minimum(y,410))
    weight=np.stack([np.maximum(np.cos(a),0)**4,np.abs(np.sin(a))**3.4,np.maximum(-np.cos(a),0)**5],-1)
    color=(front*weight[:,:,0,None]+profile*weight[:,:,1,None]+rear*weight[:,:,2,None])/weight.sum(-1)[:,:,None]
    Image.fromarray(np.uint8(color.clip(0,255))).save(ENV/"monsoon_physician_face.jpg",quality=96)
    ring_rows(m,SKIN,[[1.390,.069,.072,.003],[1.437,.065,.063,.002],[1.474,.055,.053,-.002],[1.52,.055,.062,-.006],[1.55,.067,.068,-.007]],.012)
    # The scarf dips below the temples and overlaps itself at the nape.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,109),np.linspace(0,1,28))
    base=1.598+.118*np.maximum(np.cos(a),0)**1.23-.027*np.maximum(-np.cos(a),0)
    y=base*(1-t)+(1.787+.007*np.sin(a-.7))*t
    rr=1.-.28*t**2+.080*np.sin(4.7*np.pi*t+1.35*np.sin(a))-.056*np.exp(-((t-.26-.11*np.sin(a))/.045)**2)
    scalp_x=(.095+.013*(1-t))*rr*np.sin(a)
    scalp_z=-.009+(.120-.021*t)*rr*np.cos(a)
    band=np.stack([scalp_x,y,scalp_z],-1)
    m.grid(WRAP,band,uv(a/TAU*2,t*.85))
    ellipsoid(m,KNOT,np.array([-.006,1.790,-.045]),np.array([.058,.042,.065]))
    for j in range(2):
        t,u=np.meshgrid(np.linspace(0,1,33),np.linspace(-1,1,9),indexing="ij")
        tail=np.stack([-.077-.027*t+u*.020+.009*np.sin(8*t+j),1.682-.180*t+j*.014+.012*u*t,
                       -.069-.056*t+.013*np.cos(11*t+u*2+j)],-1)
        m.grid(WRAP,tail,uv((u+1)*.5,t),reverse=True)
    return m


def arm(m,mat,controls,widths,rolled=False):
    t=np.linspace(0,1,38)
    path=curve(controls,t)
    r=np.interp(t,np.linspace(0,1,len(widths)),widths)
    def folds(t,a):return 1.+.048*np.sin(7*a+2.1*t)+.068*np.exp(-((t-.57)/.23)**2)*np.cos(29*t+2*np.sin(3*a))
    if mat==SKIN:
        def muscle(t,a):return 1.+.069*np.sin(np.pi*t)*np.cos(2*a-.9*t)+.023*np.cos(3*a+1.6*t)
        ring=sections(m,mat,path,r,r*.84,48,muscle)
    else:
        ring=sections(m,mat,path,r,r*1.12,41,folds)
    if rolled:
        # A turned cuff has a broad pale lining and thickness at the opening.
        sleeve_end=ring[-7:].copy()
        for i in range(7):
            sleeve_end[i]=path[-7+i]+(sleeve_end[i]-path[-7+i])*(1.032+.071*np.sin(i*np.pi/6))
        coords=uv(np.linspace(0,1,42)[None,:],np.linspace(0,1,7)[:,None])
        m.grid(LINEN,sleeve_end,coords)
        inner=path[-1]+(sleeve_end[-1]-path[-1])*.73
        m.grid(LINEN,np.stack([sleeve_end[-1],inner]),coords[:2])
        m.tube(FLAX,sleeve_end[0],.003,7)
    return ring


def upper_robe(m):
    # Register the collar pigment and its raised edges on the same chest surface.
    def surface(a,t):
        cy,rx,rz,cz=curve([[1.0,.173,.127,.025],[1.15,.166,.134,.048],[1.30,.194,.139,.076],
                            [1.39,.203,.136,.092],[1.431,.171,.110,.090],[1.49,.065,.062,.083]],t[:,0]).T
        front=np.maximum(0,np.cos(a))
        radius=1.+.035*np.sin(9*a+2.3*t)+.026*np.cos(6*a-2*t)
        x=rx[:,None]*np.sin(a)*radius
        y=cy[:,None]-.052*front**2*t**4+.002*np.sin(4*a)*t
        z=cz[:,None]+rz[:,None]*np.cos(a)*radius
        seam=x-np.interp(y,[1.00,1.09,1.23,1.33,1.407,1.47],[-.137,-.119,-.058,.012,.058,.067])
        far=-x-np.interp(y,[1.28,1.33,1.41,1.47],[-.014,.012,.058,.067])
        main=np.abs(seam)
        edge=np.minimum(main,np.where(y>1.311,np.abs(far),1.))
        z+=.0035*np.exp(-((edge-.029)/.007)**2)*front**3
        return np.stack([x,y,z],-1),edge,front
    for bake in [True,False]:
        a=np.linspace(-np.pi,np.pi,890 if bake else 111)[None,:]
        t=np.linspace(0,1,516 if bake else 68)[:,None]
        p,edge,front=surface(a,t)
        if bake:
            def fabric(name):
                im=Image.open(ENV/("monsoon_"+name+".jpg")).convert("RGB")
                s=((a/TAU*3.6+1)%1)*(im.width-1);v=((t*2.9)%1)*(im.height-1)
                return np.asarray(im,float)[v.astype(int),s.astype(int)]
            coat=fabric("hemp")
            indigo=fabric("collar")*np.array([.77,.81,.81])
            collar=np.clip((.034-edge)/.003,0,1)*np.clip(front*3,0,1)
            piping=np.clip(1.-np.abs(edge-.034)/.0026,0,1)*front
            throat=np.clip((p[:,:,1]-1.339)/.065,0,1)*np.clip((.046-abs(p[:,:,0]))/.020,0,1)*front
            coat=coat*(1-throat[:,:,None])+fabric("lining")*throat[:,:,None]
            rgb=coat*(1.-collar[:,:,None])+indigo*collar[:,:,None]
            rgb+=piping[:,:,None]*19.
            Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(ENV/"monsoon_crossed_robe.jpg",quality=95)
        else:
            m.grid("Overlapping robe",p,uv((a+np.pi)/TAU,t))
            rim=p[-1];inner=rim.copy()
            inner[:,0]*=.88;inner[:,2]=.083+(rim[:,2]-.083)*.88;inner[:,1]-=.004
            m.grid(TEAL,np.stack([rim,inner]),uv((a+np.pi)/TAU,np.array([[.03],[.15]])))
            m.tube(LINEN,(rim+inner)*.5,.0026,7)


def body():
    m=Geometry()
    ring_rows(m,FLAX,[[.105,.211,.145,0],[.18,.229,.158,0],[.55,.20,.142,0],[.85,.18,.121,.01],[1.10,.153,.113,.033]],.061)
    upper_robe(m)
    ring_rows(m,TIE,[[1.015,.173,.132,.03],[1.042,.183,.133,.031],[1.083,.173,.127,.034],[1.094,.17,.12,.034]],.023)
    for side in [-1,1]:
        foot=np.array([.098*side,.071,.050 if side<0 else -.028])
        ellipsoid(m,TIE,foot,np.array([.056,.069,.135]))
    # Steady the right-hand side of the jar. The thumb lies on the rim.
    palm=np.array([-.052,.831,.688])
    arm(m,FLAX,[[.151,1.365,.088],[.226,1.358,.096],[.257,1.188,.184],[.230,1.074,.340],[.135,.994,.456]],
        [.065,.094,.089,.105,.079],True)
    arm(m,SKIN,[[.135,.994,.456],[.104,.959,.510],[.035,.897,.604],palm],[.055,.055,.039,.029])
    ellipsoid(m,SKIN,palm,np.array([.043,.037,.040]))
    for j in range(4):
        y=.831-.014*j
        digit(m,[[-.053,y,.690],[-.060,y-.009,.732],[-.075,y-.015,.753],[-.088,y-.026,.760]],[.011,.009,.008,.002])
    digit(m,[[-.064,.846,.685],[-.076,.869,.667],[-.092,.873,.666]],[.013,.009,.003])
    # The pot sits directly on the desk. The water is recessed below its turned lip.
    x,y,z=JAR
    m.lathe(POT,x,z,[(.066,y),(.070,y+.009),(.111,y+.050),(.118,y+.102),(.097,y+.158),(.087,y+.178),(.101,y+.186),(.101,y+.200),(.083,y+.203),(.078,y+.188),(.086,y+.155),(.067,y+.04)],56)
    m.lathe(RIM,x,z,[(.066,y),(.070,y+.006),(.071,y+.015)],54)
    water_surface(m,np.array([x,y+.170,z]),.082)
    return m


def water_surface(m,c,radius):
    a,r=np.meshgrid(np.linspace(0,TAU,57),np.linspace(.002,1.,6))
    xx=r*np.sin(a);zz=r*np.cos(a)
    p=np.stack((xx*radius+c[0],c[1]+.0013*r**8,zz*radius+c[2]),-1)
    m.grid(WATER,p,np.stack([.5+.5*xx,.5+.5*zz],-1),reverse=True)


def pouring(raised):
    m=Geometry()
    c=HIGH if raised else LOW
    # Dipper rim cuts into the jar water at rest. Raise the handle with the fingers.
    theta=.36 if raised else .07
    axis=np.array([0.,np.cos(theta),np.sin(theta)])
    forward=np.array([0.,-np.sin(theta),np.cos(theta)])
    def at(x,y,z):return c+[x,0,0]+y*axis+z*forward
    tool=Geometry();tool.lathe(POT,0,0,[(.011,-.050),(.043,-.039),(.054,-.015),(.056,.011),(.056,.022),(.048,.023),(.048,.010),(.036,-.023),(.004,-.039)],40)

    for mat,parts in tool.parts.items():
        for p,n,uvs,col,tri in parts:
            rot=np.stack(([1.,0,0],axis,forward))
            m.parts[mat].append((p@rot+c,n@rot,uvs,col,tri))
    water_surface(m,c+[0,.002,0],.044)
    yaw=1.02
    co,si=np.cos(yaw),np.sin(yaw)
    def handle_at(x,y,z):
        return at(x*co+z*si,y,z*co-x*si)
    handle=[handle_at(-.01,.012,-.034),handle_at(-.023,.029,-.074),handle_at(-.040,.076,-.179),handle_at(-.046,.088,-.207)]
    m.tube(WOOD,handle,np.array([.021,.018,.014,.013]),10)
    grip=handle_at(-.037,.066,-.151)
    wrist=grip+[-.036,.042,-.056]
    e=np.array([-.37,1.28 if raised else 1.16,.305])
    cuff=e+.43*(wrist-e)
    arm(m,FLAX,[[-.145,1.372,.091],[-.206,1.358,.13],[-.258,1.319,.193],e,cuff],[.056,.085,.096,.107,.080],True)
    arm(m,SKIN,[cuff,cuff*.68+wrist*.32,wrist,grip+[0,.026,0]],[.057,.054,.032,.030])
    hand=Geometry()
    ellipsoid(hand,SKIN,np.array([0,.021,0]),np.array([.034,.022,.049]))
    for j in range(4):
        t=(j-1.5)*.015
        digit(hand,[[.017,.030,t],[.025,.008,t+.001],[.017,-.012,t+.003],[.004,-.015,t+.004]],[.009,.008,.006,.002])
    digit(hand,[[-.022,.028,-.019],[-.028,.007,.013],[-.015,-.005,.027],[-.003,-.007,.029]],[.011,.009,.007,.002])
    orientation=np.array([[co,0,-si],[0,1.,0],[si,0,co]])
    for material,parts in hand.parts.items():
        for p,n,coords,col,tri in parts:
            m.parts[material].append((p@orientation+grip,n@orientation,coords,col,tri))
    return m


def examination_desk():
    m=Geometry()
    for k in range(6):
        mid=-.15+.060*k
        m.box("Bench wood",(0,.267+np.sin(k)*.0008,mid),(.724,.029,.058),.0036,tint=.77+.13*np.sin(k*1.7)**2)
    for x in [-.294,.293]:
        for z in [-.13,.13]:
            m.box("Bench wood",(x,.133,z),(.032,.285,.031),.004)
        m.box("Bench wood",(x,.236,0),(.037,.052,.296),.005)
    for i in range(2):
        x=-.25+i*.128;r=.041+i*.002;y=.282
        m.lathe(POT,x,-.059,[(r*.69,y),(r*.76,y+.009),(r,y+.023),(r,y+.054),(r*.7,y+.069),
                              (r*.78,y+.073),(r*.60,y+.074),(r*.55,y+.063)],32)
        m.lathe(LINEN,x,-.059,[(r*.82,y+.055),(r*.87,y+.068),(r*.74,y+.076),(r*.07,y+.078)],28)
        m.lathe(TIE,x,-.059,[(r*.86,y+.059),(r*.88,y+.061),(r*.86,y+.063)],28)
    # Numbered bamboo slips carry the upstream/downstream register visible in the water inquiry.
    for i in range(13):
        x=.095+i*.011
        m.box("Split bamboo",(x,.289,.036),(.010,.012,.127),.002)
        coords=np.array([[[x-.0047,.2952,-.023],[x+.0047,.2952,-.023]],
                         [[x-.0047,.2952,.096],[x+.0047,.2952,.096]]])
        m.grid("Register ink",coords,np.stack(np.meshgrid([i/13,(i+1)/13],[0.,1.]),-1),reverse=True)
    for z in [.001,.075]:m.tube(TIE,[[.088,.296,z],[.164,.298,z+.001],[.235,.296,z]],.0023,6)
    return m


if __name__=="__main__":
    study=Image.open(ROOT/"docs/art/monsoon-physician.jpg").convert("RGB")
    for name,box in [("hemp",(826,322,884,393)),("lining",(552,317,576,343)),("collar",(372,518,400,551)),
                     ("palm",(625,389,645,410)),("wrap",(235,94,275,130)),("clay",(722,690,765,737))]:
        tile(study,box,name)
    paper=ImageOps.colorize(Image.open(ENV/"grain_elm.jpg").convert("L").resize((416,384)),"#88795c","#cbb991")
    brush=ImageDraw.Draw(paper)
    font=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),25)
    for j,col in enumerate(["汲水","上游","甲營","先熱","乙營","繼熱","下游","丙營","後熱","水樣","同井","軍醫","具名"]):
        for i,ch in enumerate(col):brush.text((j*32+4,91+i*51),ch,font=font,fill="#514838")
    paper.save(ENV/"monsoon_fever_register.jpg",quality=95)
    export_mesh(MODELS/"monsoon_examination_desk.glb",examination_desk(),MATS)
    export_mesh(MODELS/"monsoon_physician_head.glb",portrait(study),MATS)
    export_mesh(MODELS/"monsoon_physician_station.glb",body(),MATS)
    export_mesh(MODELS/"monsoon_sampling_arm.glb",pouring(False),MATS,poses={"LiftSample":pouring(True)})
