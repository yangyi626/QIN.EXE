"""Street-distance robes and standing poses using the guild character studies."""
from pathlib import Path

import numpy as np
from build_harbor_navigator import array, load_glb
from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
BASE = {
    "Sandals": ([.15,.103,.072],"surfaces/timber.jpg",.94,None),
    "Sash": ([.20,.13,.102],"environment/grain_canvas.jpg",.98,None),
    "Face": ([1.,1.,1.],"environment/guild_younger_headcloth.jpg",.89,None),
    "Throat": ([1.,1.,1.],"environment/guild_younger_throat.jpg",.89,None),
}

def face(mesh,doc,blob):
    for primitive in doc["meshes"][0]["primitives"]:
        name=doc["materials"][primitive["material"]]["name"]
        material={"younger_headcloth":"Face","younger_throat":"Throat"}.get(name)
        if material is None:
            continue
        read=lambda name: array(doc,blob,primitive["attributes"][name])
        p=read("POSITION").copy()
        # The porter leans into a sack. Unbend the head for a standing pose.
        angle=-.20
        cs,sn=np.cos(angle),np.sin(angle)
        pivot=np.array([0,1.48,.10])
        rotation=np.array([[1,0,0],[0,cs,-sn],[0,sn,cs]])
        p=(p-pivot)@rotation.T+pivot+[0,-.026,-.08]
        mesh.add(material,p,array(doc,blob,primitive["indices"]),read("TEXCOORD_0"),read("COLOR_0"))

def tunic(mesh,kind):
    levels=np.array([.18,.24,.47,.68,.84,.96,1.06,1.20,1.36,1.43,1.485])
    half=np.array([.215,.221,.204,.181,.162,.15,.153,.178,.206,.159,.074])
    thick=np.array([.139,.151,.14,.118,.117,.115,.12,.135,.119,.105,.071])
    theta,h=np.meshgrid(np.linspace(0,2*np.pi,45),np.linspace(levels[0],levels[-1],31))
    folds=(.065*np.cos(theta*10+h*6)+.039*np.cos(theta*16-h*23))*np.clip((1.44-h)/.49,0,1)
    x=np.interp(h,levels,half)*np.cos(theta)*(1+folds)+.030*(h-1)
    z=np.interp(h,levels,thick)*np.sin(theta)*(1+folds)
    y=h+(np.cos(theta*5+kind)+np.sin(theta*3))*np.clip((.38-h)*.06,0,.019)
    mesh.grid("Linen",np.stack((x,y,z),-1),np.stack((theta/np.pi,h*1.1),-1),reverse=True)
    mesh.lathe("Sash",-.002,0,[(.141,.946),(.154,.95),(.156,.991),(.147,1.004)],24)
    for side in (-1,1):
        x=.12*side
        z=.03*side
        mesh.tube("Linen",[(x,.12,z),(x,.22,z*.9),(x*.9,.36,0)],[.062,.065,.066],11)
        mesh.box("Sandals",(x,.055,z+.046),(.135,.11,.249),.026)

def arms(mesh,kind):
    # Hands rest at the side, fold in front, or gesture toward the merchandise.
    for side in (-1,1):
        shoulder=[side*.154,1.37,.002]
        elbow=[side*.240,1.149,.010]
        wrist=[side*.230,.92,.041]
        if kind==1:
            wrist=[side*.053,1.058,.17]
            elbow[1]=1.10
            elbow[2]=.095
        if kind==2 and side==1:
            wrist=[.173,1.27,.31]
            elbow[2]=.14
        forearm=(np.array(elbow)*.19+np.array(wrist)*.81).tolist()
        mesh.tube("Linen",[shoulder,elbow,forearm],[.088,.071,.048],14)
        end=(np.array(wrist)+.28*(np.array(wrist)-np.array(forearm))).tolist()
        mesh.tube("Hands",[forearm,wrist,end],[.034,.038,.023],12)

def build():
    doc,blob=load_glb(MODELS/"guild_wharf_carrier.glb")
    for index,(name,shade) in enumerate([
        ("souk_trader",(.66,.59,.44)),("souk_customer",(.35,.38,.27)),("souk_assistant",(.34,.27,.235))
    ]):
        mesh=Geometry()
        face(mesh,doc,blob)
        tunic(mesh,index)
        arms(mesh,index)
        materials={**BASE,
            "Linen": (shade,"environment/grain_robe.jpg",.96,None),
            "Hands": ([.48,.285,.177],None,.94,None)}
        export_mesh(MODELS/(name+".glb"),mesh,materials)

if __name__=="__main__":
    build()
