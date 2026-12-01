"""Three posed figures for the surveyed west battlement and the gate gallery."""
import numpy as np
from gltf_mesh import Geometry, export_mesh, normalized
from build_yumen_pass import MODELS
from build_harbor_navigator import load_glb, array
from build_council_witnesses import ellipsoid
from build_roman_secretary import curve

IRON="Black laced plates"
WOOL="Russet hemp"
HIDE="Boots and belt"
SKIN="Knuckles"
RIM="Hemp edging"
MATS={
    IRON:([.46,.44,.40],"materials/hero_ule_lamella.jpg",.77,None),
    WOOL:([.32,.24,.18],"materials/ice_envoy_felt.jpg",.94,None),
    HIDE:([.15,.11,.083],"materials/tooling.png",.86,None),
    SKIN:([.87,.79,.72],"materials/ule_hand_skin.jpg",.85,None),
    RIM:([.36,.26,.17],"materials/tooling.png",.87,None),
}


def coat(geo,material,rings,sides=24,fold=.0):
    a=np.linspace(0,2*np.pi,sides+1)
    levels=[]
    for y,w,d,z in rings:
        grain=1.+fold*np.cos(8*a+y*2.5)
        levels.append(np.stack((w*np.sin(a)*grain,np.full_like(a,y),z+d*np.cos(a)*grain),-1))
    uv=np.stack(np.meshgrid(a/(2*np.pi),np.linspace(1,0,len(levels))),-1)
    geo.grid(material,np.array(levels),uv)
    geo.face(material,levels[-1],[0,1,0])


def limb(geo,material,knots,radii):
    u=np.linspace(0.,1.,9)
    geo.tube(material,curve(knots,u),np.interp(u,np.linspace(0,1,len(radii)),radii),10)


def faces():
    # Retain the campaign soldiers' painted facial UVs and hairline. A position
    # and UV cluster preserves the seam on this small, distant head.
    doc,blob=load_glb(MODELS/"soldier.glb")
    result=Geometry()
    for p in doc["meshes"][0]["primitives"]:
        mat=doc["materials"][p["material"]]
        key=mat["name"]
        if key not in ["Painted skin","Combed hair","Eyes"]:continue
        pos=array(doc,blob,p["attributes"]["POSITION"])
        uv=array(doc,blob,p["attributes"]["TEXCOORD_0"])
        tint=array(doc,blob,p["attributes"]["COLOR_0"])[:,:3]
        inds=array(doc,blob,p["indices"]).reshape(-1,3)
        groups=np.column_stack((np.round(pos/.0165),np.round(uv*14)))
        _,first,remap=np.unique(groups,axis=0,return_index=True,return_inverse=True)
        tri=remap[inds]
        usable=(tri[:,0]!=tri[:,1])&(tri[:,0]!=tri[:,2])&(tri[:,1]!=tri[:,2])
        unique_tri=np.unique(tri[usable],axis=0)
        active,local_tri=np.unique(unique_tri,return_inverse=True)
        surviving=first[active]
        result.add(key,pos[surviving]*[-1.,1.,-1.],local_tri.reshape(-1,3),uv[surviving],tint[surviving])
        pbr=mat["pbrMetallicRoughness"]
        uri=doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]]["source"]]["uri"]
        MATS[key]=(pbr["baseColorFactor"][:3],uri,pbr["roughnessFactor"],None)
    return result


def rotated(points,yaw):
    x,y,z=points.T
    return np.stack((x*np.cos(yaw)+z*np.sin(yaw),y,-x*np.sin(yaw)+z*np.cos(yaw)),-1)


