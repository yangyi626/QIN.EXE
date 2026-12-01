"""Indexed mesh construction used by the environment authoring tools."""
from collections import defaultdict
from math import pi
import numpy as np

TAU = 2 * pi

def normalized(vectors):
    return vectors / np.maximum(1e-10, np.linalg.norm(vectors, axis=-1, keepdims=True))


class Geometry:
    def __init__(self):
        self.parts = defaultdict(list)

    def add(self, surface, points, indices, uv, tint=1.0):
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        indices = np.asarray(indices, dtype=int).reshape(-1, 3)
        edges = points[indices[:, 1:]] - points[indices[:, :1]]
        normals = np.zeros_like(points)
        areas = np.cross(edges[:, 0], edges[:, 1])
        for i in range(3):
            np.add.at(normals, indices[:, i], areas)
        colors = np.broadcast_to(np.asarray(tint), points.shape).copy()
        self.parts[surface].append((points, normalized(normals), np.asarray(uv).reshape(-1, 2), colors, indices))

    def face(self, surface, points, outward, uv=None, tint=1.0):
        p = np.asarray(points)
        if uv is None:
            axis = np.argmax(np.abs(outward))
            uv = p[:, [0, 2]] if axis == 1 else np.stack((p[:, 0 if axis == 2 else 2], -p[:, 1]), axis=-1)
        indices = [[0, i, i + 1] for i in range(1, len(p) - 1)]
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), outward) < 0:
            indices = [f[::-1] for f in indices]
        self.add(surface, p, indices, uv, tint)

    def grid(self, surface, points, uv, tint=1.0, reverse=False):
        rows, cols = points.shape[:2]
        a = np.arange((rows - 1) * cols).reshape(rows - 1, cols)[:, :-1].ravel()
        indices = np.concatenate([np.stack((a, a + 1, a + cols), -1),
                                  np.stack((a + 1, a + cols + 1, a + cols), -1)])
        self.add(surface, points, indices[:, ::-1] if reverse else indices, uv, tint)

    def box(self, surface, center, size, bevel=.025, tint=1.0):
        x, y, z = center
        a, h, b = np.array(size) / 2
        cut = min(bevel, a * .35, b * .35, h * .6)
        rings = []
        for dy, inset in [(-h, cut), (-h + cut, 0), (h - cut, 0), (h, cut)]:
            w, d = a - inset, b - inset
            chamfer = min(cut, w * .24, d * .24)
            ring = [(w-chamfer,d), (-w+chamfer,d), (-w,d-chamfer), (-w,-d+chamfer),
                    (-w+chamfer,-d), (w-chamfer,-d), (w,-d+chamfer), (w,d-chamfer)]
            rings.append(np.array([[x + px, y + dy, z + pz] for px, pz in ring]))
        self.face(surface, rings[0], [0,-1,0], tint=tint)
        self.face(surface, rings[-1], [0,1,0], tint=tint)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(8):
                j = (i + 1) % 8
                points = np.array([lo[i], lo[j], hi[j], hi[i]])
                outward = points.mean(0) - [x, (lo[i,1]+hi[i,1])/2, z]
                self.face(surface, points, outward, tint=tint)

    def lathe(self, surface, x, z, profile, sides=48, repeats=1, tint=1.0):
        # The profile is ordered from the foot to the rim. Reversing it makes an inner wall.
        a = np.linspace(0, TAU, sides+1)
        radii, levels = np.array(profile).T
        radius = radii[:,None]
        y = np.broadcast_to(levels[:,None], (len(profile), len(a)))
        points = np.stack((x+radius*np.sin(a), y, z+radius*np.cos(a)), -1)
        u = np.broadcast_to(a/TAU*repeats, y.shape)
        v = 1 - (y-y.min())/max(.001,float(np.ptp(y)))
        self.grid(surface, points, np.stack((u,v),-1), tint)

    def tube(self, surface, path, radius, sides=9):
        path=np.asarray(path,dtype=float)
        tangents=normalized(np.gradient(path,axis=0))
        ref=np.eye(3)[np.argmin(np.abs(tangents),axis=1)]
        # Transport one normal around bends so the rings do not twist at tangent changes.
        right=np.empty_like(tangents)
        right[0]=normalized(np.cross(tangents[0],ref[0]))
        for i in range(1,len(path)):
            right[i]=normalized(right[i-1]-np.dot(right[i-1],tangents[i])*tangents[i])
        up=np.cross(tangents,right)
        angles=np.linspace(0,TAU,sides+1)
        points=path[:,None,:]+np.asarray(radius).reshape(-1,1,1)*(right[:,None,:]*np.cos(angles)[None,:,None]+up[:,None,:]*np.sin(angles)[None,:,None])
        u,v=np.meshgrid(angles/TAU,np.linspace(0,1,len(path)))
        self.grid(surface,points,np.stack((u,v),-1))


