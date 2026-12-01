"""Rebuild the Xianyang hall from its material swatches. Requires Python, NumPy and Pillow."""
from gltf_mesh import Geometry
from math import cos, pi, sin
from pathlib import Path
import json
import struct

import numpy as np
from PIL import Image, ImageFilter

MODELS = Path(__file__).resolve().parents[2] / "assets" / "models"
TAU = 2 * pi
COLUMN_X = 5.75
# Centre bay carries the heavier decorated piers. The approach widens at the lamps.
PIER_OFFSETS = (0, 0, -.35, .45, 0)
PIER_WIDTHS = (1, 1, 1.34, 1, 1)
BAYS = (-13.6, -7.1, -.6, 5.9, 12.4)
RELIEF = np.asarray(Image.open(MODELS / "environment/xianyang_relief.jpg").convert("L"), dtype=float) / 255

# Factors are linear glTF multipliers for the authored sRGB images.
SURFACES = {
    "Cinnabar lacquer": ("lacquer", [.86, .82, .79], .09, .55),
    "Smoke-dark timber": ("lacquer", [.44, .43, .43], .08, .61),
    "Cloud dragon casting": ("relief", [.61, .55, .43], .39, .57),
    "Aged bronze": ("bronze", [1, .96, .82], .62, .42),
    "Polished bronze lip": ("bronze", [1, .95, .76], .49, .29),
    "Aisle flagstones": ("slate", [.85,.84,.82], .042, .61),
    "Honed paving": ("slate", [.86, .84, .81], .045, .62),
    "Foundation stone": ("slate", [.74, .75, .76], .045, .77),
    "Warm plaster": ("environment/earthwall.jpg", [.23, .22, .21], 0, .9),
    "Graphite join": (None, [.025, .021, .018], 0, .89),
    "Grey tile": ("environment/pantiles.jpg", [.60, .69, .73], .025, .77),
    "Undyed rush": ("environment/grain_burlap.jpg", [.83, .66, .43], 0, .87),
    "Cinnabar silk": ("materials/silk_weave.png", [.21, .032, .024], 0, .87),
    "Recessed black lacquer": (None,[.004,.004,.004],.015,.81),
    "Chased pillar bronze": ("environment/xianyang_cloud_mount.jpg",[.94,.92,.88],.24,.47),
    "Throne repoussé": ("relief",[.50,.45,.32],.32,.56),
    "Writing bronze": ("environment/xianyang_writing_bronze.jpg",[.91,.93,.90],.29,.48),
    "Survey bed": ("environment/xianyang_survey_bed.jpg",[.86,.88,.87],.08,.78),
    "Signal glass": ("environment/xianyang_lantern_panel.jpg",[1.,1.,1.],.08,.32),
    "Map relief": ("environment/xianyang_relief_map.png", [1,1,1], .24, .52),
    "Bamboo memorial": ("environment/xianyang_memorial.jpg", [1,1,1], .01, .72),
    "Carbon": ("environment/watch_charcoal.jpg", [.32, .31, .31], 0, .91),
    "Celadon light": (None, [.18, .69, .66], .15, .25),
    "Hourglass crystal": (None, [.31, .87, .78], .10, .14),
}


class HallGeometry(Geometry):
    def collar(self, radius, bottom, height):
        u, v = np.meshgrid(np.linspace(0,1,193), np.linspace(0,1,25))
        angle = TAU*u
        y = bottom + height*v
        tex_u = u*4
        sample = RELIEF[np.minimum(((1-v)*(RELIEF.shape[0]-1)).astype(int),RELIEF.shape[0]-1),
                        (tex_u*(RELIEF.shape[1]-1)).astype(int) % (RELIEF.shape[1]-1)]
        r = radius+.013+.022*np.clip((sample-.13)*2.8,0,1)
        self.grid("Cloud dragon casting", np.stack((r*np.sin(angle),y,r*np.cos(angle)),-1),
                  np.stack((tex_u,1-v),-1))

