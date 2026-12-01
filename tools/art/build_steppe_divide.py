"""Build the three connected watershed ridges around the steppe. Requires NumPy and Pillow."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
ART = ROOT / "docs/modeling-review"
SURFACE = "Snow-worn watershed"
ATLAS_WIDTH = 4096
ATLAS_HEIGHT = 768
# Vertical survey coordinate and its sightline slope above the prairie.
# The distant divide rises steeply. The close moraine spreads towards the eye.
PICTURE_ROWS = [0, .18, .36, .49, .60, .72, .86, 1.]
SIGHTLINE = [.375, .264, .157, .089, .050, .025, -.003, -.037]

# Points are surveyed on the 1086 x 362 working drawings. The top ridge is
# measured from their alpha. These are the visible divides of the two lower ranges.
WEST = ("草原侧后方山脊-补充设定.png", [
    [(0,178),(58,163),(112,150),(164,149),(184,155),(223,172),(280,148),
     (300,143),(326,156),(352,171),(380,153),(400,160),(444,180),(475,186),
     (500,180),(540,173),(576,161),(608,161),(659,146),(704,129),(741,119),
     (767,130),(800,151),(837,148),(905,122),(945,135),(985,145),(1035,156),(1086,141)],
    [(0,247),(38,238),(69,221),(102,207),(143,217),(171,224),(217,214),
     (255,198),(290,201),(337,188),(389,206),(435,212),(476,229),(541,241),
     (592,222),(625,199),(667,187),(698,180),(750,188),(785,207),(810,194),
     (860,175),(908,182),(960,204),(1000,191),(1057,162),(1086,157)]])
SOUTH = ("草原背向山口-补充设定.png", [
    [(0,100),(48,119),(100,146),(148,147),(193,158),(243,167),(291,174),
     (343,179),(385,197),(430,206),(466,202),(517,178),(560,159),(603,169),
     (641,151),(685,162),(727,151),(768,151),(815,131),(855,123),(888,130),
     (928,141),(956,147),(1007,158),(1055,155),(1086,161)],
    [(0,162),(24,151),(64,176),(86,194),(143,193),(198,188),(242,205),
     (278,197),(301,190),(333,211),(359,199),(390,205),(433,229),(460,219),
     (508,196),(549,213),(581,192),(623,181),(667,200),(704,214),(740,196),
     (778,184),(811,198),(848,192),(873,177),(910,191),(951,205),(997,191),
     (1031,197),(1062,183),(1086,169)]])

EAST = ("草原东侧石脊-补充设定.png", [
    [(0,195),(50,176),(102,165),(140,151),(173,166),(213,190),(258,200),
     (282,171),(327,147),(375,157),(429,184),(453,177),(503,167),(556,161),
     (608,153),(670,144),(712,156),(762,152),(815,165),(873,159),(932,155),
     (1005,163),(1086,168)],
    [(0,209),(39,194),(72,204),(111,215),(157,219),(180,208),(230,196),
     (270,202),(312,208),(362,222),(413,219),(455,213),(481,216),(524,196),
     (573,212),(627,210),(691,222),(736,231),(777,237),(824,229),(865,218),
     (923,205),(973,201),(1016,216),(1061,201),(1086,196)]])


def smooth(start, end, value):
    t = np.clip((value - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


class Survey:
    def __init__(self, drawing, heading):
        name, contours = drawing
        art = Image.open(ART / name).convert("RGBA")
        alpha = np.asarray(art.getchannel("A"))
        top = np.argmax(alpha >= 224, axis=0)
        # Reject isolated translucent flecks and tuck the albedo inside the edge.
        top = np.median(np.array([np.roll(top, i) for i in range(-2, 3)]), axis=0)
        self.height, self.width = alpha.shape
        self.heading = heading
        self.x = np.linspace(0, 1086, self.width)
        curves = [top / (self.height - 1)]
        for points in contours:
            x, y = np.array(points).T
            curves.append(np.maximum(curves[-1] + .022, np.interp(self.x, x, y) / 362))
        self.curves = curves
        self.image = np.asarray(art.convert("RGB"))
        self.horizon = top.astype(int)
        self.luma = np.asarray(art.convert("RGB").filter(ImageFilter.GaussianBlur(7)).convert("L")) / 255

    def offset(self, angle):
        return (np.rad2deg(angle) - self.heading + 180) % 360 - 180

    def longitude(self, angle):
        return np.clip(.5 + self.offset(angle) / 128, .001, .999)

    def weight(self, angle):
        return 1 - smooth(56, 64, np.abs(self.offset(angle)))

    def sample(self, angle, depth, layer):
        u = self.longitude(angle)
        crest = np.interp(u * 1086, self.x, self.curves[layer])
        toe = (np.interp(u * 1086, self.x, self.curves[layer + 1]) + .11
               if layer < 2 else .96)
        v = crest + (toe - crest) * depth
        x = np.asarray(u * (self.width - 1), dtype=int)
        y = np.asarray(np.clip(v + .004, 0, 1) * (self.height - 1), dtype=int)
        return v, x, y


def survey_at(surveys, angle, depth, layer):
    combined = np.zeros((*angle.shape, 2))
    for survey in surveys:
        v, x, y = survey.sample(angle, depth, layer)
        combined += survey.weight(angle)[..., None] * np.stack((v, survey.luma[y, x]), axis=-1)
    return combined


def make_range(mesh, surveys, layer):
    # World azimuth is measured from north (-Z). Each lee slope folds back
    # behind the summit. Both feet descend beneath the continuous terrain.
    angle, depth = np.meshgrid(np.linspace(-np.pi, np.pi, 721), np.linspace(0, 1, 37))
    v, light = np.moveaxis(survey_at(surveys, angle, depth, layer), -1, 0)
    ridge_radius = [99., 73., 51.][layer]
    length = [26., 22., 18.][layer]
    phase = angle + .045 * np.sin(3 * angle - .5 * layer)
    spur = (2.3 * np.sin(7 * phase + layer) + 1.5 * np.cos(11 * angle - .8 * depth)
            + .65 * np.sin(21 * phase - 1.9 * depth))
    thalweg = np.sin(22 * phase + 2.8 * depth + .9 * np.sin(8 * angle - depth))
    incision = np.exp(-8 * thalweg ** 2) + .45 * np.exp(-11 * np.sin(37 * phase - 3 * depth) ** 2)
    rock_fold = (light - .45) * 2.4 + .75 * spur - .85 * incision
    radius = (ridge_radius + 3.3 * np.sin(4 * angle + layer) + .85 * np.sin(17 * phase)
              - length * depth + rock_fold * (.45 + .55 * np.sin(np.pi * depth)))
    # The photographed northern divide already carries the front camera's
    # registered peaks. Let the flanking ranges descend into its foothills.
    flank = smooth(27, 54, np.abs(np.rad2deg(angle)))
    rise = np.interp(v, PICTURE_ROWS, SIGHTLINE)
    compression = .13 + .87 * flank
    height = 1.6 + (radius + 13) * rise * compression
    height += np.sin(np.pi * depth) * (.05 * rock_fold - .055 * incision)
    height -= (2.2 if layer < 2 else 1.9) * smooth(.82, 1, depth)
    toe = np.stack((radius * np.sin(angle) - 2.1, height, 1.8 - radius * np.cos(angle)), axis=-1)
    crest = toe[0]
    slope = np.linspace(1, 0, 12)[:, None]
    rear_radius = radius[:1] + slope * (11.5 + 3.4 * np.sin(5 * phase[:1] + layer))
    rear_height = crest[:,1] + (-2.4 - crest[:,1]) * slope ** 1.14
    rear = np.stack((rear_radius * np.sin(angle[:1]) - 2.1, rear_height,
                     1.8 - rear_radius * np.cos(angle[:1])), axis=-1)
    points = np.concatenate((rear[:-1], toe))
    # Register colour by the actual elevation and bearing of each vertex.
    # All three ridges share a survey frame, including the folds between them.
    horizontal = np.hypot(points[..., 0] + 2.1, points[..., 2] - 1.8)
    tangent = (points[..., 1] - 1.6) / ((horizontal + 13) * compression[:1])
    v = np.interp(-tangent, -np.asarray(SIGHTLINE), PICTURE_ROWS)
    uv = np.stack((np.broadcast_to((angle[:1] + np.pi) / (2 * np.pi), v.shape),
                   np.clip(v, 0, .998)), axis=-1)
    mesh.grid(SURFACE, points, uv, reverse=True)


def build():
    surveys = [Survey(WEST, -63), Survey(EAST, 57), Survey(SOUTH, 177)]
    angle = (np.arange(ATLAS_WIDTH) + .5) * 2 * np.pi / ATLAS_WIDTH - np.pi
    v = (np.arange(ATLAS_HEIGHT)[:, None] + .5) / ATLAS_HEIGHT
    colors = np.zeros((ATLAS_HEIGHT, ATLAS_WIDTH, 3))
    for survey in surveys:
        x = (survey.longitude(angle) * (survey.width - 1)).astype(int)
        y = np.maximum((v * (survey.height - 1)).astype(int), survey.horizon[x] + 3)
        colors += survey.weight(angle)[None, :, None] * survey.image[y, x]
    atlas = Image.fromarray(np.uint8(np.clip(colors, 0, 255)))
    mesh = Geometry()
    for layer in range(3):
        make_range(mesh, surveys, layer)
    path = "environment/steppe_winter_divide.jpg"
    atlas.save(MODELS / path, quality=94, subsampling=0, optimize=True)
    export_mesh(MODELS / "steppe_winter_divide.glb", mesh, {SURFACE: ([1, 1, 1], path, .98, None)})


if __name__ == "__main__":
    build()