def export_mesh(path, geometry, materials, alpha_cutoffs=None, poses=None, metallic=None):
    """Write one glTF mesh. Each material specifies a base colour, image, roughness and normal map."""
    import json
    import struct

    binary = bytearray()
    doc = {k: [] for k in ("bufferViews","accessors","images","textures","materials")}
    primitives = []

    def attribute(array, kind):
        array = np.ascontiguousarray(array, dtype="<u4" if kind == "SCALAR" else "<f4")
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=array.nbytes))
        binary.extend(array.tobytes())
        item = dict(bufferView=view, type=kind, count=len(array), componentType=5125 if kind=="SCALAR" else 5126)
        if kind == "VEC3":
            item.update(min=array.min(0).tolist(), max=array.max(0).tolist())
        doc["accessors"].append(item)
        return len(doc["accessors"])-1

    def texture(uri):
        image = {"uri":uri}
        if image not in doc["images"]:
            doc["textures"].append({"source":len(doc["images"])})
            doc["images"].append(image)
        return {"index":doc["images"].index(image)}

    for name, parts in geometry.parts.items():
        colour, image, roughness, normal = materials[name]
        pbr = dict(baseColorFactor=[*colour,1], metallicFactor=(metallic or {}).get(name,0), roughnessFactor=roughness)
        if image:
            pbr["baseColorTexture"] = texture(image)
        material = dict(name=name,pbrMetallicRoughness=pbr,doubleSided=True)
        if alpha_cutoffs and name in alpha_cutoffs:
            material.update(alphaMode="MASK", alphaCutoff=alpha_cutoffs[name])
        if normal:
            material["normalTexture"] = {**texture(normal),"scale":.52}
        doc["materials"].append(material)
        positions, normals, uv, tint, faces = zip(*parts)
        starts = np.cumsum([0]+[len(points) for points in positions[:-1]])
        primitives.append({
            "material":len(doc["materials"])-1,
            "attributes":{key:attribute(np.concatenate(pieces),kind) for key,kind,pieces in [
                ("POSITION","VEC3",positions),("NORMAL","VEC3",normals),("TEXCOORD_0","VEC2",uv),("COLOR_0","VEC3",tint)]},
            "indices":attribute(np.concatenate([f+start for f,start in zip(faces,starts)]).ravel(),"SCALAR")})
        if poses:
            targets = []
            for pose in poses.values():
                deformed = pose.parts[name]
                targets.append({key:attribute(np.concatenate([end[channel]-rest[channel]
                    for rest,end in zip(parts,deformed,strict=True)]),"VEC3")
                    for key,channel in [("POSITION",0),("NORMAL",1)]})
            primitives[-1]["targets"]=targets
    doc.update(asset={"version":"2.0","generator":"Qin environment workshop"},scene=0,
               scenes=[{"nodes":[0]}],nodes=[{"mesh":0,"name":path.stem}],
               meshes=[{"name":path.stem,"primitives":primitives}],buffers=[{"byteLength":len(binary)}])
    if poses:
        doc["meshes"][0].update(weights=[0.0]*len(poses),extras={"targetNames":list(poses)})
    header=json.dumps(doc,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    path.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(binary))+
                     struct.pack("<II",len(header),0x4e4f534a)+header+
                     struct.pack("<II",len(binary),0x004e4942)+binary)