class Hall:
    def __init__(self):
        self.meshes = {}
        self.instances = []

    def place(self, name, mesh, position=(0,0,0), yaw=0, scale=(1,1,1)):
        self.instances.append((name,mesh,position,yaw,scale))

    def export(self, destination):
        binary=bytearray()
        tree={k:[] for k in ("accessors","bufferViews","images","textures","materials","meshes","nodes")}
        tree.update(asset={"version":"2.0","generator":"Xianyang hall workshop"},scene=0,scenes=[{"nodes":[]}])
        def accessor(data, kind, target):
            dtype="<u4" if kind=="SCALAR" else "<f4"
            arr=np.ascontiguousarray(data,dtype=dtype)
            view=len(tree["bufferViews"])
            tree["bufferViews"].append(dict(buffer=0,byteOffset=len(binary),byteLength=arr.nbytes,target=target))
            binary.extend(arr.tobytes())
            result=dict(bufferView=view,componentType=5125 if kind=="SCALAR" else 5126,count=len(arr),type=kind)
            if kind=="VEC3":
                result.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
            tree["accessors"].append(result)
            return len(tree["accessors"])-1
        textures={}
        def texture(path):
            if path not in textures:
                textures[path]=len(textures)
                tree["images"].append({"uri":path})
                tree["textures"].append({"source":textures[path]})
            return {"index":textures[path]}
        for name,(swatch,color,metal,rough) in SURFACES.items():
            pbr=dict(baseColorFactor=color+[.36 if name=="Hourglass crystal" else 1],
                     metallicFactor=metal,roughnessFactor=rough)
            material=dict(name=name,pbrMetallicRoughness=pbr)
            if swatch:
                external="." in swatch
                pbr["baseColorTexture"]=texture(swatch if external else f"environment/xianyang_{swatch}.jpg")
                if not external:
                    material["normalTexture"]={**texture(f"environment/xianyang_{swatch}_n.png"),
                                               "scale": {"slate":.18, "relief":.51, "lacquer":.28, "bronze":.32}[swatch]}
            if name == "Aisle flagstones":
                material["occlusionTexture"] = {**texture("environment/xianyang_floor_ao.png"),"texCoord":1}
            if name=="Hourglass crystal":material.update(alphaMode="BLEND",doubleSided=True,emissiveFactor=[.023,.12,.11])
            if name=="Celadon light":material["emissiveFactor"]=[.21,.92,.83]
            tree["materials"].append(material)
        for name, geometry in self.meshes.items():
            primitives=[]
            for mat,pieces in geometry.parts.items():
                pos,norm,uv,tint,local=zip(*pieces)
                offsets=np.cumsum([0]+[len(v) for v in pos[:-1]])
                faces=np.concatenate([ind+base for ind,base in zip(local,offsets)])
                primitives.append(dict(material=list(SURFACES).index(mat),indices=accessor(faces.ravel(),"SCALAR",34963),
                    attributes={k:accessor(np.concatenate(v),typ,34962) for k,v,typ in [
                        ("POSITION",pos,"VEC3"),("NORMAL",norm,"VEC3"),("TEXCOORD_0",uv,"VEC2"),("COLOR_0",tint,"VEC3")]}))
                if mat == "Aisle flagstones":
                    vertices=np.concatenate(pos)
                    floor_uv=(vertices[:,[0,2]]+[11.8,19.6])/[23.6,36.5]
                    primitives[-1]["attributes"]["TEXCOORD_1"]=accessor(floor_uv,"VEC2",34962)
            tree["meshes"].append(dict(name=name,primitives=primitives))
        for name,mesh,position,yaw,scale in self.instances:
            tree["scenes"][0]["nodes"].append(len(tree["nodes"]))
            tree["nodes"].append(dict(name=name,mesh=list(self.meshes).index(mesh),translation=position,
                                      rotation=[0,sin(yaw/2),0,cos(yaw/2)],scale=scale))
        tree["buffers"]=[dict(byteLength=len(binary))]
        header=json.dumps(tree,separators=(",",":")).encode()
        header+=b" "*(-len(header)%4)
        destination.write_bytes(b"glTF"+struct.pack("<II",2,28+len(header)+len(binary))+
            struct.pack("<II",len(header),0x4e4f534a)+header+struct.pack("<II",len(binary),0x004e4942)+binary)


def corbel(m, center, span, depth, rise, along_z=False):
    """A dougong arm has a curved soffit and a level bearing for the next arm."""
    x,y,z=center
    xx=np.linspace(-span/2,span/2,31)
    ratio=np.abs(xx)/(span/2)
    lower=rise*(ratio**1.85)-.18
    top=rise+.11
    def point(u,v,w):
        return [x+w,y+v,z+u] if along_z else [x+u,y+v,z+w]
    for i in range(len(xx)-1):
        a,b=xx[i:i+2]; h,k=lower[i:i+2]
        for side in [-1,1]:
            d=side*depth/2
            points=[point(a,h,d),point(b,k,d),point(b,top,d),point(a,top,d)]
            normal=[side,0,0] if along_z else [0,0,side]
            m.face("Cinnabar lacquer",points,normal,[(a,.95-h),(b,.95-k),(b,.95-top),(a,.95-top)])
        m.face("Smoke-dark timber",[point(a,h,-depth/2),point(b,k,-depth/2),point(b,k,depth/2),point(a,h,depth/2)],[0,-1,0])
    for edge in [0,-1]:
        a,h=xx[edge],lower[edge]
        side=-1 if edge==0 else 1
        m.face("Aged bronze",[point(a,h,-depth/2),point(a,h,depth/2),point(a,top,depth/2),point(a,top,-depth/2)],
               [0,0,side] if along_z else [side,0,0])
    m.face("Smoke-dark timber",[point(a,top,b) for a,b in [(-span/2,-depth/2),(span/2,-depth/2),(span/2,depth/2),(-span/2,depth/2)]],[0,1,0])


def chased_mounts(m):
    # Coordinates trace the left pillar in the project painting, including the
    # separate cloud sprig. Remove the painted side-light before lighting it in 3D.
    art=Image.open(MODELS.parents[1]/"assets/cinematic/palace.jpg").convert("L")
    plate=art.crop((335,290,498,519)).resize((326,458),Image.Resampling.BICUBIC)
    intensity=np.asarray(plate,float)
    large=np.asarray(plate.filter(ImageFilter.GaussianBlur(18)),float)
    chase=np.clip(np.log((intensity+9)/(large+9)),-1.1,1.1)
    tone=np.clip(.39+.63*chase,0,1)[:,:,None]**1.35
    albedo=np.array([24,19,12])+tone*[165,133,93]
    Image.fromarray(np.uint8(albedo)).save(MODELS/"environment/xianyang_cloud_mount.jpg",quality=95)
    # Each cross-section gives the two edges of the cut bronze at that height.
    main=[[69,119,129],[74,106,140],[81,94,145],[90,93,151],[97,80,163],
          [108,74,173],[120,80,179],[131,78,169],[142,71,178],[153,78,182],
          [164,83,173],[173,79,156],[181,70,168],[192,66,182],[202,56,194],
          [214,50,204],[227,48,210],[242,43,215],[257,47,218],[269,51,215]]
    # The lateral bud meets a narrow stem below its fork.
    sprig=[[151,236,241],[154,232,248],[161,228,253],[170,220,250],[180,218,243],
           [191,215,235],[204,217,231],[218,218,226],[233,216,223],[254,214,222],[269,213,223]]
    bud=[[148,207,213],[153,201,218],[160,194,221],[167,198,221],
         [174,207,224],[184,213,225],[207,218,225]]
    for y_start,y_scale in [(.96,1.65),(5.80,-.61)]:
        for turn in range(4):
            mid=turn*np.pi/2
            for outline,rows,cols in [(main,56,30),(sprig,26,9),(bud,20,8)]:
                pixels=np.asarray(outline,float)
                yy=np.linspace(pixels[0,0],pixels[-1,0],rows)
                lo=np.interp(yy,pixels[:,0],pixels[:,1])
                hi=np.interp(yy,pixels[:,0],pixels[:,2])
                u=np.linspace(0,1,cols)[None,:]
                xx=lo[:,None]+(hi-lo)[:,None]*u
                y=np.broadcast_to(yy[:,None],xx.shape)
                uv=np.stack((xx/325,y/457),-1)
                h=y_start+(269-y)/200*y_scale
                shaft=np.interp(h,[.65,1.28,3.15,5.78,6.12],[.626,.62,.59,.55,.57])
                theta=mid+(xx-140)*.00480/shaft
                emboss=chase[np.rint(y).astype(int),np.rint(xx).astype(int)]
                radius=shaft+.019+.029*(emboss+1.1)/2.2+.016*np.sin(u*np.pi)
                pt=np.stack((radius*np.sin(theta),h,radius*np.cos(theta)),-1)
                m.grid("Chased pillar bronze",pt,uv,reverse=y_scale>0)
                for edge in [pt[:,0],pt[:,-1]]:
                    m.tube("Aged bronze",edge,.0058 if y_scale>0 else .0042,6)


