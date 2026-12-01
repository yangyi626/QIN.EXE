"""Build the canvas intake shelter, its supply table and seated patients."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from build_council_witnesses import MATS as GARMENTS
from build_council_witnesses import SKIN, SILK, LINEN, BELT, digit, ellipsoid, sleeve, torso
from build_harbor_navigator import array, load_glb
from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
TAU = 2*np.pi
CANVAS, HEM, CORD, TIMBER = "Rain-darkened canvas", "Canvas seam", "Hemp guys", "Split timber"
CLAY, GLAZE, COVER, BRASS, MAT = "Unglazed clay", "Brown glazed jars", "Linen lids", "Brass fittings", "Reed mats"
LINING, TABLETOP, WRAP, RUNOFF = "Inner canvas", "Rain-soaked table", "Patient head cloth", "Ditch water"
FACING = "Patient hem facing"
MATERIALS = {
    CANVAS: ([1.,.99,.96],"environment/monsoon_tent_canvas.jpg",.91,"materials/council_weave_n.jpg"),
    HEM: ([.62,.60,.50],"environment/monsoon_tent_canvas.jpg",.95,None),
    CORD: ([.49,.38,.23],"environment/grain_burlap.jpg",.94,None),
    TIMBER: ([.70,.60,.47],"environment/grain_elm.jpg",.78,None),
    LINING: ([.64,.59,.50],"environment/monsoon_tent_canvas.jpg",.97,None),
    TABLETOP: ([.67,.58,.50],"environment/grain_elm.jpg",.46,"environment/monsoon_bank_n.jpg"),
    CLAY: ([.47,.31,.22],"environment/monsoon_clay.jpg",.83,None),
    GLAZE: ([.68,.43,.30],"environment/monsoon_clay.jpg",.43,None),
    COVER: ([.86,.81,.67],"environment/monsoon_lining.jpg",.93,None),
    BRASS: ([.59,.45,.26],"environment/core_bronze.jpg",.66,None),
    MAT: ([.66,.60,.48],"environment/monsoon_split_reed.jpg",.94,None),
    WRAP: ([.65,.68,.71],"environment/monsoon_wrap.jpg",.94,None),
    FACING: ([.47,.50,.47],"environment/monsoon_collar.jpg",.94,None),
    RUNOFF: ([.38,.34,.25],"environment/monsoon_bank.jpg",.22,"environment/monsoon_bank_n.jpg"),
}

class TriageGeometry(Geometry):
    """Use the actual landing camera's scale for high-density donor garments."""
    def grid(self,surface,points,uv,tint=1.,reverse=False):
        height,width=points.shape[:2]
        if height>=26 and width>=26 and height*width>=2400:
            rows=np.r_[np.arange(0,height-1,2),height-1]
            columns=np.r_[np.arange(0,width-1,2),width-1]
            stations=np.ix_(rows,columns)
            if np.ndim(tint):
                colors=np.broadcast_to(tint,(height*width,3)).reshape(height,width,3)
                tint=colors[stations].reshape(-1,3)
            points=points[stations]
            uv=uv[stations]
        super().grid(surface,points,uv,tint,reverse)


def fabric():
    art=Image.open(ROOT/"assets/expedition/monsoon_water.jpg").convert("RGB")
    sample=art.crop((852,201,905,246)).resize((256,256),Image.Resampling.LANCZOS)
    fibers=np.array(sample,dtype=float)-np.array(sample.filter(ImageFilter.GaussianBlur(5.5)),dtype=float)
    y,x=np.mgrid[:256,:256]
    yarn=1.8*np.cos(2.25*x+.38*np.sin(y*.47))+1.2*np.cos(2.08*y)
    weave=np.array([143,137,122])+.63*fibers+yarn[...,None]
    Image.fromarray(weave.clip(0,255).astype("uint8")).save(MODELS/"environment/monsoon_tent_canvas.jpg",quality=94)


