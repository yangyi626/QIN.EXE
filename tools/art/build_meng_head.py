"""Sculpt Meng Yi from his front and profile drawings in the guild costume sheet."""
from pathlib import Path

import numpy as np
from PIL import Image
from build_shahe_head import image, sample, soften
from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TAU = 2*np.pi
SCALE = .00122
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
    side+=(4.7*sockets-3.6*cheekbone-2.6*ridges)*near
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
        support=.047+.0012*np.sin(a)
        ridge=.016*np.sin(np.pi*t)**1.24
        x=side*(support+(ridge-.0037*np.exp(-((t-.39)/.15)**2))*(1+.12*np.sin(a)))
        u=.5+.46*t*np.sin(a)
        v=.5-.46*t*np.cos(a)
        mesh.grid("Ear",np.stack([x,y,z],-1),np.stack([u,v],-1),reverse=side<0)
    y,x=np.meshgrid(np.linspace(129,169,154),np.linspace(1591,1628,125),indexing="ij")
    pigment=sample(study,x,y)
    image("meng_quay_ear.jpg",np.array([147,102,80])+.69*(pigment-pigment.mean(axis=(0,1))))

def bound_hair(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,241),np.linspace(0,1,89))
    edge=89+42*(1-np.cos(a))*.5+4*np.sin(a)**2
    y=edge+(34-edge)*t
    cap=positions(a,y)
    dome=soften((t-.55)/.45)
    cap[:,:,0]*=1-.77*dome
    cap[:,:,2]=-.031+(cap[:,:,2]+.031)*(1-.76*dome)
    cap[:,:,1]+=.005*dome
    outward=normalized(cap-[0,.166,-.017])
    track=33*a+4*t+2.2*np.sin(a)*np.sin(np.pi*t)
    ridge=(.0011*np.cos(track)+.00048*np.sin(track*3))*np.sin(np.pi*t)**.36
    cap+=outward*(.0047+ridge)[:,:,None]
    mesh.grid("Combed hair",cap,np.stack([a/TAU+.5,t],-1))
    # The cloth band wraps over the roots and follows the slope from forehead to nape.
    rows=15
    band=cap[:rows]+outward[:rows]*(.0018+.0009*np.sin(np.pi*t[:rows]/t[rows-1,0]))[:,:,None]
    mesh.grid("Binding",band,np.stack([a[:rows]/TAU*2,t[:rows]/t[rows-1,0]],-1))
    for row in [0,2,12,14]:
        mesh.tube("Bound rim",band[row],.00066,7)
    # The topknot swells above the blue binding. Lean its axis toward the crown.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,109),np.linspace(0,1,61))
    width=np.interp(t,[0,.09,.26,.44,.60,.75,.88,.96,1],[.015,.020,.020,.021,.028,.027,.020,.011,.0012])
    twist=a+1.2*t
    width+=.0008*np.sin(23*twist)*np.sin(np.pi*t)**.6
    y=.250+.047*t+.005*np.cos(a)*np.sin(np.pi*t)
    p=np.stack([width*np.sin(a),y,-.029-.019*t+.86*width*np.cos(a)],-1)
    mesh.grid("Combed hair",p,np.stack([twist/TAU+.5,t],-1))
    bound=(t[:,0]>=.08)&(t[:,0]<=.48)
    tie=p[bound].copy()
    tie[:,:,0]+=.00165*np.sin(a[bound])
    tie[:,:,2]+=.00165*np.cos(a[bound])
    mesh.grid("Knot wrap",tie,np.stack([a[bound]/TAU,2.5*t[bound]],-1))
    for row in range(1,len(tie),4):
        mesh.tube("Knot wrap",tie[row],.00073,7)

def throat(mesh,study):
    # Follow the same jaw edge as the face, so there is no intersecting neck shell underneath it.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(0,1,43))
    c=np.cos(a)
    edge=positions(a,jaw_line(a))
    fraction=soften((t-.73)/.27)[...,None]
    w=np.interp(t,[0,.22,.55,1],[.062,.055,.049,.049])
    depth=np.where(c>0,.043+.009*(1-t),.060+.017*t)
    tendon=.0033*np.exp(-((np.abs(a)-.64)/.19)**2)*np.sin(np.pi*t)**2
    neck=np.stack([w*np.sin(a),-.112+(edge[:,:,1]+.112)*t,depth*c-.011+tendon],-1)
    neck[:,:,[0,2]]=(neck*(1-fraction)+edge*fraction)[:,:,[0,2]]
    mesh.grid("Throat",neck,np.stack([a/TAU+.5,t],-1))
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,720),np.linspace(0,1,288))
    uv=face_uv(a,jaw_line(a))
    painted=np.array(Image.open(MODELS/"materials/meng_registered_skin.jpg"),dtype=float)
    upper=sample(painted,uv[:,:,0]*(painted.shape[1]-1),uv[:,:,1]*(painted.shape[0]-1))
    grain=sample(study,1572+9*np.sin(a*2.0),196+14*t)
    grain-=grain.mean(axis=(0,1))
    tint=(.99-.15*np.exp(-((t-.87)/.30)**2)*np.maximum(np.cos(a),0))
    lower=tint[...,None]*np.array([143,102,77])+.43*grain
    mix=soften((t-.84)/.16)[...,None]
    image("meng_quay_throat.jpg",lower*(1-mix)+upper*mix)

