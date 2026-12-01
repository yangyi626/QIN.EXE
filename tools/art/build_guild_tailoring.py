"""Fit Shahe's robe to his seated pose in the guild investigation."""
from math import sin, cos
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from build_harbor_navigator import load_glb
from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
SASH = {
    "Wool": ([1.,1.,1.],"materials/shahe_seated_wool.jpg",.96,None),
    "Facing": ([1.,1.,1.],"materials/shahe_lapel_weave.jpg",.93,None),
    "Piping": ([.15,.043,.031],None,.93,None),
    "Linen": ([.35,.29,.24],"environment/grain_robe.jpg",.96,None),
    "Linen binding": ([.56,.48,.39],"environment/grain_robe.jpg",.97,None),
    "Bronze": ([.55,.35,.16],"materials/tooling.png",.64,None),
    "Braid": ([.58,.36,.32],"materials/shahe_seated_wool.jpg",.97,None),
}
# Match MerchantGuildView.seat_merchant and rest_hands.
SEAT = np.array([-.535,-.295,1.825])
TURN = .91
HAND_POINTS = {"Left":np.array([-.329,.8024,2.263]),"Right":np.array([-.105,.8016,2.077])}

def wrist(side, reading):
    sign = -1 if side=="Left" else 1
    p = HAND_POINTS[side]-SEAT
    if side=="Right":
        p += [reading,0,-reading]
    c,s=cos(TURN),sin(TURN)
    return p@np.array([[c,0,s],[0,1,0],[-s,0,c]])-[sign*.011,-.034,.142]

def elbow_and_wrist(nodes, side, reading):
    a=np.array(nodes[side+"Arm"]["translation"])
    first = np.linalg.norm(nodes[side+"Forearm"]["translation"])
    second = np.linalg.norm(nodes[side+"Hand"]["translation"])
    target=wrist(side,reading)
    pole=np.array([-.45,1.06,.10] if side=="Left" else [.43,1.08,.04])
    axis=normalized(target-a)
    d=np.clip(np.linalg.norm(target-a),abs(first-second)+.001,first+second-.001)
    t=(first*first-second*second+d*d)/(2*d)
    outer=normalized(pole-a-np.dot(pole-a,axis)*axis)
    return a,a+t*axis+outer*np.sqrt(first*first-t*t),a+axis*d

def sleeve(mesh,nodes,side,reading):
    a,e,w=elbow_and_wrist(nodes,side,reading)
    sign=np.sign(a[0])
    # Make a single cloth surface across the elbow, tucking the inset shoulder into the coat.
    mount=np.array([sign*.119,1.446,-.020])
    a=a+[-sign*.006,-.029,.006]
    # Smooth all four stations together so the sleeve falls from the robe instead of capping the arm.
    stations=np.array([mount,a,e,w])
    tangents=np.gradient(stations,axis=0)
    sections=[]
    for i in range(3):
        count=(14,24,25)[i]
        t=np.linspace(0,1,count,endpoint=False)[:,None]
        sections.append((2*t**3-3*t*t+1)*stations[i]+(t**3-2*t*t+t)*tangents[i]
                        +(-2*t**3+3*t*t)*stations[i+1]+(t**3-t*t)*tangents[i+1])
    spine=np.vstack([*sections,w])
    T=normalized(np.gradient(spine,axis=0))
    horizontal=normalized(np.cross(T,[0,0,1]))
    upright=normalized(np.cross(horizontal,T))
    theta,t=np.meshgrid(np.linspace(0,2*np.pi,65),np.linspace(0,1,len(spine)))
    radial=np.interp(t,[0,.13,.30,.54,.69,.86,1],[.031,.048,.061,.074,.074,.059,.040])
    # Long shoulder folds taper into the shorter compression folds at the elbow and cuff.
    shoulder_fall=np.sin(np.pi*np.clip(t/.72,0,1))**1.2
    folds=(.007*np.sin(4*theta+1.25*t)+.004*np.sin(7*theta-2.4*t))*shoulder_fall
    inner=np.clip(np.cos(theta+sign*.34),0,1)
    folded_t=t+.063*np.cos(theta-sign*.4)+.019*np.sin(2*theta+sign)
    shade=np.ones_like(t)
    for line, depth, width in [(.45,.015,.063),(.56,.025,.056),(.675,.028,.048),
                               (.782,.023,.044),(.877,.015,.035),(.942,.007,.023)]:
        fold=(folded_t-line)/width
        folds+=depth*fold*np.exp(-fold**2)*(.48+.52*inner)*np.sin(np.pi*t)**.48
        shade-=.11*(depth/.028)*np.exp(-((fold+.53)/.70)**2)*np.sin(np.pi*t)
    rings=spine[:,None,:]+(radial+folds)[:,:,None]*(
        horizontal[:,None,:]*np.sin(theta[:,:,None])+upright[:,None,:]*np.cos(theta[:,:,None]))
    rings[:,:,1]-=.023*np.sin(np.pi*t)**1.5*np.clip(np.cos(theta),0,1)
    uv=np.stack([theta/(2*np.pi),t*.95],-1)
    mesh.grid("Wool",rings,uv,tint=shade.reshape(-1,1))
    # Rolled red facing plus the narrow gray inner linen seen in the design study.
    last=rings[-1]
    cuff=np.array([last,last+.005*T[-1],w+(last-w)*.84+.006*T[-1]])
    mesh.grid("Wool",cuff,uv[-3:],tint=.79)
    inner_cuff=np.array([cuff[-1],cuff[-1]+.012*T[-1],w+(last-w)*.60+.015*T[-1]])
    mesh.grid("Linen",inner_cuff,uv[-3:])

