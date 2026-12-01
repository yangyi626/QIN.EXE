"""Three-view registered model of Tang He in the gallery helmet and shipboard armour."""
from pathlib import Path
import numpy as np
from PIL import Image
from gltf_mesh import Geometry,export_mesh
from build_council_witnesses import uv, digit, SKIN, NAIL
from build_roman_secretary import sections, curve
from portrait_projection import project

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
S=.00183
FRONT,SIDE,BACK=297,762,1244
ATLAS="materials/penglai_tanghe.jpg"
MAT={"Dark armour":([1.,.98,.96],ATLAS,.59,None),"Skin and beard":([1.,.99,.96],ATLAS,.79,None),"Navy cloth":([.96,.98,1.],ATLAS,.91,None)}
MAT[SKIN]=([.91,.83,.74],"environment/roman_hand.jpg",.77,None)
MAT[NAIL]=([.53,.337,.265],None,.70,None)
TAU=2*np.pi

def chart_hand():
    hand=Geometry()
    t=np.linspace(0,1,29)
    path=curve([[0,.001,-.018],[.001,0,.016],[.004,-.014,.055],[.001,-.024,.090],[.001,-.026,.103]],t)
    widths=np.interp(t,[0,.22,.55,.82,1],[.023,.027,.039,.040,.026])
    thickness=np.interp(t,[0,.36,.74,1],[.021,.021,.016,.009])
    sections(hand,SKIN,path,widths,thickness,34)
    for x,length in [(-.027,.048),(-.010,.062),(.009,.072),(.027,.077)]:
        spread=x*.19
        digit(hand,[[x,-.023,.083],[x,-.022,.107],[x+spread,-.034,.094+length*.56],
                    [x+spread,-.044,.086+length],[x+spread,-.045,.094+length]],
              [.0088,.0083,.0078,.0061,.0021])
    digit(hand,[[.023,-.007,.034],[.042,-.012,.048],[.056,-.023,.067],
                [.060,-.033,.086],[.059,-.036,.097]],[.013,.012,.0095,.007,.0025])
    for surface,parts in hand.parts.items():
        for i,(points,normals,uvs,colors,faces) in enumerate(parts):
            # The little finger rests a fraction lower than the index on the curled sheet.
            distal=np.clip((points[:,2]-.106)/.028,0,1)
            correction=np.interp(points[:,0],[-.032,-.012,.011,.032],[-.00115,-.00059,-.00013,.00021])
            points[:,1]+=distal*correction
    return hand