def defender(heads,stance):
    crouched=stance==0
    drop=[.45,.09,0.][stance]
    suit=Geometry()
    coat(suit,WOOL,[(.60,.241,.16,0),(.72,.24,.158,0),(.91,.182,.136,0),
                    (1.08,.166,.12,0),(1.38,.209,.132,0),(1.47,.12,.104,0)],fold=.08)
    coat(suit,IRON,[(1.02,.179,.139,.006),(1.10,.179,.143,.008),(1.29,.214,.151,.006),
                    (1.39,.208,.132,0),(1.445,.128,.109,0)])
    coat(suit,HIDE,[(.96,.193,.151,.004),(.985,.194,.151,.004),(1.019,.185,.146,.005)])
    # Narrow overlapping skirt lames leave the front split free as the knees bend.
    for layer in range(3):
        h=.74+.082*layer
        coat(suit,IRON,[(h,.233-layer*.012,.171-layer*.011,0),
                        (h+.086,.218-layer*.012,.159-layer*.011,0)],20,.045)
    for side in [-1,1]:
        limb(suit,RIM,[[side*.071,1.45,.086],[side*.100,1.395,.12],[side*.118,1.36,.128]],
             [.013,.014,.014])
    for side in [-1,1]:
        shoulder=np.array([side*.187,1.384,.001])
        if stance==0:
            elbow=np.array([side*.288,1.085,.245])
            hand=np.array([side*.169,.98,.384])
        elif stance==1:
            elbow=np.array([side*.272,1.15,.080])
            hand=np.array([side*.213,.992,.30]) if side>0 else np.array([-.094,1.00,.166])
        else:
            elbow=np.array([side*.256,1.12,.021 if side>0 else .064])
            hand=np.array([.269,.891,.131]) if side>0 else np.array([-.124,1.02,.211])
        limb(suit,WOOL,[shoulder,shoulder*.39+elbow*.61,elbow,elbow*.58+hand*.42,hand],
             [.102,.090,.072,.076,.050])
        limb(suit,IRON,[shoulder,shoulder*.70+elbow*.30,shoulder*.46+elbow*.54],[.108,.111,.092])
        wrist=elbow*.24+hand*.76
        limb(suit,HIDE,[wrist,hand],[.061,.049])
        ellipsoid(suit,SKIN,hand+[0,-.026,.014],[.043,.055,.038],12)
    chin=np.array([0,1.45,0])
    for mat,parts in heads.parts.items():
        for points,_,uv,tint,tri in parts:
            pose=rotated(points-chin,[-.21,.53,-.27][stance])+chin
            suit.add(mat,pose,tri,uv,tint)
    result=Geometry()
    for mat,parts in suit.parts.items():
        for points,_,uv,tint,tri in parts:
            q=points.copy();q[:,1]-=drop
            q[:,2]+=([.22,.08,.018][stance])*(q[:,1]+drop-.83)
            result.add(mat,q,tri,uv,tint)
    for side in [-1,1]:
        foot=np.array([side*(.184 if crouched else .143),.076,.11 if side>0 else -.095])
        knee=np.array([side*(.203 if crouched else .145),(.43 if crouched else .49),(.33 if crouched else .065)+foot[2]*.55])
        hip=np.array([side*.12,.86-drop,0.])
        limb(result,WOOL,[hip,hip*.45+knee*.55,knee],[.102,.108,.082])
        limb(result,HIDE,[knee,knee*.43+foot*.57,foot],[.086,.072,.061])
        ellipsoid(result,HIDE,foot+[0,-.017,.037],[.075,.059,.149],14)
    return result


def build():
    heads=faces()
    group=Geometry()
    # The first sentry crouches on the west tower. The two on the gallery
    # stand on the upper plank face, between the actual surveyed column axes.
    stations=[([7.265,5.351,-5.18],-.63,.33),
              ([8.80,5.101,-4.67],-.85,.382),
              ([10.10,5.142,-3.72],-.27,.39)]
    for i,(position,yaw,scale) in enumerate(stations):
        guard=defender(heads,i)
        for mat,parts in guard.parts.items():
            for points,_,uv,tint,tri in parts:
                group.add(mat,rotated(points,yaw)*scale+position,tri,uv,tint)
    export_mesh(MODELS/"yumen_gallery_watch.glb",group,MATS,metallic={IRON:.20})


if __name__=="__main__":
    build()
