"""Rebuild the winter riverbank from its two registered rock faces. Requires NumPy."""
import json
from pathlib import Path
import struct

import numpy as np

from gltf_mesh import Geometry, export_mesh, normalized

MODEL = Path(__file__).resolve().parents[2] / 'assets/models/steppe_ranges.glb'
FACES = ('steppe_schist', 'steppe_nearstone')
CUT = 'Exposed schist'
SEDGE = 'Winter sedge'


def load_surveys():
    raw = MODEL.read_bytes()
    size = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + size])
    data = raw[28 + size:]

    def array(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        width = {'SCALAR': 1, 'VEC3': 3, 'VEC2': 2}[a['type']]
        dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        return np.frombuffer(data, dtype, a['count'] * width,
                             view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, width)

    mesh, materials, faces = Geometry(), {}, {}
    for primitive in doc['meshes'][0]['primitives']:
        material = doc['materials'][primitive['material']]
        name = material['name']
        if name in (CUT, SEDGE):
            continue
        pbr = material['pbrMetallicRoughness']
        tex = doc['textures'][pbr['baseColorTexture']['index']]['source']
        materials[name] = (pbr['baseColorFactor'][:3], doc['images'][tex]['uri'], pbr['roughnessFactor'], None)
        fields = [array(primitive['attributes'][key]) for key in ['POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0']]
        indices = array(primitive['indices']).reshape(-1, 3)
        if name == 'Slate':
            # The original material also closes the two northern mountain ranges.
            indices = indices[np.all(fields[0][indices, 2] < 0, axis=1)]
            used, renumbered = np.unique(indices, return_inverse=True)
            fields = [field[used] for field in fields]
            indices = renumbered.reshape(-1, 3)
        mesh.parts[name].append((*fields, indices))
        if name in FACES:
            faces[name] = fields[0].reshape(30, -1, 3)
    return mesh, materials, faces


def stone_uv(points):
    return np.stack((points[..., 0] * .68 + points[..., 2] * .31,
                     -points[..., 1] * 1.45 + points[..., 2] * .65), axis=-1)


def flake(mesh, rng, center, width, depth, height, yaw):
    # Splits follow two joint sets: the long edge runs along the outcrop and
    # the tilted upper face exposes a broad bed between its weathered edges.
    count = int(rng.integers(7, 11))
    angle = (np.arange(count) + rng.uniform(-.2, .2, count)) * 2 * np.pi / count
    unit = np.stack((np.cos(angle), np.sin(angle)), axis=-1)
    ring = np.sign(unit) * np.abs(unit) ** .70 * rng.uniform(.80, 1.07, (count, 1))
    ring *= [width, depth]
    strike = np.array([np.cos(yaw), np.sin(yaw)])
    across = np.array([-strike[1], strike[0]])
    footprint = ring[:, :1] * strike + ring[:, 1:] * across
    dip = .38 * ring[:, 0] + .16 * ring[:, 1]
    dip *= min(1, height / (np.ptp(dip) + .01))
    top = height + dip + rng.uniform(-.075, .075, count) * height
    shear = (.33 * strike - .12 * across) * height
    rows = []
    brightness = rng.uniform(.80, 1.05)
    for rise, radius in [(-.28, .79), (.17, 1.), (.67, .98), (.88, .94), (1., .75)]:
        xz = center[[0, 2]] + radius * footprint + rise * shear
        rows.append(np.column_stack((xz[:, 0], center[1] + rise * top, xz[:, 1])))
    for i in range(count):
        j = (i + 1) % count
        outward = [footprint[i, 0] + footprint[j, 0], 0, footprint[i, 1] + footprint[j, 1]]
        for bottom, upper in zip(rows, rows[1:]):
            face = np.array([bottom[i], bottom[j], upper[j], upper[i]])
            mesh.face(CUT, face, outward, uv=stone_uv(face), tint=brightness)
    mesh.face(CUT, rows[-1], [0, 1, 0], uv=stone_uv(rows[-1]), tint=brightness)


def sedge(mesh, rng, root, size):
    for _ in range(rng.integers(7, 15)):
        yaw = rng.uniform(0, 2 * np.pi)
        along = np.array([np.cos(yaw), 0, np.sin(yaw)])
        across = np.array([-along[2], 0, along[0]])
        height = size * rng.uniform(.46, 1.43)
        t = np.linspace(0, 1, 7)
        base = root + along * rng.uniform(0, .053)
        centers = (base + (height * (.29 * t + .92 * t * t))[:, None] * along
                   + (height * (1.51 * t - .63 * t * t))[:, None] * [0, 1, 0])
        width = (.012 + .013 * size) * (1 - .98 * t ** 1.38)
        # A folded blade has a lit and a shaded half even in silhouette.
        blade = np.stack((centers - width[:, None] * across, centers + .42 * width[:, None] * along,
                          centers + width[:, None] * across), axis=1)
        uv = np.stack(np.meshgrid([0, .5, 1.], t), axis=-1)
        mesh.grid(SEDGE, blade, uv, tint=rng.uniform(.49, .98))


def apron(mesh, face, rng, spread):
    edge = np.concatenate((face[1:, 0][::-1], face[0], face[1:, -1]))
    # Smooth the horizontal normals near the corners where side and crest meet.
    edge_xz = edge[:, [0, 2]]
    pads = np.pad(edge_xz, ((4, 4), (0, 0)), mode='edge')
    tangent = normalized(pads[8:] - pads[:-8])
    outward = np.column_stack((tangent[:, 1], -tangent[:, 0]))
    x, y, z = edge.T
    width = spread * (.97 + .10 * np.sin(2.7 * x + z) + .07 * np.cos(z * 3.1))
    width *= np.clip((y + .65) / .80, .08, 1.)
    feet = -.58 - .12 * np.cos(3 * x)
    rows = []
    for t in np.linspace(0, 1, 43):
        level = (1 - t) * y + t * feet
        phase = (level - .42 * x + .24 * z) * 2.1 + .10 * np.sin(x * 2.4)
        foliation = np.sin(2 * np.pi * phase)
        ledge = .10 * foliation + .085 * np.maximum(0, foliation) ** 3
        fault = np.exp(-10 * np.sin(2.1 * x - .65 * level + .30 * z) ** 2)
        offset = width * (t ** .88 + np.sin(np.pi * t) * (ledge - .13 * fault))
        xz = edge_xz + outward * offset[:, None]
        rows.append(np.column_stack((xz[:, 0], level, xz[:, 1])))
    surface = np.asarray(rows)
    mesh.grid(CUT, surface, stone_uv(surface))
    # Align the large blades with the strata. Outer chips bury their bases
    # in the soil; the survey lip stays on its reference-camera silhouette.
    for i in range(3, len(edge) - 3, 3):
        if y[i] < .18:
            continue
        for tier in range(3):
            t = rng.uniform(.18, .85) if tier < 2 else rng.uniform(.80, .97)
            j = round(t * (len(surface) - 1))
            center = surface[j, i].copy()
            large = rng.uniform(.38, .85) if tier == 0 else rng.uniform(.15, .39)
            center[1] -= .28 * large
            flake(mesh, rng, center, large, large * rng.uniform(.36, .63),
                  large * rng.uniform(.46, .89), rng.uniform(-.48, .12))
    for i in range(7, len(edge) - 7, 8):
        if y[i] > .48 and rng.random() < .70:
            j = rng.integers(8, 28)
            base = surface[j, i].copy()
            base[1] -= .055
            sedge(mesh, rng, base, rng.uniform(.19, .51))
    # Low shingle clusters at the foot, with the same dip as their parent bed.
    for i in range(5, len(edge) - 5, 9):
        if y[i] < .36:
            continue
        for _ in range(5):
            d = rng.uniform(.75, 1.15)
            xz = edge_xz[i] + outward[i] * width[i] * d + rng.uniform(-.28, .28, 2)
            size = rng.uniform(.09, .32)
            # Embed the toe below the lowest surveyed soil and expose only
            # the thick upper course near the high bank.
            flake(mesh, rng, np.array([xz[0], -.34, xz[1]]), size, .63 * size,
                  .45 + .5 * size, rng.uniform(-.7, .25))


def river_stones():
    # Individual stones are instanced at their own terrain height. A single
    # baked cluster would hang over the ice on the steeper parts of the bank.
    material = {CUT: ([.90, .88, .85], 'environment/steppe_bedrock.jpg', .91, None)}
    rng = np.random.default_rng(8174)
    shard = Geometry()
    flake(shard, rng, np.array([0., -.16, 0.]), .76, .39, .58, -.19)
    export_mesh(MODEL.with_name('steppe_split_stone.glb'), shard, material)

    pebble = Geometry()
    angle, level = np.meshgrid(np.linspace(0, 2 * np.pi, 19),
                               [-1.52, -1.25, -.82, -.39, 0, .46, .85, 1.22, 1.56])
    belt = np.cos(level) * (1 + .072 * np.sin(3 * angle + .63) + .041 * np.sin(5 * angle))
    x = .72 * belt * np.cos(angle)
    z = .49 * belt * np.sin(angle)
    y = -.038 + .37 * np.sin(level) + .14 * x - .10 * z
    points = np.stack((x, y, z), axis=-1)
    pebble.grid(CUT, points, stone_uv(points), reverse=True)
    export_mesh(MODEL.with_name('steppe_stream_pebble.glb'), pebble, material)


def build():
    mesh, materials, faces = load_surveys()
    materials[CUT] = ([1, 1, 1], 'environment/steppe_bedrock.jpg', .95, None)
    materials[SEDGE] = ([.52, .33, .14], None, .98, None)
    rng = np.random.default_rng(71530)
    for name, spread in zip(FACES, [1.70, 1.03]):
        apron(mesh, faces[name], rng, spread)
    export_mesh(MODEL, mesh, materials)
    river_stones()


if __name__ == '__main__':
    build()
