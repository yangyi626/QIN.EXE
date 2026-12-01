"""Dazexiang's two torchbearers, listening villagers and projected envoy."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps

from gltf_mesh import Geometry, export_mesh
from portrait_projection import project
from build_council_witnesses import uv, ring_rows, ellipsoid, digit, SKIN, NAIL
from build_roman_secretary import curve, sections
from build_harbor_navigator import load_glb, array

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
TAU=2*np.pi
SILK="Projected robe"
TRIM="Woven robe binding"
CLOTH="Work jacket"
TORSO="Cross-collar and sash"
HAIR="Tied hair"
SOLE="Woven shoes"
WOOD="Rain-darkened wood"
CORD="Bound hemp"
MATS={TRIM:([.62,.84,.80],None,.83,None),WOOD:([.72,.64,.52],"environment/daze_elm.jpg",.77,None),
      CORD:([.65,.48,.33],"environment/daze_hemp.jpg",.93,None),
      SKIN:([.86,.84,.79],"environment/daze_clerk_skin.jpg",.86,None),
      NAIL:([.46,.29,.23],None,.73,None), SILK:([.85,.92,.95],None,.78,None),
      "Eyes":([.83,.80,.74],"environment/harbor_pilot_eyes.jpg",.46,None)}

def grip(m,pos,side,closed):
    pos=np.asarray(pos)
    ellipsoid(m,SKIN,pos,[.031,.043,.024],26)
    for j in range(4):
        dy=.024-.014*j
        base=pos+[side*.008,dy,.012]
        if closed:
            path=[base,base+[side*.024,.002,.012],base+[side*.029,-.001,.031],base+[side*.009,-.004,.041],base+[-side*.004,-.004,.035]]
        else:
            path=[base,base+[side*.021,-.014,.010],base+[side*.023,-.034,.017],base+[side*.013,-.046,.024]]
        digit(m,path,np.linspace(.008,.003,len(path)))
    base=pos+[-side*.015,.029,.005]
    digit(m,[base,base+[-side*.015,.013,.016],base+[-side*.018,.009,.035],base+[-side*.004,.002,.044]],[.010,.010,.007,.003])

def stance_points(points,broad,pivot=None):
    # Rigid objects share the rotation and translation of the hand that carries them.
    x,y,z=np.asarray(points).T
    if pivot is not None:
        anchor=np.broadcast_to(pivot,np.shape(points))
        local=np.asarray(points)-anchor
        lx,ly,lz=local.T
        x,y,z=anchor.T
    blend=np.clip(y/.90,0,1)
    weight=blend**2*(3-2*blend)
    tilt=(.255 if broad else .34)*weight
    co,si=np.cos(tilt),np.sin(tilt)
    py=.90+(y-.90)*co-z*si-(.14 if broad else .115)*weight
    pz=(y-.90)*si+z*co+.095*np.sin(np.pi*blend)**2
    step=np.clip((.76-y)/.56,0,1)*np.tanh(x/.047)
    posed=np.stack([x+.033*step,py,pz+.055*step],-1)
    if pivot is not None:posed+=np.stack([lx,ly*co-lz*si,ly*si+lz*co],-1)
    return posed

def working_stance(mesh,broad,pivot=None):
    result=Geometry()
    for material,parts in mesh.parts.items():
        for points,_,coords,tint,faces in parts:
            result.add(material,stance_points(points,broad,pivot),faces,coords,tint)
    return result

def citizen(broad):
    kind="miller" if broad else "porter"
    img=Image.open(ROOT/"docs/art/daze-torchbearers.jpg").convert("RGB")
    sheet=img.crop((0,470 if broad else 0,1536,1012 if broad else 469)).resize((1536,512),Image.Resampling.LANCZOS)
    photo=np.asarray(sheet,float)
    mats=MATS.copy()
    atlas=Image.new("RGB",(1536,1536))
    atlas_path="materials/daze_"+kind+".jpg"
    for label in [TORSO,HAIR,SOLE]:mats[label]=([1.,.98,.94],atlas_path,.87,None)
    cloth_path="materials/daze_"+kind+"_hemp.jpg"
    weave=Image.open(MODELS/"environment/daze_hemp.jpg").convert("L").resize((384,384))
    ImageOps.colorize(ImageOps.autocontrast(weave),"#36261e" if broad else "#23282a","#84634c" if broad else "#657078").save(MODELS/cloth_path,quality=94)
    mats[CLOTH]=([.93,.90,.85],cloth_path,.91,None)
    body,head,arm=Geometry(),Geometry(),Geometry()
    scale=.00358 if broad else .00340
    sole=507
    neck=(sole-86)*scale
    slot=0
    def shell(mesh,material,rows,sign=1,leg=False,hair=False):
        nonlocal slot
        control=np.array(rows,float)
        y0,y1=control[0,0],control[-1,0]
        left,top=slot%3*512,slot//3*384;slot+=1
        for bake in [True,False]:
            a,y=np.meshgrid(np.linspace(-np.pi,np.pi,512 if bake else 69),np.linspace(y0,y1,384 if bake else 45))
            if hair and not bake:
                edge=34+(.5-.5*np.cos(a))*55
                y=y0+(y-y0)/(y1-y0)*(edge-y0)
            mid,width,front,rear=[np.interp(y,control[:,0],control[:,k]) for k in (1,2,3,4)]
            x=sign*(mid+width*np.sin(a));center=(front+rear)*.5
            z=center+.5*(front-rear)*np.cos(a)
            if bake:
                # The profile photograph has an arm hanging over the side of the jacket.
                # Dress these side panels from the unobstructed back panel and its seams.
                side_px=1230.+sign*np.sin(a)*width*.78 if material==TORSO else z
                col=project(photo,x,y,side_px,a,303,1230)
                atlas.paste(Image.fromarray(np.uint8(np.clip(col,0,255))),(left,top))
            else:
                yy=(sole-y)*scale
                zz=(z-765)*scale
                if leg:zz+=sign*(.107 if broad else .135)*np.clip((y-244)/218,0,1)
                else:zz+=.055*np.maximum(yy-.8,0.)
                p=np.stack([x*scale,yy,zz],-1)
                if hair:p-=np.array([0,neck,.035])
                coords=uv((left+.5+511*(a+np.pi)/TAU)/1536,(top+.5+383*(y-y0)/(y1-y0))/1536)
                mesh.grid(material,p,coords,reverse=sign>0)
    w=1.15 if broad else 1.
    def prof(rows):
        return [(y,mid,r*w,front,back) for y,mid,r,front,back in rows]
    shell(body,TORSO,prof([(79,0,12,783,749),(93,0,29,787,742),(112,0,47,795,734),(149,0,43,801,732),(185,0,43,802,733),(199,0,39,797,734),(213,0,41,801,732),(228,0,45,804,728),(270,0,51,810,728),(294,0,54,809,725)]))
    for side in [-1,1]:
        shell(body,SOLE,[(254,27,22,788,738),(295,29,26,794,736),(336,36,27,790,730),(378,40,25,785,730),(402,42,19,779,731),(424,43,13,770,738),(467,45,11,769,739),(483,46,13,775,738),(495,48,18,794,732),(507,49,17,797,729)],side,leg=True)
    shell(head,HAIR,[(9,0,7,755,738),(15,0,15,759,734),(24,0,13,772,736),(33,0,25,790,733),(48,0,26,792,730),(61,0,22,791,735),(78,0,17,782,742),(94,0,12,776,748)],hair=True)
    doc,blob=load_glb(MODELS/"harbor_quay_hand.glb")
    face_file="materials/daze_"+kind+"_face.jpg"
    sheet.crop((254,18,352,104)).resize((392,344),Image.Resampling.LANCZOS).save(MODELS/face_file,quality=96)
    mats["Village face"]=([.94,.91,.86],face_file,.86,None)
    for prim in doc["meshes"][0]["primitives"]:
        name=doc["materials"][prim["material"]]["name"]
        if name not in ["Painted skin","Eyes"]:continue
        att=prim["attributes"];p=array(doc,blob,att["POSITION"])*[-1.,1.,-1.]
        f=array(doc,blob,prim["indices"]).reshape(-1,3)
        x,y,z=p.T
        py=np.interp(y,[1.45,1.51,1.53,1.575,1.597,1.615,1.657,1.69,1.735,1.79],
                     [100,88,80,68,62,58,49,41,29,17] if broad else [103,91,84,73,66,63,52,45,30,17])
        az=np.arctan2(x/.099,(z+.004)/.122)
        if name=="Painted skin":
            hidden=(py<34+(.5-.5*np.cos(az))*55)
            shoulder=(y<1.514)&((abs(x)>.053)|(abs(z)>.066))
            f=f[~hidden[f].all(1)&~shoulder[f].any(1)]
            coords=np.stack([(303+x*238-254)/98,(py-18)/86],-1)
        else:coords=array(doc,blob,att["TEXCOORD_0"])
        points=np.stack([x*(.87 if broad else .81),(sole-py)*scale-neck,z*.86+.014],-1)
        head.add("Village face" if name=="Painted skin" else "Eyes",points,f,coords)
    # The collar and ties lift away from the coat when the farmer leans into the gesture.
    mats["Damp binding"]=([.59,.54,.46],cloth_path,.78,None)
    lapels=[[[-.062,neck-.003,.052],[-.075,neck-.069,.085],[-.026,neck-.133,.136],[.058,neck-.24,.139],[.110,neck-.30,.105]],
            [[.057,neck-.001,.055],[.056,neck-.063,.100],[.018,neck-.131,.139],[-.008,neck-.151,.142]]]
    for lapel in lapels:
        spine=curve(lapel,np.linspace(0,1,29))
        edge=spine+[-.014,-.002,.003]
        body.grid("Damp binding",np.stack([spine,edge],1),uv(np.array([[.28,.34]]),np.linspace(0,1,29)[:,None]))
    for j in range(2):
        t=np.linspace(0,1,28);x=.067+(.042 if j==0 else -.021)*t
        path=np.stack([x,1.035-(.197 if j==0 else .158)*t,.123+.014*np.sin(4*t)],-1)
        body.grid("Damp binding",np.stack([path,path+[.015,-.007,.002]],1),uv(np.array([[.30,.37]]),t[:,None]))
    # The raised arm and the flame share a shoulder pivot. The other hand and pole stay with the body.
    shoulder_y=1.40 if broad else 1.35
    wrist=np.array([.413,1.82 if broad else 1.67,.135])
    for side in [-1,1]:
        # A sewn sleeve cap overlaps the armhole as the detached upper arm pivots.
        ellipsoid(body,CLOTH,[side*.135,shoulder_y-.032,.016],[.078,.083,.079],30)
        end=wrist if side>0 else np.array([-.32,.865,.23])
        elbow=np.array([side*(.356 if side>0 else .244),1.55 if side>0 else 1.114,.063])
        start=np.array([side*.125,shoulder_y,.015])
        t=np.linspace(0,1,42)
        path=curve([start,start+[side*.074,-.009,.012],elbow,elbow*.52+end*.48,end],t)
        dest=arm if side>0 else body
        width=np.interp(t,[0,.21,.46,.56,.72,1],[.043,.079,.067,.054,.047,.03])
        till=27 if not broad else 29
        outer=sections(dest,CLOTH,path[:till],width[:till],width[:till]*1.07,36,
                       lambda t,a:1.+.06*np.cos(7*a+3*t)+.045*np.sin(26*t+2*np.sin(2*a)))
        dest.tube(CLOTH,outer[-1],.005,7)
        sections(dest,SKIN,path[till-3:],width[till-3:]*.84,width[till-3:]*.83,28)
        grip(dest,end,side,True)
    # The left hand balances a real handle across the waist; the other hand is free to signal.
    hand=np.array([-.32,.865,.257])
    axis=np.array([.72,.44,-.30]) if broad else np.array([.93,.31,-.25])
    axis/=np.linalg.norm(axis)
    handle=Geometry()
    handle.tube(WOOD,[hand-axis*.70,hand,hand+axis*.57],[.012,.016,.019],12)
    if not broad:
        tip=hand+axis*.57
        blade=curve([tip,tip+[.025,-.07,.012],tip+[.045,-.14,.034],tip+[.039,-.218,.051]],np.linspace(0,1,18))
        sections(handle,"Worn iron",blade,np.linspace(.023,.002,18),np.linspace(.008,.001,18),12)
    mats["Worn iron"]=([.43,.42,.39],"environment/daze_iron.jpg",.53,None)
    # The grip is at waist height. Tilt the whole implement rigidly with the palm.
    export_mesh(MODELS/("daze_"+kind+"_handle.glb"),working_stance(handle,broad,hand),mats)
    # A bound, scorched head over the hand; the visible flame is animated in Godot.
    top=wrist+np.array([.026,.288,.035]);base=wrist+[.0,-.16,.029]
    arm.tube(WOOD,[base,top],[.018,.025],11)
    arm.tube(CORD,[top-[.003,.066,0],top,top+[0,.071,.006]],[.027,.043,.036],13)
    listening=Geometry()
    t=np.linspace(0,1,32)
    end=np.array([.13,1.07,.207]) if broad else np.array([.286,.849,.124])
    path=curve([[.125,shoulder_y,.015],[.208,shoulder_y-.055,.025],[.257,1.106,.069],end],t)
    widths=np.interp(t,[0,.25,.57,.75,1.],[.045,.075,.069,.044,.029])
    sections(listening,CLOTH,path[:23],widths[:23],widths[:23]*1.07,29)
    sections(listening,SKIN,path[20:],widths[20:]*.86,widths[20:]*.87,25)
    grip(listening,end,1,False)
    atlas.save(MODELS/atlas_path,quality=95)
    for name,mesh in [(kind,body),(kind+"_head",head),(kind+"_torch_arm",arm),(kind+"_listening_arm",listening)]:
        export_mesh(MODELS/("daze_"+name+".glb"),mesh if mesh is head else working_stance(mesh,broad),mats)

def village_head(elder):
    name="reedcutter" if elder else "weaver"
    photo=np.asarray(Image.open(ROOT/"docs/art/daze-reedcutter-weaver.jpg").convert("RGB"),float)
    if not elder:photo=photo[512:]
    # y, half-width in frontal view, profile nose and occiput.
    rows=np.array([(4,9,1150,1175),(18,29,1136,1191),(42,40,1120,1195),(53,52,1040,1186),
        (76,87,987,1198),(103,109,949,1203),(148,116,922,1209),(177,120,902,1210),
        (195,122,914,1207),(218,126,903,1200),(246,125,888,1196),(263,120,899,1191),
        (285,106,909,1183),(302,95,907,1175),(340,79,912,1160),(358,53,926,1144),(418,61,978,1121)]
        if elder else [(0,23,1117,1158),(12,40,1092,1179),(34,49,1088,1190),(50,70,1015,1190),
        (63,94,966,1197),(88,115,940,1206),(116,123,923,1214),(146,124,913,1210),(177,120,896,1201),
        (195,123,902,1194),(223,126,888,1187),(249,123,876,1180),(265,119,894,1176),
        (295,106,901,1170),(314,97,902,1160),(342,80,901,1146),(362,48,922,1137),(430,64,978,1120)],float)
    # Subpixel filtering preserves the distinction between sideburn, temple and cloth.
    def sample(x,y):
        x=np.clip(x,0,photo.shape[1]-2);y=np.clip(y,0,photo.shape[0]-2)
        u,v=x.astype(int),y.astype(int);fx=(x-u)[:,:,None];fy=(y-v)[:,:,None]
        return (photo[v,u]*(1-fx)+photo[v,u+1]*fx)*(1-fy)+(photo[v+1,u]*(1-fx)+photo[v+1,u+1]*fx)*fy
    tmin,tmax=rows[0,0],rows[-1,0]
    scale=.000737 if elder else .000732
    mat="Reed cutter portrait" if elder else "Weaver portrait"
    image="materials/daze_"+name+"_portrait.jpg"
    mats={**MATS,mat:([.95,.93,.90],image,.85,None)}
    head=Geometry()
    def shell(angle,y):
        w,tip,nape=[np.interp(y,rows[:,0],rows[:,i]) for i in (1,2,3)]
        x=w*np.sin(angle)
        c=np.cos(angle);mid=(tip+nape)*.5
        profile=mid-(nape-tip)*.5*c
        return x,profile
    a,y=np.meshgrid(np.linspace(-np.pi,np.pi,768),np.linspace(tmin,tmax,512))
    x,z=shell(a,y);front=sample((473 if elder else 472)+x,y)
    side=sample(z,y)
    rear=sample(np.minimum(z,1178 if elder else 1170),y)
    side_mix=np.clip((.88-np.cos(a))/.72,0,1)[:,:,None]
    rear_mix=np.clip((-np.cos(a)-.58)/.38,0,1)[:,:,None]
    col=front*(1-side_mix)+(side*(1-rear_mix)+rear*rear_mix)*side_mix
    Image.fromarray(np.uint8(np.clip(col,0,255))).save(MODELS/image,quality=95)
    def tex(a,y):return uv((a+np.pi)/TAU,(y-tmin)/(tmax-tmin))
    def height(y):return (392.-y)*scale
    hair_front=60 if elder else 115
    def hairline(a):return hair_front+(1.-np.cos(a))*.5*(244 if elder else 193)
    a,t=np.meshgrid(np.linspace(-np.pi,np.pi,101),np.linspace(0,1,54))
    y=tmin+t*(hairline(a)-tmin);x,z=shell(a,y)
    head.grid(mat,np.stack([x*scale,height(y),(1042.-z)*scale],-1),tex(a,y),reverse=True)
    doc,blob=load_glb(MODELS/"harbor_quay_hand.glb")
    levels=[1.45,1.50,1.529,1.554,1.575,1.597,1.615,1.657,1.675,1.707,1.75,1.79]
    landmarks=[418,390,355,324,291,263,249,189,169,124,68,35] if elder else [427,395,360,330,296,262,247,196,174,125,71,36]
    for prim in doc["meshes"][0]["primitives"]:
        source=doc["materials"][prim["material"]]["name"]
        if source not in ["Painted skin","Eyes"]:continue
        att=prim["attributes"];p=array(doc,blob,att["POSITION"])*[-1.,1.,-1.]
        f=array(doc,blob,prim["indices"]).reshape(-1,3)
        x,y,z=p.T
        py=np.interp(y,levels,landmarks)
        az=np.arctan2(x/.099,(z+.004)/.122)
        if source=="Painted skin":
            hidden=py<hairline(az)
            shoulders=(y<1.51)&((abs(x)>.053)|(abs(z)>.066))
            f=f[~hidden[f].all(1)&~shoulders[f].any(1)]
            coords=tex(az,py)
        else:coords=array(doc,blob,att["TEXCOORD_0"])
        xx=x*(.91 if elder else .96)
        xx*=1.-(.11 if elder else .045)*np.exp(-((y-1.57)/.045)**2)
        zz=z*(.93 if elder else .89)+.016
        pts=np.stack([xx,height(py),zz],-1)
        head.add(mat if source=="Painted skin" else "Eyes",pts,f,coords)
    if not elder:
        t=np.linspace(0,1,32)
        center=np.stack([.062+.022*t,.224-.143*t,-.082-.024*t],-1)
        flap=np.stack([center+[-.014,0,0],center+[.014,-.008,.003]],1)
        head.grid(mat,flap,uv(np.array([[.85,.92]]),(.16+.12*t)[:,None]))
    export_mesh(MODELS/("daze_"+name+"_head.glb"),head,mats)

def rain_cape():
    m=Geometry();rng=np.random.default_rng(9485)
    fiber="Braided rain straw"
    mats={fiber:([.61,.55,.37],"environment/monsoon_thatch.jpg",.92,None),CORD:MATS[CORD]}
    for j in range(4):
        count=82+12*j
        for n in range(count):
            a=(n+rng.uniform(-.15,.15))*TAU/count
            facing=.5-.5*np.cos(a)
            if np.cos(a)>.84 and j>=2:continue
            root=np.array([(.071+.042*j)*np.sin(a),1.43-.075*j,(.091+.017*j)*np.cos(a)])
            t=np.linspace(0,1,8)[:,None]
            d=np.array([(.12-.015*j)*np.sin(a),-rng.uniform(.18,.29)-facing*.08,(.098-.011*j)*np.cos(a)])
            spine=root+t*d
            spine[:,1]+=.032*np.sin(np.pi*t[:,0])
            span=np.array([np.cos(a),0,-np.sin(a)])*.012*rng.uniform(.8,1.3)*(1.-.75*t)
            uv_y=t*.23+.11*(n%6)
            m.grid(fiber,np.stack([spine-span,spine+span],1),uv(np.array([[.017*(n%42),.017*(n%42)+.06]]),uv_y),tint=rng.uniform(.61,1.))
    a=np.linspace(0,TAU,70)
    m.tube(CORD,np.stack([.145*np.sin(a),1.332-.018*np.cos(a),.109*np.cos(a)],-1),.007,8)
    export_mesh(MODELS/"daze_reed_cape.glb",working_stance(m,True),mats)

def envoy():
    m=Geometry()
    # Control points are measured on a 3x enlargement of the envoy in the original still.
    # The centre of each section moves independently of its thickness.
    reference=Image.open(ROOT/"assets/hidden/dazexiang.jpg").crop((377,112,522,334))
    reference=np.asarray(reference.resize((435,666),Image.Resampling.BICUBIC),float)/255
    scale=.00278
    def point(x,y,depth):
        return np.stack(np.broadcast_arrays((257-x)*scale,(646-y)*scale,depth),-1)
    t=np.linspace(0,1,76)[:,None]
    a=np.linspace(0,TAU,121)[None,:]
    def body(rows,mat,folds=0,hem=0):
        levels=np.linspace(0,1,12)[:,None] if mat==TRIM else t
        y,left,right,depth,offset=curve(rows,levels[:,0]).T
        y,left,right,depth,offset=[v[:,None] for v in (y,left,right,depth,offset)]
        flare=(.4+.6*levels)*folds*(.65*np.cos(11*a-1.3*levels)+.35*np.sin(7*a+3.8*levels))
        px=(left+right)*.5+(right-left)*.5*np.sin(a)*(1.+flare)
        py=y+hem*levels**4*np.cos(a)+1.8*np.sin(7*a+1.4*levels)*levels**3
        z=offset-depth*np.cos(a)*(1.+flare)
        skin=point(px,py,z)
        m.grid(mat,skin,uv(a/TAU,levels))
        return skin
    inner=body([(289,213,305,.119,0),(404,204,321,.126,.004),(504,192,337,.144,.009),(596,176,350,.16,.012)],SILK,.085,10)
    outer=body([(282,207,308,.126,0),(381,197,323,.144,.007),(480,185,335,.163,.012),(562,169,356,.181,.010)],SILK,.075,14)
    for sheet in [inner,outer]:m.tube(TRIM,sheet[-1],.004,9)
    body([(130,237,281,.068,0),(151,202,308,.103,-.003),(181,185,326,.132,-.006),(225,200,319,.134,-.012),(265,211,305,.123,0),(280,209,304,.115,0)],SILK,.13)
    body([(125,243,277,.056,0),(131,237,284,.069,0),(145,230,291,.077,0)],TRIM,.024)
    for j in range(4):
        y=259+10*j
        body([(y,210,306,.120,0),(y+4,207,309,.132,0),(y+9,210,306,.122,0)],TRIM,.017)
    for left in (True,False):
        # The big sleeve hangs from the lifted wrist. Its lowest seam sweeps
        # back towards the ribs and the cuff opening has an inner return.
        sections_px=([(208,150,224,.076,.003),(181,161,288,.095,.014),(145,182,355,.103,.028),
                      (108,186,377,.108,.060),(74,184,382,.103,.089)]
                     if left else [(296,148,224,.069,.005),(319,162,293,.087,.001),
                                   (335,184,351,.090,.019),(353,190,365,.093,.037),(369,190,348,.081,.070)])
        x,top,bottom,radius,offset=[u[:,None] for u in curve(sections_px,t[:,0]).T]
        h=(1.-np.sin(a))*.5
        py=top+(bottom-top)*h
        px=x+(9. if left else -8.)*h*h*t
        gathers=.023*np.sin(17.*h+5.*t+.8*np.sin(4.*t))+.011*np.cos(29*h-2*t)
        depth=offset-(radius+gathers*(.35+.65*t))*np.cos(a)
        surface=point(px,py,depth)
        m.grid(SILK,surface,uv(a/TAU,t),reverse=left)
        rim=surface[-1]
        m.tube(TRIM,rim,.0045,9)
        inside=rim.copy()
        inside[:,0]+=-.032 if left else .032
        inside[:,1]=np.mean(rim[:,1])+(rim[:,1]-np.mean(rim[:,1]))*.95
        m.grid(SILK,np.stack([rim,inside]),uv(a/TAU,np.array([[0.],[1.]])))
        hand=point(62 if left else 371,182,.089)
        mirror=1. if left else -1.
        ellipsoid(m,SILK,hand,[.039,.026,.016])
        for j in range(5):
            reach=[(.027,.045),(.073,.060),(.083,.042),(.078,.026),(.063,.008)][j]
            root=hand+[mirror*(.014+.009*min(j,2)),.016-.007*j,.002*j]
            tip=hand+[mirror*reach[0],reach[1],.017+.006*np.sin(j)]
            m.tube(SILK,[root,root*.4+tip*.6+[0,.003,.005],tip],[.0062,.0048,.0024],10)
        foot=point(217 if left else 306,608,.023)
        m.tube(SILK,[foot+[0,.09,0],foot,foot+[0,-.063,.012]],[.047,.05,.040],24)
        shoe=foot+[mirror*.021,-.075,.034]
        ellipsoid(m,SILK,shoe,[.071,.026,.122],36)
    # Reuse the original court head, including its front and profile. The knotted hair
    # and horizontal pin break the silhouette on the rear view.
    doc,blob=load_glb(MODELS/"council_attendant_head.glb")
    for prim in doc["meshes"][0]["primitives"]:
        att=prim["attributes"]
        pts=array(doc,blob,att["POSITION"])*[.98,.95,1.]+point(255,132,.00)
        m.add(SILK,pts,array(doc,blob,prim["indices"]).reshape(-1,3),array(doc,blob,att["TEXCOORD_0"]))
    knots=point(269,43,-.037)
    m.tube(TRIM,[knots+[.088,.006,0],knots,knots+[-.088,-.008,.006]],[.004,.006,.003],12)
    # The unlit colour follows the volume as it turns. Fill the few boundary texels
    # with neighbouring cyan cloth so colours from the background cannot enter the robe.
    r,g,b=np.moveaxis(reference,-1,0)
    valid=(g>r*1.25+.045)&(b>r*1.16+.04)
    texture=reference.copy()
    for _ in range(24):
        if valid.all():break
        summed=np.zeros_like(texture);count=np.zeros_like(g)
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0)):
            near=np.roll(valid,(dy,dx),axis=(0,1))
            summed+=np.roll(texture,(dy,dx),axis=(0,1))*near[:,:,None]
            count+=near
        edge=(~valid)&(count>0)
        texture[edge]=summed[edge]/count[edge,None];valid|=edge
    texture[~valid]=[.14,.55,.59]
    painted=Geometry()
    for material,parts in m.parts.items():
        for pos,normals,coords,tint,faces in parts:
            x,y,z=pos.T
            u=np.clip(np.rint(257-x/scale).astype(int),0,434)
            v=np.clip(np.rint(646-y/scale).astype(int),0,665)
            col=texture[v,u]
            painted.add(material,pos,faces,coords,col)
    return painted

def elm_and_bank():
    m=Geometry();rng=np.random.default_rng(6028)
    bark,leaves,reed="Elm bark","Wet leaves","Wet reedgrass"
    MATS[bark]=([.24,.23,.21],"environment/europe_oak_bark.jpg",.84,None)
    MATS[leaves]=([.15,.20,.17],"environment/europe_oak_leaves.png",.80,None)
    MATS[reed]=([.22,.25,.16],"environment/daze_hemp.jpg",.87,None)
    origin=np.array([1.65,-.09,2.65])
    controls=[[0,0,0],[-.20,.62,.15],[-.42,1.34,.18],[-.29,2.13,-.04],[-.64,2.82,-.18],[-1.38,3.29,-.31],[-2.16,3.54,-.56]]
    t=np.linspace(0,1,42);spine=origin+curve(controls,t)
    m.tube(bark,spine,np.interp(t,[0,.17,.43,.67,1],[.37,.27,.235,.17,.075]),17)
    for i in range(7):
        a=i*TAU/7
        tip=origin+np.array([.98*np.sin(a),-.08,1.08*np.cos(a)])
        m.tube(bark,[tip,(origin+tip)*.5+[0,.15,0],origin+[0,.45,0]],[.028,.101,.202],10)
    for i in range(20):
        h=.32+.66*(i/19);root=spine[int(h*(len(t)-1))]
        angle=i*2.40+.2
        axis=np.array([np.cos(angle),0,np.sin(angle)])*(1.05+.91*rng.random())
        crook=root+.49*axis+[0,.62,0];tip=root+axis+[0,.99+.54*rng.random(),0]
        branch=curve([root,root+.21*axis+[0,.31,0],crook,tip],np.linspace(0,1,24))
        m.tube(bark,branch,np.linspace(.085,.014,len(branch)),9)
        for j in range(5):
            start=branch[9+j*3];az=angle+(j%2-.5)*1.6
            end=start+[.79*np.cos(az),.26+rng.uniform(-.13,.33),.79*np.sin(az)]
            m.tube(bark,[start,(end+start)*.5+[0,.12,0],end],[.028,.018,.006],7)
            for k in range(9):
                at=end+rng.normal(0,[.31,.12,.31]);a=rng.uniform(-np.pi,np.pi)
                across=np.array([np.cos(a),rng.uniform(-.30,.19),np.sin(a)])*rng.uniform(.22,.41)
                down=np.array([-.45*np.sin(a),-.48,.45*np.cos(a)])*rng.uniform(.51,.98)
                m.grid(leaves,np.array([[at-across,at+across],[at-across+down,at+across+down]]),np.array([[[0,0],[1,0]],[[0,1],[1,1]]]))
    # Clumps on the shoulder of the lane leave the pressed, watery path open.
    for i in range(223):
        side=1 if i%3==0 else -1
        z=rng.uniform(2.25,8.62)
        x=(.31+.58*rng.random()) if side==1 else -3.79-rng.uniform(.11,1.37)
        if z<5.9 and x<0:continue
        root=np.array([x,-.008,z]);h=rng.uniform(.07,.24)
        for j in range(6):
            a=rng.uniform(0,TAU);r=rng.uniform(.08,.19)
            spread=np.array([r*np.cos(a),0,r*np.sin(a)])
            cross=np.array([-np.sin(a),0,np.cos(a)])*.012
            mid=root+spread*.44+[0,h*.83,0];tip=root+spread+[0,h,0]
            m.face(reed,[root-cross*.64,root+cross*.64,mid+cross,tip,mid-cross],[np.cos(a),.2,np.sin(a)])
    # A real split-bamboo hamper frames the lane from its left verge.
    center=np.array([-3.73,-.025,7.34]);a=np.linspace(0,TAU,61)
    for j in range(27):
        az=j*TAU/27
        m.tube(CORD,[center+[.242*np.cos(az),0,.242*np.sin(az)],center+[.334*np.cos(az),.44,.334*np.sin(az)]],.009,6)
    for j in range(19):
        h=.016+.023*j
        radius=.243+.09*h/.44+.006*np.cos(13*a+np.pi*j)
        line=center+np.stack([radius*np.cos(a),h+0*a,radius*np.sin(a)],-1)
        m.grid(CORD,np.stack([line,line+[0,.020,0]]),uv(a/TAU*2,np.array([[0.],[.15]])))
    m.tube(WOOD,center+np.stack([.34*np.cos(a),a*0+.45,.34*np.sin(a)],-1),.021,9)
    return m

def lane_edges():
    m=Geometry();rng=np.random.default_rng(9714)
    bark,grass,chip="Soaked willow","Reed blade","Sod and root"
    mats={bark:([.19,.24,.23],"environment/europe_oak_bark.jpg",.57,None),
          grass:([.20,.25,.17],"environment/monsoon_thatch.jpg",.71,None),
          chip:([.38,.34,.27],"environment/daze_mud.jpg",.68,None),
          CORD:MATS[CORD],WOOD:MATS[WOOD]}
    for ix,(x,y,z,r) in enumerate([(.42,-.08,6.03,.17),(-6.54,-.08,4.65,.14)]):
        sign=1. if ix==0 else -1.
        root=np.array([x,y,z])
        spine=curve([root,root+[sign*.17,1.02,.13],root+[sign*.28,1.91,-.11],root+[sign*.04,2.63,-.20],root+[-sign*.53,3.03,-.38]],np.linspace(0,1,32))
        m.tube(bark,spine,np.linspace(r,.063,len(spine)),17)
        for k in range(9):
            at=spine[15+k]
            tip=at+[-sign*(.54+.63*rng.random()),.72+.90*rng.random(),.12-.49*rng.random()]
            axis=tip-at
            limb=curve([at,at+.35*axis+[0,.108,0],at+.66*axis+[sign*.11,-.016,-.07],tip],np.linspace(0,1,18))
            m.tube(bark,limb,np.linspace(.050,.008,18),9)
            for j in range(4):
                start=limb[6+3*j]
                end=start+[-sign*rng.uniform(.10,.44),rng.uniform(.12,.44),rng.uniform(-.33,.13)]
                m.tube(bark,[start,.46*start+.54*end+[0,-.051,0],end],[.013,.008,.002],7)
    # Mixed sedges grow on the raised banks. The compacted path and cartwheel tracks stay open.
    for i in range(162):
        z=rng.uniform(1.72,6.3)
        on_left=i%3>0
        x=rng.uniform(-5.62,-4.95) if on_left else rng.uniform(.32,1.31)
        base=np.array([x,.012+rng.uniform(-.01,.013),z])
        for j in range(rng.integers(5,12)):
            a=rng.uniform(0,TAU);h=rng.uniform(.08,.32);length=rng.uniform(.07,.19)
            ray=length*np.array([np.cos(a),0,np.sin(a)])
            start=base+rng.normal(0,.027,3)*[1,.1,1]
            t=np.linspace(0,1,7)[:,None]
            spine=start+ray*t**1.48+t*np.array([0,h,0])
            spine[:,1]-=.095*t[:,0]**2.4
            half=np.array([-np.sin(a),0,np.cos(a)])*rng.uniform(.006,.014)*(1.-.92*t)
            m.grid(grass,np.stack([spine-half,spine+half],1),uv(np.array([[.31,.36]]),t*.16),tint=rng.uniform(.40,.88))
    # Irregular wet clods form relief between the puddles under the crowd.
    for i in range(340):
        z=rng.uniform(1.50,6.55);x=rng.uniform(-6.0,.2)
        if np.cos(4.27*z+.98*x+np.sin(2.7*x))<.08:continue
        r=rng.uniform(.021,.097)
        ellipsoid(m,chip,[x,-.014,z],[r*1.8,r*.33,r*.59],8)
    # Woven rush blind between the front purlin and the street. Its ties hang clear of the desk.
    for j in range(48):
        y=2.63-.027*j
        x=.89+.020*np.sin(j*.52)
        m.tube(WOOD,[[x,y,1.15],[1.29,y-.008,1.175],[1.64+.025*np.sin(j*.81),y-.019,1.18]],[.013,.015,.011],7)
    for x in [.97,1.55]:
        m.tube(CORD,[[x,2.71,1.14],[x,2.58,1.171],[x,1.42,1.184],[x-.007,1.29,1.192]],.009,7)
    return m,mats

if __name__=="__main__":
    edges,edge_materials=lane_edges()
    export_mesh(MODELS/"daze_lane_edges.glb",edges,edge_materials)
    village_head(True)
    village_head(False)
    rain_cape()
    citizen(False)
    citizen(True)
    export_mesh(MODELS/"daze_envoy_robe.glb",envoy(),MATS)
    export_mesh(MODELS/"daze_elm_bank.glb",elm_and_bank(),MATS,alpha_cutoffs={"Wet leaves":.37})
