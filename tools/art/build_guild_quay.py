"""Build the sheltered plank quay in the same coordinates as the guild's stone arcades."""
import numpy as np
from PIL import Image, ImageFilter

from build_guild_warehouse import MODELS, trim_portico
from gltf_mesh import Geometry, export_mesh, normalized

WATERLINE = -.70
EDGE = 2.64
# Along-quay coordinates of the four bollards carrying the dock-side cleats.
TIES = [-2.97,-.66,1.33,3.45]
MATERIALS = {
    "Salt-grey deck": ([.59,.491,.381],"environment/yumen_trestle_elm.jpg",.93,None),
    "Wet end grain": ([.31,.285,.224],"environment/yumen_trestle_elm.jpg",.74,None),
    "Cross bracing": ([.41,.33,.249],"environment/grain_elm.jpg",.91,None),
    "Wet pile": ([.26,.228,.163],"environment/grain_elm.jpg",.79,None),
    "Water mark": ([.148,.173,.112],"environment/grain_elm.jpg",.89,None),
    "Iron straps": ([.213,.179,.143],"materials/tooling.png",.68,None),
    "Hemp turns": ([.54,.421,.279],"environment/grain_burlap.jpg",.98,None),
    "Limpet shells": ([.38,.337,.242],None,.82,None),
}

def sail_canvas():
    art = Image.open(MODELS.parent/"expedition/market_port.jpg").convert("RGB")
    swatch = art.crop((1008,111,1034,126)).resize((512,640),Image.Resampling.LANCZOS)
    dye = np.asarray(swatch,dtype=float)-np.asarray(swatch.filter(ImageFilter.GaussianBlur(25)),dtype=float)
    v,u = np.indices((640,512))
    yarn = np.cos(u*np.pi/2+.21*np.sin(v*np.pi/4))+np.cos(v*np.pi/2+.23*np.sin(u*np.pi/4))
    salt = 4.3*np.cos(.017*u+.40*np.sin(.029*v))+2.4*np.sin(.021*v+.017*u)
    foot = 11*np.exp(-((v-20)/101)**2)*(.71+.29*np.sin(.011*u)**2)
    canvas = np.array([182,164,135])+.69*dye+(2.2*yarn+salt-foot)[...,None]
    Image.fromarray(np.uint8(np.clip(canvas,0,255))).save(MODELS/"environment/guild_berth_canvas.jpg",quality=94)


def point(along,y,seaward):
    return np.array([along,y,-seaward])


def strut(mesh,a,b,radius):
    axis = normalized(b-a)
    direction = normalized(np.cross(axis,[1,0,0]))*radius
    other = np.cross(axis,direction)
    corners = np.array([[p-direction-other,p+direction-other,p+direction+other,p-direction+other] for p in [a,b]])
    length = np.linalg.norm(b-a)
    for i in range(4):
        j = (i+1)%4
        side = corners[[0,0,1,1],[i,j,j,i]]
        mesh.face("Cross bracing",side,side.mean(0)-(a+b)/2,
                  uv=[[0,0],[0,.73],[length*.94,.73],[length*.94,0]])
    mesh.face("Cross bracing",corners[0],-axis)
    mesh.face("Cross bracing",corners[-1],axis)


def plank(mesh,u,width,j,rng):
    across,t = np.meshgrid(np.linspace(-1,1,7),np.linspace(0,1,12))
    shore = .953 + rng.uniform(-.017,.017)
    shore_end = EDGE + rng.uniform(-.032,.021)
    v = shore+(shore_end-shore)*t
    drift = .0033*np.sin(6.9*t+j*.73)+.0017*np.cos(14*t+j)
    x = u+across*(width/2-.002)+drift
    rise = rng.uniform(-.005,.009)+.007*np.sin(t*np.pi)*np.cos(j*2.7)
    rise += .0025*np.cos(across*2.3)-.004*abs(across)**5
    y = .008+rise+.0018*np.cos(8*t+3*across+j)
    top = np.stack([x,y,-v],-1)
    offset = rng.uniform(-2.,2.)
    tex = np.stack([v*.98+offset,across*.33+offset*.62],-1)
    tone = rng.uniform(.69,1.02)
    # Salt bleaching varies along a board and darkens at the exposed end.
    tint = tone*(.93+.07*np.sin(np.pi*t)-.205*t**13)
    mesh.grid("Salt-grey deck",top,tex,tint=tint.reshape(-1,1))
    lower = top-[0,.100,0]
    for edge,below,uv in [(top[:,0],lower[:,0],tex[:,0]),(top[:,-1],lower[:,-1],tex[:,-1]),
                          (top[0],lower[0],tex[0]),(top[-1],lower[-1],tex[-1])]:
        mesh.grid("Wet end grain",np.array([edge,below]),np.array([uv,uv+[0,.25]]),tint=tone)
    for s in [-1,1]:
        for v in [1.17,2.39]:
            if (j*7+s)%13>1:
                nail = (u+s*width*.23,float(y.mean())-.002,-v)
                mesh.box("Iron straps",nail,(.015,.013,.017),.002,tint=rng.uniform(.62,.96))


