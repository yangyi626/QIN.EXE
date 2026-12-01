"""Build the grain store, loose goods and suspended load for the guild's reverse view."""
from pathlib import Path
import json
import struct

import numpy as np
from PIL import Image, ImageFilter

from build_harbor_navigator import array, load_glb
from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
QUAY_ORIGIN = np.array([2.5884, 0., .22225])
ALONG = np.array([.76113, 0., .64860])
SEAWARD = np.array([.64860, 0., -.76113])
MATERIALS = {
    "Mortar": ([.32,.28,.235],"environment/guild_ashlar.jpg",.97,None),
    "Store ashlar": ([.76,.68,.57],"environment/guild_ashlar.jpg",.93,None),
    "Dressings": ([.86,.77,.64],"environment/guild_ashlar.jpg",.90,None),
    "Yard plaster": ([.65,.53,.41],"environment/roman_wall.jpg",.97,None),
    "Oak frame": ([.39,.29,.20],"surfaces/timber.jpg",.93,None),
    "Split planks": ([.53,.43,.32],"environment/grain_elm.jpg",.92,None),
    "Hessian": ([1.,.96,.91],"environment/guild_hessian.jpg",.96,"environment/guild_hessian_n.jpg"),
    "Binding": ([.43,.34,.23],"environment/grain_burlap.jpg",.93,None),
    "Stitching": ([.72,.58,.38],"environment/grain_burlap.jpg",.94,None),
    "Millet": ([.62,.94,1.],"environment/grain_millet.jpg",.92,None),
    "Terracotta": ([.48,.26,.16],"environment/grain_robe.jpg",.89,None),
    "Pot rim": ([.31,.156,.083],"environment/grain_robe.jpg",.87,None),
    "Forged iron": ([.22,.17,.13],"materials/tooling.png",.68,None),
    "Cast pockets": ([.11,.10,.083],None,.99,None),
}

def fabric():
    source = Image.open(ROOT/"docs/art/market-guild-reverse.jpg").convert("RGB")
    patch = source.crop((869,221,891,254)).resize((512,512),Image.Resampling.LANCZOS)
    residual = np.asarray(patch,dtype=float)-np.asarray(patch.filter(ImageFilter.GaussianBlur(17)),dtype=float)
    v,u = np.indices((512,512))
    threads = np.cos(u*np.pi/2+.21*np.sin(v*np.pi/4))+np.cos(v*np.pi/2+.24*np.sin(u*np.pi/4))
    lint = np.random.default_rng(19).normal(0,1.7,threads.shape)
    weave = np.array([143,120,91])+.78*residual+(1.9*threads+lint)[...,None]
    Image.fromarray(np.uint8(np.clip(weave,0,255))).save(MODELS/"environment/guild_hessian.jpg",quality=94)
    dy,dx = np.gradient(threads+.08*lint)
    bump = normalized(np.stack([-.12*dx,.12*dy,np.ones_like(dx)],-1))
    Image.fromarray(np.uint8(127.5*(bump+1))).save(MODELS/"environment/guild_hessian_n.jpg",quality=94)


def timber(mesh, a, b, width, depth):
    """Cut a rectangular beam with its long dimension along the grain."""
    a, b = np.asarray(a), np.asarray(b)
    axis = normalized(b-a)
    side = normalized(np.cross(axis, [0,0,1])) * width/2
    up = normalized(np.cross(side, axis)) * depth/2
    ends = np.array([[p-side-up,p+side-up,p+side+up,p-side+up] for p in [a,b]])
    length = np.linalg.norm(b-a)
    for i in range(4):
        j = (i+1)%4
        face = ends[[0,0,1,1],[i,j,j,i]]
        mesh.face("Oak frame",face,face.mean(0)-(a+b)/2,
                  uv=[[0,0],[width*2,0],[width*2,length],[0,length]])
    for p, outward in zip(ends,[-axis,axis]):
        mesh.face("Oak frame",p,outward)