def build():
    photo=np.asarray(Image.open(ROOT/"docs/art/penglai-tanghe.jpg").convert("RGB"),float)
    atlas=Image.new("RGB",(2048,2048));body=Geometry();head=Geometry();arm=Geometry();forearm=Geometry()
    slot=0
    def shell(mesh,material,rows,side=0,part="coat",angles=(-np.pi,np.pi),offset_y=0.):
        # Controls specify image row, lateral centre, half-width and facing profiles.
        nonlocal slot
        rows=np.asarray(rows,float);low,high=rows[0,0],rows[-1,0]
        left=slot%4*512;top=slot//4*320;slot+=1
        for bake in [False,True]:
            a,y=np.meshgrid(np.linspace(*angles,512 if bake else 85),np.linspace(low,high,320 if bake else 49))
            mid,w,nose,aft=[np.interp(y,rows[:,0],rows[:,j]) for j in (1,2,3,4)]
            x=mid+w*np.sin(a)
            depth=nose+(aft-nose)*.51
            if part=="face":
                bump=np.exp(-((y-132)/14)**2)*9+np.exp(-((y-117)/9)**2)*3
                nose=nose+bump*(1.-np.exp(-(x/10.)**2))
            c=np.cos(a)
            z=np.where(c>0,depth-(depth-nose)*np.maximum(0,c)**.73,depth+(aft-depth)*np.maximum(0,-c)**.86)
            if side:x=side*x
            # The conical aventail covers the back and both sides of the neck; its
            # two open front edges keep the eyes, cheeks and beard in the clear.
            if bake:
                color=project(photo,x,y,z,a,FRONT,BACK)
                if part=="cloak":
                    xx=np.clip((BACK-x).astype(int),0,photo.shape[1]-1);yy=y.astype(int)
                    color=photo[yy,xx]
                atlas.paste(Image.fromarray(np.uint8(np.clip(color,0,255))),(left,top))
            else:
                pos=np.stack([x*S,(994-y)*S-offset_y,(SIDE-z)*S],-1)
                if mesh is not head:
                    pos[:,:,2]+=.17*np.maximum(0.,pos[:,:,1]-.87)
                coords=uv((left+.5+511*(a-angles[0])/(angles[1]-angles[0]))/2048,
                          (top+.5+319*(y-low)/(high-low))/2048)
                if mesh is arm and low<382<high:
                    cut=np.searchsorted(y[:,0],382)
                    mesh.grid(material,pos[:cut+1],coords[:cut+1],reverse=False)
                    forearm.grid(material,pos[cut:],coords[cut:],reverse=False)
                else:
                    target=forearm if mesh is arm and low>=382 else mesh
                    target.grid(material,pos,coords,reverse=side>=0)
    neck=(994-191)*S
    shell(head,"Skin and beard",[(96,0,28,716,805),(106,0,35,712,809),(118,0,38,709,812),(129,0,38,704,812),(136,0,36,701,812),(144,0,34,710,811),(153,0,32,708,809),(169,0,28,707,803),(180,0,19,711,787),(192,0,6,716,760)],part="face",offset_y=neck)
    shell(head,"Dark armour",[(48,0,7,765,789),(53,0,16,747,800),(65,0,28,730,808),(81,0,38,719,816),(91,0,43,713,820),(99,0,44,711,821),(102,0,44,713,820)],offset_y=neck)
    shell(head,"Dark armour",[(20,0,3,789,799),(26,0,9,780,811),(34,0,10,778,818),(53,0,16,767,822),(63,0,15,759,823)],offset_y=neck)
    for side in [-1,1]:
        shell(head,"Dark armour",[(96,0,44,711,819),(112,0,44,711,823),(133,0,47,709,825),(152,0,50,710,830),(172,0,55,716,834),(186,0,65,718,838)],angles=(.98,np.pi+.012),side=side,offset_y=neck)
    shell(body,"Dark armour",[(182,0,31,729,801),(201,0,64,718,805),(222,0,89,707,812),(250,0,84,695,819),(287,0,88,684,827),(338,0,89,680,829),(377,0,90,680,831),(386,0,88,676,835),(411,0,93,673,837),(434,0,87,678,835)])
    shell(body,"Dark armour",[(429,0,90,677,835),(450,0,99,673,839),(502,0,107,667,845),(585,0,120,661,850),(601,0,111,668,850)])
    for side in [-1,1]:
        shell(body,"Navy cloth",[(560,57,46,683,826),(646,65,49,682,831),(710,69,55,690,831),(768,72,58,698,835),(793,75,39,705,810)],side)
        shell(body,"Dark armour",[(582,69,48,669,828),(645,73,50,671,827),(671,76,48,672,825)],side,angles=(-1.44,1.44))
        shell(body,"Dark armour",[(790,77,36,713,806),(810,77,37,721,806),(870,78,31,735,804),(924,80,27,733,806),(960,84,33,688,807),(978,87,36,661,808),(994,88,37,657,811)],side)
        dest=arm if side<0 else body
        shell(dest,"Navy cloth",[(209,99,18,752,805),(229,110,34,731,819),(291,131,34,735,827),(336,148,29,747,823),(373,155,30,750,821),(400,169,26,751,819),(428,175,24,748,807),(477,183,18,741,793),(500,184,15,741,785)],side)
        shell(dest,"Dark armour",[(198,104,10,758,793),(211,108,28,744,808),(233,113,32,733,820),(250,119,33,736,827),(302,139,32,737,832),(316,143,30,737,830)],side)
        shell(dest,"Dark armour",[(401,171,23,751,814),(425,176,22,748,809),(468,182,18,741,797),(494,185,18,740,787)],side)
        if side>0:shell(dest,"Skin and beard",[(494,185,13,740,784),(508,187,16,732,780),(532,188,17,726,776),(552,189,14,727,770),(570,185,7,732,760),(578,181,2,741,751)],side)
    shell(body,"Navy cloth",[(207,0,109,739,811),(275,0,116,732,837),(385,0,130,735,853),(513,0,143,720,874),(665,0,167,709,901),(741,0,176,701,921)],part="cloak",angles=(1.53,TAU-1.53))
    atlas.save(MODELS/ATLAS,quality=95)
    for name,mesh in [("tanghe",body),("tanghe_head",head),("tanghe_arm",arm),("tanghe_forearm",forearm),("tanghe_hand",chart_hand())]:
        export_mesh(MODELS/("penglai_"+name+".glb"),mesh,MAT,metallic={"Dark armour":.21})
if __name__=="__main__":build()
