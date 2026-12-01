"""Author the returning navigator and his sounding sheet in metres, facing local +Z."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from gltf_mesh import Geometry, export_mesh, normalized
from build_roman_secretary import curve, sections, write_glb

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
ENV=MODELS/"environment"
TAU=2*np.pi
PIVOT=np.array([0.,1.493,0.])
FACE,EYES,HAIR,LOCK="Navigator skin","Brown eyes","Swept hair","Loose strands"
COAT,LINEN,TRIM,IRON,LACE,RIVET="Indigo coat","Salt-worn sleeves","Hide edging","Blue iron","Flax ties","Bronze studs"
GLOVE,TIP,NAIL,PAGE,EDGE="Fingerless gloves","Fingertips","Nails","Sounding sheet","Page edges"
MATS={
 FACE:([.99,.95,.91],"environment/harbor_pilot_skin.jpg",.78,None),
 EYES:([.90,.90,.84],"environment/harbor_pilot_eyes.jpg",.30,None),
 HAIR:([.24,.22,.20],"materials/combed_hair.jpg",.72,None),
 LOCK:([.049,.039,.032],None,.64,None),
 "Collar linen":([.43,.43,.41],"environment/harbor_pilot_weave.jpg",.94,"environment/harbor_pilot_weave_n.jpg"),
 "Weathered canvas":([.20,.18,.146],"environment/harbor_pilot_weave.jpg",.94,"environment/harbor_pilot_weave_n.jpg"),
 "Boot hide":([.135,.098,.065],"materials/tooling.png",.89,None),
 "Boot wrapping":([.22,.160,.115],"environment/grain_canvas.jpg",.97,None),
 COAT:([.15,.22,.31],"environment/grain_robe.jpg",.93,None),
 LINEN:([.75,.60,.48],"environment/harbor_pilot_weave.jpg",.94,"environment/harbor_pilot_weave_n.jpg"),
 TRIM:([.145,.118,.105],"materials/tooling.png",.78,None),
 IRON:([.64,.69,.73],"environment/harbor_pilot_iron.jpg",.53,None),
 LACE:([.21,.17,.13],"environment/grain_canvas.jpg",.92,None),
 RIVET:([.44,.32,.18],None,.47,None),
 GLOVE:([.25,.21,.18],"environment/wool_felt.jpg",.94,None),
 TIP:([.79,.64,.52],"environment/roman_hand.jpg",.76,None),
 NAIL:([.51,.32,.24],None,.73,None),
 PAGE:([.98,.96,.88],"environment/harbor_sounding_leaf.jpg",.93,None),
 EDGE:([.47,.34,.19],None,.95,None),
}


def textures():
    face=Image.open(ROOT/"docs/art/harbor-navigator-face.jpg").convert("RGB")
    skin=np.asarray(face).copy()
    # The eyeballs occupy real sockets. Extend lid pigment behind the opening.
    for cx in [525,771]:
        for x in range(cx-56,cx+57):
            u=(x-cx)/56;arc=np.sqrt(max(0.,1-u*u))
            top=round(524-15*arc);bottom=round(524+15*arc)
            for y in range(top,bottom+1):
                t=(y-top)/max(1,bottom-top)
                skin[y,x]=skin[top-3,x]*(1-t)+skin[bottom+3,x]*t
    Image.fromarray(skin).save(ENV/"harbor_pilot_skin.jpg",quality=95)
    ref=Image.open(ROOT/"docs/art/harbor-navigator.jpg")
    patch=ref.crop((1404,423,1446,459)).resize((192,192),Image.Resampling.LANCZOS)
    grain=ImageOps.colorize(ImageOps.autocontrast(patch.convert("L"),cutoff=3),"#665e53","#b0a290")
    tile=Image.new("RGB",(384,384));tile.paste(grain);tile.paste(ImageOps.mirror(grain),(192,0))
    tile.paste(ImageOps.flip(tile.crop((0,0,384,192))),(0,192))
    yy,xx=np.indices((384,384))
    threads=np.sin(xx*TAU/4.)+.7*np.cos(yy*TAU/5.+.39*np.sin(xx*TAU/8.))
    woven=np.asarray(tile,dtype=float)*(.98+.029*threads[:,:,None])
    Image.fromarray(woven.clip(0,255).astype("uint8")).save(ENV/"harbor_pilot_weave.jpg",quality=94)
    dy,dx=np.gradient(threads)
    normal=normalized(np.stack([-.24*dx,.24*dy,np.ones_like(dx)],-1))
    Image.fromarray(np.uint8(127.5*(normal+1))).save(ENV/"harbor_pilot_weave_n.jpg",quality=95)
    # Colour and fine hammering from the reference's shoulder plate, without its borders.
    steel=ref.crop((1287,290,1312,318)).resize((130,144),Image.Resampling.LANCZOS)
    steel=ImageOps.colorize(ImageOps.autocontrast(steel.convert("L"),cutoff=3),"#41403e","#928c7e")
    mt=Image.new("RGB",(260,288));mt.paste(steel);mt.paste(ImageOps.mirror(steel),(130,0))
    mt.paste(ImageOps.flip(mt.crop((0,0,260,144))),(0,144));mt.save(ENV/"harbor_pilot_iron.jpg",quality=93)
    eye=Image.open(MODELS/"materials/brown_iris.png").convert("RGB")
    rgb=np.asarray(eye,dtype=float).copy();yy,xx=np.indices(rgb.shape[:2]);ux=(xx+.5)/eye.width;vy=(yy+.5)/eye.height
    for cx,cy in [(.291,.705),(.708,.296)]:
        dx=(ux-cx)/.122;dy=(vy-cy)/.122;radius=np.hypot(dx,dy);ang=np.arctan2(dy,dx)
        iris=np.asarray(face)[np.clip((523+np.sin(ang)*np.minimum(radius,1.)*11).astype(int),0,1253),
                              np.clip((525+np.cos(ang)*np.minimum(radius,1.)*20).astype(int),0,1253)].astype(float)
        lit=np.clip((radius-.34)/.15,0,1)[:,:,None]
        pigment=iris*lit+[25,24,22]*(1-lit)
        limbus=1-.35*np.clip((radius-.84)/.16,0,1);pigment*=limbus[:,:,None]
        glint=np.exp(-((dx+.26)**2+(dy+.34)**2)/.009)[:,:,None]
        pigment=pigment*(1-.65*glint)+np.array([198,196,177])*.65*glint
        mix=np.clip((1.04-radius)/.08,0,1)[:,:,None]
        rgb=rgb*(1-mix)+pigment*mix
    Image.fromarray(rgb.clip(0,255).astype('uint8')).save(ENV/"harbor_pilot_eyes.jpg",quality=96)
    rng=np.random.default_rng(957)
    # Fine rag fibres, softened salt stains and a crease across the loose sheet.
    fibres=np.asarray(ImageOps.grayscale(Image.open(ENV/"roman_papyrus.jpg").resize((720,500))),dtype=float)
    fibres=(fibres-np.median(fibres))/max(1.,np.std(fibres))
    small_noise=Image.fromarray(np.uint8(rng.uniform(0,255,(18,25))))
    stains=np.asarray(small_noise.resize((720,500),Image.Resampling.BICUBIC),dtype=float)/255.-.5
    yy,xx=np.indices((500,720));crease=np.exp(-((yy-273-.16*xx-4*np.sin(xx/46.))/2.5)**2)
    distress=3.9*fibres+16*stains+2.1*rng.normal(size=(500,720))-7.*crease
    edge=np.minimum(np.minimum(xx,719-xx),np.minimum(yy,499-yy))
    distress-=12.*np.exp(-edge/6.)
    paper=Image.fromarray(np.uint8(np.clip(np.array([188,161,123])+distress[:,:,None],0,255)))
    d=ImageDraw.Draw(paper)
    # Source the handwriting from the project font, as in the evidence book.
    font_path=ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"
    small=ImageFont.truetype(str(font_path),22);large=ImageFont.truetype(str(font_path),32)
    for x,words,font in [(633,"返航測深簿",large),(571,"近岸水深",small),(535,"潮退礁現",small),(494,"循風分泊",small)]:
        for i,c in enumerate(words):d.text((x,60+i*(font.size+7)),c,font=font,fill="#4a4030")
    d.line([(38,109),(77,128),(125,136),(156,161),(173,182),(215,199),(237,224),(297,233),(326,256),(378,266),(411,297)],fill="#776347",width=3)
    for i,(x,y) in enumerate([(110,190),(164,232),(210,265),(278,289),(331,329),(411,345)]):
        d.ellipse((x-4,y-4,x+4,y+4),outline="#514936",width=2)
        if i:d.line((x-30,y-14,x-10,y-5),fill="#877454",width=2)
    for k in range(31):
        x=47+k*11;y=115+.42*x+7*np.sin(x/43)
        d.line((x,y,x-6-rng.uniform(1,8),y+6+rng.uniform(0,9)),fill="#988164",width=1)
    for j in range(3):
        for i in range(44):
            x=40+i*8;y=264+j*25+.22*x+5*np.sin(x*.055+j)
            d.line((x,y,x+4,y+1),fill="#ae9979")
    d.text((70,281),"淺",font=small,fill="#76654f")
    d.text((362,352),"深",font=small,fill="#77654e")
    d.rectangle((570,354,616,400),outline="#914d37",width=4)
    d.text((579,361),"舟",font=small,fill="#914d37")
    paper.save(ENV/"harbor_sounding_leaf.jpg",quality=94)


def load_glb(path):
    data=path.read_bytes()
    n=struct.unpack_from("<I",data,12)[0]
    return json.loads(data[20:20+n]),data[28+n:]


def array(doc,blob,i):
    a=doc["accessors"][i];view=doc["bufferViews"][a["bufferView"]]
    dtype={5126:"<f4",5123:"<u2",5125:"<u4"}[a["componentType"]]
    width={"VEC2":2,"VEC3":3,"SCALAR":1}[a["type"]]
    return np.frombuffer(blob,dtype,a["count"]*width,view.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,width)


def face_uv(p):
    x,y,z=p.T
    v=np.interp(y,[1.45,1.5,1.52,1.55,1.572,1.60,1.615,1.66,1.68,1.74,1.79],
                [1190,1090,978,890,804,705,675,524,457,240,100])
    # Wrap colour around the temples; carry the cheek colour under the unexposed scalp.
    u=646+x*np.interp(y,[1.5,1.55,1.60,1.66,1.74],[2710,2910,2960,3070,2850])
    rear=np.clip((.046-z)/.061,0,1)
    u=u*(1-rear)+(646+np.sign(x)*(226+23*np.sin(21*y)))*rear
    v=v*(1-rear)+np.clip(704-(y-1.6)*2130,585,1120)*rear
    return np.stack([u,v],-1)/1254.


def scalp(a,t):
    hairline=.90+.87*(1-np.cos(a))+.36*np.sin(a)**6+.033*np.sin(5*a+.9)*np.exp(-a*a*.36)
    phi=hairline*(1-t)+.012*t
    return np.stack([.107*np.sin(phi)*np.sin(a)-.009*t*np.sin(np.pi*t),
        1.659+.148*np.cos(phi)+.008*np.sin(phi)**2,
        .129*np.sin(phi)*np.cos(a)-.009-.009*t],-1)


def head():
    m=Geometry();doc,b=load_glb(MODELS/"harbor_quay_hand.glb")
    for pr in doc["meshes"][0]["primitives"]:
        name=doc["materials"][pr["material"]]["name"]
        if name not in ["Painted skin","Eyes"]:continue
        att=pr["attributes"];p=array(doc,b,att["POSITION"])*[-1.,1.,-1.]
        f=array(doc,b,pr["indices"]).reshape(-1,3)
        if name=="Painted skin":
            direction=(p-[0.,1.659,-.005])/[.102,.137,.121]
            azi=np.arctan2(direction[:,0],direction[:,2])
            polar=np.arccos(np.clip(normalized(direction)[:,1],-1,1))
            hidden=polar < .90+.87*(1-np.cos(azi))+.36*np.sin(azi)**6-.12
            cropped_shoulder=(p[:,1]<1.502)&((np.abs(p[:,0])>.067)|(np.abs(p[:,2])>.066))
            f=f[~hidden[f].all(1)&~cropped_shoulder[f].any(1)]
        cheeks=np.exp(-((p[:,1]-1.625)/.023)**2)*np.clip((p[:,2]-.035)/.06,0,1)
        p[:,0]*=1.+.024*cheeks-.05*np.exp(-((p[:,1]-1.55)/.041)**2)
        uv=face_uv(p) if name=="Painted skin" else array(doc,b,att["TEXCOORD_0"])
        m.add(FACE if name=="Painted skin" else EYES,p-PIVOT,f,uv)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,101),np.linspace(0,1,24))
    pts=scalp(a,t)
    m.grid(HAIR,pts-PIVOT,np.stack([a/TAU*4,t*1.2],-1))
    rng=np.random.default_rng(918)
    # Broad swept locks overlap from the part to the temples, then gather at the nape.
    for j in range(114):
        side=1 if j%2 else -1;start=rng.uniform(.12,2.93);end=min(3.04,start+rng.uniform(.33,.85))
        ts=np.linspace(0,1,20);az=side*(start+(end-start)*ts)
        ht=(1-ts)**1.25*rng.uniform(.60,.95)+.01
        mid=scalp(az,ht);tang=normalized(np.gradient(mid,axis=0))
        normal=normalized((mid-[0,1.659,-.005])/[.102,.137,.121])
        cross=normalized(np.cross(tang,normal))
        w=.0004+rng.uniform(.002,.008)*np.sin(np.pi*ts)**.55
        curl=rng.uniform(.001,.005)*np.sin(np.pi*ts)
        mid+=normal*(.001+curl[:,None])
        ribbon=np.stack([mid-cross*w[:,None],mid+normal*.0017,mid+cross*w[:,None]],1)
        m.grid(HAIR,ribbon-PIVOT,np.stack(np.meshgrid(np.linspace(.0,.34,3),ts),-1),tint=rng.uniform(.70,1.12))
    # Wind combs the outside locks away from a broken part above the left brow.
    for j in range(72):
        side=-1 if j%3==0 else 1
        f=rng.uniform(0,1);ts=np.linspace(0,1,25)
        az=side*(.13+f*.91+(1.17+.32*f)*ts**.85)
        ht=(.60+.22*f)*(1-ts)**.84+.018*(1-ts)
        mid=scalp(az,ht);normal=normalized(mid-[0,1.662,0])
        mid+=normal*(.001+.009*np.sin(np.pi*ts)**.85)[:,None]
        tangent=normalized(np.gradient(mid,axis=0));cross=normalized(np.cross(tangent,normal))
        w=.00015+rng.uniform(.0023,.0064)*np.sin(np.pi*ts)**.58
        q=np.stack([mid-cross*w[:,None],mid+normal*.0026,mid+cross*w[:,None]],1)
        m.grid(HAIR,q-PIVOT,np.stack(np.meshgrid(np.linspace(.1,.55,3),ts),-1),tint=rng.uniform(.84,1.46))
        if j%5==0:m.tube(LOCK,mid-PIVOT+normal*.003,.00022+.00037*np.sin(np.pi*ts),5)
    for side in [-1,1]:
        for j in range(17):
            f=j/17
            path=curve([[side*(.054+.031*f),1.765-.016*f,.061-.042*f],
                        [side*(.099+.012*f),1.731-.03*f,.042-.044*f],
                        [side*(.109+.016*f),1.681-.029*f,-.026-.017*f],
                        [side*(.096+.027*f),1.661-.053*f,-.085-.060*f]],np.linspace(0,1,23))
            m.tube(HAIR,path-PIVOT,.00018+(.0006+.0005*f)*np.sin(np.linspace(0,np.pi,23))**.4,5)
    # Taper individual temple hairs past the cap and onto the brow at either side of the part.
    for side in [-1,1]:
        for j in range(25):
            f=j/24;ts=np.linspace(0,1,22)
            az=side*(.12+.49*f+(.52+.4*f)*ts)
            ht=(.36+.13*f)*(1-ts)-(.028+.095*f)*ts**2
            mid=scalp(az,ht);n=normalized(mid-[0,1.66,0])
            mid+=n*(.0025+.005*np.sin(np.pi*ts))[:,None]
            m.tube(HAIR,mid-PIVOT,.00010+(.00065+.0008*f)*np.sin(np.pi*ts)**.55,6)
    # Low braided knot and loose locks around the ear.
    knot_phi,knot_a=np.meshgrid(np.linspace(-np.pi/2,np.pi/2,16),np.linspace(0,TAU,39),indexing="ij")
    knot=np.stack([.048*np.cos(knot_phi)*np.cos(knot_a),1.595+.040*np.sin(knot_phi),
                   -.126+.035*np.cos(knot_phi)*np.sin(knot_a)],-1)
    m.grid(HAIR,knot-PIVOT,np.stack([knot_a/TAU,knot_phi/np.pi+.5],-1))
    for j in range(7):
        a=np.linspace(0,TAU,46)
        ring=np.stack([.046*np.cos(a)+.004*np.sin(3*a+j),1.578+.027*np.sin(a)+.005*j,
                       -.108-.005*j+.010*np.cos(2*a+j)],-1)
        m.tube(HAIR,ring-PIVOT,.0085,8)
    for side in [-1,1]:
        for j in range(10):
            t=np.linspace(0,1,14)
            path=curve([[side*.065,1.758,.060],[side*.098,1.708,.028],[side*.096,1.669,-.004],
                       [side*(.103+j*.0011),1.626-j*.002,-.019-.003*j]],t)
            m.tube(LOCK,path-PIVOT,.00018+.0009*np.sin(np.pi*t)**.5,5)
    return m


def garment_rows(mesh,mat,shape,turn=0.,hem=0.,count=72):
    a=np.linspace(0,TAU,count+1);rows=[];uv=[]
    for y,rx,rz in shape:
        k=np.clip((1.15-y)/.77,0,1);fold=.008*np.cos(a*11+.57*y)+(.006+.015*k)*np.cos(7*a-1.77*y)
        r=1+fold/max(rx,.01)
        rows.append(np.stack([rx*r*np.sin(a),y+hem*k*(.48+.52*np.cos(a+turn))+.012*k*np.sin(4*a),rz*r*np.cos(a)],-1))
        uv.append(np.stack([a/TAU*3,np.full_like(a,y*2.4)],-1))
    mesh.grid(mat,np.asarray(rows),np.asarray(uv))


def boots_and_coat(m):
    for side in [-1,1]:
        dz=side*.065
        p=curve([[side*.095,.91,0],[side*.112,.63,.012],[side*.130,.42,dz],[side*.139,.12,dz]],np.linspace(0,1,16))
        m.tube("Weathered canvas",p,np.interp(np.linspace(0,1,16),[0,.3,.72,1],[.094,.098,.085,.060]),30)
        a=np.linspace(0,TAU,39);rings=[]
        for y,rx,rz,shift in [(.012,.066,.134,.047),(.034,.069,.140,.049),(.064,.067,.137,.049),(.093,.063,.107,.030),(.137,.061,.069,0),(.173,.063,.068,0)]:
            rings.append(np.stack([side*.139+rx*np.sin(a),y+np.zeros_like(a),dz+shift+rz*np.cos(a)],-1))
        shoe=np.asarray(rings);m.grid("Boot hide",shoe,shoe[:,:,[0,2]]*6)
        sole=np.stack([shoe[0]-[0,.008,0],shoe[0]+[0,.006,0],shoe[1]])
        m.grid(TRIM,sole,sole[:,:,[0,2]]*6)
        for j in range(6):
            a=np.linspace(0,TAU,35);r=.068+.0025*j
            loop=np.stack([side*.136+r*np.sin(a),.172+j*.029+.014*np.cos(a+(.7 if j%2 else -.9)),dz+r*np.cos(a)],-1)
            m.tube("Boot wrapping",loop,.008,7)
    garment_rows(m,COAT,[(.33,.22,.16),(.36,.223,.16),(.53,.218,.163),(.74,.213,.155),
                (.93,.195,.139),(1.045,.157,.117),(1.16,.163,.116),(1.33,.17,.119),(1.44,.178,.110),(1.477,.108,.076),(1.492,.059,.059)],hem=.115)
    for side in [-1,1]:
        t=np.linspace(0,1,25)
        path=curve([[side*.074,1.503,-.037],[side*.077,1.480,.064],[side*.061,1.445,.109],
                    [side*.011,1.410,.149],[-side*.054,1.37,.156]],t)
        if side<0:path=path[:17]
        w=np.array([.015,-.009,-.002]);q=np.stack([path-w,path+[0,.001,.002],path+w],1)
        m.grid(COAT,q,q[:,:,[0,1]]*7)
        m.tube(LACE,q[:,2],.0025,6)
    # Collar stands away from the neck behind the ears and folds open at the front.
    a=np.linspace(-np.pi,np.pi,77);front=np.maximum(np.cos(a),0.)
    for tier in range(2):
        rings=[]
        for t in np.linspace(0,1,13):
            r=.063+.040*t+.006*tier+.0035*np.sin(t*12.+2*np.sin(3*a))
            yy=1.515-.035*t-.022*tier-front**3*(.028+.030*t)-.004*np.sin(5*a+t)
            yy+=.004*np.sin(7*a+2*t)*np.sin(np.pi*t)
            rings.append(np.stack([r*np.sin(a),yy,(r+.013*t)*np.cos(a)],-1))
        q=np.asarray(rings)
        uv=np.stack(np.meshgrid(np.linspace(0,2.,len(a)),np.linspace(0,.55,len(rings))),-1)
        m.grid("Collar linen",q,uv);m.tube(LACE,q[-1],.0018,6)
    # Two overlapping sleeveless outer panels, cut away from the hands and breast armour.
    for side in [-1,1]:
        y=np.linspace(.32,1.45,35);u=np.linspace(0,1,20);u,y=np.meshgrid(u,y)
        high=np.clip((y-1.)/.45,0,1)
        angle=side*(1.06+1.74*u+.27*np.cos(5*y+.8*side)-.31*high+.07*np.sin(9*y+3*u))
        r=.212+.031*(1-high)+.015*np.cos(14*angle-4*y)
        x=r*np.sin(angle)
        z=(.18+.015*np.cos(13*angle-3*y))*np.cos(angle)
        pos=np.stack([x,y+.048*np.sin(np.pi*u)*np.clip((1-y)/.65,0,1),z],-1)
        m.grid(COAT,pos,np.stack([u*2,y*3],-1),reverse=side>0)
        m.tube(TRIM,pos[:,0],.004,7)
    garment_rows(m,TRIM,[(.982,.18,.148),(.997,.18,.15),(1.036,.176,.144),(1.047,.175,.142)])
    m.box(RIVET,(.016,1.022,.154),(.053,.038,.012),.006)


def stud(mesh,center,normal,radius):
    n=normalized(normal);right=normalized(np.cross(n,[0.,1.,0.]));up=np.cross(n,right)
    phi,a=np.meshgrid(np.linspace(0,np.pi/2,5),np.linspace(0,TAU,11),indexing="ij")
    dome=center+radius*((np.cos(a)[:,:,None]*right+np.sin(a)[:,:,None]*up)*np.cos(phi)[:,:,None]
                        +n*.69*np.sin(phi)[:,:,None])
    mesh.grid(RIVET,dome,np.stack([a/TAU,phi/(np.pi/2)],-1))


def plate_field(m):
    # The upper cuirass and shoulder guards overlap in horizontal rows with visible lacing.
    for row in range(6):
        y=1.059+row*.061;rx=.182+row*.005;rz=.154
        for i in range(20):
            a=TAU*(i+.43*(row%2))/20
            angles=a+np.linspace(-.151,.151,5)
            rows=[]
            for dy,flare in [(-.034,.008),(-.026,.010),(.036,.001),(.045,-.001)]:
                rows.append(np.stack([(rx+flare)*np.sin(angles),np.full_like(angles,y+dy),
                                      (rz+flare)*np.cos(angles)],-1))
            q=np.array(rows);m.grid(IRON,q,q[:,:,[0,1]]*3,tint=.80+.15*np.cos(a+row))
            if i%2==0 or np.cos(a)>.3:
                for da in [-.085,.085]:
                    s=a+da;u=np.array([np.sin(s),0,np.cos(s)])
                    at=np.array([rx*np.sin(s),y+.013,rz*np.cos(s)])+u*.011
                    tangent=np.array([np.cos(s),0,-np.sin(s)])
                    m.tube(LACE,[at+[0,.013,0]+tangent*.003,at+u*.003,at-[0,.009,0]-tangent*.003],.0021,6)
                outward=np.array([np.sin(a),0,np.cos(a)])
                rivet=np.array([rx*np.sin(a),y-.016,rz*np.cos(a)])+.010*outward
                stud(m,rivet,outward,.0045)
    for side in [-1,1]:
        for row in range(4):
            for j in range(8):
                a=np.linspace(-1.88+j*.47,-1.88+(j+1)*.47-.016,5)
                bands=[]
                for dy,expand in [(-.046,.006),(-.036,.009),(.008,.004),(.016,.0)]:
                    x=side*(.165+.017*row+(.079+expand)*np.cos(a))
                    y=1.477-.028*row+dy+.008*np.cos(a)
                    z=(.103+expand)*np.sin(a)
                    bands.append(np.stack([x,y,z],-1))
                plate=np.asarray(bands);m.grid(IRON,plate,plate[:,:,[0,1]]*4)
                m.tube(TRIM,plate[0],.0024,6)
                dr=np.array([side*np.cos(a[2]),0,np.sin(a[2])])
                pin=plate[2,2]+dr*.004;stud(m,pin,dr,.0041)
    # Split skirt armour leaves the sailor space to step between deck beams.
    for side in [-1,1]:
        for row in range(4):
            for col in range(6):
                a=side*(.16+.19*col);y=.898-.073*row
                aa=np.linspace(a-.081,a+.081,4);rx=.20+.007*row;rz=.162+.004*row
                q=np.array([np.stack([(rx+r)*np.sin(aa),np.full_like(aa,y+h),(rz+r)*np.cos(aa)],-1)
                            for h,r in [(-.046,.011),(-.034,.010),(.038,0.)]])
                m.grid(IRON,q,q[:,:,[0,1]]*3,tint=.75)


def sheet_point(x,v,read):
    # Both poses use the very same grip points and the same curled leaf.
    u=x/.173
    return np.stack(np.broadcast_arrays(x*.87+.002*np.sin(7*v+5*u)*u+.007*read,
        1.035+.066*read+(.166+.002*u+.011*read)*v+.016*u*u+.003*np.sin(7*u)*v+.020*u*(.7+.3*read),
        .304+.031*read-(.113-.046*read)*v+.021*np.sin(3.1*u)+.018*v*np.sin(3.8*u)+.018*u),axis=-1)



def sheet_normal(x,v,read):
    along=sheet_point(x+.0001,v,read)-sheet_point(x-.0001,v,read)
    across=sheet_point(x,v+.001,read)-sheet_point(x,v-.001,read)
    return normalized(np.cross(along,across))


def fingertip(mesh,material,center,radius):
    lat,a=np.meshgrid(np.linspace(-np.pi/2,np.pi/2,11),np.linspace(0,TAU,21),indexing="ij")
    cap=radius*np.stack([np.cos(lat)*np.cos(a),np.sin(lat),np.cos(lat)*np.sin(a)],-1)
    mesh.grid(material,cap+center,cap[:,:,[0,1]]*4)


def hands_and_log(read):
    m=Geometry();u=np.linspace(-.173,.173,31);v=np.linspace(0,1,19)
    x,h=np.meshgrid(u,v);q=sheet_point(x,h,read)
    uv=np.stack(np.broadcast_arrays((x+.173)/.346,1-h),-1)
    m.grid(PAGE,q,uv)
    for path in [q[0],q[-1],q[:,0],q[:,-1]]:m.tube(EDGE,path,.00085,5)
    for side in [-1,1]:
        grip=sheet_point(side*.166,.29,read)
        wrist=grip+[side*.054,-.041,-.029]
        shoulder=np.array([side*.172,1.437,-.012]);elbow=np.array([side*(.249+.012*side),1.132+.021*read+.017*side,.055+.016*side])
        # Cuffs gather into the wrists while the shoulders remain under the armour.
        t=np.linspace(0,1,49)
        path=curve([shoulder,[side*.231,1.297,.013],elbow,[side*.259,1.093+.063*read,.164],wrist],t)
        widths=np.interp(t,[0,.19,.43,.55,.80,1],[.086,.084,.075,.077,.065,.046])
        def folds(t,a):return 1.+.08*np.cos(8*a+4*t)+.077*np.cos(t*48+2.5*np.sin(2*a))*np.sin(np.pi*t)
        sleeve=sections(m,LINEN,path,widths,widths*.94,40,folds)
        for k in [40,44,48]:
            m.tube(LINEN,sleeve[k],.0024,6)
        inner=path[-1]+.85*(sleeve[-1]-path[-1])
        rim=np.stack([sleeve[-1],inner,inner-.006*normalized(path[-1]-path[-3])])
        m.grid(TRIM,rim,rim[:,:,[0,2]]*6)
        m.tube(GLOVE,[wrist,grip+[side*.023,-.009,-.010],grip+[side*.005,.004,-.008]],[.042,.040,.037],22)
        for j in range(4):
            base=grip+np.array([side*(.015+.003*j),.010-j*.0115,-.016])
            gx=side*(.141+.002*(j-1.5)**2);gv=.33-j*.058
            normal=sheet_normal(gx,gv,read)
            tip=sheet_point(gx,gv,read)-normal*.00717
            knots=[base,base+[side*.007,.002,-.021],tip+[side*.011,0,-.009],tip]
            m.tube(GLOVE,curve(knots,np.linspace(0,1,10)),np.linspace(.010,.0064,10),11)
            fingertip(m,GLOVE,tip,.0071)
        tx=side*.143;tv=.41
        normal=sheet_normal(tx,tv,read)
        target=sheet_point(tx,tv,read)+normal*.0081
        thumb=curve([grip+[side*.033,-.012,.002],grip+[side*.016,.020,.019],
                   target+[side*.013,.004,.006],target],np.linspace(0,1,14))
        m.tube(GLOVE,thumb[:8],np.linspace(.014,.0125,8),13)
        m.tube(TIP,thumb[6:],np.linspace(.012,.0075,8),13)
        fingertip(m,TIP,target,.008)
        nail=thumb[-3]+normal*.0078
        a=np.linspace(0,TAU,17)[None,:]
        ring=np.stack([nail[0]+.006*np.cos(a[0]),nail[1]+.0038*np.sin(a[0]),nail[2]+np.zeros_like(a[0])],-1)
        m.face(NAIL,ring[:-1],[0,0,1])
    return m


def socket_depth(mesh,material,x,y):
    depth=np.full((len(y),len(x)),-1.)
    p,_,_,_,triangles=mesh.parts[material][0]
    p=p+PIVOT
    faces=p[triangles]
    keep=(faces[:,:,0].min(1)<=x[-1])&(faces[:,:,0].max(1)>=x[0])&(faces[:,:,1].min(1)<=y[-1])&(faces[:,:,1].max(1)>=y[0])
    for a,b,c in faces[keep]:
        cols=np.where((x>=min(a[0],b[0],c[0]))&(x<=max(a[0],b[0],c[0])))[0]
        rows=np.where((y>=min(a[1],b[1],c[1]))&(y<=max(a[1],b[1],c[1])))[0]
        if not len(cols) or not len(rows):continue
        xx,yy=np.meshgrid(x[cols]-a[0],y[rows]-a[1]);ab=b-a;ac=c-a
        det=ab[0]*ac[1]-ab[1]*ac[0]
        if abs(det)<1e-11:continue
        s=(xx*ac[1]-yy*ac[0])/det;t=(yy*ab[0]-xx*ab[1])/det
        z=np.where((s>=0)&(t>=0)&(s+t<=1),a[2]+s*ab[2]+t*ac[2],-1.)
        sel=np.ix_(rows,cols);depth[sel]=np.maximum(depth[sel],z)
    return depth


def lids(head_mesh):
    poses=[Geometry(),Geometry()]
    for sign in [-1,1]:
        x=np.sort(sign*np.linspace(.019,.062,63));y=np.linspace(1.648,1.672,90)
        eye=socket_depth(head_mesh,EYES,x,y);face=socket_depth(head_mesh,FACE,x,y)
        opening=(eye>face)&(eye>.060);active=np.where(opening.any(0))[0]
        xs=x[active];lower=y[opening[:,active].argmax(0)];upper=y[len(y)-1-np.argmax(opening[::-1,active],axis=0)]
        for pose,m in enumerate(poses):
            rows=[];uv=[]
            for t in np.linspace(0,1,8):
                yy=(1-t)*(upper+.0016)+t*(lower-.00055 if pose else upper+.0001)
                zz=np.array([np.interp(h,y,eye[:,col]) for h,col in zip(yy,active)])
                pos=np.stack([xs,yy,zz+.00085],-1)
                rows.append(pos-PIVOT)
                pigment=pos.copy();pigment[:,1]=upper+.001+(1-t)*.003
                uv.append(face_uv(pigment))
            q=np.asarray(rows);m.grid(FACE,q,np.array(uv));m.tube(LOCK,q[-1],.00030,6)
    return poses


def assemble(folder):
    doc={"asset":{"version":"2.0","generator":"Qin character workshop"},"scene":0,
         "scenes":[{"nodes":[0]}],"nodes":[{"name":"FleetNavigator","children":[1,2,4]}],
         **{k:[] for k in ["meshes","materials","textures","images","bufferViews","accessors"]}}
    binary=bytearray()
    for name in ["Dress","Face","Lids","Reading"]:
        part,blob=load_glb(folder/(name+".glb"))
        vbase=len(doc["bufferViews"]);abase=len(doc["accessors"]);mbase=len(doc["materials"])
        ibase=len(doc["images"]);tbase=len(doc["textures"])
        for v in part["bufferViews"]:v["byteOffset"]=v.get("byteOffset",0)+len(binary)
        for a in part["accessors"]:a["bufferView"]+=vbase
        for tex in part["textures"]:tex["source"]+=ibase
        for mat in part["materials"]:
            pbr=mat["pbrMetallicRoughness"]
            if "baseColorTexture" in pbr:pbr["baseColorTexture"]["index"]+=tbase
            if "normalTexture" in mat:mat["normalTexture"]["index"]+=tbase
            if mat["name"]==IRON:pbr["metallicFactor"]=.29
            if mat["name"]==RIVET:pbr["metallicFactor"]=.57
        mesh=part["meshes"][0]
        for pr in mesh["primitives"]:
            pr["indices"]+=abase;pr["material"]+=mbase
            for key in pr["attributes"]:pr["attributes"][key]+=abase
            for target in pr.get("targets",[]):
                for key in target:target[key]+=abase
        for key in ["accessors","bufferViews","images","textures","materials"]:doc[key].extend(part[key])
        node={"mesh":len(doc["meshes"]),"name":name}
        if name=="Face":node.update(translation=PIVOT.tolist(),children=[3])
        doc["nodes"].append(node);doc["meshes"].append(mesh);binary.extend(blob)
    doc["buffers"]=[{"byteLength":len(binary)}];write_glb(MODELS/"harbor_navigator.glb",doc,binary)


if __name__=="__main__":
    textures()
    with TemporaryDirectory() as folder:
        f=Path(folder);body=Geometry();boots_and_coat(body);plate_field(body)
        export_mesh(f/"Dress.glb",body,MATS)
        portrait=head();export_mesh(f/"Face.glb",portrait,MATS)
        open_lids,closed_lids=lids(portrait)
        export_mesh(f/"Lids.glb",open_lids,MATS,poses={"Blink":closed_lids})
        export_mesh(f/"Reading.glb",hands_and_log(0.),MATS,poses={"Read":hands_and_log(1.)})
        assemble(f)