def warehouse_wall(mesh, rng):
    x0, x1, z = -4.58, 1.36, 9.09
    openings = [(-3.79,-3.30),(-2.18,-1.69),(-.57,-.08)]
    sill, lintel = 2.42, 2.93
    courses = np.unique(np.r_[np.arange(.25,3.86,.237),sill,lintel,3.89])
    for bottom, top in zip(courses[:-1],courses[1:]):
        segments = [(x0,x1)]
        if bottom >= sill and top <= lintel:
            intervals = [x0,*[x for opening in openings for x in opening],x1]
            segments = list(zip(intervals[::2],intervals[1::2]))
        for start, end in segments:
            h = top-bottom
            width = end-start
            mesh.box("Mortar",((start+end)/2,bottom+h/2,z+.083),(width,h,.32),.003)
            left = start
            while left < end-.025:
                span = min(end-left,rng.uniform(.33,.69))
                if end-left-span < .18:
                    span = end-left
                tone = rng.uniform(.77,1.04)
                mesh.box("Store ashlar",(left+span/2,bottom+h/2,z+rng.uniform(-.018,.016)),
                         (max(.02,span-.011),h-.008,.25),.014,tint=tone)
                left += span
    for left, right in openings:
        mid = (left+right)/2
        mesh.box("Dressings",(mid,sill,8.94),(.66,.089,.29),.014)
        mesh.box("Dressings",(mid,lintel,9.0),(.66,.127,.27),.014)
        for x in np.linspace(left+.086,right-.086,5):
            mesh.box("Oak frame",(x,(sill+lintel)/2,9.05),(.022,.48,.038),.005)
        mesh.box("Oak frame",(mid,(sill+lintel)/2,9.05),(.49,.041,.04),.005)

def receiving_yard_wall(mesh):
    # Rebuild the full rear wall with an open gallery above the work yard.
    z = 10.10
    mesh.box("Yard plaster",(-5.60,1.217,z),(21.20,2.594,.43),.018)
    for center, width in [(-10.48,11.44),(3.25,3.50)]:
        mesh.box("Yard plaster",(center,2.966,z),(width,.972,.43),.018)
    mesh.box("Dressings",(-1.65,2.44,z),(6.36,.154,.51),.016)
    for x in [-4.61,1.47]:
        mesh.box("Store ashlar",(x,2.93,z),(.30,.995,.49),.016)
    for x in [-14.83,-13.25,2.96,4.65]:
        mesh.box("Dressings",(x,3.46,z),(.29,.09,.48),.015)

def loading_floor(mesh):
    # These flags close the upper surface of the loading step beneath the loose sacks.
    rng = np.random.default_rng(652)
    for i in range(7):
        z=6.52+i*.405
        x=-4.050
        while x<1.325:
            width=min(1.33-x,rng.uniform(.45,.81))
            if 1.33-(x+width)<.17:
                width=1.33-x
            mesh.box("Store ashlar",(x+width/2,.237,z),(width-.006,.037,.399),.006,
                     tint=rng.uniform(.84,1.02))
            x+=width


def lateral_bay(mesh, x, rng):
    center, radius, spring = 7.76, 1.06, 1.80
    for z in (6.53,8.98):
        mesh.box("Dressings",(x,.333,z),(.56,.16,.54),.02)
        for i in range(6):
            mesh.box("Store ashlar",(x,.51+.224*i,z),(.43,.213,.405),
                     .017,tint=rng.uniform(.79,1.01))
        mesh.box("Dressings",(x,1.767,z),(.52,.126,.50),.019)
    for i in range(15):
        left = np.pi*i/15+.003
        right = np.pi*(i+1)/15-.003
        outer = radius+.225+(.056 if i==7 else 0.)
        outline = [(r*np.cos(a)+center,r*np.sin(a)+spring)
                   for r,a in [(radius,left),(radius,right),(outer,right),(outer,left)]]
        inner_face, outer_face = (np.array([[x+offset,y,z] for z,y in outline])
                                 for offset in [-.245,.245])
        tone = rng.uniform(.85,1.03)
        for face, direction in [(inner_face,[-1,0,0]),(outer_face,[1,0,0])]:
            mesh.face("Dressings",face,direction,tint=tone)
        for k in range(4):
            j = (k+1)%4
            side = np.array([inner_face[k],inner_face[j],outer_face[j],outer_face[k]])
            expected = side.mean(0)-(inner_face.mean(0)+outer_face.mean(0))/2
            mesh.face("Store ashlar",side,expected,tint=tone*.92)