def beard(mesh):
    rng=np.random.default_rng(79)
    for i in range(146):
        x=rng.uniform(-.020,.020)
        h=.062-.24*abs(x)+rng.uniform(-.007,.007)
        depth=patch(x/SCALE,125+(.142-h)/SCALE,.0011)[2]+rng.uniform(0,.0023)
        length=.013+.027*(1-abs(x)/.021)+rng.uniform(0,.010)
        swing=rng.uniform(-.003,.003)
        path=[(x,h,depth),(x*.86+swing,h-length*.35,depth+.0029),
              (x*.55+swing,h-length*.74,depth+.0013),(x*.30+swing,h-length,depth-.006)]
        mesh.tube("Silver beard" if i%4==0 else "Grey beard",path,[.00032,.00028,.00016,.000057],5)

def express(study):
    for sign,side in [(-1,"left"),(1,"right")]:
        u,v=np.meshgrid(np.linspace(0,1,31),np.linspace(0,1,13))
        x=sign*(8.5+32.7*u)
        arc=np.sin(np.pi*u)
        line=124.8-3.66*arc-1.7*u
        opening=line+(v-.70)*1.25*arc
        closing=line+(v-.25)*8.7*arc
        colors=sample(study,1159+x,line-3.9+3.2*v)
        image("meng_"+side+"_blink.jpg",colors)
        uv=np.stack([u,v],-1)
        skin,blink=Geometry(),Geometry()
        skin.grid("Lid",patch(x,opening,.0011),uv,reverse=sign>0)
        blink.grid("Lid",patch(x,closing,.0016),uv,reverse=sign>0)
        export_mesh(MODELS/("meng_quay_"+side+"_lid.glb"),skin,
                    {"Lid":([1.,1.,1.],"materials/meng_"+side+"_blink.jpg",.87,None)},poses={"Blink":blink})
    u,v=np.meshgrid(np.linspace(-1,1,33),np.linspace(0,1,9))
    y=182.5+1.05*u*u
    arc=1-u*u
    mouth,speaking=Geometry(),Geometry()
    uv=np.stack([(u+1)/2,v],-1)
    mouth.grid("Mouth",patch(22*u,y+.31*v*arc,.0012),uv,reverse=True)
    speaking.grid("Mouth",patch(22*u,y+(v-.09)*5.9*arc,.0014),uv,reverse=True)
    export_mesh(MODELS/"meng_quay_mouth.glb",mouth,{"Mouth":([.075,.029,.022],None,.9,None)},poses={"Speak":speaking})

def build():
    source=Image.open(ROOT/"docs/art/guild-costumes.jpg").convert("RGB")
    study=np.asarray(source,dtype=float)
    face_map(study)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,1248),np.linspace(0,1,480))
    track=33*a+4*t+2.2*np.sin(a)*np.sin(np.pi*t)
    threads=2.7*np.sin(track*5+.37*np.sin(a*14))+2.0*np.cos(track*9)
    glint=10.5*np.exp(-((t-.45-.12*np.cos(a))/.26)**2)*(.54+.46*np.cos(track))
    grain=np.random.default_rng(210).normal(0,1.4,track.shape)
    image("meng_quay_cap.jpg",np.array([36,33,34])+(threads+glint+grain)[...,None])
    m=Geometry()
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(0,1,137))
    top=91+42*(1-np.cos(a))*.5+4*np.sin(a)**2
    y=top+(jaw_line(a)-top)*t
    face=positions(a,y)
    uv=face_uv(a,y)
    m.grid("Skin",face,uv,reverse=True)
    throat(m,study)
    ears(m,study)
    bound_hair(m)
    beard(m)
    export_mesh(MODELS/"meng_quay_registered_head.glb",m,{
        "Skin":([1,1,1],"materials/meng_registered_skin.jpg",.85,None),
        "Throat":([1,1,1],"materials/meng_quay_throat.jpg",.88,None),
        "Ear":([1,1,1],"materials/meng_quay_ear.jpg",.87,None),
        "Combed hair":([1,1,1],"materials/meng_quay_cap.jpg",.67,None),
        "Binding":([.087,.062,.048],"environment/grain_canvas.jpg",.90,None),
        "Bound rim":([.121,.087,.064],"environment/grain_canvas.jpg",.93,None),
        "Knot wrap":([.053,.065,.092],"environment/grain_canvas.jpg",.93,None),
        "Grey beard":([.080,.067,.059],None,.90,None),
        "Silver beard":([.17,.146,.123],None,.91,None),
    })
    express(study)

if __name__=="__main__":
    build()
