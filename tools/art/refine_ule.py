"""Retouch the cheek planes and winter pelt on the existing rigged Ule portrait."""
import json
from pathlib import Path
import struct

import numpy as np

from gltf_mesh import normalized


MODEL = Path(__file__).resolve().parents[2] / "assets/models/hero_ule.glb"


def refine(path):
    source = path.read_bytes()
    end = 20 + struct.unpack_from("<I", source, 12)[0]
    doc = json.loads(source[20:end])
    extras = doc["asset"].setdefault("extras", {})
    if extras.get("winterPortrait", 0) >= 1:
        return
    binary = bytearray(source[end+8:])

    def array(index):
        attr = doc["accessors"][index]
        view = doc["bufferViews"][attr["bufferView"]]
        components = {"VEC3":3,"VEC2":2,"SCALAR":1}[attr["type"]]
        dtype = {5126:"<f4",5125:"<u4",5123:"<u2"}[attr["componentType"]]
        start = view.get("byteOffset",0) + attr.get("byteOffset",0)
        return np.frombuffer(binary,dtype,count=attr["count"]*components,offset=start).reshape(-1,components)

    def bounds(index):
        points = array(index)
        doc["accessors"][index].update(min=points.min(0).tolist(),max=points.max(0).tolist())

    surfaces = {doc["materials"][s["material"]]["name"]:s for m in doc["meshes"] for s in m["primitives"]}
    vertices = surfaces["Weathered skin"]["attributes"]
    # The original frontal and profile survey share a rectangular UV grid.
    uv = array(vertices["TEXCOORD_0"])
    cols = len(np.unique(uv[:,0]))
    grid = array(vertices["POSITION"]).reshape(-1,cols,3)
    depth = grid[:,:,2].copy()
    radius = 12
    kernel = np.exp(-.5*(np.arange(-radius,radius+1)/5.4)**2)
    padded = np.pad(depth,((radius,radius),(0,0)),mode="edge")
    smooth = sum(w*padded[i:i+len(depth)] for i,w in enumerate(kernel/kernel.sum()))
    x,y,z = grid.transpose(2,0,1)
    weight = np.clip((np.abs(x)-.008)/.020,0,1)*np.clip((z-.017)/.045,0,1)
    weight *= np.clip((y-.015)/.022,0,1)*np.clip((.20-y)/.027,0,1)
    correction = (smooth-depth)*weight*.96
    # Keep the lids and lip attached through the full blink and speech deformations.
    mid = cols//2
    face_cols = slice(mid-cols//4, mid+cols//4+1)
    def project(points):
        px,py,_ = points.T
        rows = np.interp(py,y[::-1,mid],np.arange(len(y))[::-1])
        lower = rows.astype(int)
        upper = np.minimum(lower+1,len(y)-1)
        def at(idx):
            return np.array([np.interp(v,x[r,face_cols],correction[r,face_cols]) for r,v in zip(idx,px)])
        return at(lower)*(1-(rows-lower))+at(upper)*(rows-lower)

    def normals(surface):
        attr=surface["attributes"]
        p=array(attr["POSITION"])
        faces=array(surface["indices"]).reshape(-1,3)
        edges=p[faces[:,1:]]-p[faces[:,:1]]
        area=np.cross(edges[:,0],edges[:,1])
        result=np.zeros_like(p)
        for i in range(3):
            np.add.at(result,faces[:,i],area)
        array(attr["NORMAL"])[:]=normalized(result)
        bounds(attr["POSITION"])

    for name in ("LeftLid","RightLid","Inner mouth"):
        surface=surfaces[name]
        p=array(surface["attributes"]["POSITION"])
        delta_idx=surface["targets"][0]["POSITION"]
        delta=array(delta_idx)
        rest=project(p)
        delta[:,2]+=project(p+delta)-rest
        p[:,2]+=rest
        bounds(delta_idx)
        normals(surface)
    grid[:,:,2]+=correction
    normals(surfaces["Weathered skin"])

    for name in ("Winter wolfskin","Pelt tips","Guard hairs"):
        surface=surfaces[name]
        p=array(surface["attributes"]["POSITION"])
        x,y,z=p.T
        side=np.clip((np.abs(x)-.056)/.141,0,1)
        # Lay the long guard hairs over the upper lamellae; retain the throat opening.
        y+=.049*side
        x+=np.sign(x)*.018*side
        z+=np.maximum(0,z)*.20*side
        normals(surface)

    extras["winterPortrait"]=1
    header=json.dumps(doc,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    path.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(binary))+
                     struct.pack("<II",len(header),0x4e4f534a)+header+
                     struct.pack("<II",len(binary),0x004e4942)+binary)


if __name__ == "__main__":
    refine(MODEL)