def column():
    m=HallGeometry()
    for y,size in [(.085,(1.66,.17,1.66)),(.245,(1.44,.15,1.44)),(.35,(1.34,.09,1.34))]:
        m.box("Foundation stone",(0,y,0),size,.054)
    m.lathe("Cinnabar lacquer",0,0,[(.635,.38),(.626,.65),(.62,1.28),(.59,3.15),(.55,5.78),(.57,6.12)],64,2)
    m.collar(.623,.42,.47)
    m.collar(.554,5.76,.25)
    m.collar(.621,.90,.16)
    chased_mounts(m)
    for h,rad in [(.405,.67),(.89,.67),(.94,.655),(5.22,.59),(6.01,.604)]:
        m.lathe("Polished bronze lip",0,0,[(rad-.03,h-.035),(rad,h-.015),(rad+.005,h+.013),(rad-.024,h+.034)],64)
    for _,_,_,tint,_ in m.parts["Cinnabar lacquer"]:
        tint *= [.74,.84,.82]
    m.box("Smoke-dark timber",(0,6.08,0),(1.16,.27,1.16),.068)
    corbel(m,(0,6.04,0),2.23,.53,.46)
    for x in [-.84,.84]:
        m.box("Aged bronze",(x,6.62,0),(.44,.23,.58),.047)
        corbel(m,(x,6.73,0),1.42,.36,.25,True)
    corbel(m,(0,6.62,0),2.87,.51,.39)
    return m


def crossing():
    m=HallGeometry()
    for y,size,mat in [(7.26,(12.84,.56,.57),"Smoke-dark timber"),(7.58,(13.23,.14,.65),"Cinnabar lacquer")]:
        m.box(mat,(0,y,0),size,.037)
    for x in [-4.85,0,4.85]:
        width=3.52 if x==0 else 1.62
        for side in [-1,1]:
            z=side*.297
            m.face("Cloud dragon casting",[(x-width/2,7.12,z),(x+width/2,7.12,z),(x+width/2,7.44,z),(x-width/2,7.44,z)],
                   [0,0,side],[(0,.85),(1,.85),(1,.22),(0,.22)])
    for side in [-1,1]:
        corbel(m,(side*5.75,7.48,0),3.68,.48,.36,True)
    return m


def hall_floor():
    m=HallGeometry()
    rng=np.random.default_rng(2076)
    m.box("Graphite join",(0,-.16,-1.6),(23.4,.23,36.8),.025)
    # Broken bond on the side aisles, and independently cut, long central flags.
    for col in range(-6,7):
        x=col*1.78
        start=-19.5
        while start<16.7-.015:
            end=min(16.7,start+rng.uniform(1.32,2.07))
            m.box("Aisle flagstones",(x,-.039+(rng.random()-.5)*.004,(start+end)/2),
                  (1.768,.078,max(.011,end-start-.012)),.013,rng.uniform(.78,1))
            start=end
    for x in [-2.68,-2.63,2.63,2.68]:
        m.box("Aged bronze",(x,.003,-.97),(.021,.013,33.15),.003)
    return m


def screens():
    """One six-and-a-half metre side bay, with opaque lower panels and clerestory slats."""
    m=HallGeometry()
    m.box("Warm plaster",(0,4.40,0),(.24,8.80,6.50),.013)
    m.box("Smoke-dark timber",(0,7.88,0),(.35,1.82,6.53),.024)
    for z in [-3.2,0,3.2]:
        m.box("Cinnabar lacquer",(0,3.61,z),(.48,7.22,.23),.027)
    for h,d in [(.21,.41),(.67,.17),(3.61,.22),(4.67,.24),(6.39,.30),(6.99,.28)]:
        m.box("Smoke-dark timber",(0,h,0),(.46,d,6.5),.025)
    for z in [-1.6,1.6]:
        m.box("Cinnabar lacquer",(0,2.16,z),(.30,2.84,2.83),.038)
        for side in [-1,1]:
            x=side*.157
            m.face("Cloud dragon casting",[(x,1.77,z-.93),(x,1.77,z+.93),(x,2.59,z+.93),(x,2.59,z-.93)],
                   [side,0,0],[(0,.77),(1,.77),(1,.22),(0,.22)],.53)
        for dz in np.linspace(-1.19,1.19,7):
            m.box("Smoke-dark timber",(0,5.52,z+dz),(.34,1.53,.061),.009)
    for material,shade in [("Cinnabar lacquer",[.35,.44,.46]),("Warm plaster",[.49,.52,.52])]:
        for _,_,_,tint,_ in m.parts[material]:tint*=shade
    return m