def bodice(a,y,offset=0):
    levels=[1.008,1.095,1.202,1.322,1.403,1.466,1.509,1.535]
    width=np.interp(y,levels,[.136,.147,.159,.177,.183,.164,.120,.071])
    depth=np.interp(y,levels,[.102,.118,.133,.147,.139,.114,.093,.070])
    front=np.maximum(0,np.cos(a))
    y=y-.108*front**2.1*np.clip((y-1.366)/.169,0,1)**1.05
    gathering=np.exp(-((y-1.115)/.117)**2)
    waves=(.0028+.0057*gathering)*np.cos(8*a+7*y)+.0022*np.sin(13*a-9*y)
    for side in (-1,1):
        for start, drift, depth in [(.49,1.16,.015),(.83,.83,.012),(1.16,.42,.011)]:
            direction=side*a-start+drift*(y-1.37)+.066*np.sin(9*y+side)
            fold=direction/.19
            waves+=depth*fold*np.exp(-fold**2)*np.sin(np.pi*np.clip((y-1.03)/.50,0,1))
    return np.stack([(width+offset+waves)*np.sin(a),y,(depth+offset+waves)*np.cos(a)],-1)

def inner_collar(mesh):
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,145),np.linspace(0,1,25))
    front=np.maximum(0,np.cos(a))
    edge=1.451+.104*np.clip(np.abs(a)/1.45,0,1)
    top=np.stack([.065*np.sin(a),edge,.055*np.cos(a)-.004],-1)
    beneath=bodice(a,np.full_like(a,1.535),-.009)-[0,.010,0]
    cloth=top*(1-t[...,None])+beneath*t[...,None]
    cloth[:,:,2]+=.0025*np.sin(np.pi*t)*front
    uv=np.stack([a/(2*np.pi),t],-1)
    mesh.grid("Linen",cloth,uv,reverse=True)
    mesh.grid("Linen binding",cloth[:4]+[0,.001,.0015],uv[:4],reverse=True)
    for i in (0,3):
        mesh.tube("Linen binding",cloth[i]+[0,.001,.001],.0015,7)

def coat(mesh):
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,147),np.linspace(1.008,1.535,73))
    mesh.grid("Wool",bodice(a,y),np.stack([a/np.pi,y*2.6],-1))
    inner_collar(mesh)
    # Each outer facing follows a different side of the wrap.
    for sign in (-1,1):
        span=.61 if sign<0 else 1.
        u,t=np.meshgrid(np.linspace(-1,1,15),np.linspace(0,span,53))
        angle=sign*(1.04-1.77*t**.90)+u*(.184+.084*np.sin(np.pi*t))
        height=1.526-.425*t
        facing=bodice(angle,height,.006+.003*sign+.008*(1-u*u))
        mesh.grid("Facing",facing,np.stack([(u+1)*.5,t*2.0],-1),reverse=True)
        for edge in (0,-1):
            mesh.tube("Piping",facing[:,edge],.0012,6)
    # The rectangular bronze clasp follows the chest surface, with an inset vine.
    x,y,z=0,1.429,.080
    mesh.box("Bronze",(x,y,z),(.056,.019,.008),.004)
    mesh.box("Piping",(x,y,z+.0041),(.044,.010,.0014),.001)
    u=np.linspace(-1,1,22)
    for sign in (-1,1):
        mesh.tube("Bronze",np.stack([x+.022*u,y+sign*.0033*np.cos(2*np.pi*u),np.full_like(u,z+.0054)],-1),.00105,5)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,105),np.linspace(0,1,23))
    # A wider belt bridges the draped lap and the fitted bodice, including the hips.
    band=bodice(a,.992+.070*t,.020+.0027*np.cos(6*np.pi*t+2.2*a))
    mesh.grid("Braid",band,np.stack([a/np.pi,t],-1))
    for row in [3,9,15,20]:
        cord=band[row].copy()
        angle=a[row]
        for phase in (0,np.pi):
            twist=angle*45+phase
            strand=cord+np.stack([.0028*np.sin(angle)*np.sin(twist),
                                   .003*np.cos(twist),.0028*np.cos(angle)*np.sin(twist)],-1)
            mesh.tube("Braid",strand,.0030,7)

