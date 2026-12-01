"""Register the Antarctic envoy's plate, profile and rear turnaround to solid surfaces."""
from pathlib import Path
import numpy as np
from PIL import Image
from portrait_projection import project
from gltf_mesh import Geometry,export_mesh,normalized
from build_council_witnesses import torso,ellipsoid,uv,MATS,BOOT,BELT,SKIN
from build_roman_secretary import sections,curve
ROOT=Path(__file__).resolve().parents[2];MODELS=ROOT/"assets/models";FABRIC=MODELS/"materials"
TAU=2*np.pi;S=.00115
SKULL,PLATE,COLLAR,CLOTH,LEATHER,PIN="Courier portrait","Riveted cuirass","Felt collar","Snow-dusted wool","Harness leather","Hair pin"
MATS.update({
 SKULL:([1.,1.,1.],"materials/ice_envoy_head.jpg",.77,None),
 PLATE:([1.,.98,.96],"materials/ice_envoy_plates.jpg",.63,None),
 COLLAR:([.86,.89,.90],"materials/ice_envoy_felt.jpg",.95,None),
 CLOTH:([.91,.93,.95],"materials/ice_envoy_wool.jpg",.91,None),
 LEATHER:([.82,.72,.66],"materials/ice_envoy_strap.jpg",.69,None),
 PIN:([.23,.21,.19],"materials/tooling.png",.57,None),
})

def head_section(a,y):
    profile=np.array([[99,38,1622,1716],[110,57,1596,1736],[126,71,1577,1750],[147,84,1563,1761],
         [169,88,1556,1766],[188,89,1547,1768],[203,87,1552,1768],[217,86,1546,1767],[231,85,1537,1764],
         [246,81,1529,1760],[254,79,1536,1757],[264,76,1547,1753],[275,70,1544,1747],
         [283,66,1549,1740],[298,60,1550,1724],[310,47,1550,1701],[320,32,1558,1688],[327,16,1587,1683]])
    width,front,back=[np.interp(y,profile[:,0],profile[:,i]) for i in [1,2,3]]
    x=width*np.sin(a);cos=np.cos(a);mid=front+(back-front)*.54
    # Carry the forehead into the cheeks; isolate the projecting bridge and tip to the nose.
    cheek=np.interp(y,[99,155,186,211,236,256,279,303,327],[1619,1576,1563,1566,1567,1563,1561,1564,1587])
    face=front+(cheek-front)*(1-np.exp(-(x/20.)**2))*np.clip((y-174)/32,0,1)
    z=np.where(cos>0,mid-(mid-face)*np.maximum(0,cos)**.65,mid+(back-mid)*np.maximum(0,-cos)**.84)
    z+=6.4*np.exp(-((np.abs(x)-31)/19)**2-((y-203)/10)**2)*np.maximum(cos,0)
    # Outer ear helix stands proud of the natural profile.
    d=((z-1657)/23)**2+((y-234)/32)**2
    x+=np.sign(x)*5.7*np.exp(-((np.sqrt(d)-.77)/.28)**2)*np.abs(np.sin(a))**2
    return x,z

def head(study):
    m=Geometry()
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,145),np.linspace(99,327,101))
    x,z=head_section(a,y);points=np.stack((x*S,1.884-y*S,(1642-z)*S),axis=-1)
    m.grid(SKULL,points,uv((a+np.pi)/TAU,(y-99)/228),reverse=True)
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,1024),np.linspace(99,327,512))
    x,z=head_section(a,y)
    col=project(study,x,y,z,a,1004,342,np.minimum(y,283))
    Image.fromarray(np.uint8(col)).save(FABRIC/"ice_envoy_head.jpg",quality=95)
    # Individual raised silk wraps, dark pin, and the slightly flared tied knot.
    t=np.linspace(0,1,41)[:,None];a=np.linspace(-np.pi,np.pi,81)[None,:]
    py=108-92*t;rx=np.interp(py[:,0],[16,29,57,77,99,108],[31,42,40,33,32,34])[:,None]
    p=np.stack(np.broadcast_arrays(rx*S*np.sin(a),1.884-py*S,-.047+rx*S*np.cos(a)),axis=-1)
    m.grid(CLOTH,p,uv(a/TAU,t))
    for i in range(6):
        y=1.884-(106-i*4.1)*S;r=(33+i*.13)*S;aa=np.linspace(0,TAU,51)
        m.tube(PIN,np.stack([r*np.sin(aa),y+.002*np.cos(aa+i*.4),-.047+r*np.cos(aa)],-1),.0022,7)
    m.tube(PIN,[[-.090,1.804,-.047],[-.046,1.804,-.047],[.047,1.804,-.047],[.070,1.806,-.047]],[.004,.0029,.0026,.0007],9)
    return m

BODY_PROFILE=np.array([[351,.096,.083],[388,.199,.123],[427,.220,.141],[456,.220,.144],[516,.210,.141],
                       [578,.205,.137],[660,.192,.132],[738,.183,.134],[784,.185,.133]])
