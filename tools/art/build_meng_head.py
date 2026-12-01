"""Sculpt Meng Yi from his front and profile drawings in the guild costume sheet."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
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
        support=.051+.0012*np.sin(a)
        ridge=.0175*np.sin(np.pi*t)**1.24
        x=side*(support+(ridge-.0045*np.exp(-((t-.39)/.15)**2))*(1+.12*np.sin(a)))
        u=.5+.46*t*np.sin(a)
        v=.5-.46*t*np.cos(a)
        mesh.grid("Ear",np.stack([x,y,z],-1),np.stack([u,v],-1),reverse=side<0)
    y,x=np.meshgrid(np.linspace(129,169,154),np.linspace(1591,1628,125),indexing="ij")
    image("meng_quay_ear.jpg",sample(study,x,y))

def bound_hair(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,158),np.linspace(0,1,65))
    edge=85+44*(1-np.cos(a))*.5+3*np.sin(a)**2
    y=edge+(34-edge)*t
    cap=positions(a,y)
    dome=soften((t-.79)/.21)
    cap[:,:,0]*=1-.12*dome
    cap[:,:,2]=-.016+(cap[:,:,2]+.016)*(1-.11*dome)
    cap[:,:,1]+=.004*dome
    shell=normalized(cap-[0,.178,-.010])
    rib=np.sin(a*47+1.8*t)*np.sin(np.pi*t)**.6
    cap+=shell*(.0048+.0010*rib)[:,:,None]
    mesh.grid("Cap",cap,np.stack([a/TAU*2,t],-1))
    mesh.tube("Bound rim",cap[0],.0028,9)
    mesh.tube("Cap",cap[2],.0017,7)
    # Hair bun tied at the crown. The band spirals up a compact, tilted knot.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,83),np.linspace(0,1,33))
    width=np.interp(t,[0,.14,.36,.57,.80,.93,1],[.026,.031,.023,.031,.030,.022,.004])
    y=.246+.044*t+.006*np.cos(a)*np.sin(np.pi*t)
    z=-.030-.018*t+width*np.cos(a)
    x=width*np.sin(a)
    p=np.stack([x,y,z],-1)
    mesh.grid("Cap",p,np.stack([a/TAU+.5,t],-1))
    for row in [4,9,13]:
        mesh.tube("Bound rim",p[row],.0020,8)
    mesh.face("Cap",cap[-1,:-1],[0,1,0])

def throat(mesh):
    # Extend the throat into the reverse collar and overlap the jaw when he looks down.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,91),np.linspace(0,1,43))
    c=np.cos(a)
    crest=.075+.048*(1-c)*.5
    y=-.112+(crest+.112)*t
    w=np.interp(t,[0,.18,.40,.65,1],[.062,.057,.048,.046,.052])
    f=np.interp(t,[0,.18,.40,.65,1],[.055,.046,.039,.038,.042])
    b=np.interp(t,[0,.18,.40,.65,1],[.059,.064,.069,.074,.079])
    x=w*np.sin(a)
    z=np.where(c>0,f,b)*c
    z+=.003*np.exp(-((np.abs(a)-.72)/.17)**2)*np.sin(np.pi*t)**2
    shadow=.29*np.exp(-((t-.80)/.28)**2)*np.maximum(c,0)**1.18
    colors=.94+.058*np.sin(t*np.pi*.65)+.060*c-shadow+.044*np.sin(5*a+t*.8)
    mesh.grid("Throat",np.stack([x,y,z],-1),np.stack([a/TAU+.5,t],-1),
              tint=np.broadcast_to(colors[...,None],(*colors.shape,3)).reshape(-1,3))

def beard(mesh):
    rng=np.random.default_rng(79)
    for i in range(65):
        x=rng.uniform(-.020,.020)
        h=.066-.22*abs(x)+rng.uniform(-.005,.005)
        depth=patch(x/SCALE,125+(.142-h)/SCALE,.0011)[2]+rng.uniform(0,.0023)
        length=.010+.015*(1-abs(x)/.021)+rng.uniform(0,.009)
        path=[(x,h,depth),(x*.83,h-length*.43,depth+.0028),
              (x*.54,h-length,depth-.0018)]
        mesh.tube("Silver beard" if i%5==0 else "Grey beard",path,[.00038,.00031,.00009],5)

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
    patch=source.crop((1560,190,1587,213)).resize((180,144),Image.Resampling.LANCZOS)
    p=np.array(patch,dtype=float)-np.array(patch.filter(ImageFilter.GaussianBlur(6)),dtype=float)
    u,v=np.meshgrid(np.linspace(-np.pi,np.pi,p.shape[1]),np.linspace(0,1,p.shape[0]))
    front=np.maximum(0,np.cos(u))
    shade=1-.19*np.exp(-((v-.99)/.25)**2)*front-.11*np.sin(u)**4
    tendon=.055*np.exp(-((np.abs(u)-.59-v*.13)/.21)**2)*np.sin(np.pi*v)**1.4
    pigment=np.array([139,98,75])*(shade+tendon)[...,None]+.66*p
    image("meng_quay_throat.jpg",pigment)
    weave=source.crop((1114,47,1210,81)).resize((224,256),Image.Resampling.LANCZOS)
    pigment=np.array(weave,dtype=float)
    local=np.array(weave.filter(ImageFilter.GaussianBlur(7)),dtype=float)
    yy,xx=np.mgrid[:pigment.shape[0],:pigment.shape[1]]
    threads=np.cos(xx*2.2+np.cos(yy*.055))*1.3
    image("meng_quay_cap.jpg",np.array([54,52,53])+.73*(pigment-local)
          +.24*(local-local.mean(axis=(0,1)))+threads[...,None])
    m=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(34,216,137))
    face=positions(a,y)
    uv=face_uv(a,y)
    m.grid("Skin",face,uv,reverse=True)
    m.face("Skin",face[-1,:-1],[0,-1,0],uv=uv[-1,:-1])
    throat(m)
    ears(m,study)
    bound_hair(m)
    beard(m)
    export_mesh(MODELS/"meng_quay_registered_head.glb",m,{
        "Skin":([1,1,1],"materials/meng_registered_skin.jpg",.85,None),
        "Throat":([1,1,1],"materials/meng_quay_throat.jpg",.88,None),
        "Ear":([1,1,1],"materials/meng_quay_ear.jpg",.87,None),
        "Cap":([1,1,1],"materials/meng_quay_cap.jpg",.94,None),
        "Bound rim":([.075,.059,.055],"environment/grain_canvas.jpg",.94,None),
        "Grey beard":([.080,.067,.059],None,.90,None),
        "Silver beard":([.17,.146,.123],None,.91,None),
    })
    express(study)

if __name__=="__main__":
    build()
