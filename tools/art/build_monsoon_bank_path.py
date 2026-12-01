"""Wet split-stone treads and a short trestle that meets the existing infirmary stairs."""
from pathlib import Path
import numpy as np
from gltf_mesh import Geometry, export_mesh

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
STONE="Rain-polished cleavage"
EDGE="Broken bedding"
WOOD="Worn timber"
MATS={
    STONE:([.97,.94,.86],"environment/monsoon_basalt.jpg",.52,"environment/monsoon_bank_n.jpg"),
    "Wet sedge":([.82,.89,.62],"environment/monsoon_bamboo_leaf.jpg",.62,None),
    EDGE:([.60,.57,.49],"environment/monsoon_basalt.jpg",.78,None),
    WOOD:([.63,.55,.43],"environment/grain_elm.jpg",.78,None),
    "Binding":([.41,.34,.24],"environment/grain_elm.jpg",.87,None),
}


def fieldstone(seed):
    rng=np.random.default_rng(seed)
    m=Geometry()
    rim=np.array([[-.48,-.25],[-.33,-.47],[.06,-.46],[.30,-.50],[.48,-.30],
                  [.50,.02],[.40,.36],[.22,.49],[-.16,.43],[-.39,.48],[-.50,.17]])
    rim+=rng.uniform(-.080,.080,rim.shape)
    # Split bedding breaks at different points on each stone.
    rim[:,1]+=.11*np.sin(4.6*rim[:,0]+seed*.91)
    rim[:,0]+=.047*np.cos(rim[:,1]*7.+seed)
    heights=rng.uniform(.001,.016,len(rim))
    rings=[]
    for radius,level in [(.81,-.090),(1.,-.014),(.94,.006),(.82,.014)]:
        coords=rim*radius
        rings.append(np.c_[coords[:,0],level+heights,coords[:,1]])
    for i,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for j in range(len(lo)):
            k=(j+1)%len(lo)
            face=np.array([lo[j],lo[k],hi[k],hi[j]])
            normal=face.mean(0)*[1,0,1]
            m.face(EDGE,face,normal,tint=.80+.10*(i/3))
    outer=rings[-1]
    inner=outer*.62
    inner[:,1]=.028+.006*np.cos(np.arange(len(outer))*.7+seed)
    plane=[.04,.030,.03]
    for j in range(len(outer)):
        k=(j+1)%len(outer)
        for pts in [[outer[j],outer[k],inner[j]],[outer[k],inner[k],inner[j]],[inner[j],inner[k],plane]]:
            pts=np.array(pts)
            uv=pts[:,[0,2]]*[1.13,.48]+[.07*seed,.12*seed]
            m.face(STONE,pts,[0,1,0],uv,tint=.96+.03*np.sin(seed))
    return m


def trestle():
    m=Geometry()
    # Coordinates are local to the veranda. Tread 3 on the main stair is at z=1.388, y=-.445.
    z=1.388
    for zz in [z-.14,z+.14]:
        m.box(WOOD,(-1.038,-.502,zz),(1.56,.083,.056),.008)
        for x in [-1.73,-1.10,-.39]:
            a=np.array([x-.013,-1.48,zz+.012])
            b=np.array([x,-.499,zz])
            m.tube(WOOD,[a,b],[.040,.036],9)
            phi=np.linspace(0,4*np.pi,28)
            p=b+np.stack((.045*np.cos(phi),-.045+.013*phi/(4*np.pi),.045*np.sin(phi)),-1)
            m.tube("Binding",p,.004,5)
        m.tube(WOOD,[[-1.72,-.756,zz],[-1.13,-.51,zz]],.021,8)
    rng=np.random.default_rng(802)
    for i in range(16):
        x=-1.826+(i+.5)*.098
        width=rng.uniform(.091,.096)
        m.box(WOOD,(x,-.462+rng.uniform(-.002,.002),z+rng.uniform(-.013,.013)),
              (width,.034,rng.uniform(.414,.453)),.007,tint=rng.uniform(.72,.92))
    return m


def verge():
    rng=np.random.default_rng(4071)
    m=Geometry()
    for tuft in range(7):
        origin=np.array([rng.uniform(-.16,.16),-.015,rng.uniform(-.14,.14)])
        for _ in range(rng.integers(8,15)):
            a=rng.uniform(0,np.pi*2)
            ray=np.array([np.sin(a),0,np.cos(a)])
            across=np.array([ray[2],0,-ray[0]])
            foot=origin+ray*rng.uniform(.005,.032)
            rise=rng.uniform(.06,.17)
            reach=rng.uniform(.047,.20)
            t=np.array([0.,.31,.65,.87,1.])
            h=rise*(1.-(1.-t)**2)-.34*reach*t**3
            nodes=foot+np.outer(t**1.36*reach,ray)+np.outer(h,[0,1,0])
            w=rng.uniform(.003,.008)*np.array([.69,1,.79,.50,.025])
            blades=np.stack([nodes-across*w[:,None],nodes+np.outer(w*.34,[0,1,0]),nodes+across*w[:,None]],1)
            uv=np.stack(np.meshgrid([0,.5,1],t),-1)
            tint=np.broadcast_to((.32+.58*t)[:,None,None],blades.shape).reshape(-1,3)
            m.grid("Wet sedge",blades,uv,tint,reverse=True)
    return m


if __name__=="__main__":
    export_mesh(MODELS/"monsoon_path_sedge.glb",verge(),MATS)
    for name,seed in [("flag",13),("shale",31),("cobble",62)]:
        export_mesh(MODELS/("monsoon_path_"+name+".glb"),fieldstone(seed),MATS)
    export_mesh(MODELS/"monsoon_shore_walk.glb",trestle(),MATS)
