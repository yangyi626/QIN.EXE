"""Build the mounted winter sentry in the cavalry mount's local, metre-scale coordinates."""
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
STUDY = ROOT / "docs/art/steppe-scout-study.jpg"
BIT_Y, BIT_Z = 1.39482, -.86428
PALM_Y, PALM_Z = 1.425, -.238
GRIP_OFFSET = .139  # clear the 0.192-metre half-width of the neck at rein height
TAU = 2 * np.pi
# Landmarks from the matched frontal and profile studies (source pixels).
# y, frontal half-width, tip of the profile, rear of the profile.
LANDMARKS = np.array([
    (4, 4, 974, 985), (25, 56, 902, 1045), (66, 135, 819, 1109),
    (128, 185, 743, 1161), (166, 204, 659, 1174), (215, 232, 645, 1193),
    (265, 249, 643, 1191), (289, 249, 656, 1192), (313, 242, 679, 1197),
    (345, 225, 690, 1199), (364, 214, 685, 1198), (394, 175, 665, 1195),
    (428, 173, 645, 1192), (454, 169, 641, 1189), (472, 165, 661, 1185),
    (498, 159, 680, 1173), (521, 154, 672, 1154), (548, 145, 686, 1123),
    (578, 130, 689, 1047), (605, 103, 691, 973), (622, 75, 713, 908),
    (635, 20, 763, 847),
]).T


def head_section(angle, row):
    level, widths, fronts, backs = LANDMARKS
    width, front, rear = [np.interp(row, level, v) for v in (widths, fronts, backs)]
    x = width * np.sin(angle)
    cos = np.cos(angle)
    # Keep the bridge and tip narrow. The cheek follows a smooth separate profile.
    cheek = np.interp(row, [4, 265, 313, 345, 395, 454, 500, 548, 605, 635],
                      [974, 643, 679, 702, 711, 714, 711, 707, 710, 763])
    nasal = np.exp(-(x / 42) ** 2)
    side_front = front + np.maximum(0, cheek - front) * (1 - nasal)
    ear = front * .39 + rear * .61
    depth = ear - np.maximum(cos, 0) * (ear - side_front) + np.maximum(-cos, 0) * (rear - ear)
    return x, depth


def swatches():
    study = Image.open(STUDY).convert("RGB")
    # Mirror each crop at its edges for continuous sampling around sleeves and fingers.
    for name, box in {"glove":(1370,357,1416,408), "coat":(1065,818,1128,871),
                      "cuff":(1692,646,1748,712)}.items():
        tile = np.asarray(study.crop(box))
        mean = tile.mean(axis=(0,1))
        tile = np.clip(mean + (tile-mean)*.63,0,255).astype("uint8")
        tile = np.concatenate((tile,tile[:,::-1]),axis=1)
        tile = np.concatenate((tile,tile[::-1]),axis=0)
        Image.fromarray(tile).save(MODELS / f"materials/watch_scout_{name}.jpg", quality=96)


def head(geo):
    photo = np.asarray(Image.open(STUDY).convert("RGB"))
    def sample(x, y):
        return photo[np.rint(y).astype(int), np.rint(x).astype(int)].astype(float)
    def coordinates(cols, rows):
        return np.meshgrid(np.linspace(-np.pi, np.pi, cols), np.linspace(4, 635, rows))
    angle, row = coordinates(1024, 640)
    x, depth = head_section(angle, row)
    weight = np.clip((np.abs(angle) - .47) / .75, 0, 1)
    weight = (weight ** 2 * (3 - 2 * weight))[..., None]
    color = sample(308 + x * .98, row) * (1 - weight) + sample(depth, row) * weight
    Image.fromarray(color.astype("uint8")).save(MODELS / "materials/watch_scout_head.jpg", quality=94)
    angle, row = coordinates(81, 71)
    x, depth = head_section(angle, row)
    points = np.stack((x * .000414, 2.057 - row * .000405, .07 + (depth - 930) * .000385), -1)
    geo.grid("Sentry", points, np.stack((angle / TAU + .5, (row - 4) / 631), -1))


