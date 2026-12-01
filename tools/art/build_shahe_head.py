"""Reconstruct Shahe's head from the registered frontal and profile studies."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
SCALE = .00064
TAU = 2*np.pi
# Scanline, front half-width, facial center, side of the face, back of the skull.
PROFILE = np.array([
    [9,26,957,957,1032],[18,70,907,907,1088],[33,96,875,875,1119],
    [54,116,852,852,1139],[76,130,833,833,1146],[104,139,819,819,1151],
    [136,143,805,805,1155],[159,144,798,798,1160],[175,142,798,802,1161],
    [191,140,806,812,1163],[211,140,798,818,1163],[237,136,780,822,1164],
    [263,132,768,825,1161],[279,129,771,827,1156],[286,128,796,828,1155],
    [303,126,788,822,1150],[315,121,797,817,1132],[327,118,803,817,1108],
    [344,108,813,817,1064],[363,95,803,810,1021],[381,79,799,803,962],
    [397,55,809,811,927],[410,25,829,829,903],[414,8,848,848,881],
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

def sculpt_hair(a,y,head):
    # Sweep the scalp itself. The sculpt and skin remain one surface at the hairline.
    hairline=np.interp(np.abs(a),[0,.40,.74,1.07,1.44,1.72,2.20,2.65,np.pi],
                       [66,66,73,103,140,167,285,328,341])+3*np.cos(8*a)
    t=np.clip((hairline-y)/np.maximum(1,hairline-9),0,1)
    up=normalized(head-[0,.126,-.018])
    sweep=24*a+31*t+2.4*np.sin(5*a+6*t)+1.6*np.cos(9*t-2*a)
    relief=(.0045+.00175*np.sin(sweep)+.00061*np.sin(sweep*2.3))*soften(t/.19)
    relief*=.67+.33*soften(np.abs(a)/1.24)
    return head+up*relief[:,:,None]

def hair_knot(mesh):
    # A wide, tied low knot with fine concentric strands, broken by the twist.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,91),np.linspace(.012,np.pi-.012,35))
    turn=a+.41*np.sin(t)
    waves=.0009*np.sin(21*turn+5*t)+.0006*np.cos(39*turn-3*t)
    p=np.stack(((.043+waves)*np.sin(t)*np.sin(a),
                .075+(.035+waves)*np.cos(t),
                -.105+(.034+waves)*np.sin(t)*np.cos(a)),-1)
    mesh.grid("Hair knot",p,np.stack([a/TAU+.5,t/np.pi],-1),reverse=True)

def neck(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,99),np.linspace(0,1,37))
    y=-.112+.172*t
    c=np.cos(a)
    neck_width=np.interp(t,[0,.24,.53,.75,1],[.069,.066,.055,.051,.069])
    front=np.interp(t,[0,.24,.53,.75,1],[.053,.048,.034,.034,.043])
    back=np.interp(t,[0,.24,.53,.75,1],[.055,.068,.080,.090,.095])
    x=neck_width*np.sin(a)
    z=np.where(c>0,front,back)*c
    tendon=.0035*np.exp(-((np.abs(a)-.59-(1-t)*.26)/.21)**2)*np.sin(np.pi*t)**2
    z+=tendon
    uv=np.stack([a/TAU+.5,1-t],-1)
    tint=.87+.13*soften((t+.10)/.76)+.05*c
    colors=np.repeat(tint[:,:,None],3,axis=2).reshape(-1,3)
    mesh.grid("Neck",np.stack((x,y,z),-1),uv,tint=colors)

def eyelids(study):
    for sign,side in [(-1,"left"),(1,"right")]:
        u,v=np.meshgrid(np.linspace(0,1,39),np.linspace(0,1,13))
        dx=sign*(23+58*u)
        arc=np.sin(np.pi*u)
        crease=192-7.5*arc-1.4*u
        open_y=crease+(v-.8)*3.1*arc
        shut_y=crease+(v-.44)*15.8*arc
        uv=np.stack([u,v],-1)
        # Upper eyelid pigment sampled immediately above the eyelashes.
        color=sample(study,336+dx,crease-5.2+3.2*v)
        image("shahe_"+side+"_blink.jpg",(color*.96)+(4*np.sin(np.pi*v))[...,None])
        m=Geometry()
        pose=Geometry()
        m.grid("Lid",patch(dx,open_y,.0012),uv,reverse=sign>0)
        pose.grid("Lid",patch(dx,shut_y,.0017),uv,reverse=sign>0)
        export_mesh(MODELS/("shahe_"+side+"_lid.glb"),m,{"Lid":([1,1,1],"materials/shahe_"+side+"_blink.jpg",.81,None)},poses={"Blink":pose})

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
    piece=img.crop((980,352,1021,403)).resize((128,128),Image.Resampling.LANCZOS)
    detail=np.array(piece,dtype=float)-np.array(piece.filter(ImageFilter.GaussianBlur(5)),dtype=float)
    image("shahe_throat.jpg",np.array([137,96,70])+detail*.66)
    mesh=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,181),np.linspace(9,414,147))
    head=sculpt_hair(a,y,points(a,y))
    uv=coords(a,y)
    mesh.grid("Face",head,uv,reverse=True)
    mesh.face("Face",head[0,:-1],[0,1,0],uv=uv[0,:-1])
    mesh.face("Face",head[-1,:-1],[0,-1,0],uv=uv[-1,:-1])
    neck(mesh)
    hair_knot(mesh)
    export_mesh(MODELS/"shahe_registered_head.glb",mesh,{
        "Face":([1,1,1],"materials/shahe_registered_face.jpg",.86,None),
        "Neck":([1,1,1],"materials/shahe_throat.jpg",.92,None),
        "Hair knot":([.20,.17,.15],"materials/combed_hair.jpg",.92,None),
    })
    eyelids(study)
    mouth()

if __name__=="__main__":
    build()
