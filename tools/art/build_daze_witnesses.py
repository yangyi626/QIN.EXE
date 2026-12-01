"""The petitioner and the clerk at the Daze register, projected from their own three-view sheet."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

from gltf_mesh import Geometry, export_mesh
from build_council_witnesses import uv, digit, ellipsoid, SKIN, NAIL
from build_roman_secretary import curve, sections
from build_penglai_tanghe import chart_hand
from portrait_projection import project
from build_harbor_navigator import load_glb, array

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
TAU=2*np.pi

def curled_hand(mesh,wrist,writing,upper):
    if writing:
        palm=wrist+np.array([.003,.012,.050])
        ellipsoid(mesh,SKIN,palm,[.031,.024,.055],32)
        tip=wrist+np.array([.021,-.022,.123])
        shaft=np.array([.031,.182,-.084])
        mesh.tube("Brush",[tip,tip+shaft],.0046,9)
        mesh.tube("Bristles",[tip,tip+[-.002,-.004,.005]],[.0045,.0004],9)
        grasp=tip+shaft*.30
        for i in range(4):
            sx=-.016+i*.012;start=palm+[sx,.007,.026]
            end=grasp+[-.002+i*.001,-.012+i*.004,-.014+i*.006]
            digit(mesh,[start,start+[.001,.015,.021],end+[-.010,.010,.005],end],[.0082,.0078,.0067,.0035])
        digit(mesh,[palm+[.016,-.004,.005],palm+[.035,.007,.036],grasp+[.006,.006,-.007],grasp+[.002,0,.001]],[.011,.010,.008,.003])
    else:
        sign=1 if upper else -1
        palm=wrist+np.array([-.014*sign,.003,.038])
        ellipsoid(mesh,SKIN,palm,[.034,.019,.049])
        for i in range(4):
            start=palm+[sign*(-.018+.012*i),.002,.023]
            digit(mesh,[start,start+[-sign*.002,.009,.024],start+[-sign*.013,-.002,.043],start+[-sign*.022,-.013,.041]],[.0083,.008,.007,.003])
        digit(mesh,[palm+[-sign*.018,0,0],palm+[-sign*.034,.013,.018],palm+[-sign*.031,.014,.049],palm+[-sign*.017,.009,.056]],[.011,.009,.007,.003])

def human_face(head,mats,clerk,name,scale,sole,neck_y):
    # Fit the project's MakeHuman face to the eyes, nose, lips and chin in each study.
    doc,blob=load_glb(MODELS/"harbor_quay_hand.glb")
    title="Portrait skin"
    photo=Image.open(ROOT/"docs/art/daze-witness-faces.jpg").convert("RGB")
    left=768 if clerk else 0
    texture="materials/daze_"+name+"_face.jpg"
    photo.crop((left,0,left+768,1024)).save(MODELS/texture,quality=96)
    mats[title]=([.96,.95,.94],texture,.84,None)
    mats["Eyes"]=([.88,.85,.80],"environment/harbor_pilot_eyes.jpg",.36,None)
    levels=[1.45,1.50,1.529,1.554,1.575,1.597,1.615,1.657,1.675,1.707,1.75,1.79]
    row=[104,95,86,77,68,60,56,45,41,30,15,2] if clerk else [108,99,91,85,79,73,70,59,54,41,25,15]
    raster_y=[1010,937,846,761,706,630,602,476,435,344,214,80] if clerk else [1022,942,836,779,721,651,626,516,466,355,218,86]
    for primitive in doc["meshes"][0]["primitives"]:
        source=doc["materials"][primitive["material"]]["name"]
        if source not in ["Eyes","Painted skin"]:continue
        att=primitive["attributes"]
        p=array(doc,blob,att["POSITION"])*[-1.,1.,-1.]
        f=array(doc,blob,primitive["indices"]).reshape(-1,3)
        x,y,z=p.T
        py=np.interp(y,levels,row)
        az=np.arctan2(x/.099,(z+.004)/.122)
        hair_edge=(31 if clerk else 38)+(.5-.5*np.cos(az))*(67 if clerk else 56)
        if source=="Painted skin":
            below_collar=(y<1.51)&((abs(x)>.054)|(abs(z)>.066))
            hidden=py<hair_edge+.5
            f=f[~hidden[f].all(1)&~below_collar[f].any(1)]
            center=1163-left if clerk else 437
            pixel_x=center+x*np.interp(y,[1.50,1.55,1.63,1.66,1.73],[2080,2380,2470,2430,2460])
            pixel_y=np.interp(y,levels,raster_y)
            # The unexposed nape takes neck colour; wrap hair around the ear without projecting the studio backdrop.
            rear=np.clip((.012-z)/.068,0,1)
            pixel_x=pixel_x*(1.-rear)+(center+np.sign(x)*(85.+16.*np.cos(35*y)))*rear
            pixel_y=pixel_y*(1.-rear)+(921.+23.*np.sin(43*y))*rear
            coords=np.stack([pixel_x/768,pixel_y/1024],-1)
        else:coords=array(doc,blob,att["TEXCOORD_0"])
        xx=x*(.86 if clerk else .83)
        zz=z*(.91 if clerk else .88)+.014
        if not clerk:
            xx*=1.-.087*np.exp(-((y-1.554)/.036)**2)
            zz-=.006*np.exp(-((y-1.615)/.021)**2)*np.exp(-(x/.023)**2)
        points=np.stack([xx,(sole-py)*scale-neck_y,zz],-1)
        head.add(title if source=="Painted skin" else "Eyes",points,f,coords)

def build(clerk):
    name="clerk" if clerk else "petitioner"
    source=Image.open(ROOT/"docs/art/daze-petitioner-clerk.jpg").convert("RGB")
    row=512 if clerk else 0
    sheet=source.crop((0,row,1536,row+512))
    photo=np.asarray(sheet,float)
    scale=.00340 if clerk else .00331
    sole=498 if clerk else 501
    front,back,side=306,(1234 if clerk else 1227),765
    atlas=Image.new("RGB",(2048,1536))
    weave=Image.open(MODELS/"environment/daze_hemp.jpg").convert("L").resize((512,512),Image.Resampling.LANCZOS)
    fabric=ImageOps.colorize(ImageOps.autocontrast(weave,cutoff=1),
                            "#302d30" if clerk else "#443127","#635e61" if clerk else "#957460")
    fabric_file="environment/daze_"+name+"_cloth.jpg"
    fabric.save(MODELS/fabric_file,quality=94)
    image="materials/daze_"+name+".jpg"
    skin_file="environment/daze_"+name+"_skin.jpg"
    skin=Image.open(MODELS/"environment/roman_hand.jpg").convert("L")
    ImageOps.colorize(ImageOps.autocontrast(skin),"#805f50" if clerk else "#8d6353","#b09079" if clerk else "#be9883").save(MODELS/skin_file,quality=94)
    garment,face,linen="Wet robes","Face and hair","Sleeve folds"
    mats={garment:([.99,.98,.96],image,.91,None),face:([.99,.98,.97],image,.78,None),
          linen:([.86,.81,.76],fabric_file,.88,None),SKIN:([.91,.88,.84],skin_file,.86,None),
          NAIL:([.49,.32,.24],None,.71,None),"Dark hair":([.070,.049,.039],None,.88,None),
          "Brush":([.55,.33,.14],"environment/daze_elm.jpg",.67,None),"Bristles":([.15,.11,.08],None,.80,None)}
    body,head=Geometry(),Geometry()
    neck_y=(sole-(92 if not clerk else 89))*scale
    lean=.30 if clerk else .36
    head_pivot=np.array([0.,neck_y,lean*(neck_y-.82)])
    slot=0
    def part(mesh,mat,rows,xsign=1,is_head=False):
        # Source coordinates run top to bottom. Nose and occiput come from the left profile.
        nonlocal slot
        controls=np.array(rows,float)
        x0=(slot%4)*512;y0=(slot//4)*384
        slot+=1
        for baking in [False,True]:
            a,py=np.meshgrid(np.linspace(-np.pi,np.pi,512 if baking else 75),np.linspace(controls[0,0],controls[-1,0],384 if baking else 49))
            if is_head and not baking:
                # Hair and cap have separate silhouettes; the forehead, eyes and jaw use facial topology.
                lower=(31 if clerk else 38)+(.5-.5*np.cos(a))*(67 if clerk else 56)
                py=controls[0,0]+(py-controls[0,0])/(controls[-1,0]-controls[0,0])*(lower-controls[0,0])
            mid,wide,nose,nape=[np.interp(py,controls[:,0],controls[:,k]) for k in range(1,5)]
            px=xsign*(mid+wide*np.sin(a))
            c=np.cos(a)
            if is_head:
                nose=nose+(1.-np.exp(-(px/6.4)**2))*(4.7*np.exp(-((py-(60 if not clerk else 61))/9)**2))
            center=(nose+nape)*.5
            pz=center+np.where(c>=0,-(center-nose)*np.maximum(c,0)**.75,(nape-center)*np.maximum(-c,0)**.84)
            if baking:
                sampler=project(photo,px,py,pz,a,front,back)
                atlas.paste(Image.fromarray(np.uint8(np.clip(sampler,0,255))),(x0,y0))
            else:
                yy=(sole-py)*scale
                zz=(side-pz)*scale+(head_pivot[2] if is_head else lean*np.maximum(yy-.82,0.))
                pos=np.stack([px*scale,yy,zz],-1)
                if is_head:
                    pos-=head_pivot
                    pos[:,:,0]*=1.045
                    pos[:,:,2]=pos[:,:,2]*1.047+.002*np.cos(a)
                tex=uv((x0+.5+511*(a+np.pi)/TAU)/2048,(y0+.5+383*(py-controls[0,0])/(controls[-1,0]-controls[0,0]))/1536)
                mesh.grid(mat,pos,tex,reverse=xsign>0)
    if clerk:
        head_rows=[(4,0,17,759,793),(9,0,23,744,797),(20,0,21,738,797),(29,0,26,731,800),(36,0,27,729,798),(43,0,25,731,795),(50,0,23,730,794),(58,0,23,728,791),(64,0,21,723,790),(70,0,21,730,787),(77,0,19,733,782),(85,0,10,737,778),(92,0,9,741,776)]
        upper=[(81,0,11,741,779),(92,0,17,737,785),(104,0,36,732,787),(127,0,42,728,786),(158,0,43,723,790),(193,0,42,718,794),(204,0,43,722,793),(218,0,43,717,797)]
        coat=[(208,0,42,718,794),(233,0,49,715,796),(287,0,56,711,802),(350,0,59,707,809),(404,0,66,709,816)]
    else:
        head_rows=[(7,0,8,779,797),(16,0,19,755,808),(25,0,25,735,807),(35,0,29,730,806),(48,0,29,730,800),(54,0,26,727,798),(62,0,25,723,796),(67,0,23,730,796),(73,0,22,730,794),(84,0,16,733,783),(92,0,11,740,777),(102,0,12,743,778)]
        upper=[(89,0,13,742,779),(99,0,20,738,787),(113,0,42,732,791),(132,0,45,726,794),(159,0,44,720,796),(181,0,39,723,790),(195,0,37,726,791),(208,0,38,719,794),(237,0,51,715,798),(284,0,59,711,804),(293,0,58,714,805)]
        coat=[(209,0,39,726,789),(249,0,53,721,798),(293,0,59,717,807),(339,0,65,714,811),(392,0,72,713,816),(415,0,72,714,817)]
    part(head,face,head_rows,is_head=True)
    human_face(head,mats,clerk,name,scale,sole,neck_y)
    part(body,garment,upper);part(body,garment,coat)
    for xsign in [-1,1]:
        part(body,garment,[(390,43,19,737,794),(424,43,20,740,794),(454,45,19,742,792),
                            (470,46,13,746,791),(478,46,12,742,788),(488,49,17,724,789),(sole,49,18,723,792)],xsign)
        # Distinct arm paths put the clerk's right hand over the entries and the petitioner's two hands on the edge.
        wrist=np.array([xsign*(.14 if clerk else .095),.964 if clerk else .960,
                         (.57 if xsign<0 else .42) if clerk else (.394 if xsign<0 else .361)])
        if not clerk:
            wrist=np.array([xsign*(.045 if xsign<0 else .034),.991+(.029 if xsign>0 else 0.),.365 if xsign>0 else .345])
        shoulder=np.array([xsign*.132,1.302 if clerk else 1.263,.143])
        elbow=np.array([xsign*(.193 if clerk else .186),1.058 if clerk else 1.028,.220])
        t=np.linspace(0,1,45)
        path=curve([shoulder+[-xsign*.091,.001,-.012],shoulder,shoulder+[xsign*.035,-.11,.014],elbow,elbow*.37+wrist*.63+[0,-.015,.016],wrist],t)
        width=np.interp(t,[0,.17,.35,.54,.75,.89,1],[.021,.050,.067,.059,.060,.049,.037])
        def folds(t,a):
            return 1.+.087*np.cos(7*a+5*t)+.074*np.sin(29*t+1.8*np.sin(3*a))*np.sin(np.pi*t)
        end=43 if clerk else 33
        sleeve=sections(body,linen,path[:end],width[:end],width[:end]*1.04,36,folds)
        inner=path[end-1]+.76*(sleeve[-1]-path[end-1])
        body.grid(linen,np.stack([sleeve[-1],inner,inner-.005*(path[end-1]-path[end-3])]),
                  uv(np.linspace(0,1,37),np.array([[0.],[.14],[.29]])))
        for j in [end-4,end-1]:body.tube(linen,sleeve[j],.0035,7)
        start=end-2
        skin_r=np.linspace(.040 if clerk else .045,.027,len(path[start:]))
        sections(body,SKIN,path[start:],skin_r,skin_r*.84,31)
        if not clerk or xsign<0:
            curled_hand(body,wrist,clerk,xsign>0)
        else:
            palm=chart_hand()
            for material,parts in palm.parts.items():
                for v,n,u,c,f in parts:
                    transform=np.array([-.88,.88,.90])
                    body.parts[material].append((v*transform+wrist,n*np.sign(transform),u,c,f[:,::-1]))
    if not clerk:
        for sign in [-1,1]:
            path=curve([[sign*.075,.201,.025],[sign*.098,.161,.044],[sign*.086,.108,.052],[sign*.099,.064,.052],[sign*.087,.016,.043]],np.linspace(0,1,23))
            head.tube("Dark hair",path,np.linspace(.0031,.0006,len(path)),6)
    atlas.save(MODELS/image,quality=96)
    export_mesh(MODELS/("daze_"+name+".glb"),body,mats)
    export_mesh(MODELS/("daze_"+name+"_head.glb"),head,mats)
    print(name,"head pivot",head_pivot)

if __name__=="__main__":
    build(False)
    build(True)