def loft(geo, mat, sections):
    rings = np.asarray(sections)
    angle, height = np.meshgrid(np.linspace(0, TAU, 35), rings[:, 0])
    points = np.stack((rings[:, 1, None] * np.sin(angle), height,
                       rings[:, 2, None] * np.cos(angle) + rings[:, 3, None]), -1)
    geo.grid(mat, points, np.stack((angle / TAU, 1 - (height - height.min()) / np.ptp(height)), -1))


def strap(geo, s):
    t = np.linspace(0, 1, 38)
    sag = np.sin(np.pi * t)
    points = np.stack((s * (.07325 + (.096 + GRIP_OFFSET - .07325) * t + .067 * sag),
                       BIT_Y + (PALM_Y - BIT_Y) * t - .105 * sag,
                       BIT_Z + (PALM_Z - BIT_Z) * t), -1)
    points = np.vstack((points, [s*(.096+GRIP_OFFSET), PALM_Y-.020, PALM_Z+.012],
                        [s*(.096+GRIP_OFFSET), PALM_Y-.048, PALM_Z+.012], [s*(.089+GRIP_OFFSET), PALM_Y-.078, PALM_Z+.018]))
    # Orient the flat strap edge-on to the horse's neck; bevel both edges.
    tangent = np.gradient(points, axis=0)
    width = np.stack((np.zeros(len(points)), tangent[:, 2], -tangent[:, 1]), -1)
    width /= np.linalg.norm(width, axis=1, keepdims=True)
    section = np.array([[-.0015,-.0047],[-.0007,-.006],[.0007,-.006],[.0015,-.0047],
                        [.0015,.0047],[.0007,.006],[-.0007,.006],[-.0015,.0047],[-.0015,-.0047]])
    rings = points[:, None] + section[:, :1] * np.array([1, 0, 0]) + section[:, 1:] * width[:, None]
    u, v = np.meshgrid(np.linspace(0, 1, len(section)), np.linspace(0, 4, len(points)))
    geo.grid("Bridle", rings, np.stack((u, v), -1))


def rider(geo):
    loft(geo, "Quilt", [(1.16,.188,.143,.17),(1.32,.176,.142,.145),(1.55,.194,.146,.122),
                        (1.70,.194,.130,.103),(1.76,.123,.096,.09),(1.79,.066,.061,.081)])
    loft(geo, "Wool", [(1.71,.185,.136,.098),(1.74,.15,.14,.091),(1.78,.102,.115,.082),
                       (1.815,.085,.091,.078),(1.84,.065,.062,.08)])
    # The winter mantle drapes over the sleeve heads and opens below the throat.
    angle,t = np.meshgrid(np.linspace(-np.pi,np.pi,77), np.linspace(0,1,24))
    width = .065 + .171 * np.sin(t*np.pi*.48)
    depth = .068 + .083 * t
    folded = .005 * np.cos(13*angle + 2*t) * t
    y = 1.82 - t**1.6 * (.085 + .075*np.abs(np.sin(angle)) + .038*np.maximum(np.cos(angle),0))
    shell = np.stack(((width+folded)*np.sin(angle),y,.087+(depth+folded)*np.cos(angle)),-1)
    geo.grid("Wool",shell,np.stack((3*angle/TAU,t),-1),reverse=True)
    loft(geo,"Cuff",[(1.331,.179,.144,.143),(1.34,.182,.147,.143),(1.369,.184,.146,.143)])
    for s in (-1,1):
        def tube(material, path, radius, sides=12):
            points = np.array(path, dtype=float)
            if material in ("Gloves", "Cuff"):
                points[:,0] += GRIP_OFFSET
            elif material == "Quilt" and points[0,1] > 1.5:
                points[:,0] += np.interp(points[:,2], [-.192,-.098,.030,.073,.095], [GRIP_OFFSET,.095,.029,.017,0])
            geo.tube(material, points * [s,1,1], radius, sides)
        tube("Quilt",[(.105,1.27,.18),(.227,1.17,.09),(.245,1.04,-.10)],[.104,.089,.075])
        tube("Boots",[(.245,1.07,-.10),(.249,.82,-.04),(.25,.73,-.10),(.252,.70,-.17),
                      (.252,.694,-.245)],[.069,.053,.05,.055,.023])
        tube("Quilt",[(.120,1.731,.097),(.164,1.723,.094),(.193,1.694,.088),(.207,1.61,.073),(.216,1.50,.030),
                      (.162,1.463,-.098),(.110,1.435,-.192)],[.046,.063,.071,.07,.067,.054,.042])
        tube("Cuff",[(.125,1.448,-.158),(.113,1.439,-.187),(.105,1.431,-.204)],[.046,.045,.036])
        tube("Gloves",[(.105,1.431,-.196),(.107,1.426,-.218),(.110,1.428,-.239),
                       (.111,1.431,-.249)],[.026,.029,.026,.017])
        # Four independently curled fingers, little finger closest to the strap tail.
        for i, length in enumerate((1,1,.95,.82)):
            y = 1.446 - .0128 * i
            z = -.245 + i * .004
            tube("Gloves",[(.116,y,z),(.110,y+.002,z-.016*length),(.098,y,z-.023*length),
                           (.086,y-.004,z-.018*length),(.085,y-.006,z-.009*length)],
                 [.009,.0095,.0084,.0075,.0038], 10)
        tube("Gloves",[(.093,1.441,-.215),(.083,1.45,-.228),(.080,1.449,-.242),
                       (.086,1.442,-.252),(.094,1.438,-.252)],[.013,.012,.011,.009,.005])
        strap(geo, s)
    head(geo)


