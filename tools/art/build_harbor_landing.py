"""Build the lee-side fishing settlement and finish the chart wharf timbers."""
from pathlib import Path
import json
import struct

import numpy as np

from build_roman_secretary import write_glb
from finish_harbor_pier import timber_uv
from gltf_mesh import Geometry, export_mesh

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
TAU=2*np.pi
PALETTE={
    "Grey driftwood": ([.50,.42,.321],"environment/yumen_trestle_elm.jpg",.92,None),
    "Wattle and lime": ([.70,.630,.52],"environment/roman_wall.jpg",.94,None),
    "Dry reeds": ([.63,.50,.34],"environment/monsoon_thatch.jpg",.96,None),
    "Pitch seam": ([.194,.153,.104],"environment/grain_elm.jpg",.95,None),
    "Thatch binding": ([.43,.32,.17],"environment/grain_burlap.jpg",.94,None),
    "Basalt footings": ([.38,.38,.342],"environment/harbor_basalt.jpg",.96,None),
    "Baked clay": ([.51,.325,.202],"environment/roman_column.jpg",.92,None),
    "Oiled canoe": ([.41,.32,.24],"environment/yumen_trestle_elm.jpg",.87,None),
    "Salted cord": ([.36,.258,.144],"environment/grain_burlap.jpg",.94,None),
}


def roof(mesh,span,half_depth,ridge,eave,rng):
    x,t=np.meshgrid(np.linspace(-span,span,79),np.linspace(0,1,26))
    for sign in (-1,1):
        crown=ridge+(eave-ridge)*t-.058*np.sin(np.pi*t)
        variation=.012*np.sin(19*x+sign)+.0048*np.sin(53*x+8*t)
        edge=half_depth-.021*np.cos(37*x+.6*np.sin(74*x))
        p=np.stack([x,crown+variation,sign*edge*t],-1)
        uv=np.stack([x/.51,t*1.4],-1)
        mesh.grid("Dry reeds",p,uv,reverse=sign<0)
        underside=p-[0,.056,0]
        mesh.grid("Thatch binding",underside,uv,reverse=sign>0)
        for level in [.64,.82,1.0]:
            row=round(level*(len(t)-1))
            mesh.tube("Thatch binding",p[row]+[0,-.010,0],.009,7)
        for strand in np.linspace(-span,span,140):
            to=sign*(half_depth+rng.uniform(-.023,.045))
            height=eave+rng.uniform(-.032,.009)
            points=[[strand,eave+.108,sign*(half_depth-.171)],
                    [strand+.006*np.sin(25*strand),height+.036,sign*(half_depth-.047)],
                    [strand+.017*np.sin(strand*18),height,to]]
            mesh.tube("Dry reeds",points,[.0040,.0035,.0017],4)
    mesh.tube("Thatch binding",[[-span-.04,ridge+.006,0],[span+.04,ridge+.006,0]],.029,10)


def jar(mesh,x,z,scale):
    outline=[(.09,0),(.148,.06),(.167,.143),(.146,.230),(.100,.272),(.079,.309),
             (.091,.326),(.072,.328),(.061,.308),(.059,.261)]
    mesh.lathe("Baked clay",x,z,[(r*scale,.035+y*scale) for r,y in outline],27,1.5)


def hut(open_workshop):
    mesh=Geometry()
    half_width=.99 if not open_workshop else 1.21
    half_depth=.57 if not open_workshop else .64
    eave=.99;ridge=1.49 if not open_workshop else 1.39
    rng=np.random.default_rng(732+int(open_workshop))
    for x in [-half_width,half_width]:
        for z in [-half_depth,half_depth]:
            mesh.box("Basalt footings",(x,-.125,z),(.272,.52,.255),.036,tint=rng.uniform(.76,.98))
            mesh.tube("Grey driftwood",[(x+.045,-.44,z-.026),(x,.98,z)],.047,11)
        mesh.box("Grey driftwood",(x,.94,0),(.085,.079,half_depth*2.19),.012)
    for z in [-half_depth,half_depth]:
        mesh.box("Grey driftwood",(0,.944,z),(2*half_width+.13,.089,.085),.012)
    mesh.box("Grey driftwood",(0,.058,0),(2*half_width+.03,.102,2*half_depth+.016),.009)
    for side in [-1,1]:
        z=side*half_depth
        if side<0:
            spans=[(-half_width,half_width)]
        elif open_workshop:
            spans=[(-half_width,-.51),(.56,half_width)]
        else:
            spans=[(-half_width,-.243),(.244,half_width)]
        for left,right in spans:
            mesh.box("Wattle and lime",((left+right)*.5,.564,z),(right-left,.746,.063),.015,tint=rng.uniform(.84,1.12))
            for x in np.linspace(left+.05,right-.05,max(2,round((right-left)/.291))):
                mesh.box("Grey driftwood",(x,.543,z+.027*side),(.026,.814,.023),.004)
        for x in [-.27,.27] if not open_workshop else [-.51,.56]:
            if side>0:
                mesh.tube("Grey driftwood",[(x,.051,z+.019),(x,.967,z+.006)],.034,8)
        mesh.box("Basalt footings",(0,.104,z),(2*half_width,.117,.095),.018)
    for side in [-1,1]:
        x=side*half_width
        mesh.box("Wattle and lime",(x,.550,0),(.073,.729,2*half_depth-.09),.013,tint=rng.uniform(.86,1.04))
        mesh.tube("Grey driftwood",[(x,.883,-half_depth),(x,ridge-.07,-.011),(x,.883,half_depth)],.027)
    roof(mesh,half_width+.144,half_depth+.184,ridge,eave,rng)
    for x,z,scale in ([(-.70,.82,.78),(.73,.73,.92),(.92,.83,.53)] if open_workshop else
                       [(-.58,.72,.86),(-.77,.75,.45),(.81,.68,.67)]):
        jar(mesh,x,z,scale)
    if open_workshop:
        mesh.box("Grey driftwood",(.05,.454,.62),(1.07,.080,.292),.013)
        for x in [-.43,.53]:
            mesh.tube("Grey driftwood",[(x,.10,.58),(x,.484,.58)],.024)
    else:
        for index in range(3):
            mesh.box("Grey driftwood",(0,.082-index*.067,.60+index*.099),(.535,.066,.122),.008)
    return mesh


