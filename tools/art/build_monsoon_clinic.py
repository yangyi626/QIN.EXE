"""Re-roof the existing veranda without moving its numbered evidence or its stair."""
from pathlib import Path
import numpy as np
from gltf_mesh import Geometry, export_mesh
from build_harbor_navigator import load_glb, array

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
REED="Laid river reed"
END="Cut bundles"
DARK="Underside of thatch"
RAFTER="Adzed rafters"
TIE="Split cane lashings"
MATS={
    REED:([.62,.59,.49],"environment/monsoon_thatch.jpg",.92,None),
    END:([.71,.65,.48],"environment/monsoon_thatch.jpg",.94,None),
    DARK:([.32,.30,.24],"environment/reed_weave.jpg",.97,None),
    RAFTER:([.57,.47,.34],"environment/grain_elm.jpg",.84,None),
    TIE:([.48,.42,.28],"environment/grain_canvas.jpg",.90,None),
}


def veranda(m):
    doc,data=load_glb(MODELS/"monsoon_infirmary.glb")
    for prim in doc["meshes"][0]["primitives"]:
        material=doc["materials"][prim["material"]]
        name=material["name"]
        if name=="Thatch":continue
        pbr=material["pbrMetallicRoughness"]
        texture=doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]]["source"]]["uri"]
        MATS[name]=(pbr["baseColorFactor"][:3],texture,pbr["roughnessFactor"],None)
        v,n,uv,color=[array(doc,data,prim["attributes"][key]) for key in ["POSITION","NORMAL","TEXCOORD_0","COLOR_0"]]
        tri=array(doc,data,prim["indices"]).reshape(-1,3)
        top=v[tri,1].max(1);bottom=v[tri,1].min(1)
        if name=="Cord":tri=tri[top<1.16]
        elif name=="Reed wall":
            # Open the tall left panel to the back shelves above the treatment bench.
            left=(np.mean(v[tri,0],1)<-.51)&(np.mean(v[tri,2],1)>-.12)
            tri=tri[~left]
        elif name=="River timber":
            # Old roof spars ran down both pitches. Keep the wall posts and lintels.
            cutoff=(top>1.15)|((bottom>.78)&(np.max(np.abs(v[tri,2]),1)>.83))
            tri=tri[~cutoff]
        used,indices=np.unique(tri,return_inverse=True)
        # Hang the dressings in the adjoining bay, out of the sampling station.
        if name in ["Linen","Indigo","Cord"]:
            v=v.copy()
            hanging=(v[:,2]>.55)&(v[:,1]>.38)
            v[hanging,0]+=.56
        tone=np.ones((len(v),1))
        if name in ["River timber","Cane","Reed wall","Wet teak"]:
            shelter=np.clip((.79-v[:,2])/.69,0,1)*np.clip((v[:,1]+.06)/.36,0,1)
            tone[:,0]-=.35*shelter
        m.parts[name].append((v[used],n[used],uv[used],(color*tone)[used],indices.reshape(-1,3)))


def point(side,u,t):
    # A short hipped end turns the roof down over the downstream gable.
    left=-1.70-.18*t
    right=1.01+.82*t
    x=left+(right-left)*u
    ridge=1.90-.20*u+.045*np.cos(np.pi*2*u)
    lip=1.15-.21*u+.033*np.cos(5.6*u+.4)
    y=ridge*(1.-t)+lip*t-.071*np.sin(np.pi*t)
    z=-.085*(1-t)+side*(1.11+.053*np.cos(4*u))*t
    return np.stack(np.broadcast_arrays(x,y,z),-1)