def tent(mesh):
    u,v=np.meshgrid(np.linspace(0,1,68),np.linspace(0,1,89))
    uv=np.stack([u*2.7,v*3.4],-1)
    for side in [-1,1]:
        z=-1.29+2.65*v
        eave=.76+.065*np.cos(2*np.pi*v)
        ridge=1.78+.15*v+.036*np.sin(2*np.pi*v)
        x=side*u*(1.18+.16*v+.027*np.sin(7*np.pi*v))
        y=(ridge*(1-u)+eave*u-.125*np.sin(np.pi*u)**1.22
           +.019*np.sin(12*u+25*v)*np.sin(np.pi*u)*np.sin(np.pi*v)**.3)
        z+=.07*np.sin(np.pi*u)**2*(2*v-1)
        roof=np.stack([x,y,z],-1)
        tone=.83+.17*(1-u)**.5+.054*np.cos(18*v+4*u)*u*.64
        mesh.grid(CANVAS,roof,uv,tint=tone[...,None].reshape(-1,1),reverse=side<0)
        roof_lining=roof.copy()
        roof_lining[:,:,1]-=.010
        mesh.grid(LINING,roof_lining,uv,tint=(.67+.15*v).reshape(-1,1),reverse=side>0)
        mesh.tube(HEM,roof[:,-1],.012,7)
        mesh.tube(HEM,roof[-1],.019,7)
        # Vertical rain skirts lap the sloped roof. Each lower edge follows
        # the guy tension instead of sitting in a straight plane.
        x,y,z=roof[:,-1].T
        x1=x[:,None]+side*(.036*u+.034*np.sin(9*v+u*3)*np.sin(np.pi*u))
        y1=y[:,None]*(1-u)+(.036+.033*np.sin(11*v))*u
        z1=z[:,None]+.026*u*np.sin(13*v)
        skirt=np.stack([x1,y1,z1],-1)
        wet=.51+.42*(1.-u)**.34+.029*np.sin(63*v+5*u)
        mesh.grid(CANVAS,skirt,uv,tint=wet[...,None].reshape(-1,1),reverse=side>0)
        inside=skirt.copy()
        inside[:,:,0]-=side*.01
        mesh.grid(LINING,inside,uv,tint=(.48+.24*v).reshape(-1,1),reverse=side<0)
        mesh.tube(HEM,skirt[:,-1],.014,7)
        for j in (9,44,77):
            x0,y0,z0=roof[j,-1]
            anchor=np.array([x0+side*.37,-.048,z0-.09 if j<50 else z0+.11])
            mesh.tube(CORD,[(x0,y0-.045,z0),(anchor+[0,.035,0]),anchor],.006,6)
            mesh.tube(TIMBER,[anchor+[side*.040,-.10,.012],anchor+[-side*.057,.13,-.018]],.016,7)
    # Back gable closes the tent without blocking the doorway.
    a,b=np.meshgrid(np.linspace(-1,1,65),np.linspace(0,1,65))
    back_top=1.77-1.01*abs(a)
    rear=np.stack([a*1.18,.034+(back_top-.034)*b,-1.29+.041*np.cos(a*12)*np.sin(np.pi*b)],-1)
    mesh.grid(LINING,rear,np.stack([a*1.08+.5,b*1.82],-1),tint=.58)
    a,b=np.meshgrid(np.linspace(0,1,49),np.linspace(0,1,79))
    for side in [-1,1]:
        middle=.019+1.096*b**.79
        outer=.031+1.315*np.minimum(1,b/.67)
        x=side*(middle+(outer-middle)*a+.015*np.sin(b*45+8*a)*b)
        y=1.92*(1-b)+.026*b+.038*np.sin(np.pi*a)*b
        z=1.36+.058*np.sin(np.pi*a)+.035*np.sin(29*b+7*a)*np.sin(np.pi*a)-.069*b
        panel=np.stack([x,y,z],-1)
        mesh.grid(CANVAS,panel,np.stack([a*1.15,b*1.82],-1),tint=.88,reverse=side>0)
        mesh.tube(HEM,panel[:,0],.014,7)
        bound=panel[52,5].copy()
        circle=np.linspace(0,TAU*3,35)
        tie=bound+np.stack([.039*np.cos(circle),.014*circle/TAU,.034*np.sin(circle)],-1)
        mesh.tube(CORD,tie,.008,7)
    # The front upright stands beside the eave. A ridge pole and rear upright
    # carry the hanging canvas, leaving the doorway and the two mats usable.
    mesh.tube(TIMBER,[(0,1.756,-1.45),(.015,1.90,1.59),(.007,1.93,1.69)],.029,10)
    mesh.tube(TIMBER,[(0,-.09,-1.19),(.007,1.797,-1.19)],.030,9)
    for side in [-1,1]:
        mesh.tube(TIMBER,[(side*1.21,-.11,1.27),(side*1.24,.879,1.27)],.025,8)
    for x in [-.48,.49]:
        mesh.box(MAT,(x,.023,.13),(.93,.014,1.74),.003)
        for z in [-.72,.98]:
            mesh.tube(CORD,[(x-.465,.035,z),(x+.465,.035,z)],.006,6)