def beach_gear():
    mesh=Geometry()
    rng=np.random.default_rng(19)
    for x,z,scale in [(-.21,.084,.112),(.16,-.03,.171),(.295,.170,.096),(-.12,-.22,.078)]:
        angles=np.linspace(0,TAU,13)
        y,v=np.meshgrid(np.linspace(-.14,1.,7),angles,indexing="ij")
        radius=scale*np.cos(y*np.pi/2)**.53*(1.+.17*np.cos(3*v+x))
        stone=np.stack([x+radius*np.cos(v),y*scale*.52,z+radius*.69*np.sin(v)],-1)
        mesh.grid("Basalt footings",stone,stone[:,:,[0,2]]*1.8,tint=rng.uniform(.80,1.12))
    return mesh


def canoe():
    mesh=Geometry()
    t=np.linspace(-1,1,58)
    a,u=np.meshgrid(np.linspace(-np.pi*.5,np.pi*.5,33),t)
    width=.204*np.maximum(.01,1-u*u)**.70
    keel=.026+.185*np.abs(u)**4
    edge=.145+.078*np.abs(u)**2
    points=np.stack([width*np.sin(a),edge-(edge-keel)*np.cos(a),u*.924],-1)
    uv=np.stack([u*.78,a*.37],-1)
    mesh.grid("Oiled canoe",points,uv,reverse=True)
    inner=points.copy()
    inner[:,:,0]*=.88
    inner[:,:,1]+=.018*np.maximum(0,np.cos(a))+.002
    mesh.grid("Grey driftwood",inner,uv)
    for index in [0,-1]:
        mesh.grid("Oiled canoe",np.stack([points[:,index],inner[:,index]]),np.stack([uv[:,index],uv[:,index]]))
        mesh.tube("Pitch seam",points[:,index]+[0,.006,0],.014,7)
    for station in [.18,.31,.65,.81]:
        row=round(station*(len(t)-1))
        mesh.tube("Oiled canoe",inner[row]+[0,.013,0],.010,7)
    for z in [-.274,.291]:
        mesh.box("Grey driftwood",(0,.143,z),(.333,.036,.126),.008)
    return mesh


def mooring_cleat():
    mesh=Geometry()
    mesh.box("Grey driftwood",(0,.027,0),(.089,.054,.204),.016)
    for x in [-.028,.028]:
        mesh.tube("Grey driftwood",[(x,.045,-.016),(x,.117,.017)],.019)
    mesh.tube("Grey driftwood",[(0,.115,-.101),(0,.121,.094)],.022,11)
    t=np.linspace(0,TAU*2.4,87)
    ring=np.stack([.024*np.cos(t),.117+.022*np.sin(t),.017-.035*t/t[-1]],-1)
    mesh.tube("Salted cord",ring,.009,6)
    return mesh


def mooring_line():
    mesh=Geometry()
    t=np.linspace(0,1,35)
    slack=-.143*4.*t*(1.-t)
    path=np.stack([.0038*np.sin(t*19)*np.sin(np.pi*t),slack,t],-1)
    mesh.tube("Salted cord",path,.0102,7)
    return mesh


def finish_timber(model):
    path=MODELS/(model+".glb")
    raw=path.read_bytes()
    n=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+n])
    blob=bytearray(raw[28+n:])
    flags=doc.setdefault("extras",{})
    if flags.get("landingGrain"):
        return

    def data(i):
        item=doc["accessors"][i]
        view=doc["bufferViews"][item["bufferView"]]
        width={"SCALAR":1,"VEC2":2,"VEC3":3}[item["type"]]
        types={5123:"<u2",5125:"<u4",5126:"<f4"}
        return np.frombuffer(blob,types[item["componentType"]],item["count"]*width,
            view.get("byteOffset",0)+item.get("byteOffset",0)).reshape(-1,width)

    for part in doc["meshes"][0]["primitives"]:
        material=doc["materials"][part["material"]]["name"]
        if material in ["Salted boards","Pier timber","Wet pilings","Hardened planking"]:
            attrs=part["attributes"]
            timber_uv(data(attrs["POSITION"]),data(part["indices"]).reshape(-1,3),data(attrs["TEXCOORD_0"]))
    flags["landingGrain"]=True
    write_glb(path,doc,blob)


if __name__=="__main__":
    for name,mesh in [("harbor_lee_hut",hut(False)),("harbor_lee_workshop",hut(True)),
                      ("harbor_lee_rocks",beach_gear()),("harbor_lee_canoe",canoe()),
                      ("harbor_mooring_cleat",mooring_cleat()),("harbor_mooring_line",mooring_line())]:
        export_mesh(MODELS/(name+".glb"),mesh,PALETTE)
    for name in ["harbor_inner_landing","harbor_chart_table"]:
        finish_timber(name)