def frame(mesh):
    for x in [-4.33,1.13]:
        mesh.box("Dressings",(x,.322,6.08),(.40,.152,.43),.019)
        mesh.box("Oak frame",(x,1.83,6.08),(.241,2.89,.225),.016)
        side = 1 if x<0 else -1
        timber(mesh,[x,2.63,6.09],[x+side*.65,3.43,6.09],.134,.10)
        timber(mesh,[x,2.64,6.17],[x,3.47,6.89],.145,.107)
        for y,z in [(2.70,5.967),(3.25,5.97)]:
            mesh.box("Forged iron",(x,y,z),(.029,.025,.016),.004)
    mesh.box("Oak frame",(-1.60,3.48,6.08),(5.90,.275,.27),.024)
    mesh.box("Oak frame",(-1.12,3.46,6.84),(.24,.23,1.73),.017)
    for x in [-3.66,-2.92,-2.16,-.24,.51]:
        mesh.box("Oak frame",(x,3.76,7.73),(.118,.151,3.48),.012)
    for i in range(30):
        x = -4.47+i*.198
        y = 3.938+.012*np.sin(i*2.93)
        # The boards meet the old portico canopy and close the nave above the joists.
        mesh.box("Split planks",(x,y,7.97),(.196,.081,2.61),.006,
                 tint=.78+.10*np.cos(4*i))
    # The platform sill and its side skids bear the cargo before it is weighed.
    for x in [-3.82,-2.60,-1.24,.15,.92]:
        mesh.box("Dressings",(x,.12,5.86),(.95,.15,.275),.016)
    for z in [6.90,8.75]:
        mesh.box("Oak frame",(-1.58,.276,z),(5.1,.065,.083),.01)


def grain_sack(mesh, center, scale, angle, rng, slouch=(0.,0.), open_mouth=False):
    a,t = np.meshgrid(np.linspace(-np.pi,np.pi,41),np.linspace(0,1,28))
    width = np.interp(t,[0,.10,.37,.62,.78,.87,.93,1],[.203,.269,.267,.232,.178,.11,.069,.083])
    depth = np.interp(t,[0,.11,.45,.70,.87,.95,1],[.147,.225,.212,.174,.099,.057,.067])
    if open_mouth:
        width = np.interp(t,[0,.10,.37,.62,.78,.92,1],[.208,.270,.271,.244,.218,.219,.244])
        depth = np.interp(t,[0,.11,.45,.68,.81,.94,1],[.152,.224,.216,.186,.174,.176,.188])
    gather = .009*np.sin(9*a+14*t)+.013*np.cos(5*a-1.7*t)
    gather += .011*np.sin(13*a+2*np.sin(5*t))*t*t
    x = (width+gather)*np.sin(a)+.041*t**2*np.cos(angle)+slouch[0]*t**1.1
    z = (depth+gather)*np.cos(a)+.021*t*np.sin(angle)+slouch[1]*t**1.15
    y = (.615 if open_mouth else .674)*t+.015*t*t*np.sin(3*a+.30)
    ca, sa = np.cos(angle), np.sin(angle)
    rings = np.stack([ca*x-sa*z,y,sa*x+ca*z],-1)*scale+center
    tint = rng.uniform(.79,1.07)
    mesh.grid("Hessian",rings,np.stack([a/np.pi*2.,t*2.5],-1),tint=tint)
    if open_mouth:
        mouth = rings[-1]
        edge = mouth.mean(0)
        mesh.tube("Hessian",mouth,.0138*scale,9)
        inside = edge+(mouth-edge)*[.91,1.,.91]-[0,.035*scale,0]
        mesh.grid("Hessian",np.array([mouth,inside]),np.stack([a[-2:]/np.pi*2.,t[-2:]*2.5],-1),tint=tint*.82)
        pile = np.array([edge+(inside-edge)*[r,1.,r]+[0,.071*(1-r**1.5)*scale,0]
                         for r in [1.,.82,.59,.33,.10,0.]])
        mesh.grid("Millet",pile,pile[:,:,[0,2]]*4.2)
    else:
        mesh.face("Hessian",rings[-1,:-1],[0,1,0],tint=tint*.82)
        for offset in [.001,.010]:
            mesh.tube("Binding",rings[-3]+[0,offset*scale,0],.0038*scale,6)
    seam = rings[2:-5,9].copy()
    seam += np.stack([.0017*np.cos(angle)*np.ones(len(seam)),np.zeros(len(seam)),
                      .0035*np.sin(angle)*np.ones(len(seam))],-1)
    mesh.tube("Binding",seam,.00209*scale,5)
    for row in range(1,len(seam)-1,2):
        p = seam[row]
        stitch = np.array([.005*ca,.0025,.005*sa])*scale
        mesh.tube("Stitching",[p-stitch,p+[0,.002,0],p+stitch],.00106*scale,4)