def pile(mesh,u,v,height,rng,cleat=False):
    a = np.linspace(0,2*np.pi,26)
    stages = [-1.75,-1.29,-.90,-.77,-.69,-.60,-.46,-.24,-.08,height-.022,height]
    root = rng.uniform(0,2*np.pi)
    radius = .158 if cleat else rng.uniform(.094,.132)
    rings = []
    for y in stages:
        knots = 1+.045*np.sin(5*a+root)+.024*np.cos(9*a-2*y)
        rim = radius*knots*(.94+.072*np.clip((y+.8)/1.2,0,1))
        if y == height:
            rim *= .89
        rings.append(np.stack([u+rim*np.sin(a)+.011*(y-height),np.full_like(a,y),
                               -v+rim*np.cos(a)-.015*(y-height)],-1))
    rings = np.array(rings)
    uv = np.stack(np.meshgrid(a/np.pi, np.asarray(stages)*.88),-1)
    mesh.grid("Wet pile",rings[:4],uv[:4])
    mesh.grid("Water mark",rings[3:7],uv[3:7],tint=rng.uniform(.79,1.02))
    mesh.grid("Cross bracing",rings[6:],uv[6:],tint=rng.uniform(.64,.91))
    mesh.face("Wet end grain",rings[-1,:-1],[0,1,0])
    if cleat:
        for offset in [.073,.102]:
            wrap = rings[-1]-[0,offset,0]
            mesh.tube("Hemp turns",wrap,.010,7)
        mesh.tube("Iron straps",rings[-3]+[0,.018,0],.012,7)
    # Intertidal marks and small shells sit just above and below the mean water.
    for _ in range(rng.integers(13,24)):
        angle = rng.uniform(0,2*np.pi)
        y = WATERLINE+rng.uniform(-.13,.084)
        out = np.array([np.sin(angle),0.,np.cos(angle)])
        side = np.array([np.cos(angle),0.,-np.sin(angle)])
        center = point(u+.011*(y-height),y,v+.015*(y-height))+out*radius*.979
        angles = np.linspace(0,2*np.pi,7)
        rim = (side*np.cos(angles[:,None])+[0,1,0]*np.sin(angles[:,None]))*rng.uniform(.004,.011)
        shape = np.stack([center+rim,center+rim*.58+.006*out,center+rim*.29+.007*out])
        mesh.grid("Limpet shells",shape,shape[:,:,[0,1]],tint=rng.uniform(.65,1.))


def quay():
    rng = np.random.default_rng(727)
    mesh = Geometry()
    u = -15.79
    i = 0
    while u < 4.60:
        span = rng.uniform(.174,.283)
        plank(mesh,u+span/2,span-.006,i,rng)
        u += span
        i += 1
    for v in [1.20,2.40]:
        mesh.box("Cross bracing",point(-5.58,-.202,v),(20.43,.195,.141),.012)
    mesh.box("Wet end grain",point(-5.57,-.089,EDGE-.016),(20.44,.137,.086),.009)
    for u in np.arange(-15.15,4.38,1.61):
        mesh.box("Cross bracing",point(u,-.156,1.81),(.156,.161,1.60),.014)
        pile(mesh,u,1.23,-.021,rng)
        if all(abs(u-tie)>.27 for tie in TIES):
            pile(mesh,u,2.49,rng.uniform(.14,.24),rng)
        strut(mesh,point(u,-.28,1.23),point(u,-.97,2.44),.041)
    for u in TIES:
        pile(mesh,u,2.52,.32,rng,cleat=True)
    return mesh


def retired_quay(material,along,y,seaward):
    if material in {"Elm joinery","Trestle elm"}:
        return seaward>.905


if __name__ == "__main__":
    sail_canvas()
    export_mesh(MODELS/"guild_quay_deck.glb",quay(),MATERIALS,metallic={"Iron straps":.35})
    trim_portico(MODELS/"guild_portico.glb",retired_quay)
