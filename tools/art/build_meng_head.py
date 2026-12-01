"""Sculpt Meng Yi from his front and profile drawings in the guild costume sheet."""
from pathlib import Path

import numpy as np
from PIL import Image
from build_shahe_head import hair_ribbon, image, sample, soften, spline
from gltf_mesh import Geometry, export_mesh, normalized
from witness_eyes import EYES, EYE_MATERIAL, Eye, build_globes, build_lids, cut_face
from witness_mouth import build_mouth, mouth_cut

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TAU = 2*np.pi
SCALE = .00122
APERTURES = {
    -1: Eye(10.9, 35.8, 126.8, 127.0, 4.6, 3.6, .533),
     1: Eye(10.6, 36.9, 126.7, 127.2, 4.8, 3.45, .571),
}
# Image row, half width at the skin, midline profile, cheek plane and far skull.
SHAPE = np.array([
    [34,38,1579,1579,1656],[43,48,1563,1563,1664],[55,56,1547,1547,1669],
    [72,60,1527,1527,1672],[87,61,1522,1522,1670],[101,57,1520,1520,1668],
    [116,56,1524,1526,1667],[125,54,1527,1530,1665],[136,53,1518,1531,1663],
    [148,51,1511,1533,1661],[157,48,1506,1535,1658],[164,47,1511,1537,1654],
    [170,45,1520,1538,1649],[179,42,1517,1535,1645],[186,39,1518,1534,1636],
    [197,31,1519,1531,1618],[207,20,1520,1529,1593],[216,7,1531,1531,1569],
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
    sockets=np.exp(-((np.abs(x)-25)/13)**2-((y-125)/8.6)**2)
    cheekbone=np.exp(-((np.abs(x)-39)/9.3)**2-((y-146)/9.8)**2)
    ridges=np.exp(-((np.abs(x)-25)/14)**2-((y-113)/4.9)**2)
    lid=np.exp(-((np.abs(x)-26)/12)**2-((y-133)/3.2)**2)
    side+=(3.7*sockets-4.1*cheekbone-1.4*ridges-1.55*lid)*near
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
    image("meng_registered_skin.jpg",c*(1-back[...,None])+rear*back[...,None])

def ears(mesh,study):
    a,t=np.meshgrid(np.linspace(0,TAU,55),np.linspace(.018,1,26))
    for side in (-1,1):
        # The helix sits just outside the skull and curves back around the concha.
        y=.108+.0215*t*np.cos(a)-.004*np.sin(a)*t
        z=-.016+.015*t*np.sin(a)-.003*t*np.cos(a)
        support=.052+.0012*np.sin(a)
        ridge=.0105*np.sin(np.pi*t)**1.30
        x=side*(support+(ridge-.0019*np.exp(-((t-.39)/.19)**2))*(1+.12*np.sin(a)))
        u=.5+.46*t*np.sin(a)
        v=.5-.46*t*np.cos(a)
        mesh.grid("Ear",np.stack([x,y,z],-1),np.stack([u,v],-1),reverse=side<0)
    y,x=np.meshgrid(np.linspace(129,169,154),np.linspace(1591,1628,125),indexing="ij")
    pigment=sample(study,x,y)
    image("meng_quay_ear.jpg",np.array([139,98,78])+.81*(pigment-pigment.mean(axis=(0,1))))

# Width, brow side and far edge of the hair mass measured on the costume study.
CROWN=np.array([
    [34,19,1586,1638],[39,27,1568,1644],[45,37,1556,1649],
    [52,44,1547,1653],[60,51,1538,1657],[72,58,1531,1662],
    [83,62,1526,1668],[95,63,1525,1671],[110,62,1528,1671],
    [133,58,1534,1665],
],dtype=float)

def hairline(a):
    return 90+41*(1-np.cos(a))*.5+3.8*np.sin(a)**2+.7*np.sin(a*3)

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
    for root in np.linspace(-np.pi,np.pi,43,endpoint=False):
        bend=.12*np.sin(root+.16)+rng.uniform(-.07,.07)
        a=root+bend*np.sin(np.pi*travel)+.21*travel**1.7
        row=(1-travel)*(hairline(a)-10)+travel*(34+rng.uniform(0,6))
        row+=1.5*np.sin(travel*12+2*root)*np.sin(np.pi*travel)
        spine,outward=scalp(a,row)
        hair_ribbon(mesh,spine,outward,travel,rng.uniform(.0039,.0057),rng.uniform(.00120,.00225),
                    rng.uniform(.74,1.04),surface="Combed locks")

    # The broad forehead wrap follows the scalp; the upper and lower seams stay against cloth.
    a,v=np.meshgrid(np.linspace(-np.pi,np.pi,157),np.linspace(0,1,15))
    row=hairline(a)-12.3+12.7*v+1.2*np.sin(a+.4)*v*(1-v)
    band,outward=scalp(a,row)
    band+=outward*(.0017+.00072*np.sin(np.pi*v))[...,None]
    uv=np.stack([a/TAU*3,v],-1)
    mesh.grid("Binding",band,uv,reverse=True)
    for row in [0,2,12,14]:
        mesh.tube("Bound rim",band[row],.00058,6)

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
    pass_height=.10+.40*t+.018*np.sin(a+.7)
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
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,720),np.linspace(0,1,288))
    uv=face_uv(a,jaw_line(a))
    painted=np.array(Image.open(MODELS/"materials/meng_registered_skin.jpg"),dtype=float)
    upper=sample(painted,uv[:,:,0]*(painted.shape[1]-1),uv[:,:,1]*(painted.shape[0]-1))
    neck=throat_points(a,t)
    row=125+(.142-neck[:,:,1])/SCALE
    width=np.clip((245-row)*.88,4,38)
    front=sample(study,1159+np.clip(neck[:,:,0]/SCALE,-width,width),np.minimum(row,232))
    profile=sample(study,1593-neck[:,:,2]/SCALE,np.minimum(row,223))
    profile_weight=soften((np.abs(a)-.51)/.81)
    source=front*(1-profile_weight[...,None])+profile*profile_weight[...,None]
    r,g,b=np.moveaxis(source,-1,0)
    skin=.75*soften((g-b-5)/14)*soften((r-g-7)/16)*soften((r-56)/44)
    shade=1-.12*np.exp(-((t-.75)/.22)**2)*np.maximum(np.cos(a),0)**2
    lower=shade[...,None]*np.array([138,100,80])*(1-skin[...,None])+source*skin[...,None]
    mix=soften((t-.86)/.14)[...,None]
    image("meng_quay_throat.jpg",lower*(1-mix)+upper*mix)