def cargo_rack(mesh, x, z, rng):
    for side in [-1,1]:
        for front in [-1,1]:
            mesh.box("Oak frame",(x+.90*side,1.397,z+.27*front),(.095,2.26,.089),.009)
    for y in [.46,1.154,1.83]:
        mesh.box("Oak frame",(x,y-.048,z-.23),(1.92,.089,.063),.010)
        for offset in [-.18,0,.18]:
            mesh.box("Split planks",(x,y,z+offset),(1.94,.061,.174),.007,
                     tint=rng.uniform(.79,1.))
    for side in [-1,1]:
        timber(mesh,[x+.90*side,.49,z-.28],[x+.90*side,1.17,z+.26],.069,.054)


def amphora(mesh, x, y, z, s):
    shape = [(0,.071),(.03,.095),(.15,.169),(.29,.177),(.40,.121),(.46,.061),(.53,.057)]
    mesh.lathe("Terracotta",x,z,[(r*s,y+h*s) for h,r in shape],32,1.5)
    rim = [(.055,.513),(.069,.523),(.070,.546),(.063,.557),(.052,.550),(.044,.527),(.041,.486)]
    mesh.lathe("Pot rim",x,z,[(r*s,y+h*s) for r,h in rim],32)
    mesh.lathe("Cast pockets",x,z,[(.046*s,y+.49*s),(.002,y+.49*s)],26)
    a = np.linspace(0,np.pi,21)
    for sign in [-1,1]:
        grip = np.stack([x+sign*s*(.089+.071*np.sin(a)+.031*np.cos(a)),
                         y+s*(.386+.104*np.cos(a)),z+np.zeros_like(a)],-1)
        mesh.tube("Terracotta",grip,.012*s,8)


def box_of_measures(mesh,x,z,y,scale,rng):
    for i in range(5):
        mesh.box("Split planks",(x,y+.017,z+.070*(i-2)*scale),(.51*scale,.035,.066*scale),.005,
                 tint=rng.uniform(.72,1.07))
    for a in [-1,1]:
        mesh.box("Oak frame",(x+a*.25*scale,y+.124,z),(.045,.248*scale,.35*scale),.007)
    for a in [-1,1]:
        for level in [.065,.162]:
            mesh.box("Split planks",(x,y+level*scale,z+a*.168*scale),(.49*scale,.091*scale,.028),.006)
        for xoff in [-.207,.207]:
            mesh.box("Forged iron",(x+xoff*scale,y+.186*scale,z+a*.182*scale),(.016,.020,.01),.003)

def sack_pallet(mesh):
    for x in [-3.96,-3.09,-2.16,-1.35]:
        mesh.box("Oak frame",(x,.292,8.12),(.089,.080,.91),.012)
    for i in range(5):
        z=7.75+i*.183
        mesh.box("Split planks",(-2.65,.346,z),(2.79,.047,.173),.007,tint=.88+.09*np.sin(5*i))


def pulley(mesh):
    # Two outer plates enclose the sheave with a through-pin and a rope guard.
    for sign in [-1,1]:
        mesh.box("Oak frame",(-1.12+sign*.058,2.921,6.62),(.04,.335,.214),.019)
        mesh.box("Forged iron",(-1.12+sign*.089,2.918,6.62),(.019,.041,.043),.007)
    angle = np.linspace(0,2*np.pi,43)
    for radius,x,material in [(.101,-1.142,"Forged iron"),(.101,-1.098,"Forged iron"),(.077,-1.12,"Binding")]:
        wheel = np.stack([np.full_like(angle,x),2.92+radius*np.cos(angle),6.62+radius*np.sin(angle)],-1)
        mesh.tube(material,wheel,.014 if material=="Forged iron" else .007,9)
    mesh.tube("Forged iron",[[-1.12,3.061,6.62],[-1.12,3.23,6.62],
                             [-1.08,3.295,6.62],[-1.12,3.35,6.62]],.014,8)
    # The lead passes over the sheave and rises back toward the timber.
    lead = np.linspace(0,np.pi,25)
    rope = np.stack([np.full_like(lead,-1.12),2.92+.082*np.sin(lead),6.62+.082*np.cos(lead)],-1)
    mesh.tube("Binding",rope,.0108,9)
    mesh.tube("Binding",[[-1.12,2.92,6.702],[-1.12,3.21,6.742],[-1.12,3.37,6.90]],.0108,9)