def ceiling():
    m=HallGeometry()
    for x in [-9.2,-5.75,5.75,9.2]:
        m.box("Smoke-dark timber",(x,7.06,-.7),(.61,.74,36.4),.045)
    # Two high clerestories admit the light seen on the imperial screen and paving.
    for side in [-1,1]:
        m.box("Smoke-dark timber",(side*6.64,8.82,-.8),(10.32,.25,37.6),.035)
    start=-19.60
    for low, high in [(-11.16,-9.80),(-4.66,-3.30),(18.0,18.0)]:
        m.box("Smoke-dark timber",(0,8.82,(start+low)/2),(2.96,.25,low-start),.026)
        if low!=high:
            for side in [-1,1]:
                m.box("Aged bronze",(side*1.46,8.75,(low+high)/2),(.077,.20,high-low),.016)
        start=high
    for x in np.arange(-10.7,10.71,2.14):
        m.box("Cinnabar lacquer",(x,8.62,-.8),(.14,.18,37.6),.018)
    for z in np.arange(-18.43,17.7,1.625):
        m.box("Cinnabar lacquer",(0,8.48,z),(23.4,.25,.146),.025)
    return m


def steps_and_screen():
    m=HallGeometry()
    for number in range(4):
        front=-12.01-number*.37
        back=-18.70
        top=(number+1)*.142
        width=9.5-number*.25
        m.box("Foundation stone",(0,top/2,(front+back)/2),(width,top,front-back),.035)
        m.box("Aged bronze",(0,top-.026,front+.001),(width-.10,.022,.032),.005)
    m.box("Smoke-dark timber",(0,4.16,-18.48),(23.1,8.30,.49),.045)
    for n in range(-4,5):
        x=n*2.41
        m.box("Cinnabar lacquer",(x,3.70,-18.16),(2.24,6.29,.19),.039)
        if abs(n)<=1:
            m.box("Cinnabar lacquer",(x,3.71,-18.00),(2.00,4.53,.11),.042)
            m.box("Cloud dragon casting",(x,3.71,-17.93),(1.68,1.83,.09),.031)
        for edge in [-1,1]:
            m.box("Aged bronze",(x+edge*1.07,3.7,-18.03),(.034,6.15,.046),.008)
    for _,_,_,tint,_ in m.parts["Cinnabar lacquer"]:
        tint *= [.18,.28,.30]
    # Throne frame and rear embroidered screen, with cast finials rather than square armrests.
    for x in [-1.05,1.05]:
        m.box("Smoke-dark timber",(x,2.63,-14.84),(.19,4.23,.24),.03)
        m.lathe("Aged bronze",x,-14.84,[(.11,4.70),(.15,4.78),(.09,4.88),(.025,4.98)],24)
    m.box("Smoke-dark timber",(0,2.67,-14.88),(1.97,3.76,.12),.035)
    # A framed repoussé screen catches the clerestory light behind the seat.
    for x in [-.90,.90]:
        m.box("Polished bronze lip",(x,2.64,-14.76),(.048,3.45,.061),.012)
    for y in [1.00,4.29]:
        m.box("Polished bronze lip",(0,y,-14.76),(1.84,.047,.061),.012)
    u,v = np.meshgrid(np.linspace(0,1,71),np.linspace(0,1,83))
    chasing = RELIEF[np.rint((1-v)*(RELIEF.shape[0]-1)).astype(int),
                     np.rint(u*(RELIEF.shape[1]-1)).astype(int)]
    for x in [-.427,.427]:
        for y in [1.83,3.44]:
            points=np.stack((x+(u-.5)*.82,y+(v-.5)*1.55,-14.77+.054*chasing),-1)
            m.grid("Throne repoussé",points,np.stack((u,1-v),-1))
    for x in [-1.69,1.69]:
        m.box("Smoke-dark timber",(x,2.94,-15.31),(.18,4.7,.21),.035)
    m.box("Aged bronze",(0,5.23,-15.32),(3.57,.16,.23),.038)
    m.box("Smoke-dark timber",(0,5.39,-15.37),(3.78,.19,.29),.041)
    m.box("Aged bronze",(0,4.58,-14.87),(2.28,.12,.27),.025)
    m.box("Cinnabar lacquer",(0,.53,-12.13),(.85,.25,.71),.047)
    m.box("Cinnabar silk",(0,.689,-12.11),(.81,.094,.69),.041)
    for sign in [-1,1]:
        x=sign*.429
        m.box("Smoke-dark timber",(x,.53,-12.12),(.063,.81,.63),.022)
        rail=[[x,1.13,-12.46],[x,1.05,-12.40],[x,.97,-12.32],[x,.931,-12.18],[x,.938,-11.85]]
        m.tube("Smoke-dark timber",rail,[.029,.030,.025,.024,.026],14)
        m.lathe("Smoke-dark timber",x,-12.43,[(.032,.47),(.028,.68),(.030,.95),(.021,1.15)],20)
    across=np.linspace(-1,1,75)
    crest=np.stack((.469*across,1.168+.063*(1.-across**2),
                    -12.49+.071*across**2),-1)
    m.tube("Smoke-dark timber",crest,.023+.010*(1.-across**2),16)
    for x in [-.27,-.13,0,.13,.27]:
        t=np.linspace(0,1,29)
        top=1.226-.061*(x/.469)**2
        stem=np.stack((x*(.88+.12*t),.71+(top-.71)*t,
                       -12.455-.041*np.sin(np.pi*t)+.04*(x/.469)**2*t),-1)
        m.tube("Smoke-dark timber",stem,.011+.005*np.cos(t*np.pi)**2,12)
    return m