def jar(mesh,x,y,z,size):
    rings=[(.01,0),(.152,.013),(.181,.057),(.224,.153),(.23,.241),(.209,.305),
           (.156,.385),(.139,.423),(.153,.437),(.155,.457),(.143,.478),(.131,.476)]
    rings=np.array(rings)*size
    rings[:,1]+=y
    mesh.lathe(GLAZE,x,z,rings[2:],45)
    mesh.lathe(CLAY,x,z,rings[:3],45)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,93),np.linspace(0,1,33))
    profile=.141+.04*t+.021*np.sin(a*5+2*t)*t+.009*np.sin(a*11)*t
    crease=.012*np.cos(a*12)*t
    shell=np.stack([x+(profile+crease)*size*np.sin(a),y+(.489-.105*t+.026*np.cos(a*5)*t)*size,
                     z+(profile+crease)*size*np.cos(a)],-1)
    mesh.grid(COVER,shell,np.stack([a/TAU+.5,t],-1),reverse=True)
    mesh.tube(CORD,shell[9],.0048,7)
    mesh.face(COVER,shell[0,:-1],[0,1,0])


def supply_table(mesh):
    center=np.array([-1.62,0,2.29])
    for x in [-.59,.59]:
        for z in [-.33,.33]:
            mesh.box(TIMBER,center+[x,.36,z],(.111,.85,.101),.011)
            mesh.tube(TIMBER,[center+[x-.03,.19,z],center+[.73*x,.644,z]],.032,8)
    for x in [-.61,.61]:
        mesh.box(TIMBER,center+[x,.651,0],(.11,.145,.83),.007)
    for i in range(7):
        mesh.box(TABLETOP,center+[-.66+(i+.5)*.188,.765,0],(.184,.056,.88),.012,tint=.77+.17*np.sin(i*6.3)**2)
    for x,z,size in [(-.47,.12,.87),(-.036,-.020,.98),(.322,-.084,.73)]:
        jar(mesh,center[0]+x,.795,center[2]+z,size)
    chest=center+np.array([.47,.904,.274])
    mesh.box(TIMBER,chest,(.39,.225,.22),.019)
    mesh.box(TIMBER,chest+[0,.123,0],(.39,.068,.235),.019)
    for x in [-.178,.178]:
        for z in [-.114,.114]:
            mesh.box(BRASS,chest+[x,.008,z],(.031,.24,.017),.003)
    mesh.box(BRASS,chest+[0,.060,.125],(.061,.078,.013),.004)
    a=np.linspace(0,TAU,20)
    loop=chest+[0,.047,.14]+np.stack([.013*np.cos(a),.021*np.sin(a),np.zeros_like(a)],-1)
    mesh.tube(BRASS,loop,.0032,6)


def drain(mesh):
    across,z=np.meshgrid(np.linspace(-1,1,35),np.linspace(-1.47,2.85,91))
    banks=.136+.012*np.sin(2.4*z)+.009*np.cos(3.1*z)
    x=1.78+.094*np.sin(.93*z)+across*banks
    y=-.058+.0023*np.sin(9.4*z+across)*np.cos(across*2.2)
    mesh.grid(RUNOFF,np.stack([x,y,z],-1),np.stack([x,z],-1),reverse=True)


