"""Build the wooded headland behind the fishing inlet, in harbour world metres."""
from pathlib import Path
import numpy as np
from PIL import Image
from gltf_mesh import Geometry, export_mesh

ROOT=Path(__file__).resolve().parents[2]
EYE=np.array([11.8,.65])
FORWARD=np.array([-.723,.691])
RIGHT=np.array([-.691,-.723])
ROCK="Inlet slopes"
LEAF="Evergreen crowns"
rng=np.random.default_rng(62418)


def coast(s):
    return 61.+5.*np.sin(s*.093)+3.7*np.sin(s*.197)+.88*np.sin(s*.64)


def ground(s,d):
    # The sea-facing side has a steep rock toe and several intersecting gullies.
    inland=d-coast(s)
    tip=np.clip((35.-s)/17.,0,1)*np.clip((s+82.)/13.,0,1)
    crest=tip*(12.7+4.5*np.exp(-((s+27.)/14.)**2)+2.9*np.sin(s*.108+.65)
               +1.7*np.sin(s*.27)+.83*np.cos(s*.52))
    crest*=1.-.42*np.clip((s-7.)/17.,0,1)
    shoulder=np.clip((inland+.9)/11.,0,1)
    rear=np.clip((33.-inland)/18.,0,1)
    body=crest*np.sin(shoulder*np.pi*.50)**.76*np.sin(rear*np.pi*.50)**1.12
    gully=np.abs(np.sin(s*.33+.16*inland+np.sin(.28*inland)))
    beds=.44*np.sin(inland*1.12+np.sin(s*.37))+.30*np.cos(s*.95-inland*.21)
    return -1.32+body+tip*np.minimum(shoulder,rear)*(beds+1.7*gully**.66)


def xyz(s,y,d):
    return np.stack((EYE[0]+RIGHT[0]*s+FORWARD[0]*d,y,EYE[1]+RIGHT[1]*s+FORWARD[1]*d),axis=-1)


# Trace the treeline and pale rock faces in the harbour's clean colour study.
SOURCE=ROOT/"assets/models/environment/harbor_capes.jpg"
SURVEY=np.asarray(Image.open(SOURCE).convert("RGB"))
H,W=SURVEY.shape[:2]
GUIDE=np.array([(0,144),(90,162),(161,207),(248,246),(289,265),(353,248),(416,238),
                (493,221),(532,210),(583,212),(642,229),(680,259),(724,293),(772,321),
                (826,342),(888,389),(923,426)])


def survey_uv(s,y,peak):
    tx=np.clip((s+83.)/119.,0,1)*810.+27.
    sky=np.interp(tx,*GUIDE.T)+8.
    toe=439.-.009*tx
    ty=toe+(sky-toe)*np.clip((y+.3)/(peak+.3),0,1)
    return np.stack((tx/W,ty/H),axis=-1)


def terrain(mesh):
    s,offset=np.meshgrid(np.linspace(-83,36,290),np.linspace(-2,34,90))
    d=coast(s)+offset
    y=ground(s,d)
    peaks=np.maximum(1.,y.max(axis=0,keepdims=True))
    grid=xyz(s,y,d)
    mesh.grid(ROCK,grid,survey_uv(s,y,peaks))



def crowns(mesh):
    # Contiguous clusters with uneven sunlit crowns and shaded skirts. Steep cliffs stay exposed.
    angles=np.arange(10)*2*np.pi/9
    for _ in range(1450):
        s=rng.uniform(-80,32);d=coast(s)+rng.uniform(.7,29)
        y=ground(s,d)
        if y<.63:continue
        slope=np.hypot(ground(s+.3,d)-ground(s-.3,d),ground(s,d+.3)-ground(s,d-.3))/.6
        if slope>1.02 or (slope>.72 and rng.random()<.8):continue
        spread=rng.uniform(.58,1.52)
        for j in range(rng.integers(2,5)):
            a=s+rng.normal(0,.72)*spread;b=d+rng.normal(0,.51)*spread
            anchor=ground(a,b)
            if anchor<.45:continue
            h=spread*rng.uniform(.57,1.12)
            rad=spread*rng.uniform(.55,.97)
            ring=angles+rng.uniform(0,6.28)
            w=rng.uniform(.82,1.2,10);w[-1]=w[0]
            k=rng.uniform(.82,1.31)
            pts=[];tints=[]
            peak=max(1.,ground(a,coast(a)+13.))
            uv=survey_uv(a,anchor,peak)
            sampled=SURVEY[int(uv[1]*H),int(uv[0]*W)]/255.
            shade=(.72*sampled+.28*np.array([.26,.40,.19]))*rng.uniform(.90,1.1)
            sun=rng.uniform(.84,1.16)
            for radius,height,light in [(.43,-.28,.48),(1.0,.20,.70),(.79,.69,.95),(.39,.94,1.11),(.035,1.,1.19)]:
                ss=a+np.cos(ring)*rad*w*radius;dd=b+np.sin(ring)*rad*k*w*radius
                yy=anchor+h*(height+.065*np.sin(3*ring+j)*radius)
                pts.append(xyz(ss,yy,dd))
                side=.97+.13*np.cos(ring+.6)*radius
                tints.append(shade[None,:]*(light*side[:,None])*[sun,1.,.96])
            pts=np.asarray(pts)
            mesh.grid(LEAF,pts,pts[:,:,[0,2]],tint=np.array(tints).reshape(-1,3))


if __name__=="__main__":
    mesh=Geometry();terrain(mesh);crowns(mesh)
    export_mesh(ROOT/"assets/models/harbor_inlet_cape.glb",mesh,{
        ROCK:([1.,1.,1.],"environment/harbor_capes.jpg",.91,None),
        LEAF:([.87,.93,.84],None,.98,None)})
