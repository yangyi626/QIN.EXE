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
    "Facing": ([.71,.53,.49],"materials/shahe_seated_wool.jpg",.93,None),
    "Linen": ([.38,.30,.23],"environment/grain_robe.jpg",.96,None),
    "Bronze": ([.45,.27,.10],"materials/tooling.png",.64,None),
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
    mount=np.array([sign*.113,1.451,-.020])
    a=a+[sign*.005,-.028,.006]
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
    radial=np.interp(t,[0,.13,.30,.54,.69,.86,1],[.029,.052,.068,.071,.076,.059,.042])
    # Long folds along the biceps. Compression is localized to the inside of the bent elbow.
    inner=np.clip(np.cos(theta+sign*.34),0,1)
    bunch=np.exp(-((t-.60)/.15)**2)*inner
    folds=.0028*np.cos(5*theta+t*4)+.0018*np.sin(9*theta-t*2.4)+.0042*bunch*np.cos(70*t+2*theta)
    rings=spine[:,None,:]+(radial+folds)[:,:,None]*(
        horizontal[:,None,:]*np.sin(theta[:,:,None])+upright[:,None,:]*np.cos(theta[:,:,None]))
    rings[:,:,1]-=.017*np.sin(np.pi*t)**1.5*np.clip(np.cos(theta),0,1)
    uv=np.stack([theta/(2*np.pi)*1.93,t*1.22],-1)
    mesh.grid("Wool",rings,uv,reverse=True)
    # Rolled red facing plus the narrow gray inner linen seen in the design study.
    last=rings[-1]
    cuff=np.array([last,last+.005*T[-1],w+(last-w)*.84+.006*T[-1]])
    mesh.grid("Facing",cuff,uv[-3:],reverse=True)
    inner_cuff=np.array([cuff[-1],cuff[-1]+.012*T[-1],w+(last-w)*.60+.015*T[-1]])
    mesh.grid("Linen",inner_cuff,uv[-3:],reverse=True)

def lapels(mesh):
    # Cross the robe instead of printing the opening over the whole torso.
    rows=[
        [(-.062,1.516,.064),(-.058,1.479,.101),(-.040,1.437,.126),(-.013,1.403,.147),(.029,1.370,.151)],
        [(.056,1.523,.063),(.058,1.482,.108),(.043,1.443,.132),(.015,1.404,.150),(-.016,1.365,.155),(-.049,1.331,.157)]
    ]
    for row in rows:
        pts=np.array(row)
        t=np.linspace(0,1,len(pts))
        s=np.linspace(0,1,8)
        rings=pts[:,None,:]+(s[None,:,None]-.5)*[.023,.008,0]
        u,v=np.meshgrid(s,t)
        mesh.grid("Facing",rings,np.stack([u*.4,v],-1),reverse=True)
        mesh.tube("Linen",rings[:, -1]+[0,.001,.002],.0031,7)
    rail=[(0,1.401,.155),(.008,1.404,.155),(.019,1.401,.155)]
    mesh.box("Bronze",(.010,1.400,.157),(.051,.017,.009),.0035)
    mesh.tube("Bronze",rail,.0018,5)

def fabric():
    img=Image.open(ROOT/"docs/art/guild-costumes.jpg").convert("RGB")
    patch=img.crop((606,295,675,412)).resize((288,320),Image.Resampling.LANCZOS)
    # Keep the weave and small creases while removing the studio lighting gradient.
    pixels=np.array(patch,dtype=float)
    low=np.array(patch.filter(ImageFilter.GaussianBlur(10)),dtype=float)
    color=np.array([104.,42.,49.])+.73*(pixels-low)+.16*(low-low.mean(axis=(0,1)))
    Image.fromarray(np.clip(color,0,255).astype(np.uint8)).save(MODELS/"materials/shahe_seated_wool.jpg",quality=94)

def build():
    doc,_=load_glb(MODELS/"hero_shahe.glb")
    nodes={node["name"]:node for node in doc["nodes"]}
    def at(reading):
        mesh=Geometry()
        for side in HAND_POINTS:
            sleeve(mesh,nodes,side,reading)
        lapels(mesh)
        return mesh
    fabric()
    poses={"ReadAhead":at(.024),"ReadBack":at(-.024)}
    export_mesh(MODELS/"shahe_seated_robe.glb",at(0),SASH,poses=poses,metallic={"Bronze":.3})

if __name__=="__main__":
    build()