def table(imperial=False):
    m=HallGeometry()
    m.box("Cinnabar lacquer",(0,.827,0),(3.55,.15,1.24),.055)
    m.box("Smoke-dark timber",(0,.925,0),(3.59,.078,1.25),.023)
    if imperial:
        patina=np.asarray(Image.open(MODELS/"environment/xianyang_bronze.jpg").convert("RGB"),float)
        light=patina.mean(2)[:,:,None]
        bronze=np.clip([33,36,37]+light*[1.02,.92,.74]+(patina-light)*.19,0,255)
        Image.fromarray(np.uint8(bronze)).save(MODELS/"environment/xianyang_writing_bronze.jpg",quality=95)
        m.box("Writing bronze",(0,.966,0),(3.55,.012,1.21),.005)
        for side in [-1,1]:
            m.box("Polished bronze lip",(side*1.742,.972,0),(.006,.002,1.15),.0005,.65)
            m.box("Polished bronze lip",(0,.972,side*.567),(3.49,.002,.006),.0005,.65)
            m.box("Cloud dragon casting",(0,.838,side*.618),(3.40,.111,.024),.006)
    else:
        m.box("Undyed rush",(0,.966,-.03),(3.26,.012,1.02),.004)
    for x in [-1.58,1.58]:
        for z in [-.48,.48]:
            m.box("Cinnabar lacquer",(x,.413,z),(.146,.82,.16),.019)
            m.box("Aged bronze",(x,.10,z),(.162,.18,.176),.022)
        m.box("Smoke-dark timber",(x,.25,0),(.072,.069,.99),.011)
    for z in [-.54,.54]:
        m.box("Cloud dragon casting",(0,.72,z),(3.24,.159,.092),.021)
    return m


def survey_table():
    """Fitted bronze field on a black lacquer chest, with gilt edging and recessed feet."""
    patina=np.asarray(Image.open(MODELS/"environment/xianyang_bronze.jpg").convert("L"),float)/255
    bed=np.array([61,57,49])+np.expand_dims(patina,2)*[150,143,119]
    Image.fromarray(np.uint8(np.clip(bed,0,255))).save(MODELS/"environment/xianyang_survey_bed.jpg",quality=94)
    m=HallGeometry()
    m.box("Recessed black lacquer",(0,.55,0),(3.95,.64,1.43),.047,.17)
    m.box("Recessed black lacquer",(0,.85,0),(4.02,.085,1.50),.024)
    m.box("Survey bed",(0,.90,0),(4.04,.032,1.51),.014)
    for x in [-1.75,1.75]:
        for z in [-.52,.52]:
            m.box("Cloud dragon casting",(x,.146,z),(.32,.29,.275),.032)
            m.box("Polished bronze lip",(x,.044,z),(.348,.063,.297),.02)
    for side in [-1,1]:
        z=side*.744
        m.box("Recessed black lacquer",(0,.809,z),(3.94,.124,.038),.013,.22)
        for h in [.860]:
            m.box("Polished bronze lip",(0,h,z+side*.020),(3.996,.012,.018),.005,.12)
        m.box("Aged bronze",(side*2.003,.803,0),(.029,.131,1.48),.012)
        m.box("Polished bronze lip",(side*1.954,.917,0),(.012,.004,1.427),.002,.37)
        m.box("Polished bronze lip",(0,.917,side*.707),(3.916,.004,.013),.002,.37)
    for parts in m.parts.values():
        for points,_,_,_,_ in parts:
            # A narrower far end exposes the front feet of the brazier from the aisle.
            points[:,0]*=.80+.032*np.clip((points[:,2]+.755)/1.51,0,1)
    return m


def entrance():
    m=HallGeometry()
    for side in [-1,1]:
        m.box("Cinnabar lacquer",(side*7.47,3.61,15.76),(8.63,7.22,.59),.041)
        m.box("Smoke-dark timber",(side*3.23,3.4,15.62),(.48,6.79,.88),.047)
        for x in [4.64,7.5,10.36]:
            m.box("Smoke-dark timber",(side*x,3.34,15.39),(2.66,5.77,.095),.043)
            m.box("Cloud dragon casting",(side*x,2.76,15.30),(2.14,2.31,.07),.033)
    m.box("Smoke-dark timber",(0,7.01,15.72),(23.5,1.62,.81),.038)
    m.box("Aged bronze",(0,6.32,15.67),(6.62,.13,.96),.035)
    return m


def door_leaf():
    m=HallGeometry()
    for i in range(6):
        m.box("Cinnabar lacquer",(.23+i*.46,3.1,0),(.454,6.07,.22),.012)
    for y in [.19,1.55,3.17,4.72,6.05]:
        m.box("Aged bronze",(1.38,y,0),(2.73,.105,.263),.013)
        for x in np.linspace(.28,2.5,6):
            for z in [-.128,.128]:
                m.box("Polished bronze lip",(x,y,z),(.086,.086,.07),.027)
    for z in [-.154,.154]:
        x=2.12
        m.box("Cloud dragon casting",(x,2.27,z),(.45,.58,.086),.072)
        t=np.linspace(0,TAU,36)
        m.tube("Polished bronze lip",np.stack((x+.139*np.sin(t),2.13+.17*np.cos(t),np.full_like(t,z*1.37)),-1),.026)
    return m