def cuirass(m,study):
    def shell(a,y):
        rx=np.interp(y,BODY_PROFILE[:,0],BODY_PROFILE[:,1]);rz=np.interp(y,BODY_PROFILE[:,0],BODY_PROFILE[:,2])
        return np.stack(np.broadcast_arrays(rx*np.sin(a),1.884-y*S,-.011+rz*np.cos(a)),axis=-1)
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,1024),np.linspace(351,784,620))
    p=shell(a,y);x=p[:,:,0]/S
    # Profile shoulder leather is exposed near the neck; lower side view shows a wool sleeve.
    side=1647-p[:,:,2]/S
    col=project(study,x,y,side,a,1003,343)
    Image.fromarray(np.uint8(col)).save(FABRIC/"ice_envoy_plates.jpg",quality=95)
    for lo,hi in [(351,458),(457,577),(576,659),(658,735),(734,784)]:
        a,y=np.meshgrid(np.linspace(-np.pi,np.pi,109),np.linspace(lo,hi,16))
        p=shell(a,y)
        # A slight flare gives each lower edge a readable thickness in grazing light.
        v=(y-lo)/(hi-lo);p[:,:,0]+=.0038*v*np.sin(a);p[:,:,2]+=.0038*v*np.cos(a)
        m.grid(PLATE,p,uv((a+np.pi)/TAU,(y-351)/433),reverse=True)
        if hi!=784:m.tube(BOOT,p[-1],.0017,6)
    for aft in [1.,-1.]:
        for side in [-1.,1.]:
            y=np.linspace(365,770,65)[:,None]
            px=side*np.interp(y,[365,470,740,770],[.130,.118,.089,.087])+np.linspace(-.009,.009,7)[None,:]
            a=np.arcsin(np.clip(px/np.interp(y,BODY_PROFILE[:,0],BODY_PROFILE[:,1]),-.965,.965))
            if aft<0:a=np.pi-a
            p=shell(a,y);p[:,:,2]+=aft*.006
            m.grid(LEATHER,p,uv(np.linspace(0,1,7)[None,:],(y-365)/405))
    # Felt neck guard bridges the throat, shoulders and the back plates.
    t=np.linspace(0,1,16)[:,None];a=np.linspace(-np.pi,np.pi,91)[None,:]
    y=1.884-(354-66*t)*S-.041*np.maximum(0,np.cos(a))**3
    p=np.stack(np.broadcast_arrays((.119-.037*t)*np.sin(a),y,-.017+(.105-.032*t)*np.cos(a)),-1)
    m.grid(COLLAR,p,uv(a/TAU*2,t))

def stride(body,leading):
    # The planted boot travels back beneath the pelvis while the opposite knee
    # carries its hem forward. Plates above the sash keep their fitted shape.
    pose=Geometry()
    for material,parts in body.parts.items():
        for points,normals,coords,color,faces in parts:
            x,y,z=points.T
            split=np.tanh(x/.046)*leading
            lower=np.clip((.86-y)/.68,0,1)
            reach=.158*split*lower
            lift=.042*np.maximum(split,0)*lower**2
            sway=np.zeros_like(x)
            if material in [CLOTH,SKIN]:
                sleeve=np.clip((1.44-y)/.46,0,1)*np.clip((abs(x)-.12)/.07,0,1)
                reach-=.078*split*sleeve
                sway+=.007*np.sign(x)*sleeve
            if material==BOOT:lift+=.014*np.maximum(split,0)*np.clip((z+.02)/.14,0,1)
            moved=points+np.stack([sway,lift,reach],-1)
            pose.add(material,moved,faces,coords,color)
    return pose

def build():
    study=np.asarray(Image.open(ROOT/"docs/art/antarctic-courier.jpg").convert("RGB"),float)
    for name,box in [("wool",(557,570,598,640)),("strap",(440,510,454,626)),("felt",(309,306,372,335))]:
        tex=Image.fromarray(study.astype(np.uint8)).crop(box).resize((128,192),Image.Resampling.BICUBIC)
        tex.save(FABRIC/("ice_envoy_"+name+".jpg"),quality=94)
    m=Geometry();torso(m,False,"courier");cuirass(m,study)
    for side in [-1,1]:
        c=curve([[side*.14,1.435,-.014],[side*.205,1.417,-.018],[side*.231,1.323,-.003],
                 [side*.252,1.187,.044],[side*.245,1.064,.096],[side*.222,.989,.123]],np.linspace(0,1,49))
        radius=np.interp(np.linspace(0,1,len(c)),[0,.23,.49,.76,1],[.061,.085,.073,.060,.038])
        sections(m,CLOTH,c,radius,radius*.98,52,folds=lambda t,a:1+.051*np.cos(7*a+t*3)+.067*np.sin(4*a+21*t)*np.sin(t*np.pi)**2)
        ellipsoid(m,SKIN,[side*.221,.957,.125],[.026,.055,.023])
    export_mesh(MODELS/"antarctic_courier.glb",m,MATS,poses={"Left step":stride(m,-1),"Right step":stride(m,1)})
    export_mesh(MODELS/"antarctic_courier_head.glb",head(study),MATS)
if __name__=="__main__":build()
