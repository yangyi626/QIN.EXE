"""Model Meng Yi's quay armor from the front and profile costume study."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from build_harbor_navigator import array, load_glb
from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TAU = 2*np.pi
MATERIALS = {
    "Indigo": ([.088,.12,.19],"environment/grain_robe.jpg",.92,None),
    "Sleeve wool": ([.96,.97,1.],"materials/meng_guild_sleeve.jpg",.94,None),
    "Wrapping": ([.42,.32,.25],"environment/grain_robe.jpg",.96,None),
    "Facing": ([.78,.79,.86],"materials/meng_guild_sleeve.jpg",.95,None),
    "Inner binding": ([.27,.225,.183],"environment/grain_canvas.jpg",.96,None),
    "Iron": ([.90,.87,.85],"materials/meng_guild_iron.jpg",.66,None),
    "Leather": ([.26,.185,.119],"materials/tooling.png",.91,None),
    "Rivets": ([.37,.24,.127],"materials/tooling.png",.63,None),
    "Lacing": ([.32,.22,.143],"environment/grain_robe.jpg",.92,None),
    "Iron rim": ([.235,.176,.14],"materials/tooling.png",.73,None),
    "Sash": ([.35,.16,.115],"environment/grain_canvas.jpg",.94,None),
}
METAL = {"Iron":.37,"Iron rim":.26,"Rivets":.42}

def torso(a,y,offset=0):
    levels=[1.0,1.10,1.24,1.34,1.41,1.465,1.51,1.53]
    width=np.interp(y,levels,[.163,.171,.185,.196,.201,.173,.100,.064])
    depth=np.interp(y,levels,[.111,.129,.147,.152,.136,.117,.082,.067])
    return np.stack(((width+offset)*np.sin(a),y,(depth+offset)*np.cos(a)),-1)

def rivet(mesh,at,out,r):
    # A flattening dome, with the edge sitting on the plate.
    n=normalized(out)
    x=normalized(np.cross([0,1,0],n))
    z=np.cross(n,x)
    a,b=np.meshgrid(np.linspace(0,TAU,10),np.linspace(0,np.pi/2,5))
    p=np.asarray(at)+.66*r*np.cos(b[:,:,None])*n+r*np.sin(b[:,:,None])*(
        np.cos(a[:,:,None])*x+np.sin(a[:,:,None])*z)
    mesh.grid("Rivets",p,np.stack([a/TAU,b*2/np.pi],-1),reverse=True)

def plate(mesh,points,uv,outer,tint,fasteners):
    # The visible face, leather underside, and four closed sides move together.
    inward=points-outer*.0045
    normal=np.cross(points[0,1]-points[0,0],points[1,0]-points[0,0])
    reverse=np.dot(normal,outer[0,0])<0
    mesh.grid("Iron",points,uv,tint=tint,reverse=reverse)
    mesh.grid("Leather",inward,uv,reverse=not reverse)
    for outside,inside in [(points[0],inward[0]),(points[-1],inward[-1]),
                           (points[:,0],inward[:,0]),(points[:,-1],inward[:,-1])]:
        p=np.stack([outside,inside])
        u,v=np.meshgrid(np.linspace(0,1,len(outside)),[0,1])
        mesh.grid("Iron rim",p,np.stack([u,v],-1))
    for k,j in fasteners:
        rivet(mesh,points[k,j],outer[k,j],.0026)

def lace_plate(mesh, points, outer):
    # The two cords are fed into the upper holes and into the plate underneath.
    for column in (2,points.shape[1]-3):
        path=points[2:5,column]+outer[2:5,column]*np.array([.001,.0054,.001])[:,None]
        mesh.tube("Lacing",path,[.00132,.00145,.00121],7)
    path=points[1,1:-1]+outer[1,1:-1]*.0027
    mesh.tube("Lacing",path,.00125,7)

def border(mesh, points, outer):
    strip=points+outer*.0013
    for edge in [strip[0],strip[-1],strip[:,0],strip[:,-1]]:
        mesh.tube("Iron rim",edge,.00093,6)

def jacket():
    m=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,83),np.linspace(1.,1.53,41))
    p=torso(a,y)
    creases=.005*(np.sin(12*a+9*y)+.5*np.cos(18*a-8*y))
    p+=np.stack([np.sin(a)*creases,np.zeros_like(a),np.cos(a)*creases],-1)*np.clip((1.53-y)*2.6,0,.8)[:,:,None]
    opening=.067*np.maximum(np.cos(a),0)**4*np.clip((y-1.424)/.106,0,1)**1.5
    p[:,:,1]-=opening
    m.grid("Indigo",p,np.stack([a/TAU*2,y*1.9],-1))
    for s in (-1,1):
        t,u=np.meshgrid(np.linspace(0,1,24),np.linspace(-1,1,7),indexing="ij")
        y=1.528-.213*t
        a=s*(.76-1.25*t)+u*.112
        facing=torso(a,y,.006)
        facing[:,:,1]-=.58*opening.max()*np.maximum(np.cos(a),0)**3*(1-t)**2
        m.grid("Facing",facing,np.stack([u*.21,t],-1),reverse=s>0)
        inner=facing[:16,0 if s>0 else -1].copy()
        inner[:,1]+=.002
        m.tube("Inner binding",inner,.0019,6)
    for row in range(4):
        for k in range(15):
            u,t=np.meshgrid(np.linspace(0,1,13),np.linspace(0,1,9))
            center=(k+.5)*TAU/15-np.pi
            a=center+(u-.5)*(.409-.018*np.abs(2*t-1)**5)
            y=1.062+row*.068+t*.078+.018*np.maximum(np.cos(a),0)**4*t*(row/3)**2
            y+=.003*np.sin(2*a)-.006*np.abs(2*u-1)**6
            crown=.0035*np.sin(np.pi*t)*np.sin(np.pi*u)
            lip=.0042*np.exp(-((t-.09)/.13)**2)
            p=torso(a,y,.007+.0065*(1-t)+crown+lip)
            out=np.stack((np.sin(a),np.zeros_like(a),np.cos(a)),-1)
            tint=.82+.11*np.sin(k*1.3+row*2.6)**2
            plate(m,p,np.stack([u,t],-1),out,tint,[(3,2),(3,10)])
            lace_plate(m,p,out)
            border(m,p,out)
    # Wide wrap belt with a rectangular buckle inset into the bronze rim.
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,99),np.linspace(0,1,9))
    y=1.014+t*.054
    m.grid("Sash",torso(a,y,.017),np.stack([a/TAU*3,t],-1))
    m.box("Rivets",(0,1.041,.146),(.086,.046,.012),.008)
    m.box("Leather",(0,1.041,.152),(.071,.034,.006),.005)
    t=np.linspace(0,2*np.pi,29)
    for x in (-.024,-.008,.008,.024):
        p=np.stack([x+.0092*np.sin(t),1.041+.012*np.cos(t+.48*np.sin(t)),np.full_like(t,.1556)],-1)
        m.tube("Rivets",p,.00128,6)
    # The flared ends of the shoulder straps rivet onto the top chest plate.
    for s in (-1,1):
        u,t=np.meshgrid(np.linspace(0,1,13),np.linspace(0,1,19))
        for front in (-1,1):
            x=s*(.112+.038*t)+(u-.5)*(.065-.014*t)
            y=1.326+.152*t+.012*s*(u-.5)*t
            z=front*(.147-.067*t)+front*.005*np.sin(np.pi*u)
            points=np.stack([x,y,z],-1)
            out=np.broadcast_to([0,0,front],points.shape)
            points=points[:,::-1] if front<0 else points
            plate(m,points,np.stack([u,t],-1),out,.83,[(3,2),(3,10),(14,2),(14,10)])
            border(m,points,out)
    return m

def inherited_sleeve(model,blob,node):
    arm=Geometry()
    meshdata=next(n for n in model["nodes"] if n["name"]==node+"Arm")
    for part in model["meshes"][meshdata["mesh"]]["primitives"]:
        if model["materials"][part["material"]]["name"]!="Upper sleeves":
            continue
        source=part["attributes"]
        pts=array(model,blob,source["POSITION"])
        uv=array(model,blob,source["TEXCOORD_0"])
        arm.add("Sleeve wool",pts,array(model,blob,part["indices"]),uv)
    return arm

def shoulder(model,blob,name,sign):
    m=inherited_sleeve(model,blob,name)
    for index in range(3):
        u,t=np.meshgrid(np.linspace(0,1,33),np.linspace(0,1,11))
        # Lower leaves flare away from the wool and tuck under the upper edge of the next plate.
        a=(u-.5)*(3.86-.19*index-.22*np.abs(2*t-1)**7)
        outer=np.maximum(np.cos(a),0)
        rim=.0045*np.exp(-((t-.10)/.14)**2)
        x=sign*((.062+.007*index+.007*(1-t)+rim)*np.cos(a)+.004+.004*index)
        z=(.079+.004*index+.0045*(1-t)+rim)*np.sin(a)+.017
        y=.005-.041*index+(.062-.016*outer)*t-.038*outer**2-.019*np.sin(a)**2
        y-=.015*np.abs(2*u-1)**5
        if sign>0:
            x,y,z,a=[p[:,::-1] for p in (x,y,z,a)]
        p=np.stack([x,y,z],-1)
        n=np.stack([sign*np.cos(a),.16*np.ones_like(a),np.sin(a)],-1)
        plate(m,p,np.stack([u,t],-1),n,.88-.035*index,[(3,4),(3,28),(7,8),(7,24)])
        lace_plate(m,p,n)
        border(m,p,n)
    return m

def forearm():
    m=Geometry()
    # The rounded sleeve passes the hinge and sits inside the upper sleeve.
    # The cuff ends at the same wrist pivot as the unchanged hands.
    origin=np.array([0.,.035,-.015])
    wrist=np.array([0.,-.222,.061])
    axis=normalized(wrist-origin)
    face=normalized(np.cross([1,0,0],axis))
    def points(a,t,r):
        center=origin+(wrist-origin)*t[...,None]
        circle=np.cos(a[...,None])*[1,0,0]+np.sin(a[...,None])*face
        return center+r[...,None]*circle
    a,t=np.meshgrid(np.linspace(0,TAU,67),np.linspace(0,1,49))
    radius=np.interp(t,[0,.11,.23,.4,.62,.83,1],[.039,.064,.074,.076,.064,.051,.039])
    folds=(.004*np.sin(26*t+3*np.cos(a))+.003*np.sin(33*t+2*a))*np.sin(np.pi*t)
    uv=np.stack([a/TAU,t],-1)
    m.grid("Sleeve wool",points(a,t,radius+folds),uv)
    a,u=np.meshgrid(np.linspace(0,TAU,61),np.linspace(0,1,41))
    t=.58+.42*u-.015*np.cos(a)*np.sin(np.pi*u)
    wrap=np.interp(t,[.56,.65,.83,1],[.068,.064,.053,.041])+.002
    ridges=.0017*np.cos(6*TAU*u+.62*np.cos(a)+.3*a)
    m.grid("Wrapping",points(a,t,wrap+ridges),np.stack([a/TAU*2,u*1.4],-1))
    rows=np.linspace(0,TAU,32)
    t=np.full_like(rows,.993)
    m.tube("Wrapping",points(rows,t,np.full_like(rows,.041)),.002,6)
    return m

def skirts():
    m=Geometry()
    u,t=np.meshgrid(np.linspace(0,1,107),np.linspace(0,1,47))
    angle=TAU*u-np.pi
    pleats=.009*np.sin(16*angle+4*t)+.006*np.cos(11*angle-2*t)
    x=(.159+.08*(1-t)+pleats)*np.sin(angle)
    z=(.117+(.168-.117)*(1-t)+pleats)*np.cos(angle)
    y=.205+.815*t+.009*np.cos(5*angle)*(1-t)**2
    m.grid("Indigo",np.stack([x,y,z],-1),np.stack([u*3,t*2],-1))
    for k in range(14):
        u,t=np.meshgrid(np.linspace(0,1,13),np.linspace(0,1,28))
        a=(k+.5)*TAU/14-np.pi+(u-.5)*(.405-.016*np.abs(2*t-1)**7)
        y=.41+.608*t+.023*np.cos((k+.6)*2.3)*(1-t)**2-.010*(1-abs(2*u-1))*(1-t)
        flare=1-t
        x=(.180+.067*flare)*np.sin(a)
        z=(.143+.043*flare)*np.cos(a)
        for belt_row in range(4):
            start=belt_row*6
            rows=slice(start,min(start+8,len(x)))
            p=np.stack([x[rows],y[rows],z[rows]],-1)
            n=np.stack([np.sin(a[rows]),np.zeros_like(a[rows]),np.cos(a[rows])],-1)
            plate(m,p,np.stack([u[rows],t[rows]],-1),n,.74+.12*np.sin(k*1.6+belt_row)**2,[(2,2),(2,10)])
            lace_plate(m,p,n)
    return m

def trousers(doc,blob):
    m=Geometry()
    node=next(n for n in doc["nodes"] if n["name"]=="LeftLeg")
    primitive=doc["meshes"][node["mesh"]]["primitives"][0]
    attr=primitive["attributes"]
    p=array(doc,blob,attr["POSITION"])*[.72,1,.82]
    uv=array(doc,blob,attr["TEXCOORD_0"])
    m.add("Indigo",p,array(doc,blob,primitive["indices"]),uv)
    return m

def build():
    image=Image.open(ROOT/"docs/art/guild-costumes.jpg").convert("RGB")
    patch=image.crop((1154,344,1188,393)).resize((192,224),Image.Resampling.LANCZOS)
    detail=np.array(patch,dtype=float)-np.array(patch.filter(ImageFilter.GaussianBlur(7)),dtype=float)
    rng=np.random.default_rng(54)
    grain=rng.normal(0,1.6,detail.shape[:2])
    spots=Image.fromarray(rng.integers(0,255,detail.shape[:2],dtype=np.uint8))
    patina=np.maximum(0,np.array(spots.filter(ImageFilter.GaussianBlur(2.1)),dtype=float)-125)
    steel=np.clip(np.array([68,64,62])+detail*.93+grain[...,None]
                  +patina[...,None]*[1.30,.76,.47],0,255).astype("uint8")
    Image.fromarray(steel).save(MODELS/"materials/meng_guild_iron.jpg",quality=92)
    donor=Image.open(MODELS/"materials/hero_meng_quay_quay_upper.jpg").convert("RGB")
    patch=donor.crop((9,int(donor.height*.58),donor.width-9,donor.height-4))
    patch=patch.resize((321,240),Image.Resampling.LANCZOS)
    rgb=np.array(patch,dtype=float)
    local=np.array(patch.filter(ImageFilter.GaussianBlur(12)),dtype=float)
    wool=np.array([36,38,49])+.65*(rgb-local)+.37*(local-local.mean(axis=(0,1)))
    Image.fromarray(np.clip(wool,0,255).astype("uint8")).save(MODELS/"materials/meng_guild_sleeve.jpg",quality=94)
    doc,blob=load_glb(MODELS/"hero_meng_quay.glb")
    parts={
        "meng_guild_cuirass":jacket(),
        "meng_guild_hem":skirts(),
        "meng_guild_trousers":trousers(doc,blob),
        "meng_guild_forearm":forearm(),
        "meng_guild_left_arm":shoulder(doc,blob,"Left",-1),
        "meng_guild_right_arm":shoulder(doc,blob,"Right",1),
    }
    for name,mesh in parts.items():
        export_mesh(MODELS/(name+".glb"),mesh,MATERIALS,metallic=METAL)

if __name__=="__main__":
    build()