def seated_skirt(mesh):
    # The front projects over both bent knees. Loose side folds descend behind the calves.
    levels=[.23,.37,.52,.68,.80,.92,1.046]
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,153),np.linspace(levels[0],levels[-1],70))
    w=np.interp(y,levels,[.223,.218,.213,.223,.226,.180,.147])
    front=np.interp(y,levels,[.305,.347,.405,.452,.438,.324,.132])
    back=np.interp(y,levels,[.136,.136,.137,.155,.159,.146,.107])
    c=np.cos(a)
    gather=np.clip((1.046-y)/.48,0,1)
    fold=(.014*np.cos(14*a+4*y)+.007*np.sin(23*a-3*y))*gather
    z=(np.where(c>0,front,back)+fold)*c
    ridge=(.010*np.exp(-((abs(a)-.46)/.12)**2))*(1-np.clip(abs(y-.69)/.31,0,1))
    points=np.stack([(w+fold)*np.sin(a),y+.018*gather*np.cos(8*a),z+ridge],-1)
    waist=np.clip((y-.91)/.136,0,1)
    waist=(waist*waist*(3-2*waist))[...,None]
    points=points*(1-waist)+bodice(a,y,.013)*waist
    uv=np.stack([a/np.pi,y*2.4],-1)
    mesh.grid("Wool",points,uv)
    mesh.tube("Piping",points[0],.0024,6)

def fabric():
    img=Image.open(ROOT/"docs/art/guild-costumes.jpg").convert("RGB")
    patch=img.crop((136,291,180,389)).resize((288,320),Image.Resampling.LANCZOS)
    # Remove the studio gradient and short creases. The drape now comes from the mesh.
    pixels=np.array(patch.filter(ImageFilter.GaussianBlur(.72)),dtype=float)
    low=np.array(patch.filter(ImageFilter.GaussianBlur(13)),dtype=float)
    u,v=np.meshgrid(np.arange(patch.width),np.arange(patch.height))
    threads=np.cos(2*np.pi*u/4)*np.cos(2*np.pi*v/5)
    # Preserve broad yarn variation as well as the weave in the reference.
    hue=2.2*np.sin(u*.061+1.3*np.sin(v*.073))+1.5*np.sin(v*.104+u*.029)
    color=np.array([80.,35.,39.])+.63*(pixels-low)+(1.6*threads+hue)[...,None]
    Image.fromarray(np.clip(color,0,255).astype(np.uint8)).save(MODELS/"materials/shahe_seated_wool.jpg",quality=94)
    u,v=np.meshgrid(np.linspace(-1,1,144),np.linspace(0,1,320))
    lozenge=np.cos(4*np.pi*(v+.22*u))*np.cos(4*np.pi*(v-.22*u))
    vine=np.cos(10*np.pi*u+3*np.sin(8*np.pi*v))
    edge=np.exp(-((abs(u)-.85)/.07)**2)
    motif=(2.6*lozenge+1.6*vine)*(1-u*u)+4*edge
    color=np.array([68,30,33])+motif[...,None]*[1.5,1.,.8]
    Image.fromarray(np.clip(color,0,255).astype(np.uint8)).save(MODELS/"materials/shahe_lapel_weave.jpg",quality=95)

def build():
    doc,_=load_glb(MODELS/"hero_shahe.glb")
    nodes={node["name"]:node for node in doc["nodes"]}
    def sleeves_at(reading):
        mesh=Geometry()
        for side in HAND_POINTS:
            sleeve(mesh,nodes,side,reading)
        return mesh
    fabric()
    robe=Geometry()
    coat(robe)
    seated_skirt(robe)
    export_mesh(MODELS/"shahe_seated_robe.glb",robe,SASH,metallic={"Bronze":.3})
    poses={"ReadAhead":sleeves_at(.024),"ReadBack":sleeves_at(-.024)}
    export_mesh(MODELS/"shahe_seated_sleeves.glb",sleeves_at(0),SASH,poses=poses)

if __name__=="__main__":
    build()