def courtyard():
    m=HallGeometry()
    m.box("Honed paving",(0,-.20,32),(36,.28,35),.06)
    for s in [-1,1]:
        for z in np.arange(18,42,3):
            m.box("Foundation stone",(s*6,.44,z),(.40,.91,.40),.055)
            m.box("Honed paving",(s*6,.94,z),(.47,.14,.47),.041)
            for y in [.34,.66]:
                m.box("Foundation stone",(s*6,y,z+1.5),(.17,.121,2.94),.023)
        m.box("Warm plaster",(s*12,1.52,39.5),(16.8,3.04,.80),.04)
    for x in [-1.68,1.68]:
        for z in [45.0,47.1]:
            m.lathe("Cinnabar lacquer",x,z,[(.18,-.07),(.141,3.58)],24)
            m.box("Foundation stone",(x,.09,z),(.50,.26,.50),.043)
            m.box("Cinnabar lacquer",(x,3.59,z),(.72,.26,.53),.035)
    m.box("Cinnabar lacquer",(0,3.72,46),(4.35,.46,3.25),.041)
    for side in [-1,1]:
        u,v=np.meshgrid(np.linspace(-1,1,49),np.linspace(0,1,14))
        width=1.74+1.36*v
        x=width*u
        y=5.69-2.05*v**.67+.37*np.abs(u)**5*v
        z=46.0+side*2.14*v
        points=np.stack((x,y,z),-1)
        m.grid("Grey tile",points,np.stack((u*4,v*1.45),-1),reverse=side>0)
        m.tube("Smoke-dark timber",points[-1],.073,8)
        for k in range(0,points.shape[1],2):
            m.tube("Grey tile",points[:,k]+[0,.030,0],.043,7)
        # Hip faces turn the ends down towards the courtyard, leaving the ridge shorter than the eaves.
        points=np.stack((side*width,5.69-2.05*v**.67+.37*v**1.7,46.0+(2.14*v)*u),-1)
        m.grid("Grey tile",points,np.stack((u*2,v*1.5),-1),reverse=side<0)
        for sign in [-1,1]:
            m.tube("Grey tile",points[:,0 if sign<0 else -1]+[0,.04,0],.080,8)
    m.box("Grey tile",(0,5.71,46),(3.64,.17,.17),.057)
    for s in [-1,1]:
        m.tube("Grey tile",[[s*1.46,5.71,46],[s*1.72,5.78,46],[s*1.91,6.07,46]],.096)
        for z in [21.3,31.5,41.4]:
            m.box("Cinnabar lacquer",(s*3.8,1.94,z),(.095,3.88,.095),.012)
            m.box("Cinnabar silk",(s*3.8+.29,3.06,z),(.56,1.38,.034),.013)
            m.box("Aged bronze",(s*3.8+.28,3.81,z),(.70,.045,.062),.009)
    # The second enclosure closes the axis beyond the gate and receives the grey daylight.
    m.box("Warm plaster",(0,1.08,63),(26,2.28,.58),.041)
    m.box("Grey tile",(0,2.33,63),(26.4,.24,1.02),.053)
    m.box("Honed paving",(0,-.18,57),(33,.24,18),.051)
    return m


def brazier():
    m=HallGeometry()
    m.lathe("Foundation stone",0,0,[(.05,.01),(.71,.012),(.74,.051),(.71,.103),(.62,.14)],48)
    for i in range(3):
        a=i*TAU/3+.32
        path=np.array([[.49,.13],[.41,.22],[.43,.48],[.37,.61],[.48,.79],[.43,.93]])
        m.tube("Aged bronze",np.stack((np.sin(a)*path[:,0],path[:,1],np.cos(a)*path[:,0]),-1),
               [.103,.067,.087,.098,.14,.11],12)
    m.lathe("Cloud dragon casting",0,0,[(.34,.74),(.45,.78),(.52,.95),(.51,1.14),(.46,1.23),(.65,1.38),(.70,1.52),(.69,1.71)],72,3)
    m.lathe("Aged bronze",0,0,[(.705,1.72),(.643,1.72),(.565,1.51),(.27,1.39),(.001,1.39)],64)
    for h,r in [(1.15,.525),(1.43,.714),(1.71,.724)]:
        m.lathe("Polished bronze lip",0,0,[(r-.032,h-.03),(r,h-.016),(r,h+.014),(r-.024,h+.034)],64)
    rng=np.random.default_rng(140)
    for i in range(20):
        angle=rng.uniform(0,TAU);dist=rng.uniform(.04,.48);x=dist*sin(angle);z=dist*cos(angle)
        m.box("Carbon",(x,1.5+rng.uniform(-.03,.045),z),(.14,.11,.17),.049)
    return m


def route_lantern():
    source=Image.open(MODELS.parents[1]/"assets/cinematic/palace.jpg").convert("RGB")
    panel=source.transform((244,368),Image.Transform.QUAD,(1399,314,1400,443,1485,440,1486,311),Image.Resampling.BICUBIC)
    panel.save(MODELS/"environment/xianyang_lantern_panel.jpg",quality=96)
    m=HallGeometry()
    for x in [-.37,.37]:
        for z in [-.30,.30]:
            m.tube("Aged bronze",[[x*1.33,.047,z*1.36],[x*1.07,.132,z*1.09],[x*.88,.46,z*.94],[x,.70,z]],[.098,.055,.065,.083],12)
    for y,w,d,h in [(.035,1.13,.96,.07),(.60,1.02,.84,.12),(.72,.97,.79,.15),(1.80,.98,.81,.14),(1.91,1.084,.913,.11)]:
        m.box("Cloud dragon casting",(0,y,0),(w,h,d),.043)
        m.box("Polished bronze lip",(0,y+h*.45,0),(w+.014,.020,d+.014),.008)
    for side in [-1,1]:
        for back in [-1,1]:
            x,z=side*.432,back*.343
            m.lathe("Aged bronze",x,z,[(.070,.74),(.047,.88),(.041,1.62),(.069,1.81)],16)
            m.lathe("Polished bronze lip",x,z,[(.041,1.09),(.055,1.10),(.053,1.125),(.041,1.137)],16)
    for i in range(4):
        angle=i*np.pi*.5
        outward=np.array([np.sin(angle),0,np.cos(angle)])
        right=np.array([np.cos(angle),0,-np.sin(angle)])
        z=.319 if i%2==0 else .407
        half=.405 if i%2==0 else .312
        u,v=np.meshgrid(np.linspace(-1,1,13),np.linspace(0,1,11))
        pts=outward*(z+.014*(1.-u*u)*(1.-(2*v-1)**2))[:,:,None]+right*(half*u)[:,:,None]
        pts[:,:,1]=.781+v*.975
        m.grid("Signal glass",pts,np.stack([(u+1)*.5,1-v],-1))
        # Interior pattern lies on the glass. Cast spandrels overlap only the corners.
        for corner in [-1,1]:
            for y,direction in [(.786,1),(1.743,-1)]:
                def at(x,h):return outward*(z+.018)+right*x+[0,h,0]
                m.face("Cloud dragon casting",[at(corner*half,y),at(corner*(half-.115),y),
                        at(corner*(half-.051),y+direction*.061),at(corner*half,y+direction*.123)],outward)
    m.lathe("Smoke-dark timber",0,0,[(.44,1.96),(.413,2.01),(.24,2.13),(.068,2.20)],8)
    for x in [-.34,0,.34]:
        m.lathe("Polished bronze lip",x,0,[(.038,2.04),(.023,2.14),(.032,2.19),(.009,2.26)],12)
    # Raise the housing on its four existing bracket feet. The glass retains
    # its measured aspect, and the sole plate stays flush with the paving.
    for parts in m.parts.values():
        for points,_,_,_,_ in parts:
            points[:,1]+=.425*np.clip((points[:,1]-.071)/.47,0,1)
    return m


