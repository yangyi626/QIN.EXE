"""Formal Qin witnesses, seated Meng Yi's gesture, and the co-signing implements."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from gltf_mesh import Geometry, export_mesh, normalized
from build_roman_secretary import curve, sections
from portrait_projection import project
from build_harbor_navigator import load_glb, array

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
FABRIC=MODELS/"materials"
TAU=2*np.pi
SILK,LINEN,BORDER,RED,BELT,BOOT="Graphite silk","Blue hemp","Brocaded facing","Madder edging","Woven sash","Boot hide"
SKIN,NAIL,SLIP,WOOD,CORD,METAL="Palm","Cut nail","Review inscription","Bamboo stave","Bound cord","Cast fittings"
MATS={
 SILK:([.78,.80,.83],"materials/council_silk.jpg",.81,"materials/council_weave_n.jpg"),
 LINEN:([.49,.58,.66],"materials/council_silk.jpg",.89,"materials/council_weave_n.jpg"),
 BORDER:([.81,.76,.62],"materials/council_facing.jpg",.78,None),
 RED:([.25,.105,.08],"materials/silk_weave.png",.82,None),
 BELT:([.24,.15,.11],"materials/tooling.png",.85,None),
 BOOT:([.20,.18,.17],"materials/tooling.png",.71,None),
 SKIN:([.92,.80,.76],"materials/council_palm.jpg",.82,None),
 NAIL:([.56,.31,.234],None,.71,None),
 SLIP:([.99,.95,.84],"materials/council_review_slip.jpg",.77,None),
 WOOD:([.83,.65,.42],"environment/yumen_dressed_elm.jpg",.73,None),
 CORD:([.28,.22,.17],"environment/grain_canvas.jpg",.83,None),
 METAL:([.62,.49,.28],"environment/core_bronze.jpg",.48,None),
}
REST=np.array([-.221,1.381,.209])
RAISED=np.array([-.236,1.585,.232])

def uv(u,v):
    return np.stack(np.broadcast_arrays(u,v),axis=-1)

OUTER,INNER,BODICE="Folded court silk","Unbleached inner collar","Crossed court robe"
MATS[BODICE]=([1.,.98,1.],"materials/council_crossed_robe.jpg",.89,"materials/council_weave_n.jpg")
MATS[OUTER]=([.91,.89,.90],"materials/council_sleeve_silk.jpg",.91,"materials/council_weave_n.jpg")
MATS[INNER]=([.31,.285,.255],"materials/silk_weave.png",.94,None)

def double_robe(t,a):
    y,rx,rz,cz=curve([[.995,.172,.125,0],[1.091,.164,.119,0],[1.234,.186,.125,-.003],
                     [1.365,.213,.142,-.010],[1.423,.218,.133,-.014],[1.479,.154,.106,-.014],
                     [1.550,.077,.073,-.013]],t).T
    front=np.maximum(0,np.cos(a))
    ruched=.018*np.cos(10*a-1.7*t[:,None])+.042*np.cos(6*a+7*t[:,None])*np.sin(t[:,None]*np.pi)**2
    x=rx[:,None]*np.sin(a)*(1+ruched)
    yy=y[:,None]-.021*front**2*np.clip((y[:,None]-1.42)/.13,0,1)**2
    z=cz[:,None]+rz[:,None]*np.cos(a)*(1+ruched)
    # Cloth thickness and the rolled outer edge of the diagonal lapel.
    seam=x-(-.134+.232*np.clip((yy-1.085)/.42,0,1))
    z+=front**3*(.005*np.exp(-(seam/.012)**2)+.004*np.exp(-((seam+.065)/.012)**2))
    return np.stack((x,yy,z),-1)

def robe_map(study,kind):
    a=np.linspace(-np.pi,np.pi,768)[None,:];t=np.linspace(0,1,512)
    x,y,z=double_robe(t,a).transpose(2,0,1)
    xx=356+np.interp(y,[1.,1.25,1.55],[518,480,570])*x
    yy=np.interp(y,[.995,1.087,1.24,1.37,1.44,1.51,1.55],[511,470,416,355,315,282,263])
    # The neck opening is geometry. Keep chin and skin out of the sampled cloth.
    yy=np.maximum(yy,280-11*np.clip(abs(x)/.072,0,1))
    if kind!="meng":
        middle=849 if kind=="clerk" else 1328
        xx=middle+np.interp(y,[1.,1.25,1.55],[491,466,480])*x
        yy=np.interp(y,[.995,1.087,1.24,1.37,1.44,1.533,1.55],[458,415,332,264,223,176,163])
        yy=np.maximum(yy,(182 if kind=="clerk" else 163)-10*np.clip(abs(x)/.072,0,1))
    rgb=np.asarray(study,float)
    ix=np.floor(xx).astype(int);iy=np.floor(yy).astype(int)
    u=(xx-ix)[:,:,None];v=(yy-iy)[:,:,None]
    front=(rgb[iy,ix]*(1-u)+rgb[iy,ix+1]*u)*(1-v)+(rgb[iy+1,ix]*(1-u)+rgb[iy+1,ix+1]*u)*v
    weave=np.asarray(Image.open(FABRIC/"council_silk.jpg").resize((768,512)),float)
    amount=np.clip((np.cos(a)+.16)/.73,0,1)[:,:,None]
    if kind!="meng":
        cutoff=332 if kind=="clerk" else 279
        amount=amount*np.clip((cutoff-yy)/17.,0,1)[:,:,None]
    else:
        skin=(front[:,:,0]>front[:,:,1]*1.13)&(front[:,:,0]-front[:,:,2]>15)&(yy<310)
        front[skin]=rgb[304,367]
    tex=np.clip(weave*(1-amount)+front*amount*1.19,0,255)
    name="council_crossed_robe" if kind=="meng" else "council_"+kind+"_coat"
    MATS[name]=([1.,.98,1.],"materials/"+name+".jpg",.89,"materials/council_weave_n.jpg")
    Image.fromarray(tex.astype(np.uint8)).save(FABRIC/(name+".jpg"),quality=96)

def textures():
    study=Image.open(ROOT/"docs/art/core-council-witnesses.jpg").convert("RGB")
    # Register the free fabric between shoulder and cuff, avoiding face, hands and backdrop.
    y=np.linspace(0,1,384);v=np.linspace(-1,1,186)
    center=curve([[455,300],[463,336],[481,374],[501,412],[505,452],[498,477]],y)
    width=np.interp(y,[0,.20,.55,.82,1],[7,16,27,36,28])
    sx=center[:,0,None]+width[:,None]*v
    sy=center[:,1,None]+10*v[None,:]*np.sin(np.pi*y[:,None])
    weave=np.asarray(study)[np.rint(sy).astype(int),np.rint(sx).astype(int)]
    patch=Image.fromarray(weave)
    silk=Image.new("RGB",(372,384));silk.paste(patch);silk.paste(ImageOps.mirror(patch),(186,0))
    silk.save(FABRIC/"council_sleeve_silk.jpg",quality=96)
    textile=study.crop((810,680,846,747)).resize((128,192),Image.Resampling.LANCZOS)
    tile=Image.new("RGB",(256,384));tile.paste(textile);tile.paste(ImageOps.mirror(textile),(128,0))
    tile.paste(ImageOps.flip(tile.crop((0,0,256,192))),(0,192))
    gray=ImageOps.autocontrast(tile.convert("L"),cutoff=1)
    ImageOps.colorize(gray,"#3b3c40","#4e4e54").save(FABRIC/"council_silk.jpg",quality=95)
    y,x=np.indices((384,256));threads=np.asarray(gray,dtype=float)*.0018+.13*np.sin(x*2.45+y*.26)+.10*np.cos(y*2.8-x*.35)
    dy,dx=np.gradient(threads);normal=normalized(np.stack((-dx*.13,dy*.13,np.ones_like(dx)),-1))
    Image.fromarray(np.uint8(255*(.5+.5*normal))).save(FABRIC/"council_weave_n.jpg",quality=94)
    for kind in ["meng","clerk","listener"]:robe_map(study,kind)
    # Unwrap the pictured lapel along the grain of the cloth, keeping the central design.
    t=np.linspace(0,1,320);path=curve([[400,282],[402,310],[391,339],[374,368],[355,399],[335,431],[317,454]],t)
    tang=normalized(np.gradient(path,axis=0));perp=np.stack([-tang[:,1],tang[:,0]],-1)
    pts=path[:,None,:]+perp[:,None,:]*np.linspace(-9.2,9.2,64)[None,:,None]
    sampled=np.asarray(study)[np.rint(pts[:,:,1]).astype(int),np.rint(pts[:,:,0]).astype(int)]
    strip=Image.fromarray(sampled);panel=Image.new("RGB",(64,640));panel.paste(strip);panel.paste(ImageOps.flip(strip),(0,320))
    panel.save(FABRIC/"council_facing.jpg",quality=96)
    skin=Image.open(FABRIC/"core_emperor_hand.jpg").crop((380,1000,615,1240)).resize((190,190),Image.Resampling.LANCZOS)
    skin.save(FABRIC/"council_palm.jpg",quality=94)
    w,h=180,960;y,x=np.indices((h,w));rng=np.random.default_rng(917)
    fiber=3.4*np.sin(x*.52+.8*np.sin(y*.012))+rng.normal(0,2.5,(h,w))
    pigment=np.array([172,141,98])+fiber[:,:,None]
    grain=np.asarray(Image.open(MODELS/"environment/yumen_dressed_elm.jpg").convert("L").resize((w,h)),float)
    grain=(grain-np.mean(grain))*.43
    edge=np.minimum(x,w-1-x)
    pigment+=((grain-11*np.exp(-edge/6.))[:,:,None])
    plate=Image.fromarray(np.uint8(np.clip(pigment,0,255)));pen=ImageDraw.Draw(plate)
    font=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),64)
    for i,char in enumerate("具名覆核"):pen.text((117,119+i*122),char,anchor="mt",font=font,fill="#51402f")
    small=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),37)
    for i,char in enumerate("承辦留記"):pen.text((48,150+i*73),char,anchor="mt",font=small,fill="#655139")
    for y0 in [43,53,710]:pen.line((9,y0,w-10,y0+1),fill="#8f7250",width=2)
    pen.rounded_rectangle((50,780,130,879),radius=4,outline="#7e3f31",width=4)
    pen.text((90,794),"議",anchor="mt",font=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),53),fill="#753f31")
    plate.save(FABRIC/"council_review_slip.jpg",quality=95)

def ring_rows(m,mat,controls,fold=.016,seat=False,neck=False):
    t=np.linspace(0,1,52);y,rx,rz,cz=curve(controls,t).T
    a=np.linspace(0,TAU,91)[None,:]
    flutes=fold*(.56*np.cos(12*a+t[:,None]*1.4)+.32*np.sin(7*a-t[:,None]*2.9)+.29*np.cos(17*a+t[:,None]*2.5))
    front=np.maximum(0,np.cos(a))
    r=1+flutes
    if seat:
        # The two knees support separate crests in the cloth, with slack between them.
        r+=.11*front*np.cos(5*a-np.pi)*np.sin(t[:,None]*np.pi)
    surf=np.stack((rx[:,None]*np.sin(a)*r,y[:,None]+.008*np.sin(5*a+t[:,None])*np.sin(t[:,None]*np.pi),
                   cz[:,None]+rz[:,None]*np.cos(a)*r),-1)
    if neck:surf[:,:,1]-=.115*front**2*np.clip((y[:,None]-1.37)/.14,0,1)**2
    m.grid(mat,surf,uv(a/TAU*4.5,t[:,None]*3.6))
    return surf

def torso(m,seated,kind,collar=None):
    mat=LINEN if kind=="clerk" else SILK
    if seated:
        lower=[[.409,.242,.275,.107],[.45,.266,.296,.131],[.61,.284,.316,.121],[.78,.287,.306,.105],
               [.86,.273,.283,.104],[.93,.247,.207,.081],[1.02,.210,.14,.022],[1.085,.166,.125,0]]
    else:
        lower=[[.105,.229,.151,-.006],[.147,.235,.157,-.006],[.46,.214,.147,.002],[.73,.199,.134,.005],[1.085,.165,.115,0]]
    hem=ring_rows(m,mat,lower,.061,seat=seated)
    m.tube(RED if kind=="listener" else BELT,hem[1],.0027,7)
    if kind in ["meng","clerk","listener"]:
        a=np.linspace(-np.pi,np.pi,115)[None,:];t=np.linspace(0,1,64)
        coat=BODICE if kind=="meng" else "council_"+kind+"_coat"
        outer=double_robe(t,a)
        m.grid(coat,outer,uv((a+np.pi)/TAU,t[:,None]))
        rim=outer[-1].copy()
        rim[:,0]*=.77
        rim[:,2]=-.013+(rim[:,2]+.013)*.79
        rim[:,1]-=.004+.008*np.maximum(0,np.cos(a[0]))**2
        m.grid(coat,np.stack([outer[-1],rim]),uv((a+np.pi)/TAU,np.array([[1.],[.989]])))
    else:
        ring_rows(m,mat,[[.98,.184,.126,0],[1.083,.159,.110,0],[1.235,.182,.116,-.003],[1.36,.210,.136,-.01],[1.43,.224,.125,-.012],[1.475,.178,.106,-.014],[1.525,.075,.068,-.015]],.029,neck=True)
    ring_rows(m,BELT,[[1.024,.181,.126,0],[1.032,.186,.13,0],[1.089,.177,.122,0],[1.102,.168,.116,0]],.015)
    # Crossed collar follows the chest to the sash, with a thin undercollar at the neck.
    for far in ([True,False] if kind=="courier" else []):
        line=[[-.067,1.55],[-.068,1.505],[.006,1.407],[.073,1.323]] if far else [[.061,1.551],[.082,1.498],[.030,1.413],[-.053,1.260],[-.126,1.097]]
        t=np.linspace(0,1,64);c=curve(line,t);width=.027 if far else .038
        margin=np.linspace(-1,1,13)[None,:]
        xx=c[:,0,None]+width*margin
        yy=c[:,1,None]+.014*margin*np.sin(t[:,None]*np.pi)
        rz=np.interp(yy,[1.07,1.23,1.37,1.46,1.51,1.55],[.114,.117,.139,.125,.095,.074])
        rx=np.interp(yy,[1.07,1.23,1.37,1.46,1.51,1.55],[.171,.188,.218,.205,.155,.103])
        zz=-.008+rz*np.sqrt(np.maximum(.15,1-(xx/rx)**2))+.010+.002*(1-margin**2)+(.001 if not far else 0)
        strip=np.stack([xx,yy,zz],axis=-1)
        m.grid(collar or (BORDER if kind=="meng" else mat),strip,uv(margin/2+.5,t[:,None]*.94))
        m.tube(RED if kind=="listener" else BELT,strip[:,0],.0018,7)
    # Pale inner facing turns away behind the ears instead of ending as two square tabs.
    if kind=="courier":
        a=np.linspace(.49,TAU-.49,70)[None,:];v=np.linspace(0,1,8)[:,None]
        surf=np.stack(np.broadcast_arrays((.084-.013*v)*np.sin(a),1.509+.043*v-.045*np.maximum(0,np.cos(a))**2,
                                          -.012+(.079-.004*v)*np.cos(a)),-1)
        m.grid(LINEN,surf,uv(a/TAU*2,v))
    for side in [-1,1]:
        x=side*(.17 if seated else .092);y=.39 if seated else .0;z=.31 if seated else (.04 if side<0 else -.034)
        shoe=Geometry()
        ring_rows(shoe,BOOT,[[.004,.055,.115,.032],[.023,.060,.138,.030],[.049,.056,.132,.029],[.079,.049,.117,.016],[.13,.044,.058,-.01],[.23,.044,.048,-.014]],.018)
        for key,parts in shoe.parts.items():
            for vertices,normals,coords,color,faces in parts:
                m.parts[key].append((vertices+[x,y,z],normals,coords,color,faces))

def sleeve(m,kind,side,wrist,elbow):
    wrist=np.array(wrist);elbow=np.array(elbow)
    # Start the sleeve inside the yoke, then round over the deltoid. Transport the
    # section frame through the elbow, including when the witness lifts his arm.
    controls=[[side*.125,1.430,-.018],[side*.191,1.427,-.018],[side*.221,1.393,.007],elbow,(elbow+wrist)*.5,wrist]
    court=kind=="meng"
    if court:
        controls[:3]=[[side*.089,1.487,-.015],[side*.161,1.443,-.016],[side*.216,1.383,.000]]
    elif kind in ["clerk","listener"]:
        controls[:3]=[[side*.107,1.458,-.015],[side*.167,1.418,-.016],[side*.216,1.367,.000]]
    c=curve(controls,np.linspace(0,1,73))
    tang=normalized(np.gradient(c,axis=0))
    across=np.empty_like(tang)
    across[0]=normalized(np.array([0.,0.,1.])-tang[0]*tang[0,2])
    for i in range(1,len(tang)):across[i]=normalized(across[i-1]-tang[i]*np.dot(across[i-1],tang[i]))
    deep=normalized(np.cross(tang,across));a=np.linspace(0,TAU,79)[None,:];t=np.linspace(0,1,len(c))[:,None]
    ray=across[:,None,:]*np.cos(a)[:,:,None]+deep[:,None,:]*np.sin(a)[:,:,None]
    width=np.interp(t[:,0],[0,.16,.31,.59,.82,1],[.040,.091,.104,.091,.078,.057])[:,None]
    fold=1+.041*np.cos(7*a+3*t)+.032*np.sin(10*a-5*t)+.044*np.cos(4*a+16*t)*np.sin(t*np.pi)
    if court:
        width=np.interp(t[:,0],[0,.18,.39,.58,.79,1],[.041,.061,.080,.088,.081,.061])[:,None]
        bias=np.exp(-((t-.57)/.22)**2)
        fold+=.082*np.cos(5*a-2.8*t)+.124*bias*np.sin(36*t+2.8*np.cos(a)+.65*np.sin(3*a))
    surf=c[:,None,:]+ray*(width*fold)[:,:,None]
    down=np.clip(.49-.47*ray[:,:,1]-.30*ray[:,:,2]+.09*side*ray[:,:,0],0,1)
    surf[:,:,1]-=(.168 if kind=="meng" and side<0 else .105)*t**1.54*down**1.6
    if court:
        # Wool pools below the bent elbow. The open hem hangs in a U, while
        # the narrow inner cuff stays around the hand supporting the tablet.
        hang=(.216 if side<0 else .128)*t**1.35*down**1.25
        surf[:,:,1]-=hang
        surf[:,:,0]+=side*.029*t**1.8*down
        surf[:,:,2]-=.077*t**1.65*down
        high=normalized(np.array([0.,.75,1.])-tang[-1]*np.dot(tang[-1],[0.,.75,1.]))
        cross=normalized(np.cross(high,tang[-1]))
        down_end=(1.-ray[-1]@high)*.5
        opening=wrist+np.stack([.061*(ray[-1]@cross)*np.sign(cross[0]),
                               .031-(.30 if side<0 else .21)*down_end,
                               .020-.070*down_end],-1)
        blend=np.clip((t-.72)/.28,0,1)
        blend=blend**2*(3.-2.*blend)
        surf+=blend[:,:,None]*(opening-surf[-1])[None,:,:]
    if kind=="listener":surf[:,:,1]-=.092*t*down
    mat=LINEN if kind=="clerk" else SILK
    m.grid(OUTER if court else mat,surf,uv(a/TAU+.16,t) if court else uv(a/TAU*2,t*1.7))
    band=surf[-7:].copy();band[:,:,2]+=.0012;band[:,:,0]+=side*.0011
    m.grid(BORDER if kind=="meng" else mat,band,uv(np.linspace(0,1,7)[:,None],a/TAU*2))
    m.tube(RED if kind=="listener" else BELT,surf[-1],.0024,7)
    inner=(surf[-1]-wrist)*.90+wrist-.012*tang[-1]
    m.grid(BELT,np.stack([surf[-1],inner]),uv(a/TAU,np.array([[0.],[1.]])))
    if court:
        lining=inner*.73+wrist*.27-.034*tang[-1]
        m.grid(LINEN,np.stack([inner,lining]),uv(a/TAU*2,np.array([[0.],[.3]])))
        tube=ray[-1]*.038+wrist
        m.grid(INNER,np.stack([tube-.051*tang[-1],tube+.007*tang[-1]]),uv(a/TAU,np.array([[0.],[.5]])))

def ellipsoid(m,material,center,radii,segments=32):
    a=np.linspace(0,TAU,segments+1)[None,:];b=np.linspace(-np.pi/2+.001,np.pi/2-.001,19)[:,None]
    sphere=np.stack(np.broadcast_arrays(np.cos(b)*np.sin(a),np.sin(b),np.cos(b)*np.cos(a)),-1)
    m.grid(material,center+sphere*radii,uv(a/TAU,.5-b/np.pi))

def digit(m,points,radii):
    t=np.linspace(0,1,19);path=curve(points,t)
    radius=np.interp(t,np.linspace(0,1,len(radii)),radii)
    sections(m,SKIN,path,radius,radius*.79,18)
    tip=path[-4];ellipsoid(m,NAIL,tip+[.0,.001,.002],[.0035,.002,.004],14)

def held_slip():
    m=Geometry()
    ellipsoid(m,SKIN,[0,-.017,-.006],[.022,.054,.021])
    ellipsoid(m,SKIN,[0,.022,.002],[.031,.043,.021])
    m.box(WOOD,(.004,.119,.023),(.050,.272,.011),.004)
    p=np.array([[[-.019,-.013,.0291],[.027,-.013,.0291]],[[-.019,.252,.0291],[.027,.252,.0291]]])
    m.grid(SLIP,p,np.array([[[0,1],[1,1]],[[0,0],[1,0]]]))
    for j in range(4):
        y=.052-j*.015
        digit(m,[[-.020,y,.002],[-.028,y+.003,.020],[-.023,y+.002,.033],[-.010,y,.036],[.001,y-.002,.034]],[.009,.0087,.008,.0068,.0017])
    digit(m,[[.017,.014,-.002],[.029,.038,.009],[.034,.057,.026],[.020,.073,.034],[.011,.077,.032]],[.012,.011,.009,.007,.0025])
    return m

def hands_on_roll(m):
    origin=np.array([0,1.085,.191]);a=np.linspace(0,TAU,31)
    for k in range(26):
        angle=k*TAU/26;y=.052*np.sin(angle);z=.052*np.cos(angle)
        m.tube(WOOD,[origin+[-.142,y,z],origin+[.142,y,z]],.0062,9)
    for side in [-1,1]:
        x=side*.088
        for k in [-1,0,1]:
            m.tube(CORD,origin+np.stack([np.full_like(a,x+k*.0042),np.sin(a)*.058,np.cos(a)*.058],-1),.0026,6)
        center=origin+[side*.117,-.051,.009]
        ellipsoid(m,SKIN,center,[.037,.020,.049])
        for j in range(4):
            xx=side*(.102+j*.012)
            digit(m,[origin+[xx,-.054,-.018],origin+[xx,-.052,.020],origin+[xx,-.033,.046],origin+[xx,-.019,.052]],[.008,.008,.007,.002])

def body(kind):
    m=Geometry();torso(m,kind=="meng",kind)
    if kind=="meng":
        sleeve(m,kind,1,[.185,1.205,.275],[.28,1.18,.051])
        ellipsoid(m,SKIN,[.183,1.191,.306],[.034,.019,.051])
        for j in range(4):
            x=.158+j*.014;z=.305
            digit(m,[[x,1.194,z],[x,1.186,z+.042],[x+.002,1.177,z+.068],[x+.002,1.168,z+.080-j*.003]],[.009,.009,.007,.002])
    elif kind=="clerk":
        for s in [-1,1]:sleeve(m,kind,s,[s*.141,1.045,.181],[s*.229,1.106,.058])
        hands_on_roll(m)
    else:
        sleeve(m,kind,-1,[.050,1.244,.153],[-.244,1.138,.081])
        sleeve(m,kind,1,[-.069,1.253,.176],[.259,1.144,.098])
    return m

def presenter(raised):
    m=Geometry()
    sleeve(m,"meng",-1,RAISED if raised else REST,[-.292,1.197,.134] if raised else [-.279,1.180,.099])
    return m

def head(role):
    study=np.asarray(Image.open(ROOT/"docs/art/council-witness-portraits.jpg").convert("RGB"),float)
    elder=role=="senior"
    photo=study[512:] if elder else study[:512]
    front_mid=266 if elder else 263
    back_mid=1281 if elder else 1279
    # At each height register face width and the nose/occiput profile separately.
    # A narrow nasal bridge and recessed orbits leave the side cheek smooth.
    if elder:
        rows=[[85,27,740,853],[103,67,698,871],[126,89,674,882],[150,102,659,896],
              [181,106,646,904],[203,106,634,906],[217,104,641,906],[239,103,634,903],
              [258,100,621,900],[268,99,617,896],[280,97,634,894],[297,92,630,888],
              [311,87,638,880],[329,78,641,867],[347,62,637,851],[359,48,641,828],[370,29,650,799]]
    else:
        rows=[[76,22,749,832],[92,64,699,852],[119,87,662,873],[143,103,648,885],
              [174,105,641,897],[204,106,630,904],[217,106,633,906],[230,104,638,906],
              [254,101,626,902],[279,99,616,897],[289,97,621,893],[302,94,638,887],
              [315,90,635,878],[324,87,640,873],[337,79,647,865],[351,69,649,852],
              [364,53,654,832],[374,31,665,799]]
    rows=np.asarray(rows);top,bottom=rows[0,0],rows[-1,0];scale=.00077 if elder else .00079
    vertical=lambda y:.023+(bottom-y)*scale
    def shape(a,y):
        width,nose,occiput=[np.interp(y,rows[:,0],rows[:,k]) for k in (1,2,3)]
        x=width*np.sin(a)
        # The ear rim stands proud of the head at either temple.
        core=nose+.53*(occiput-nose)
        cheek=np.interp(y,[top,155,205,235,269,291,317,347,bottom],[750,663,651,656,660,656,654,654,670])
        eye_y=218 if elder else 230
        bridge=np.exp(-((y-(eye_y+31.))/39.)**2)
        nasal_width=44.-17.*bridge
        front=nose+np.maximum(0,cheek-nose)*(1.-np.exp(-(x/nasal_width)**2))*(.14+.71*bridge)
        c=np.cos(a);z=np.where(c>0,core-(core-front)*np.maximum(0,c)**.69,core+(occiput-core)*np.maximum(0,-c)**.87)
        z+=5.*np.exp(-((abs(x)-39)/22)**2-((y-eye_y)/13)**2)*np.maximum(0,c)
        ear=((z-(803 if elder else 795))/25)**2+((y-(253 if elder else 249))/36)**2
        x+=np.sign(x)*6.5*np.exp(-((np.sqrt(ear)-.72)/.24)**2)*abs(np.sin(a))**2
        return x,z
    def shell(mesh,material,y0,y1,section,front,back,width=128,back_offset=0):
        for baking in [False,True]:
            a,y=np.meshgrid(np.linspace(-np.pi,np.pi,896 if baking else width+1),
                            np.linspace(y0,y1,512 if baking else 70))
            x,z=section(a,y)
            if baking:
                color=project(photo,x,y,z,a,front,back,y+back_offset)
                Image.fromarray(np.uint8(np.clip(color,0,255))).save(FABRIC/(material+".jpg"),quality=95)
            else:
                pts=np.stack([x*scale,vertical(y),(766.-z)*scale],-1)
                mesh.grid(material,pts,uv((a+np.pi)/TAU,(y-y0)/(y1-y0)),reverse=True)
        MATS[material]=([1.,.99,.98],"materials/"+material+".jpg",.83,None)
    m=Geometry()
    shell(m,"council_"+role+"_portrait",top,bottom,shape,front_mid,back_mid)
    # The knot has a separate silhouette: narrowing under the tie and swelling above.
    knot_y=np.array([12,18,29,45,58,72,87,102] if not elder else [9,14,28,42,53,67,80,94])
    def topknot(a,y):
        w=np.interp(y,knot_y,[15,38,49,50,44,46,50,38])
        front=np.interp(y,knot_y,[827,815,805,795,788,780,773,776])
        rear=np.interp(y,knot_y,[844,862,883,892,889,884,880,865])
        mid=(front+rear)/2
        return w*np.sin(a),mid-.5*(rear-front)*np.cos(a)
    shell(m,"council_"+role+"_topknot",knot_y[0],knot_y[-1],topknot,front_mid-3,back_mid)
    # Neck tucks into the high collar and into the lower scalp. Keep the jaw free
    # to cast its own shadow, especially under the observer's pointed beard.
    def throat(a,y):
        u=(y-315)/104
        w=57.+9*u
        return w*np.sin(a),775.+9.*u-(59.+9*u)*np.cos(a)
    shell(m,"council_"+role+"_throat",315,419,throat,front_mid,back_mid,72)
    if elder:
        def beard(a,y):
            b=(y-331)/82
            w=np.interp(b,[0,.25,.54,.85,1],[32,35,28,13,2])
            tip=np.interp(b,[0,.25,.62,1],[633,626,627,640]);depth=6.+18.*(1-b)
            return w*np.sin(a),tip+depth*(1.-np.cos(a))
        shell(m,"council_senior_beard",331,413,beard,front_mid,front_mid,64)
    return m


def meng_head():
    doc,blob=load_glb(MODELS/"hero_meng_quay.glb")
    m=Geometry()
    node=next(n for n in doc["nodes"] if n.get("name")=="Head")
    for part in doc["meshes"][node["mesh"]]["primitives"]:
        material=doc["materials"][part["material"]]
        key=material["name"];pbr=material["pbrMetallicRoughness"]
        texture=doc["textures"][pbr["baseColorTexture"]["index"]]["source"]
        MATS[key]=(pbr["baseColorFactor"][:3],doc["images"][texture]["uri"],pbr["roughnessFactor"],None)
        attr=part["attributes"];pos=array(doc,blob,attr["POSITION"]).copy()
        coords=array(doc,blob,attr["TEXCOORD_0"])
        indices=array(doc,blob,part["indices"]).reshape(-1,3)
        if key=="Weathered skin":
            # The side portrait describes the nose and lips at the midline. On the old
            # face those contours ran across both cheeks, leaving a horizontal shelf.
            cols=len(np.unique(coords[:,0]));xyz=pos.reshape(-1,cols,3)
            x,y,z=xyz.transpose(2,0,1)
            kernel=np.exp(-.5*(np.arange(-22,23)/8.4)**2);kernel/=kernel.sum()
            padded=np.pad(z,((22,22),(0,0)),mode="edge")
            soft=sum(w*padded[n:n+len(z)] for n,w in enumerate(kernel))
            cheek=np.clip((np.abs(x)-.014)/.022,0,1)
            cheek=cheek**2*(3-2*cheek)
            cheek*=np.clip((z+.014)/.04,0,1)*np.clip((.151-y)/.018,0,1)*np.clip((y-.022)/.019,0,1)
            # Preserve the narrow patch carrying the moving mouth and both eyelids.
            anchors=np.exp(-(x/.031)**6)*np.exp(-((y-.071)/.010)**4)
            z+=(soft-z)*cheek*(1-anchors)
            x-=np.sign(x)*.004*np.exp(-((np.abs(x)-.088)/.012)**2-((y-.123)/.057)**2)
        m.add(key,pos,indices,coords)
    return m


if __name__=="__main__":
    textures()
    export_mesh(MODELS/"meng_yi_head.glb",meng_head(),MATS)
    for kind in ["meng","clerk","listener"]:
        export_mesh(MODELS/("council_"+kind+"_dress.glb"),body(kind),MATS)
    for role in ["attendant","senior"]:export_mesh(MODELS/("council_"+role+"_head.glb"),head(role),MATS)
    export_mesh(MODELS/"council_presenting_sleeve.glb",presenter(False),MATS,poses={"Raise":presenter(True)})
    export_mesh(MODELS/"council_witness_slip.glb",held_slip(),MATS)
