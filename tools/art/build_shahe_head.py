"""Reconstruct Shahe's head from the registered frontal and profile studies."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from gltf_mesh import Geometry, export_mesh, normalized
from witness_eyes import EYES, EYE_MATERIAL, Eye, build_globes, build_lids, cut_face

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
SCALE = .00064
TAU = 2*np.pi
APERTURES = {
    -1: Eye(26.1, 77.8, 197.0, 193.3, 10.1, 7.1, .565),
     1: Eye(26.2, 81.5, 196.9, 192.7, 10.1, 7.1, .547),
}
# Scanline, front half-width, facial center, side of the face, back of the skull.
PROFILE = np.array([
    [9,12,978,978,1019],[18,60,907,907,1088],[33,96,875,875,1119],
    [54,116,852,852,1139],[76,130,833,833,1146],[104,139,819,819,1151],
    [136,143,805,805,1155],[159,144,798,798,1160],[175,142,798,802,1161],
    [191,140,806,812,1163],[211,140,798,818,1163],[237,136,780,822,1164],
    [263,132,768,825,1161],[279,129,771,827,1156],[286,128,796,828,1155],
    [303,126,788,822,1150],[315,121,797,817,1132],[327,118,803,817,1108],
    [344,110,813,817,1064],[363,101,803,810,1021],[381,87,799,805,962],
    [397,63,809,813,927],[410,29,829,830,903],[414,8,848,848,881],
], dtype=float)

def spline(values,y):
    rows=PROFILE[:,0]
    k=np.clip(np.searchsorted(rows,y)-1,0,len(rows)-2)
    step=rows[k+1]-rows[k]
    t=np.clip((y-rows[k])/step,0,1)
    tangent=np.gradient(values,rows)
    return ((1+2*t)*(1-t)**2*values[k]+t*(1-t)**2*step*tangent[k]
            +t*t*(3-2*t)*values[k+1]+t*t*(t-1)*step*tangent[k+1])

def soften(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def sections(a,y):
    _,spread,profile,cheek,skull=PROFILE.T
    width=spline(spread,y)
    x=width*np.sin(a)
    tip=spline(profile,y)
    minimum=spline(cheek,y)
    maximum=spline(skull,y)
    c=np.cos(a)
    front=np.maximum(0,c)
    rear=np.maximum(0,-c)
    mid=minimum+.58*(maximum-minimum)
    side=mid-(mid-minimum)*front**.73+(maximum-mid)*rear**.85
    # The nose has its own bridge and alae. At the cheek, the section uses
    # the smooth facial profile so the tip does not pull a crease across the face.
    nose_band=np.interp(y,[170,207,239,264,282,296],[25,19,18,20,21,27])
    width_at_feature=np.where(y<296,nose_band,49.)
    side-=(minimum-tip)*np.exp(-(x/width_at_feature)**2)*front**1.4
    side-=7.0*np.exp(-((np.abs(x)-23)/10)**2-((y-272)/12)**2)*front**2
    side+=4.5*np.exp(-((np.abs(x)-17)/6)**2-((y-283)/5.2)**2)*front**2
    eye=np.exp(-((np.abs(x)-54)/28)**2-((y-193)/15)**2)
    bone=np.exp(-((np.abs(x)-77)/28)**2-((y-231)/23)**2)
    side+=(9.8*eye-9.2*bone)*front**.58
    ear=((side-1015)/27)**2+((y-222)/44)**2
    x+=np.sign(x)*(13*np.exp(-((np.sqrt(ear)-.71)/.26)**2)+3*np.exp(-ear*2))*np.abs(np.sin(a))**2
    return x,side

def points(a,y):
    x,z=sections(a,y)
    return np.stack((x*SCALE,(414-y)*SCALE,(965-z)*SCALE),-1)

def coords(a,y):
    return np.stack(((a+np.pi)/TAU,(y-9)/405),-1)

def patch(x,y,z_offset):
    a=np.arcsin(np.clip(x/spline(PROFILE[:,1],y),-.94,.94))
    p=points(a,y)
    p[...,2]+=z_offset
    return p

def sample(study,x,y):
    x=np.clip(x,0,study.shape[1]-1.01);y=np.clip(y,0,study.shape[0]-1.01)
    ix=x.astype(int);iy=y.astype(int)
    u=(x-ix)[...,None];v=(y-iy)[...,None]
    return (1-v)*((1-u)*study[iy,ix]+u*study[iy,ix+1])+v*((1-u)*study[iy+1,ix]+u*study[iy+1,ix+1])

def image(path,colors):
    Image.fromarray(np.clip(np.round(colors),0,255).astype(np.uint8)).save(MODELS/"materials"/path,quality=95)

def skin_texture(study):
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,1024),np.linspace(9,414,768))
    x,px=sections(a,y)
    f=sample(study,336+.97*x,y)
    front_edge=spline(PROFILE[:,2],y)
    back_edge=spline(PROFILE[:,4],y)
    s=sample(study,np.clip(px,front_edge+4,back_edge-7),y)
    # Align the junction behind the eye before the frontal painting reaches its sideburn.
    temple=soften((y-58)/45)*(1-soften((y-240)/76))
    start=.72-.19*temple
    width=.71-.27*temple
    transition=soften((np.abs(a)-start)/width)
    c=f*(1-transition[...,None])+s*transition[...,None]
    rear=soften((np.abs(a)-2.00)/.76)*soften((357-y)/28)
    hair=sample(study,1083+26*np.sin(2.8*a+.007*y),np.clip(80+y*.52,71,306))
    # Matte pixels along the crown are studio backdrop rather than gray pigment.
    neutral=soften((14-np.ptp(c,axis=-1))/9)
    gray=soften((c.mean(axis=-1)-47)/34)
    matte=neutral*gray*(1-soften((y-42)/38))
    crown=1-soften((y-14)/26)
    rear=np.maximum(rear,np.maximum(crown,matte))
    image("shahe_registered_face.jpg",c*(1-rear[...,None])+hair*rear[...,None])

def hairline(a):
    edge=np.interp(np.abs(a),[0,.40,.74,1.07,1.42,1.64,1.81,2.12,2.52,np.pi],
                   [60,62,72,101,132,149,163,301,335,344])
    return edge+3.3*np.cos(11*a)+2*np.sin(17*a)

def strand_flow(a,t):
    return 18*a+5*t+2.4*np.sin(2*a+7*t)+.55*np.sin(7*a-8*t)

def swept_hair(mesh, study):
    # The waves run from the broken hairline to the crown and gather behind the ear.
    # Apply the same flow to the shell and to the finer fibers in its texture.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,241),np.linspace(0,1,83))
    edge=hairline(a)
    y=edge+(9-edge)*t
    skull=points(a,y)
    outward=normalized(skull-[0,.116,-.020])
    flow=strand_flow(a,t)
    wave=(.5+.5*np.sin(flow))**2
    raised=(.0041+.0048*wave+.0010*np.cos(3*flow))*soften(t/.13)
    raised*=.25+.75*soften((1-t)/.18)
    shell=skull+outward*(raised-.00065)[...,None]
    shell[:,:,1]+=.007*soften(t/.47)
    uv=np.stack([a/TAU+.5,t],-1)
    mesh.grid("Swept hair",shell,uv)
    mesh.face("Swept hair",shell[-1,:-1],[0,1,0],uv=uv[-1,:-1])
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,1232),np.linspace(0,1,650))
    edge=hairline(a)
    y=edge+(9-edge)*t
    x,z=sections(a,y)
    front=sample(study,336+.95*x,np.maximum(y-11,23))
    profile=sample(study,np.clip(z,907,1126),np.maximum(y-18,32))
    tone=soften((np.abs(a)-.52)/.78)[...,None]
    painted=front*(1-tone)+profile*tone
    # The source has a gray background and skin at the hairline. Limit those
    # samples to the palette of the painted locks before blending in smaller strands.
    painted=np.clip(painted.mean(axis=-1),12,54)
    flow=strand_flow(a,t)
    fiber=3.5*np.cos(flow)+3.2*np.sin(6*flow+.73*np.cos(10*a))+1.7*np.sin(12*flow)
    glint=4.2*np.exp(-((t-.40-.10*np.cos(4*a))/.13)**2)*(.5+.5*np.cos(flow))
    value=(painted-27)*.64+fiber+glint
    image("shahe_swept_hair.jpg",np.array([32,27,25])+value[...,None])

def hair_knot(mesh):
    # A wide, tied low knot with fine concentric strands, broken by the twist.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,91),np.linspace(.012,np.pi-.012,35))
    turn=a+.34*np.sin(2*t)
    waves=.0020*np.sin(9*turn+4*t)+.00065*np.cos(24*turn-3*t)
    p=np.stack(((.043+waves)*np.sin(t)*np.sin(a),
                .078+(.032+waves)*np.cos(t),
                -.107+(.029+waves)*np.sin(t)*np.cos(a)+.009*np.cos(t)),-1)
    mesh.grid("Swept hair",p,np.stack([a/TAU+.5,t/np.pi],-1),reverse=True)

def neck(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,99),np.linspace(0,1,37))
    y=-.134+.194*t
    c=np.cos(a)
    neck_width=np.interp(t,[0,.24,.53,.75,1],[.030,.039,.053,.051,.069])
    front=np.interp(t,[0,.24,.53,.75,1],[.022,.027,.034,.034,.043])
    back=np.interp(t,[0,.24,.53,.75,1],[.043,.056,.080,.090,.095])
    x=neck_width*np.sin(a)
    z=np.where(c>0,front,back)*c
    tendon=.0035*np.exp(-((np.abs(a)-.59-(1-t)*.26)/.21)**2)*np.sin(np.pi*t)**2
    z+=tendon
    uv=np.stack([a/TAU+.5,1-t],-1)
    shadow=np.exp(-((t-.83)/.14)**2)*np.maximum(c,0)**2
    tint=.83+.14*soften((t+.10)/.76)+.05*c-.13*shadow
    colors=np.repeat(tint[:,:,None],3,axis=2).reshape(-1,3)
    mesh.grid("Neck",np.stack((x,y,z),-1),uv,tint=colors)

def beard(mesh):
    # Grow the short fibres only where the registered reference has facial hair.
    paint=np.array(Image.open(MODELS/"materials/shahe_registered_face.jpg"),dtype=float)
    rng=np.random.default_rng(73)
    a=rng.uniform(-1.42,1.42,1550)
    y=rng.uniform(291,410,len(a))
    uv=coords(a,y)
    rgb=sample(paint,uv[:,0]*(paint.shape[1]-1),uv[:,1]*(paint.shape[0]-1))
    value=rgb@np.array([.2126,.7152,.0722])
    x,_=sections(a,y)
    mouth=(y>303)&(y<330)&(abs(x)<48)
    accepted=(value<66)&~mouth
    for angle,row in zip(a[accepted],y[accepted]):
        base=points(angle,row)
        normal=normalized(np.cross(points(angle+.008,row)-base,points(angle,row-.8)-base))
        length=rng.uniform(.0020,.0052)*(1+.18*abs(np.sin(angle)))
        sideways=rng.uniform(-.16,.16)*length
        shape=np.array([base,base+normal*length*.42+[sideways,-length*.30,0],
                        base+normal*length*.73+[sideways*2,-length*.85,0]])
        mesh.tube("Beard",shape,[.00028,.00021,.000081],4)

def mouth():
    u,v=np.meshgrid(np.linspace(-1,1,37),np.linspace(0,1,13))
    center=315.5+.9*u*u
    opening=(1-u*u)**1.35
    shape=np.stack([(u+1)/2,v],-1)
    m=Geometry()
    pose=Geometry()
    m.grid("Mouth",patch(48*u,center+.27*v*opening,.0012),shape,reverse=True)
    pose.grid("Mouth",patch(48*u,center+(v-.04)*8.7*opening,.0014),shape,reverse=True)
    export_mesh(MODELS/"shahe_mouth.glb",m,{"Mouth":([.066,.024,.020],None,.89,None)},poses={"Speak":pose})

def build():
    img=Image.open(ROOT/"docs/art/shahe-turnaround.jpg").convert("RGB")
    study=np.asarray(img,dtype=float)
    skin_texture(study)
    # Sample the shaded neck below the ear and retain the fine-grained cloth-adjacent skin.
    piece=img.crop((309,418,373,467)).resize((128,128),Image.Resampling.LANCZOS)
    detail=np.array(piece,dtype=float)-np.array(piece.filter(ImageFilter.GaussianBlur(5)),dtype=float)
    image("shahe_throat.jpg",np.array([139,98,75])+detail*.70)
    mesh=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(9,414,147))
    head=points(a,y)
    uv=coords(a,y)
    cut_face(mesh,"Face",head,uv,a,y,head[:,:,0]/SCALE,APERTURES)
    build_globes(mesh,patch,APERTURES,SCALE)
    mesh.face("Face",head[0,:-1],[0,1,0],uv=uv[0,:-1])
    mesh.face("Face",head[-1,:-1],[0,-1,0],uv=uv[-1,:-1])
    neck(mesh)
    swept_hair(mesh,study)
    hair_knot(mesh)
    beard(mesh)
    export_mesh(MODELS/"shahe_registered_head.glb",mesh,{
        "Face":([1,1,1],"materials/shahe_registered_face.jpg",.86,None),
        EYES:EYE_MATERIAL,
        "Neck":([1,1,1],"materials/shahe_throat.jpg",.92,None),
        "Swept hair":([1,1,1],"materials/shahe_swept_hair.jpg",.67,None),
        "Beard":([.034,.019,.014],None,.85,None),
    })
    build_lids(study,336,.97,patch,APERTURES,MODELS,"shahe","shahe",sample,image)
    mouth()

if __name__=="__main__":
    build()