def terminal():
    m=HallGeometry()
    for level in [0,2.02]:
        m.lathe("Cloud dragon casting",0,0,[(.60,level+.035),(.63,level+.1),(.53,level+.19),(.50,level+.30)],8,2)
    m.lathe("Aged bronze",0,0,[(.51,2.28),(.40,2.43),(.20,2.48),(.09,2.63),(.03,2.68)],16)
    for a in np.arange(8)*TAU/8:
        x,z=.473*sin(a),.473*cos(a)
        m.lathe("Aged bronze",x,z,[(.071,.27),(.055,.43),(.042,1.85),(.071,2.10)],12)
    for y,r in [(.13,.62),(.34,.5),(.43,.48),(1.96,.48),(2.09,.59),(2.26,.53),(2.40,.41)]:
        m.lathe("Polished bronze lip",0,0,[(r-.026,y-.021),(r+.007,y-.009),(r+.007,y+.008),(r-.016,y+.022)],32)
    for a in np.arange(4)*TAU/4+.18:
        for sign in [-1,1]:
            angle=a+sign*.18
            x,z=.50*sin(angle),.50*cos(angle)
            for base in [.39,1.71]:
                m.tube("Aged bronze",[[x,base,z],[x*1.09,base+.04,z*1.09],[x*1.075,base+.13,z*1.075],
                                      [x,base+.23,z]],.024,8)
        # Broken, thin enamel inlays follow the contour of the bronze cage.
        for y in [.56,1.73]:
            theta=np.linspace(a-.19,a+.19,15)
            m.tube("Celadon light",np.stack((.493*np.sin(theta),y+.17*(1-np.abs(np.linspace(-1,1,15))),
                                             .493*np.cos(theta)),-1),.009,6)
    m.lathe("Hourglass crystal",0,0,[(.35,.44),(.364,.49),(.318,.71),(.077,1.08),(.027,1.21),
                                       (.056,1.30),(.294,1.68),(.362,1.92),(.31,1.98)],64)
    m.lathe("Celadon light",0,0,[(.001,.48),(.321,.48),(.274,.58),(.052,.80),(.006,.91),(.006,1.26),
                                   (.143,1.47),(.236,1.65),(.001,1.65)],48)
    for y,r in [(.445,.36),(1.97,.36)]:
        m.lathe("Polished bronze lip",0,0,[(r-.016,y-.033),(r+.016,y),(r-.014,y+.028)],48)
    return m


def map_plaque():
    """Trim the plate to the reference silhouette, with a bevel, sidewall and raised ridges."""
    m=HallGeometry()
    source=Image.open(MODELS/"environment/xianyang_relief_map.png").convert("RGBA")
    rgba=np.asarray(source)
    gold=rgba[:,:,0].astype(float)-rgba[:,:,2].astype(float)
    line=np.clip((gold-17)/39,0,1)**.8*rgba[:,:,3]
    coverage=Image.fromarray(np.uint8(line)).filter(ImageFilter.MaxFilter(3))
    coverage.save(MODELS/"environment/xianyang_route_inlay.png",optimize=True)
    sculpt=np.asarray(source.convert("RGB").filter(ImageFilter.GaussianBlur(5.4)))
    h,w=rgba.shape[:2]
    xs=np.where((rgba[:,:,3]>200).sum(0)>16)[0]
    xx=np.linspace(xs[0]+2,xs[-1]-2,341)
    y0,y1=[],[]
    for x in xx:
        ink=np.where(rgba[:,round(x),3]>200)[0]
        y0.append(ink[0]+1);y1.append(ink[-1]-1)
    u,v=np.meshgrid(xx/(w-1),np.linspace(0,1,55))
    ypixel=np.array(y0)[None,:]*(1-v)+np.array(y1)[None,:]*v
    vtex=ypixel/(h-1)
    rgb=sculpt[np.rint(ypixel).astype(int),np.rint(u*(w-1)).astype(int)]/255
    gold=np.maximum(rgb[:,:,0]-rgb[:,:,2],0)
    ridge=np.clip(rgb.mean(2)*1.8,0,1)
    height=.009+.031*ridge+.019*ridge**2+.004*gold
    x=(u-.5)*3.02
    z=(vtex-.5)*.72
    points=np.stack((x,height,z),-1)
    m.grid("Map relief",points,np.stack((u,vtex),-1),reverse=True)
    perimeter=np.concatenate((points[0],points[1:,-1],points[-1,-2::-1],points[-2:0:-1,0],points[0,:1]))
    base=perimeter.copy();base[:,1]=.0002
    m.grid("Foundation stone",np.stack([base,perimeter]),np.stack(np.meshgrid(np.linspace(0,9,len(base)),[1,0]),-1))
    return m


def memorial():
    m=HallGeometry()
    for i in range(24):
        a=i/24;b=(i+1)/24
        x=(a-.5)*.36;xx=(b-.5)*.36-.00045
        m.box("Undyed rush",((x+xx)/2,.002,0),(xx-x,.004,.215),.0008)
        m.face("Bamboo memorial",[(x,.005,-.1075),(xx,.005,-.1075),(xx,.005,.1075),(x,.005,.1075)],
               [0,1,0],[(a,0),(b,0),(b,1),(a,1)])
    for z in [-.079,.078]:
        m.tube("Graphite join",[[-.18,.0056,z],[0,.0056,z],[.18,.0056,z]],.00062,5)
    return m