def patient(mesh,materials,number,origin,yaw,elder):
    seated=TriageGeometry()
    torso(seated,True,"courier",collar=FACING)
    for side in [-1,1]:
        lift=.015*(number-1)*side
        wrist=[side*.167,.988+lift,.287]
        sleeve(seated,"courier",side,wrist,[side*.242,1.079+lift,.11])
        shift=.023 if side>0 else -.02
        ellipsoid(seated,SKIN,[side*.149,.964+lift,.312+shift],[.036,.018,.047],24)
        for i in range(4):
            x=side*(.119+.013*i)
            z=.324+shift
            digit(seated,[[x,.972+lift,z],[x,.956+lift,z+.027],[x,.947+lift,z+.047-.003*i]],[.0092,.0078,.0029])
    head_key="senior" if elder else "attendant"
    doc,data=load_glb(MODELS/f"council_{head_key}_head.glb")
    for surface in doc["meshes"][0]["primitives"]:
        spec=doc["materials"][surface["material"]]
        mat=spec["name"]
        if "topknot" in mat:continue
        uv=array(doc,data,surface["attributes"]["TEXCOORD_0"])
        xyz=array(doc,data,surface["attributes"]["POSITION"])
        pbr=spec["pbrMetallicRoughness"]
        image=doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]]["source"]]["uri"]
        materials[mat]=([1.,.98,.93],image,.87,None)
        seated.add(mat,xyz+[0,1.52,-.009],array(doc,data,surface["indices"]),uv)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,56),np.linspace(0,1,29))
    width=(.093-.042*t**2)*(1+.038*np.sin(11*t+2*a))
    cover=np.stack([width*np.sin(a),1.676+.143*t-.013*np.cos(a),
                    -.029+1.07*width*np.cos(a)],-1)
    seated.grid(WRAP,cover,np.stack([a/TAU,t],-1))
    seated.face(WRAP,cover[-1,:-1],[0,1,0])
    seated.tube(WRAP,cover[9],.004,7)
    variants=[[.76,.74,.73],[.82,.62,.44],[.59,.70,.75]]
    bend=[.064,.088,.137][number]
    lateral=[.046,-.02,-.043][number]
    for source,parts in seated.parts.items():
        name=source
        if source in [SILK,LINEN,BELT]:
            name=f"Patient hemp {number+1} "+source
            tone=np.array(variants[number])*(.78 if source==BELT else 1.)
            materials[name]=(tone.tolist(),"environment/monsoon_hemp.jpg",.95,"materials/council_weave_n.jpg")
        c,s=np.cos(yaw),np.sin(yaw)
        rotation=np.array([[c,0,-s],[0,1,0],[s,0,c]])
        for verts,_,coords,tint,faces in parts:
            p=verts.copy()
            # Compress the folded legs while keeping the torso at its real proportions.
            y=np.interp(p[:,1],[.36,.43,.72,1.02,1.24,1.47,1.98],[.039,.067,.213,.426,.652,.870,1.362])
            torso_height=np.clip((p[:,1]-1.05)*1.75,0,1)
            p[:,0]*=1.-.06*np.exp(-((p[:,1]-1.41)/.13)**2)
            p[:,0]+=lateral*torso_height
            p[:,2]+=bend*torso_height
            p[:,1]=y
            mesh.add(name,p@rotation+origin,faces,coords,tint)


if __name__=="__main__":
    fabric()
    room=TriageGeometry()
    tent(room)
    supply_table(room)
    drain(room)
    export_mesh(MODELS/"monsoon_triage_shelter.glb",room,MATERIALS,metallic={BRASS:.40})
    people=Geometry()
    patient_materials={**GARMENTS,WRAP:MATERIALS[WRAP],FACING:MATERIALS[FACING]}
    for i,(p,bearing,elder) in enumerate([
        ([-.49,0,.56],.69,False),([.10,0,-.58],.43,True),([.67,0,.48],-1.07,False),
    ]):
        patient(people,patient_materials,i,p,bearing,elder)
    export_mesh(MODELS/"monsoon_triage_patients.glb",people,patient_materials)