def warehouse(rng):
    mesh = Geometry()
    warehouse_wall(mesh,rng)
    receiving_yard_wall(mesh)
    for x in [-4.52,1.24]:
        lateral_bay(mesh,x,rng)
    frame(mesh)
    pulley(mesh)
    sack_pallet(mesh)
    for i in range(10):
        x = -3.84+(i%5)*.59 + rng.uniform(-.07,.07)
        z = 7.44+(i//5)*.57 + rng.uniform(-.09,.09)
        y = .254 if i<5 else .3695
        lean = (rng.uniform(-.115,.115),rng.uniform(-.043,.108))
        grain_sack(mesh,[x,y,z],rng.uniform(.82,1.13),rng.uniform(-.7,.7),rng,lean,open_mouth=i in (2,3,8))
    for i in range(5):
        x = -1.0 + (i%3)*.69 + .19*(i//3)
        z = 7.70+.54*(i//3)
        grain_sack(mesh,[x,.254,z],rng.uniform(.81,1.06),rng.uniform(-.85,.85),rng,open_mouth=i==1)
    for x in [-3.45,-1.48,.22]:
        cargo_rack(mesh,x,8.66,rng)
    for i in range(9):
        x = -3.91+(i%3)*1.84+.38*(i//3)
        y = 1.19 if i%2 else 1.865
        amphora(mesh,x,y,8.57,rng.uniform(.57,.87))
    for i in range(4):
        amphora(mesh,-4.07+.27*i,.254,6.94+.14*(i%2),rng.uniform(.56,.84))
    for x,z,s in [(-.53,8.38,1.06),(.68,7.02,1.16),(-3.79,8.39,.83)]:
        box_of_measures(mesh,x,z,.254,s,rng)
    loading_floor(mesh)
    return mesh


def suspended_load(rng):
    mesh = Geometry()
    grain_sack(mesh,[0,-1.13,0],1.10,-.44,rng)
    mesh.tube("Forged iron",[[0,.009,0],[0,-.077,0],[0,-.131,.037],
                             [0,-.125,.077],[0,-.085,.086]],.013,9)
    for sign in [-1,1]:
        mesh.tube("Binding",[[0,-.113,.041],[sign*.208,-.53,.135],
                             [sign*.285,-.90,.177],[sign*.20,-1.125,.086],
                             [sign*.115,-1.137,-.17],[0,-1.12,-.219],
                             [-sign*.212,-.90,-.216],[-sign*.139,-.53,-.145],
                             [0,-.113,.041]],.0095,8)
    return mesh


def trim_portico(path, mask):
    """Retire hidden triangles without disturbing the rest of the portico's baked UVs."""
    doc, binary = load_glb(path)
    packed = bytearray(binary)
    changed = False
    for part in doc["meshes"][0]["primitives"]:
        material = doc["materials"][part["material"]]["name"]
        points = array(doc,binary,part["attributes"]["POSITION"])
        along = (points-QUAY_ORIGIN)@ALONG
        seaward = (points-QUAY_ORIGIN)@SEAWARD
        replace = mask(material,along,points[:,1],seaward)
        if replace is None:
            continue
        index_id = part["indices"]
        triangles = array(doc,binary,index_id).reshape(-1,3)
        kept = triangles[~replace[triangles].all(axis=1)]
        if len(kept)==len(triangles):
            continue
        changed = True
        accessor = doc["accessors"][index_id]
        view = doc["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset",0)+accessor.get("byteOffset",0)
        packed[start:start+triangles.nbytes] = kept.tobytes()+bytes(triangles.nbytes-kept.nbytes)
        accessor["count"] = kept.size
        if "min" in accessor:
            accessor["min"] = [int(kept.min())]
        if "max" in accessor:
            accessor["max"] = [int(kept.max())]
    if changed:
        header = json.dumps(doc,separators=(",",":")).encode()
        header += b" "*(-len(header)%4)
        path.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(packed))
                         +struct.pack("<II",len(header),0x4e4f534a)+header
                         +struct.pack("<II",len(packed),0x004e4942)+packed)


def retired_warehouse(material,along,y,seaward):
    store = (along>-4.55)&(along<1.80)
    if material in {"Sack linen","Shipping cord","Copper amphora"}:
        return store&(seaward < -6.67)
    if material in {"Elm joinery","Trestle elm"}:
        return store&(seaward < -8.35)&(y<2.45)
    if material == "Old plaster":
        return (seaward > -10.36)&(seaward < -9.84)


if __name__ == "__main__":
    fabric()
    rng = np.random.default_rng(840)
    metal = {"Forged iron":.42}
    export_mesh(MODELS/"guild_warehouse.glb",warehouse(rng),MATERIALS,metallic=metal)
    export_mesh(MODELS/"guild_hoist_load.glb",suspended_load(rng),MATERIALS,metallic=metal)
    trim_portico(MODELS/"guild_portico.glb",retired_warehouse)
