"""Bank bamboo for the medicine landing. Each root is planted on its own terrain sample."""
from pathlib import Path
import numpy as np
from PIL import Image
from gltf_mesh import Geometry, export_mesh, normalized

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
CULM="Waxed internodes"
JOINT="Node rim"
SHEATH="Paper sheath"
LEAF="Lanceolate blade"
MATS={
    CULM:([.77,.79,.68],"environment/monsoon_culm.jpg",.49,None),
    JOINT:([.63,.60,.44],"environment/monsoon_culm.jpg",.68,None),
    SHEATH:([.67,.65,.51],"environment/monsoon_shed_sheath.jpg",.91,None),
    LEAF:([.80,.86,.71],"environment/monsoon_bamboo_leaf.jpg",.66,None),
}


def blade_texture():
    # The leaf edge is geometry. Narrow longitudinal veins run into its pointed tip.
    rng=np.random.default_rng(1873)
    u,v=np.meshgrid(np.linspace(-1,1,96),np.linspace(0,1,192))
    ridges=np.cos(38*u+1.5*v+1.3*u*v)**4
    green=np.stack((95+13*ridges+8*v,115+12*ridges+11*v,54+6*ridges+3*v),-1)
    rib=np.exp(-(u/.038)**2)[:,:,None]
    green+=rib*np.array([35,29,15])
    green+=rng.normal(0,2.2,u.shape)[:,:,None]
    Image.fromarray(np.uint8(np.clip(green,0,255))).save(MODELS/"environment/monsoon_bamboo_leaf.jpg",quality=94)


def sheath_texture():
    bark=np.array(Image.open(MODELS/"environment/monsoon_culm.jpg").convert("L").resize((128,256)),dtype=float)
    fibre=(bark-bark.mean())*.19
    x=np.arange(128)[None,:]
    fibre+=3*np.sin(x*2.1)+2*np.sin(x*.77)
    paper=np.array([153,148,116])+fibre[:,:,None]
    Image.fromarray(np.uint8(np.clip(paper,0,255))).save(MODELS/"environment/monsoon_shed_sheath.jpg",quality=93)


def blade(m,root,forward,length,width,roll,tint):
    forward=normalized(forward)
    across=normalized(np.cross([0,1.,0],forward))
    normal=np.cross(forward,across)
    spread=across*np.cos(roll)+normal*np.sin(roll)
    h=np.array([0,.22,.55,.84,1.])
    line=root+forward*h[:,None]*length
    line[:,1]+=length*(.16*np.sin(np.pi*h)-.28*h**2)
    widths=width*np.array([.09,.81,1.,.55,.025])
    centers=line+normal*(.17*widths)[:,None]
    pts=np.stack([line-spread*widths[:,None],centers,line+spread*widths[:,None]],axis=1)
    uv=np.stack(np.meshgrid([0,.5,1],h),-1)
    m.grid(LEAF,pts,uv,tint,reverse=True)


def build_cane(seed,height,radius,lean):
    rng=np.random.default_rng(seed)
    m=Geometry()
    levels=np.r_[-.17,0.,np.cumsum(rng.uniform(.19,.38,16))]
    levels=levels[levels<height-.13]
    levels=np.r_[levels,height]
    def spine(y):
        t=np.maximum(y/height,0)
        return np.stack((lean*(.73*t+.27*t**2),y,.17*t*t+.028*t*np.sin(4*t)),axis=-1)
    def width(y):
        return radius*(1.-.90*max(y/height,0.)**1.5)
    angles=np.linspace(0,2*np.pi,15)
    def shell(rings,surface,tint):
        rows=[];tex=[]
        for y,r,v in rings:
            rr=r*(1+.029*np.cos(3*angles+seed))
            circle=np.stack((rr*np.sin(angles),np.zeros_like(angles),rr*np.cos(angles)),-1)
            rows.append(spine(np.asarray(y))+circle)
            tex.append(np.stack((angles/(2*np.pi),np.full_like(angles,v)),axis=-1))
        m.grid(surface,np.array(rows),np.array(tex),tint)
    rotation=rng.uniform(0,2*np.pi)
    for j,(lo,hi) in enumerate(zip(levels,levels[1:])):
        r=width(lo);r1=width(hi)
        tone=.40+.31*np.clip(hi/height,0,1)+.09*np.sin(j*1.16+seed)
        shell([(lo,r,0.),(lo+.034*(hi-lo),r*.977,.04),((lo+hi)*.5,(r+r1)*.478,.51),(hi,r1,1.)],CULM,[tone*.90,tone*.94,tone*.79])
        shell([(hi-.012,r1*.99,.65),(hi-.006,r1*1.10,.69),(hi+.004,r1*1.11,.78),(hi+.012,r1*.99,.89)],JOINT,[.73,.69,.48])
        if j in [1,4] and (j==1 or seed==29):
            # Old basal sheaths split down one side and peel away from the culm.
            a=np.linspace(rotation+j,rotation+j+2.95,15)
            v=np.linspace(0,1,5)[:,None]
            tip=(lo-hi)*(.15+.47*np.sin((a-rotation-j)/2.95*np.pi)**2)
            yy=hi+v*tip
            wrap=r1+.002+v*v*(.005+.013*(1+np.cos(a*2.1)))
            points=spine(yy)+np.stack((wrap*np.sin(a),np.zeros_like(yy),wrap*np.cos(a)),-1)
            m.grid(SHEATH,points,np.stack(np.broadcast_arrays(np.linspace(0,1,len(a))[None,:],v),-1),.65,reverse=True)
        if hi/height < (.25 if seed==29 else .40) or j==len(levels)-2:continue
        bearing=rotation+j*2.4+rng.uniform(-.35,.35)
        for b in range(2 if j%3 else 1):
            az=bearing+b*1.04
            outward=np.array([np.cos(az),0,np.sin(az)])
            across=np.array([-outward[2],0,outward[0]])
            reach=rng.uniform(.26,.53)*(.62+.60*np.sin(np.pi*hi/height))
            root=spine(np.asarray(hi))+outward*r1
            t=np.linspace(0,1,7)
            branch=root+outward*reach*t[:,None]+np.outer(.16*t+.055*np.sin(np.pi*t)-.07*t*t,[0,1,0])
            m.tube(CULM,branch,np.linspace(.009,.002,7),6)
            for k in [2,4,5]:
                side=1 if (k+b)%2==0 else -1
                ray=normalized(outward+across*side*rng.uniform(.55,1.36))
                twig=branch[k]+ray*reach*rng.uniform(.24,.46)+[0,rng.uniform(-.03,.08),0]
                m.tube(CULM,[branch[k],twig],np.array([.0034,.0016]),5)
                for n in range(5):
                    along=n/5.
                    foot=branch[k]*(1-along)+twig*along
                    direction=ray+across*(1 if n%2 else -1)*rng.uniform(.4,1.12)+[0,rng.uniform(-.48,.22),0]
                    blade(m,foot,direction,rng.uniform(.100,.211),rng.uniform(.009,.016),
                          rng.uniform(-.85,.85),rng.uniform(.54,1.0))
    return m


if __name__=="__main__":
    blade_texture()
    sheath_texture()
    for name,params in [("mature",(29,3.47,.061,.83)),("green",(16,3.08,.044,.52)),
                        ("arching",(83,2.63,.032,.84))]:
        export_mesh(MODELS/("monsoon_cane_"+name+".glb"),build_cane(*params),MATS)