def bake_floor():
    """Cosine-weighted sky visibility near fixed architecture. Moving actors keep dynamic shadows."""
    width,height=592,916
    xs=np.linspace(-11.8,11.8,width,dtype=np.float32)
    zs=np.linspace(-19.6,16.9,height,dtype=np.float32)
    occluded=np.zeros((40,height,width),dtype=np.float32)
    shapes=[]
    for side in [-1,1]:
        for z,offset,width in zip(BAYS,PIER_OFFSETS,PIER_WIDTHS):
            cx=side*(COLUMN_X+offset)
            shapes.extend([(cx,z,.83*width,.83*width,0,.39),(cx,z,.62*width,.62*width,.38,6.44)])
    for x,z,w,d in [(0,-11.25,3.55,1.24),(7.82,-6.05,2.8,1.24)]:
        shapes.append((x,z,w/2,d/2,.76,.97))
        for sx in [-1,1]:
            for sz in [-1,1]:shapes.append((x+sx*w*.445,z+sz*d*.39,.075,.08,0,.83))
    shapes.extend([(0,8.94,1.67,.75,.24,.917),(-5.87,4.28,.71,.71,0,1.99),
                   (5.90,4.28,.65,.55,0,2.83)])
    shapes.extend([(-6.08,-4.77,.71,.71,.85,2.18),(6.08,-4.77,.60,.60,0,2.90),(0,-14.7,4.65,3.96,0,.56)])
    for sgn in [-1,1]:
        shapes.append((sgn*11.34,-.9,.18,18.1,0,7.8))
    for cx,cz,hx,hz,y0,y1 in shapes:
        limit=min(4.8,1.9+y1*.65)
        xa,xb=np.searchsorted(xs,[cx-hx-limit,cx+hx+limit]); za,zb=np.searchsorted(zs,[cz-hz-limit,cz+hz+limit])
        if xb==xa or zb==za:continue
        x,z=np.meshgrid(xs[xa:xb],zs[za:zb])
        for i in range(len(occluded)):
            angle=TAU*(i+.5)/len(occluded)
            ux,uz=cos(angle),sin(angle)
            tx1,tx2=(cx-hx-x)/ux,(cx+hx-x)/ux
            tz1,tz2=(cz-hz-z)/uz,(cz+hz-z)/uz
            near=np.maximum(.025,np.maximum(np.minimum(tx1,tx2),np.minimum(tz1,tz2)))
            far=np.minimum(np.maximum(tx1,tx2),np.maximum(tz1,tz2))
            sky_loss=y1**2/(y1**2+near**2)-y0**2/(y0**2+np.maximum(far,near)**2)
            factor=np.maximum(0,1-(near/limit)**2)*(far>=near)
            out=occluded[i,za:zb,xa:xb]
            np.maximum(out,sky_loss*factor,out=out)
    visibility=np.clip(1-.99*occluded.mean(0),.18,1)
    Image.fromarray(np.uint8(255*visibility)).save(MODELS/"environment/xianyang_floor_ao.png",optimize=True)


def build():
    bake_floor()
    hall=Hall()
    hall.meshes.update(Floor=hall_floor(), Pillar=column(), Beam=crossing(), Screen=screens(),
                       Ceiling=ceiling(), Dais=steps_and_screen(), Desk=table(), WritingDesk=table(True), SurveyChest=survey_table(), RouteLamp=route_lantern(), Entrance=entrance(),
                       GateLeaf=door_leaf(), Yard=courtyard(), Brazier=brazier(), Relay=terminal(), Map=map_plaque(), Memorial=memorial())
    for name in ["Floor","Ceiling","Dais","Entrance","Yard"]:
        hall.place(name,name)
    for i,z in enumerate(BAYS):
        hall.place("Crossbeam%d"%i,"Beam",(0,0,z))
        for side in [-1,1]:
            width=PIER_WIDTHS[i]
            hall.place("Column%d%s"%(i,"East" if side>0 else "West"),"Pillar",(side*(COLUMN_X+PIER_OFFSETS[i]),0,z),scale=(width,1,width))
            hall.place("Screen%d%s"%(i,"East" if side>0 else "West"),"Screen",(side*11.25,0,z))
    for s in [-1,1]:
        hall.place("RearSidewall"+str(s),"Screen",(s*11.25,0,-17.41),scale=(1,1,.25))
    hall.place("EastDoor","GateLeaf",(-2.99,0,15.60),-1.14)
    hall.place("WestDoor","GateLeaf",(2.99,0,15.60),pi+1.14)
    hall.place("ImperialDesk","WritingDesk",(0,0,-11.25))
    hall.place("RouteTable","SurveyChest",(0,0,8.94))
    hall.place("SurveyMap","Map",(0,.916,8.99),scale=(.91,1.19,1.89))
    hall.place("RouteHearth","Brazier",(-5.87,0,4.28),scale=(.97,1.16,.97))
    hall.place("RouteLantern","RouteLamp",(5.90,0,4.28),-.687,scale=(1.08,1.04,1.08))
    hall.place("ImperialMemorial","Memorial",(.142,.973,-11.645))
    for i,(x,z) in enumerate([(7.15,-6.19),(7.71,-5.92),(8.42,-6.10)]):
        hall.place("BookOfReceipts%d"%i,"Memorial",(x,.973,z),.058*i)
    hall.place("AccountsDesk","Desk",(7.82,0,-6.05),scale=(.79,1,.99))
    hall.place("CastingFire","Brazier",(-6.08,0,-4.77),scale=(1.25,1.25,1.25))
    hall.place("Clepsydra","Relay",(6.08,0,-4.77),scale=(1.25,1.25,1.25))
    hall.export(MODELS/"xianyang_hall.glb")


if __name__=="__main__":
    build()
