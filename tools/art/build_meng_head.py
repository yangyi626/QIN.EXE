"""Sculpt Meng Yi from his front and profile drawings in the guild costume sheet."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from build_shahe_head import hair_ribbon, image, sample, smooth_neck_seam, soften, spline
from gltf_mesh import Geometry, export_mesh, normalized
from witness_eyes import EYES, EYE_MATERIAL, Eye, build_globes, build_lids, cut_face
from witness_mouth import build_mouth, mouth_cut

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TAU = 2*np.pi
SCALE = .00122
APERTURES = {
    -1: Eye(10.9, 37.0, 127.2, 128.1, 5.2, 3.0, .544),
     1: Eye(10.6, 38.1, 127.1, 127.9, 5.0, 3.2, .566),
}
# Image row, half width at the skin, midline profile, cheek plane and far skull.
SHAPE = np.array([
    [34,38,1579,1579,1656],[43,48,1563,1563,1664],[55,56,1547,1547,1669],
    [72,60,1527,1527,1672],[87,61,1522,1522,1670],[101,57,1520,1520,1668],
    [116,56,1524,1526,1667],[125,54,1527,1530,1665],[136,53,1518,1531,1663],
    [148,51,1511,1533,1661],[157,48,1506,1535,1658],[164,47,1511,1537,1654],
    [170,45,1520,1538,1649],[179,43,1517,1535,1645],[186,41,1518,1534,1636],
    [197,34,1519,1531,1618],[207,23,1520,1529,1593],[216,7,1531,1531,1569],
],dtype=float)

def contour(column, y):
    height=SHAPE[:,0]
    value=SHAPE[:,column]
    at=np.clip(np.searchsorted(height,y)-1,0,len(height)-2)
    extent=height[at+1]-height[at]
    t=np.clip((y-height[at])/extent,0,1)
    slope=np.gradient(value,height)
    return (1+2*t)*(1-t)**2*value[at]+(1-t)**2*t*extent*slope[at]+t*t*(3-2*t)*value[at+1]+t*t*(t-1)*extent*slope[at+1]

def positions(a,y):
    x=contour(1,y)*np.sin(a)
    cheek=contour(3,y)
    back=contour(4,y)
    central=cheek+.59*(back-cheek)
    c=np.cos(a)
    near=np.maximum(0,c)
    side=central-(central-cheek)*near**.68+(back-central)*np.maximum(-c,0)**.85
    breadth=np.interp(y,[107,129,157,170,178,191],[17,16,14,15,26,30])
    side-=(cheek-contour(2,y))*np.exp(-(x/breadth)**2)*near**1.3
    distance=np.abs(x)
    sockets=np.exp(-((distance-25)/13)**2-((y-124)/7.9)**2)
    cheekbone=np.exp(-((distance-39)/10.1)**2-((y-146)/11)**2)
    brow_row=110+.007*(distance-28)**2
    ridges=np.exp(-((distance-27)/15)**4-((y-brow_row)/6.9)**2)
    lid_row=134+.013*(distance-25)**2
    eye_bag=np.exp(-((distance-25)/12)**2-((y-lid_row)/4.9)**2)
    lower_crease=np.exp(-((distance-25)/15)**2-((y-lid_row-5.1)/2.1)**2)
    glabella=np.exp(-((distance-6.2)/2.8)**2-((y-107)/11.2)**2)
    fold_line=13.1+.46*np.maximum(y-152,0)
    fold=np.exp(-((distance-fold_line)/3.0)**2-((y-175)/15)**2)
    side+=(3.3*sockets-3.3*cheekbone-2.7*ridges-2.0*eye_bag
           +.68*lower_crease-.84*glabella+1.0*fold)*near
    return np.stack((x*SCALE,.142+(125-y)*SCALE,(1593-side)*SCALE),-1)

def face_uv(a,y):
    return np.stack([a/TAU+.5,(y-34)/(216-34)],-1)

def jaw_line(a):
    return 213-43*((1-np.cos(a))*.5)**.76

def patch(x,y,offset):
    a=np.arcsin(np.clip(x/contour(1,y),-.94,.94))
    mesh=positions(a,y)
    mesh[...,2]+=offset
    return mesh

def eye_rims(mesh):
    u,v=np.meshgrid(np.linspace(0,1,55),np.linspace(0,1,8))
    arc=np.sin(np.pi*u)**.8
    for sign,eye in APERTURES.items():
        x=sign*(eye.inner+(eye.outer-eye.inner)*u)
        _,bottom=eye.outline(u)
        row=bottom+(.94*v-.31)*arc
        rising=.00043*np.sin(np.pi*v)**.92*arc
        zone=np.arcsin(x/contour(1,row))
        tint=1-.10*np.exp(-(v/.23)**2)*arc
        mesh.grid("Skin",patch(x,row,rising),face_uv(zone,row),tint=tint.reshape(-1,1),reverse=sign>0)

def face_map(study):
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,1056),np.linspace(34,216,662))
    p=positions(a,y)
    x=p[:,:,0]/SCALE
    s=1593-p[:,:,2]/SCALE
    frontal=sample(study,1159+x*.994,y)
    # Limit the profile sample to the registered head and favor it beyond the eye.
    side=sample(study,np.clip(s,contour(2,y)+2,contour(4,y)-4),y)
    fade=soften((np.abs(a)-.57)/.67)
    c=frontal*(1-fade[...,None])+side*fade[...,None]
    back=soften((np.abs(a)-2.16)/.71)
    nape_fade=soften((y-151)/42)
    hair=sample(study,1637+11*np.sin(a*2.0),np.clip(136+(y-135)*.50,112,169))
    neck=sample(study,1597+8*np.sin(a*2.0),np.clip(y+14,175,208))
    rear=hair*(1-nape_fade[...,None])+neck*nape_fade[...,None]
    skin=c*(1-back[...,None])+rear*back[...,None]
    # Extract the fine texture frequencies and add pores below the photographed resolution.
    greyscale=Image.fromarray(np.uint8(np.clip(skin.mean(axis=-1),0,255)))
    fine=np.asarray(greyscale.filter(ImageFilter.GaussianBlur(.8)),dtype=float)
    blurred=np.asarray(greyscale.filter(ImageFilter.GaussianBlur(3.7)),dtype=float)
    rng=np.random.default_rng(219)
    pore=np.asarray(Image.fromarray(rng.integers(0,255,fine.shape,dtype=np.uint8))
                    .filter(ImageFilter.GaussianBlur(.85)),dtype=float)
    relief=(fine-blurred)*.024+(pore-127.5)*.0032
    dy,dx=np.gradient(relief)
    bump=normalized(np.stack([-dx,dy,np.ones_like(dx)],-1))
    image("meng_skin_relief.jpg",127.5*(bump+1))
    image("meng_registered_skin.jpg",skin+(pore-127.5)[...,None]*.047)

def ears(mesh,study):
    a,t=np.meshgrid(np.linspace(0,TAU,55),np.linspace(.018,1,26))
    for side in (-1,1):
        # The helix sits just outside the skull and curves back around the concha.
        y=.108+.0238*t*np.cos(a)-.004*np.sin(a)*t
        z=-.013+.0162*t*np.sin(a)-.004*t*np.cos(a)
        support=.052+.0012*np.sin(a)
        helix=.0086*np.sin(np.pi*t)**1.26+.0024*np.exp(-((t-.72)/.13)**2)
        concha=.0034*np.exp(-((t-.38)/.21)**2-((np.sin(a)-.31)/.64)**2)
        tragus=.0022*np.exp(-((t-.37)/.16)**2-((np.sin(a)-.91)/.28)**2)
        x=side*(support+helix-concha+tragus)
        u=.5+.46*t*np.sin(a)
        v=.5-.46*t*np.cos(a)
        mesh.grid("Ear",np.stack([x,y,z],-1),np.stack([u,v],-1),reverse=side>0)
    y,x=np.meshgrid(np.linspace(129,169,154),np.linspace(1591,1628,125),indexing="ij")
    pigment=sample(study,x,y)
    image("meng_quay_ear.jpg",np.array([139,98,78])+.81*(pigment-pigment.mean(axis=(0,1))))

# Width, brow side and far edge of the hair mass measured on the costume study.
CROWN=np.array([
    [34,19,1586,1638],[39,27,1568,1644],[45,37,1556,1649],
    [52,44,1547,1653],[60,51,1538,1657],[72,58,1531,1662],
    [83,60,1526,1668],[95,61,1525,1671],[110,60,1528,1671],
    [133,57,1534,1665],
],dtype=float)

def hairline(a):
    return 82+55*(1-np.cos(a))*.5+3.1*np.sin(a)**2+.7*np.sin(a*3)

def scalp(a,row):
    width,face,back=(spline(CROWN[:,column],row,CROWN[:,0]) for column in [1,2,3])
    oval=np.stack([width*np.sin(a)*SCALE,.142+(125-row)*SCALE,
                   (1593-(face+back)*.5+(back-face)*.5*np.cos(a))*SCALE],-1)
    fit=soften((hairline(a)-row)/32)[...,None]
    head=positions(a,row)*(1-fit)+oval*fit
    outward=normalized((head-[0,.181,-.020])/[.074**2,.085**2,.089**2])
    thickness=.0015+.0015*soften((hairline(a)-row)/33)
    return head+outward*thickness[...,None],outward

def knot_position(a,t):
    width=np.interp(t,[0,.12,.28,.47,.61,.75,.88,.97,1],
                    [.020,.024,.024,.026,.032,.032,.025,.014,.002])
    width+=.00125*np.cos(8*a+4.3*t)*np.sin(np.pi*t)**.8
    y=.239+.048*t+.0045*np.cos(a)*np.sin(np.pi*t)
    return np.stack([width*np.sin(a),y,-.027-.023*t+width*.87*np.cos(a)],-1)

def bound_hair(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,177),np.linspace(0,1,66))
    edge=hairline(a)
    cap,_=scalp(a,edge+(34-edge)*t)
    uv=np.stack([a/TAU+.5,t],-1)
    mesh.grid("Combed hair",cap,uv)
    mesh.face("Combed hair",cap[-1,:-1],[0,1,0],uv=uv[-1,:-1])

    rng=np.random.default_rng(123)
    travel=np.linspace(0,1,48)
    for root in np.linspace(-np.pi,np.pi,51,endpoint=False):
        bend=.12*np.sin(root+.16)+rng.uniform(-.07,.07)
        a=root+bend*np.sin(np.pi*travel)+.21*travel**1.7
        row=(1-travel)*(hairline(a)-10)+travel*(34+rng.uniform(0,6))
        row+=1.5*np.sin(travel*12+2*root)*np.sin(np.pi*travel)
        spine,outward=scalp(a,row)
        hair_ribbon(mesh,spine,outward,travel,rng.uniform(.0033,.0052),rng.uniform(.00092,.00188),
                    rng.uniform(.74,1.04),surface="Combed locks")
    # Isolated silver fibres run across the darker locks and stop below the crown wrap.
    travel=np.linspace(0,1,22)
    for root in rng.uniform(-np.pi,np.pi,168):
        start=rng.uniform(.08,.38)
        progress=start+travel*rng.uniform(.32,.60)
        a=root+.15*progress**1.4+.051*np.sin(3.1*progress+2*root)
        row=(1-progress)*(hairline(a)-13)+progress*36
        p,n=scalp(a,row)
        p+=n*(.00145+.00066*np.sin(np.pi*travel))[...,None]
        mesh.tube("Silver hair",p,(.000048+.000070*np.sin(np.pi*travel)**.75),4)

    # The broad forehead wrap follows the scalp; the upper and lower seams stay against cloth.
    a,v=np.meshgrid(np.linspace(-np.pi,np.pi,157),np.linspace(0,1,15))
    row=hairline(a)-14.3+14.7*v+1.5*np.sin(a+.4)*v*(1-v)
    band,outward=scalp(a,row)
    band+=outward*(.0017+.00072*np.sin(np.pi*v))[...,None]
    uv=np.stack([a/TAU*3,v],-1)
    mesh.grid("Binding",band,uv,reverse=True)
    for row in [0,2,12,14]:
        mesh.tube("Bound rim",band[row],.00068 if row in (0,14) else .00038,6)
    # The front cloth overlaps in a short vertical seam above the brows.
    mesh.tube("Bound rim",band[1:-1,76],.00039,5)

    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,119),np.linspace(0,1,49))
    mesh.grid("Combed locks",knot_position(a,t),np.stack([a/TAU+.5,t],-1))
    travel=np.linspace(0,1,30)
    for root in np.linspace(-np.pi,np.pi,14,endpoint=False):
        a=root+.65*travel+.21*np.sin(np.pi*travel)
        t=.43+.55*travel
        spine=knot_position(a,t)
        normal=normalized((spine-[0,.265,-.042])/[.032**2,.030**2,.036**2])
        hair_ribbon(mesh,spine,normal,travel,.0035,.0013,.84,surface="Combed locks")
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,107),np.linspace(0,1,29))
    pass_height=.08+.46*t+.018*np.sin(a+.7)
    wrap=knot_position(a,pass_height)
    ridge=.0012+.00065*np.cos(8*np.pi*t+a)
    wrap+=np.stack([ridge*np.sin(a),np.zeros_like(t),ridge*np.cos(a)],-1)
    mesh.grid("Knot wrap",wrap,np.stack([a/TAU*2,t],-1),reverse=True)
    for row in [1,8,15,22,28]:
        mesh.tube("Knot wrap",wrap[row],.00053,6)
    sideburns(mesh,rng)

def sideburns(mesh,rng):
    travel=np.linspace(0,1,10)
    for side in (-1,1):
        for index in range(97):
            root=rng.uniform(1.18,1.67)
            a=side*(root+(.07+.26*(root-.9))*travel)
            row=hairline(side*root)-rng.uniform(0,5)+rng.uniform(9,24)*travel
            p=positions(a,row)
            normal=normalized(p-[0,.132,-.014])
            p+=normal*(.00015+.00061*np.sin(np.pi*travel))[...,None]
            tone="Silver hair" if (index+1)%4==0 else "Dark temple hair"
            mesh.tube(tone,p,[.00016,.00019,.00020,.00019,.00018,.00014,.00011,.00008,.000045,.000022],4)

def throat_points(a,t):
    c=np.cos(a)
    edge=positions(a,jaw_line(a))
    fraction=soften((t-.63)/.37)[...,None]
    w=np.interp(t,[0,.22,.55,1],[.048,.052,.055,.049])
    depth=np.where(c>0,.028+.015*t,.052+.017*t)
    tendon=.0027*np.exp(-((np.abs(a)-.65)/.21)**2)*np.sin(np.pi*t)**2
    height=1-(1-t)**(1+1.0*np.maximum(c,0)**1.45)
    neck=np.stack([w*np.sin(a),-.112+(edge[:,:,1]+.112)*height,depth*c-.012+tendon],-1)
    neck[:,:,[0,2]]=(neck*(1-fraction)+edge*fraction)[:,:,[0,2]]
    tangent=normalized(edge-positions(a,jaw_line(a)-1))
    stitch=soften((t-.86)/.14)[...,None]
    return neck*(1-stitch)+(edge+tangent*(.045*(1-t))[...,None])*stitch

def throat(mesh,study):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(0,1,47))
    neck=throat_points(a,t)
    mesh.grid("Throat",neck,np.stack([a/TAU+.5,t],-1))
    smooth_neck_seam(mesh,"Skin","Throat",neck[-1])
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,720),np.linspace(0,1,288))
    uv=face_uv(a,jaw_line(a))
    painted=np.array(Image.open(MODELS/"materials/meng_registered_skin.jpg"),dtype=float)
    upper=sample(painted,uv[:,:,0]*(painted.shape[1]-1),uv[:,:,1]*(painted.shape[0]-1))
    neck=throat_points(a,t)
    row=125+(.142-neck[:,:,1])/SCALE
    width=np.clip((245-row)*.88,4,38)
    front=sample(study,1159+np.clip(neck[:,:,0]/SCALE,-width,width),np.minimum(row,232))
    profile_x=np.clip(1573+.83*(1593-neck[:,:,2]/SCALE-1573),1546,1620)
    profile_y=np.minimum(row,231-.44*(profile_x-1546)-3*np.sin(4*t+a))
    profile=sample(study,profile_x,profile_y)
    profile_weight=soften((np.abs(a)-.51)/.81)
    source=front*(1-profile_weight[...,None])+profile*profile_weight[...,None]
    r,g,b=np.moveaxis(source,-1,0)
    skin=.78*soften((g-b-5)/14)*soften((r-g-7)/16)*soften((r-56)/44)
    shade=1-.12*np.exp(-((t-.75)/.22)**2)*np.maximum(np.cos(a),0)**2
    lower=shade[...,None]*np.array([138,100,80])*(1-skin[...,None])+source*skin[...,None]
    mix=soften((t-.86)/.14)[...,None]
    image("meng_quay_throat.jpg",lower*(1-mix)+upper*mix)

def beard(mesh):
    rng=np.random.default_rng(79)
    for _ in range(920):
        x=rng.uniform(-31,31)
        edge=abs(x)/31
        row=rng.uniform(189.1,207.7)+3.3*edge**1.5
        row=max(row,float(lip_bounds(x)[3])+.22)
        turn=x/contour(1,row)
        if abs(turn)>.94 or row>jaw_line(np.arcsin(turn))-1.5:
            continue
        start=patch(x,row,rng.uniform(.00013,.00105))
        length=(.014+.019*(1-edge**2))*rng.uniform(.71,1.22)
        length*=.38+.62*soften((row-189)/14)
        swing=rng.uniform(-.0043,.0043)
        inflection=-.18*x*SCALE+rng.uniform(-.002,.002)
        path=[start,start+[swing*.43,-length*.31,.0026],
              start+[inflection+swing,-length*.69,.0012],
              start+[inflection+.72*swing,-length,-.0038*(1-edge)]]
        material="Silver beard" if rng.random()<.34 else "Grey beard"
        thickness=rng.uniform(.000105,.000246)
        mesh.tube(material,path,thickness*np.array([1,.84,.55,.15]),5)

    # The ends of the moustache curl past the mouth corners into the fuller beard.
    t=np.linspace(0,1,11)
    for sign in (-1,1):
        for _ in range(235):
            spread=rng.uniform(4.3,26.1)
            drift=rng.uniform(3.5,7.0)
            outer=soften((spread-14)/12)
            x=sign*(spread+drift*t-2.9*outer*t**3)
            row=166.4+.022*spread**2+rng.uniform(-2.8,2.8)
            row+=rng.uniform(3.2,8.1)*t+11.5*outer*t**1.55
            lip_top=lip_bounds(x)[2]
            row=np.where(np.abs(x)<22.,np.minimum(row,lip_top-.42),row)
            p=patch(x,row,.00024+.0011*np.sin(np.pi*t)+.00052*outer*t)
            material="Silver beard" if rng.random()<.36 else "Grey beard"
            mesh.tube(material,p,np.linspace(rng.uniform(.00011,.00021),.000024,len(t)),4)

MOUTH_HALF_WIDTH=23.

def lip_bounds(x):
    u=np.clip(x/MOUTH_HALF_WIDTH,-1,1)
    arc=(1-u*u)**1.05
    mid=182.5+.85*u*u-.22*u
    return mid,arc,mid-1.5-4.9*arc,mid+1.55+9.4*arc

def project_lip(x,row,depth):
    angle=np.arcsin(np.clip(x/contour(1,row),-.94,.94))
    return patch(x,row,depth),face_uv(angle,row)

def build():
    source=Image.open(ROOT/"docs/art/guild-costumes.jpg").convert("RGB")
    study=np.asarray(source,dtype=float)
    face_map(study)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,1248),np.linspace(0,1,480))
    track=33*a+4*t+2.2*np.sin(a)*np.sin(np.pi*t)
    threads=2.7*np.sin(track*5+.37*np.sin(a*14))+2.0*np.cos(track*9)
    glint=10.5*np.exp(-((t-.45-.12*np.cos(a))/.26)**2)*(.54+.46*np.cos(track))
    grain=np.random.default_rng(210).normal(0,1.4,track.shape)
    image("meng_quay_cap.jpg",np.array([29,26,26])+(.60*threads+.28*glint+grain)[...,None])
    u,v=np.meshgrid(np.linspace(0,1,384),np.linspace(0,1,512))
    track=u+.012*np.sin(8*v)+.008*np.sin(31*v+2*u)
    threads=4.1*np.sin(132*track)+2.3*np.cos(278*track-2*v)+1.4*np.sin(469*track+7*v)
    sheen=5.8*np.exp(-((v-.43-.10*np.sin(12*u))/.25)**2)
    image("meng_quay_hair_fibers.jpg",np.array([38,34,34])+(threads+sheen)[...,None])
    m=Geometry()
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(0,1,137))
    top=hairline(a)-1.0
    y=top+(jaw_line(a)-top)*t
    y[-1]=jaw_line(a[-1])
    face=positions(a,y)
    uv=face_uv(a,y)
    x=face[:,:,0]/SCALE
    cut_face(m,"Skin",face,uv,a,y,x,APERTURES,additional_cuts=mouth_cut(a,x,y,MOUTH_HALF_WIDTH,lip_bounds))
    build_globes(m,patch,APERTURES,SCALE)
    eye_rims(m)
    throat(m,study)
    ears(m,study)
    bound_hair(m)
    beard(m)
    export_mesh(MODELS/"meng_quay_registered_head.glb",m,{
        "Skin":([1,1,1],"materials/meng_registered_skin.jpg",.85,"materials/meng_skin_relief.jpg"),
        EYES:EYE_MATERIAL,
        "Throat":([1,1,1],"materials/meng_quay_throat.jpg",.88,None),
        "Ear":([1,1,1],"materials/meng_quay_ear.jpg",.87,None),
        "Combed hair":([1,1,1],"materials/meng_quay_cap.jpg",.82,None),
        "Combed locks":([1,1,1],"materials/meng_quay_hair_fibers.jpg",.73,None),
        "Binding":([.130,.120,.111],"environment/grain_canvas.jpg",.92,None),
        "Bound rim":([.182,.157,.136],"environment/grain_canvas.jpg",.93,None),
        "Knot wrap":([.150,.181,.275],"environment/grain_canvas.jpg",.91,None),
        "Silver hair":([.112,.106,.099],None,.80,None),
        "Dark temple hair":([.035,.028,.024],None,.84,None),
        "Grey beard":([.071,.063,.051],None,.90,None),
        "Silver beard":([.171,.154,.128],None,.91,None),
    })
    build_lids(study,1159,.994,patch,APERTURES,MODELS,"meng_quay","meng",sample,image,fit_globes=True)
    build_mouth(MODELS/"meng_quay_mouth.glb","materials/meng_registered_skin.jpg",MOUTH_HALF_WIDTH,
                lip_bounds,project_lip,(1.05,7.1),(.00086,.00126))

if __name__=="__main__":
    build()