def field(m,side):
    rng=np.random.default_rng(821 if side>0 else 619)
    u=np.linspace(0,1,97)[None,:]
    for i in range(6):
        t0=i/6;t1=min(1.,(i+1)/6+.055)
        j=np.linspace(0,1,6)[:,None]
        edge=rng.normal(0,.018,(1,u.size))
        t=t0+(t1-t0)*j+edge*j**3
        p=point(side,u,t)
        p[:,:,1]+=.060*(1.-t)+.034*(1.-j)+.009*np.sin(57*u+6*i)
        tex=np.stack(np.broadcast_arrays(u*4.4,t*2.25),-1)
        weather=np.clip(.53+.25*np.cos(16*u+7*t)+.16*np.cos(37*u-8*t)+.11*np.sin(67*u+2*t),.16,.96)
        damp=(.38+.53*weather)*(.73+.27*j)+.10*j**3
        m.grid(REED,p,tex,damp.reshape(-1,1),reverse=side>0)
        lower=p[-1].copy();lower[:,1]-=.026
        m.grid(END,np.stack([lower,p[-1]]),np.stack([tex[-1],tex[-1]+[0,.035]]),.53,reverse=side>0)
    # Full soffit and thick bundled edges can be seen from both the boat and the desk.
    u,t=np.meshgrid(np.linspace(0,1,49),np.linspace(0,1,10))
    skin=point(side,u,t)-[0,.055,0]
    tex=np.stack((u*5,t*2),-1)
    m.grid(DARK,skin,tex,reverse=side<0)
    top=point(side,u[-1],np.ones(u.shape[1]))
    low=skin[-1]-[0,.020,0]
    m.grid(END,np.stack([low,top]),np.stack(np.meshgrid(np.linspace(0,5,u.shape[1]),[.3,.48]),-1))
    # Each handful has its own cut length and slightly splayed fibres.
    for k in range(185):
        along=(k+.5)/185
        length=rng.uniform(.055,.16)
        for j in range(6):
            t=np.array([.92,.978,1.,1.+length*rng.uniform(.43,1.)])
            uu=along+rng.uniform(-.0035,.0035)
            line=point(side,uu,t)
            line[:,1]-=.025*(t>.999)+np.array([0,0,.004,rng.uniform(.007,.030)])
            line[:,0]+=np.array([0,0,0,rng.uniform(-.019,.019)])
            half=rng.uniform(.0019,.0042)*np.array([1.,.91,.68,.12])
            strands=np.stack([line-np.outer(half,[1,0,0]),line+np.outer(half,[1,0,0])],1)
            m.grid(END,strands,np.stack(np.meshgrid([.21,.26],[.68,.77,.80,.94]),-1),rng.uniform(.47,.88),reverse=side<0)
    for distance in np.linspace(.0,1,17):
        v=np.linspace(0,1,9)
        p=point(side,distance,v)-[0,.081,0]
        m.tube(RAFTER,p,np.linspace(.026,.018,len(p)),8)
    for depth in [.32,.72,.92]:
        pts=point(side,np.linspace(0,1,37),depth)-[0,.108,0]
        m.tube(RAFTER,pts,.026 if depth<.9 else .038,9)


def dispensary(m):
    for post in [-1.365,-.91,-.52]:
        m.box(RAFTER,(post,.56,-.504),(.035,.99,.061),.007)
    for n,h in enumerate([.28,.54,.79]):
        m.box(RAFTER,(-.952,h,-.458),(.90,.036,.246),.009)
        for i in range(5):
            x=-1.28+i*.157+.019*np.sin(i+n)
            r=.041+.011*np.cos(i*4.1+n)
            y=h+.018
            mat="Pottery" if (i+n)%3 else END
            m.lathe(mat,x,-.445,[(r*.72,y),(r*.76,y+.007),(r,y+.022),(r*.96,y+.073),
                                (r*.61,y+.086),(r*.67,y+.093),(r*.50,y+.094),(r*.47,y+.084)],18)
    for x in [-1.30,-.98,-.69]:
        m.tube(TIE,[[x,1.09,-.44],[x,.956,-.43]],.004,6)
        for i in range(7):
            a=i*2.4
            p=np.array([x+.032*np.cos(a),.953,-.43+.021*np.sin(a)])
            m.tube("Medicinal greens",[p,p+[.012,-.056,.004],p+[.018*np.sin(a),-.095-.024*np.sin(3*a),.009]],np.array([.005,.012,.002]),6)


def hip(m):
    rng=np.random.default_rng(941)
    for end in [0.,1.]:
        # Close the gable ends with hipped thatch downstream, woven lath upstream.
        front=point(1,end,np.linspace(.002,1,19))
        back=point(-1,end,np.linspace(.002,1,19))
        k=np.linspace(0,1,29)[None,:,None]
        p=front[:,None,:]*(1-k)+back[:,None,:]*k
        p[:,:,1]+=.019*np.sin(np.pi*k[:,:,0])
        uv=np.stack(np.meshgrid(np.linspace(0,2.,29),np.linspace(0,1.95,19)),-1)
        m.grid(REED if end else DARK,p,uv,.73,reverse=bool(end))
        if end:
            for z in np.linspace(0,1,117):
                pt=front[-1]*(1-z)+back[-1]*z
                m.tube(END,[pt+[-.072,.045,0],pt,pt+[rng.uniform(.031,.08),-rng.uniform(.043,.084),0]],.004,4)
    u=np.linspace(0,1,75)
    p=point(1,u,np.zeros_like(u))+[0,.064,0]
    m.tube(REED,p,.062,15)
    for t in np.linspace(.017,.986,29):
        top=point(1,t,0)+[0,.065,0]
        m.tube(TIE,[point(-1,t,.17)+[0,.045,0],top+[0,.053,-.025],top+[0,.055,.025],point(1,t,.17)+[0,.045,0]],.0056,7)


if __name__=="__main__":
    house=Geometry()
    veranda(house)
    for side in [-1,1]:field(house,side)
    hip(house)
    dispensary(house)
    export_mesh(MODELS/"monsoon_clinic_house.glb",house,MATS)