def beard(mesh):
    rng=np.random.default_rng(79)
    for i in range(308):
        x=rng.uniform(-.027,.027)
        relative=abs(x)/.027
        row=rng.uniform(189.4,207.2)+3.6*relative**1.4
        row=max(row,float(lip_bounds(x/SCALE)[3])+.15)
        turn=x/(SCALE*contour(1,row))
        if abs(turn)>.94 or row>jaw_line(np.arcsin(turn))-1.5:
            continue
        start=patch(x/SCALE,row,rng.uniform(.00045,.00230))
        length=(.020+.030*(1-relative))*rng.uniform(.76,1.17)
        length*=.30+.70*soften((row-189)/14)
        swing=rng.uniform(-.004,.004)+.002
        path=[start,start+[swing*.45,-length*.33,.0025],
              start+[-.25*x+swing,-length*.72,.00055],
              start+[-.55*x+swing,-length,-.006*(1-relative)]]
        material="Silver beard" if i%5==0 else "Grey beard"
        thickness=rng.uniform(.00013,.00025)
        mesh.tube(material,path,thickness*np.array([1,.84,.55,.15]),5)
    time=np.linspace(0,1,8)
    for sign in (-1,1):
        for i in range(86):
            spread=rng.uniform(5.6,22.0)
            x=sign*(spread+rng.uniform(2.5,6.0)*time)
            row=169.3+6.1*(spread/21)+rng.uniform(-1.8,3.3)+rng.uniform(3.4,10.2)*time
            p=patch(x,row,.00045+.00115*np.sin(np.pi*time))
            mesh.tube("Silver beard" if i%6==0 else "Grey beard",p,
                      np.linspace(.00015,.000025,len(time)),4)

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
    face=positions(a,y)
    uv=face_uv(a,y)
    x=face[:,:,0]/SCALE
    cut_face(m,"Skin",face,uv,a,y,x,APERTURES,additional_cuts=mouth_cut(a,x,y,MOUTH_HALF_WIDTH,lip_bounds))
    build_globes(m,patch,APERTURES,SCALE)
    throat(m,study)
    ears(m,study)
    bound_hair(m)
    beard(m)
    export_mesh(MODELS/"meng_quay_registered_head.glb",m,{
        "Skin":([1,1,1],"materials/meng_registered_skin.jpg",.85,None),
        EYES:EYE_MATERIAL,
        "Throat":([1,1,1],"materials/meng_quay_throat.jpg",.88,None),
        "Ear":([1,1,1],"materials/meng_quay_ear.jpg",.87,None),
        "Combed hair":([1,1,1],"materials/meng_quay_cap.jpg",.79,None),
        "Combed locks":([1,1,1],"materials/meng_quay_hair_fibers.jpg",.63,None),
        "Binding":([.110,.096,.081],"environment/grain_canvas.jpg",.92,None),
        "Bound rim":([.15,.117,.093],"environment/grain_canvas.jpg",.93,None),
        "Knot wrap":([.109,.139,.216],"environment/grain_canvas.jpg",.91,None),
        "Silver hair":([.083,.077,.070],None,.78,None),
        "Dark temple hair":([.035,.028,.024],None,.84,None),
        "Grey beard":([.052,.048,.041],None,.90,None),
        "Silver beard":([.139,.129,.106],None,.91,None),
    })
    build_lids(study,1159,.994,patch,APERTURES,MODELS,"meng_quay","meng",sample,image)
    build_mouth(MODELS/"meng_quay_mouth.glb","materials/meng_registered_skin.jpg",MOUTH_HALF_WIDTH,
                lip_bounds,project_lip,(1.05,7.1),(.00110,.00158))

if __name__=="__main__":
    build()