def animate(path):
    data = path.read_bytes()
    end = 20 + struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:end])
    binary = bytearray(data[end+8:])
    mesh = doc["meshes"][0]
    mesh.update(weights=[0,0], extras={"targetNames":["Look across camp","Gather reins"]})
    def delta(values):
        values = values.astype("<f4")
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=values.nbytes))
        binary.extend(values.tobytes())
        doc["accessors"].append(dict(bufferView=view, type="VEC3", componentType=5126, count=len(values),
                                     min=values.min(0).tolist(), max=values.max(0).tolist()))
        return len(doc["accessors"]) - 1
    for surface in mesh["primitives"]:
        name = doc["materials"][surface["material"]]["name"]
        attr = doc["accessors"][surface["attributes"]["POSITION"]]
        start = doc["bufferViews"][attr["bufferView"]]["byteOffset"]
        points = np.frombuffer(bytes(binary[start:start+attr["count"]*12]), "<f4").reshape(-1,3)
        x,y,z = points.T
        turn = np.zeros_like(points)
        if name == "Sentry":
            angle = .29
            turn[:,0] = (np.cos(angle)-1)*x + np.sin(angle)*(z-.08)
            turn[:,2] = -np.sin(angle)*x + (np.cos(angle)-1)*(z-.08)
        weight = np.zeros_like(x)
        if name in ("Cuff","Gloves","Quilt"):
            weight = np.clip((.028-z)/.224,0,1) * (y>1.35)
        elif name == "Bridle":
            # Use ring centres so every corner on the bit stays fixed, including bevels.
            weight = np.repeat(np.r_[np.linspace(0,1,38),1,1,1],9)
            weight = np.tile(weight, len(x)//len(weight))
        gather = np.stack((-.012*np.sign(x)*weight,.034*weight,.039*weight),-1)
        surface["targets"] = [{"POSITION":delta(turn)},{"POSITION":delta(gather)}]
    doc["buffers"][0]["byteLength"]=len(binary)
    header=json.dumps(doc,separators=(",",":")).encode()
    header+=b" "*(-len(header)%4)
    path.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(binary))+
                     struct.pack("<II",len(header),0x4e4f534a)+header+
                     struct.pack("<II",len(binary),0x004e4942)+binary)


if __name__ == "__main__":
    geo = Geometry()
    swatches()
    rider(geo)
    surface = {
        "Sentry": ([1,1,1],"materials/watch_scout_head.jpg",.86,None),
        "Wool": ([.54,.50,.44],"materials/watch_guard_hair.jpg",.93,None),
        "Quilt": ([.90,.88,.85],"materials/watch_scout_coat.jpg",.91,None),
        "Boots": ([.14,.10,.076],"materials/tooling.png",.73,None),
        "Gloves": ([.94,.72,.50],"materials/watch_scout_glove.jpg",.77,None),
        "Cuff": ([.87,.82,.75],"materials/watch_scout_cuff.jpg",.86,None),
        "Bridle": ([.17,.10,.063],"materials/tooling.png",.62,None),
    }
    output = MODELS / "watch_mounted_scout.glb"
    export_mesh(output,geo,surface)
    animate(output)
