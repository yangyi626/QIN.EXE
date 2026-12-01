"""Penglai's sea temple, tide-cut stacks, windswept pines and chart landing, in metres."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from gltf_mesh import Geometry, export_mesh
from build_paradox_court import box, turned
from build_roman_secretary import curve
from build_council_witnesses import ellipsoid
from build_council_witnesses import uv

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
ENV=MODELS/"environment"
TAU=2*np.pi
TIMBER,TILE,GOLD,RED,STONE,CLIFF,BARK,NEEDLES,BRASS,LINEN,COPPER,PAGE,GLAZE,PAPER,LIGHT="Old timber","Fired roof tiles","Gilt edges","Cinnabar posts","Wet flagstone","Sea basalt","Pine bark","Pine needles","Chest metal","Cane and linen","Coin faces","Unsigned chart","Water jar","Cabin paper","Lattice glow"
MATS={
 TIMBER:([.70,.51,.35],"environment/yumen_dressed_elm.jpg",.69,None),
 TILE:([.87,.69,.40],"environment/penglai_tile.jpg",.49,None),
 GOLD:([.93,.68,.28],"environment/xianyang_bronze.jpg",.38,None),
 RED:([.72,.43,.20],"environment/xianyang_lacquer.jpg",.52,None),
 STONE:([.56,.62,.63],"environment/xianyang_slate.jpg",.51,"environment/xianyang_slate_n.png"),
 CLIFF:([.71,.77,.77],"environment/penglai_basalt.jpg",.81,None),
 BARK:([.70,.61,.48],"environment/europe_oak_bark.jpg",.94,None),
 NEEDLES:([.83,.87,.77],"environment/penglai_needles.png",.89,None),
 BRASS:([.73,.54,.28],"environment/core_bronze.jpg",.40,None),
 LINEN:([.73,.62,.44],"environment/penglai_cane.jpg",.9,None),
 COPPER:([1.,.80,.39],"environment/penglai_coin.jpg",.34,None),
 PAGE:([1.,.98,.90],"environment/penglai_chart.jpg",.88,None),
 GLAZE:([.45,.36,.21],"environment/core_bronze.jpg",.28,None),
 PAPER:([.89,.75,.55],"environment/roman_papyrus.jpg",.86,None),
 LIGHT:([.98,.65,.26],None,.76,None),
}
CORD="Salt-stained hemp"
MATS[CORD]=([.48,.36,.21],"environment/penglai_cane.jpg",.94,None)
FRIEZE="Carved cloud beams"
MATS[FRIEZE]=([.96,.88,.74],"environment/penglai_gilding.jpg",.62,None)
SIGNED="Signed chart"
MATS[SIGNED]=([1.,.98,.90],"environment/penglai_chart_signed.jpg",.88,None)

def textures():
    atlas=Image.open(ROOT/"docs/art/penglai-materials.jpg").convert("RGB")
    w,h=atlas.size
    for i,name in enumerate(["basalt","tile","gilding","cane"]):
        x,y=i%2*w//2,i//2*h//2
        tile=atlas.crop((x+5,y+5,x+w//2-5,y+h//2-5)).resize((512,512),Image.Resampling.LANCZOS)
        sheet=Image.new("RGB",(1024,1024));sheet.paste(tile);sheet.paste(ImageOps.mirror(tile),(512,0))
        sheet.paste(ImageOps.flip(sheet.crop((0,0,1024,512))),(0,512))
        sheet.save(ENV/("penglai_"+name+".jpg"),quality=93)
    opening=Image.open(ROOT/"assets/hidden/penglai.jpg").convert("RGB")
    ocean=opening.crop((3,250,158,311)).resize((416,164),Image.Resampling.LANCZOS)
    ocean.save(ENV/"penglai_swell.jpg",quality=95)
    rng=np.random.default_rng(9084)
    field=np.zeros((320,640))
    for width,height,scale in [(9,5,.49),(23,13,.28),(61,31,.15),(142,82,.08)]:
        dots=Image.fromarray(np.uint8(rng.uniform(0,255,(height,width))))
        field+=scale*np.asarray(dots.resize((640,320),Image.Resampling.BICUBIC))
    Image.fromarray(np.uint8(np.clip((field-128)*1.8+128,0,255))).save(ENV/"penglai_fog.jpg",quality=94)
    # A detached pine spray. Alpha-cut foliage plates overlap only along real branches.
    rng=np.random.default_rng(2048);im=Image.new("RGBA",(512,256));d=ImageDraw.Draw(im)
    for i in range(96):
        base=rng.uniform(20,410); end=base+rng.uniform(40,95);y=169-.20*base+9*np.sin(base*.012)
        dy=rng.uniform(-63,45)
        d.line((base,y,end,y+dy),fill=(77,69,44,255),width=2)
        for t in np.linspace(.14,1,23):
            xx=base+(end-base)*t;yy=y+dy*t
            for side in [-1,1]:
                q=rng.uniform(.55,1.15);c=rng.uniform(.76,1.23)
                d.line((xx,yy,xx+rng.uniform(3,19)*q,yy+side*rng.uniform(6,18)*q-4),fill=(int(54*c),int(73*c),int(57*c),255),width=2)
    im.save(ENV/"penglai_needles.png")
    metal=ImageOps.colorize(ImageOps.autocontrast(Image.open(ENV/"core_bronze.jpg").convert("L")),"#76511e","#e7bc5d").resize((256,256))
    d=ImageDraw.Draw(metal);d.ellipse((10,10,245,245),outline="#f0c572",width=9);d.ellipse((25,25,230,230),outline="#775528",width=3)
    d.rectangle((103,103,152,152),fill="#4f412b",outline="#ebc576",width=5)
    fontpath=str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf")
    for x,char in [(64,"半"),(190,"兩")]:d.text((x,125),char,font=ImageFont.truetype(fontpath,48),anchor="mm",fill="#705026")
    metal.save(ENV/"penglai_coin.jpg",quality=95)
    base=Image.open(ENV/"roman_papyrus.jpg").convert("L").resize((900,620))
    chart=ImageOps.colorize(ImageOps.autocontrast(base,cutoff=1),"#99845d","#decca1")
    d=ImageDraw.Draw(chart);ink="#514535";pale="#ad9470"
    d.rounded_rectangle((22,21,878,598),radius=9,outline="#886c47",width=4)
    for radius in [44,89,138,181]:d.ellipse((353-radius,296-radius,353+radius,296+radius),outline=pale,width=2)
    for a in np.arange(16)*TAU/16:
        d.line((353,296,353+183*np.cos(a),296+183*np.sin(a)),fill=pale,width=1)
    for i in range(44):
        x,y=rng.uniform(110,590),rng.uniform(112,478);r=rng.uniform(1.6,4.2)
        d.ellipse((x-r,y-r,x+r,y+r),fill=ink)
    for track in [[(153,355),(219,310),(275,313),(350,269),(395,216),(474,183)],[(250,420),(279,379),(321,370),(356,342),(400,348),(441,308)]]:
        d.line(track,fill="#9a4f32",width=3)
        for x,y in track:d.ellipse((x-5,y-5,x+5,y+5),fill="#573b29")
    for j,line in enumerate(["東海候星","循風出海","留水知返"]):
        for k,c in enumerate(line):d.text((806-j*57,117+k*52),c,font=ImageFont.truetype(fontpath,39),anchor="mm",fill=ink)
    d.line((633,395,836,395),fill=pale,width=2)
    chart.save(ENV/"penglai_chart.jpg",quality=95)
    d.text((730,477),"湯和",font=ImageFont.truetype(fontpath,55),anchor="mm",fill="#473927")
    d.rectangle((792,492,830,530),outline="#984d38",width=4)
    d.text((811,510),"驗",font=ImageFont.truetype(fontpath,24),anchor="mm",fill="#984d38")
    chart.save(ENV/"penglai_chart_signed.jpg",quality=95)

def roof(m,cx,cz,y,w,d,h):
    # Each hip meets both pitched faces at the same swept corner. The lower eave
    # flares while the centre ridge and the roll of each tile remain independent.
    ridge=w-d*.78
    def point(side,u,t):
        sign=1 if side in [0,1] else -1
        if side%2==0:
            x=u*((1-t)*ridge+t*w);z=sign*d*t
        else:
            x=sign*((1-t)*ridge+t*w);z=u*d*t
        lift=(.10*np.power(abs(u),4)+.48*np.power(abs(u),9))*t*t
        if side%2:lift=.10*np.power(t,4)+.48*np.power(abs(u),9)*t*t
        return np.stack(np.broadcast_arrays(cx+x,y+h*(1-t)**1.65+lift,cz+z),-1)
    for side in range(4):
        u,t=np.meshgrid(np.linspace(-1,1,77),np.linspace(.005,1,25))
        p=point(side,u,t);m.grid(TILE,p,uv(u*(w if side%2==0 else d),t*2.5))
        for u0 in np.linspace(-.996,.996,int((w if side%2==0 else d)*8)):
            tt=np.linspace(.018,1,18);line=point(side,np.full_like(tt,u0),tt)
            m.tube(TILE,line+[0,.026,0],.052 if w>5 else .042,7)
        edge=p[-1];m.tube(GOLD,edge,.075,10)
        m.grid(TIMBER,np.stack([edge,edge-[0,.18,0]]),uv(np.linspace(0,5,77),np.array([[0.],[1.]])))
        if side%2==0:
            for u0 in [-1.,1.]:
                tt=np.linspace(0,1,45);line=point(side,tt*0+u0,tt)
                m.tube(GOLD,line+[0,.063,0],.088,9)
                tip=line[-1]
                m.tube(GOLD,[tip,tip+[u0*.12,.13,(1 if side==0 else -1)*.13],tip+[u0*.16,.39,(1 if side==0 else -1)*.18]],[.11,.076,.015],9)
    a=np.linspace(-1,1,59);m.tube(GOLD,np.stack([cx+a*ridge,y+h+.10+.15*a**10,cz+0*a],-1),.105,10)

def temple():
    m=Geometry();cz=-13.3
    box(m,CLIFF,0,1.81,cz,9.84,1.65,7.16,.17)
    for dz,w,d,y in [(0,10.2,7.3,2.65),(.06,10.6,7.65,2.85),(0,10.4,7.5,3.02)]:
        box(m,STONE,0,y,cz+dz,w,.25,d,.055)
    for i in range(11):
        top=1.21+i*.177
        box(m,STONE,0,(top+.48)/2,-5.41-i*.365,3.82,top-.48,.385,.019)
    # Side portico. Its outer post frames the descent to the survey table and the sea.
    for x in [-3.58,-2.02]:
        for z in [-10.90,-8.91]:
            turned(m,STONE,x,z,[(2.71,.26),(2.92,.27),(2.99,.21)],24)
            turned(m,RED,x,z,[(2.98,.18),(3.12,.20),(5.29,.157),(5.47,.198)],28)
            for y in [3.12,3.24,5.28]:
                turned(m,GOLD,x,z,[(y,.20),(y+.022,.206),(y+.045,.198)],27)
            for level in range(3):
                box(m,RED,x,5.49+.11*level,z,.37+.15*level,.12,.31+.13*level,.02)
    box(m,STONE,-2.80,2.70,-9.60,2.11,.43,2.18,.06)
    box(m,CLIFF,-2.80,1.49,-9.59,2.00,2.07,2.01,.13)
    # The lean-to springs from the hall and shelters the outward descent.
    # The near camera can see the rafter tails and the underside of the fascia.
    u,t=np.meshgrid(np.linspace(-1,1,55),np.linspace(0,1,30))
    def canopy(u,t):
        x=-2.91+2.16*u
        z=-10.98+4.81*t
        y=6.08-.97*t-.28*np.sin(np.pi*t)+.23*t**2*abs(u)**5
        return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
    top=canopy(u,t)
    m.grid(TILE,top,uv(3.5*u,4*t))
    m.grid(TIMBER,top-[0,.135,0],uv(3.5*u,4*t),reverse=True)
    for off in np.linspace(-1,1,29):
        line=canopy(np.full(27,off),np.linspace(0,1,27))
        m.tube(TILE,line+[0,.033,0],.045,7)
        m.tube(TIMBER,line-[0,.16,0],.063,8)
    edge=top[-1]
    m.grid(FRIEZE,np.stack([edge,edge-[0,.14,0]]),uv(np.linspace(0,4.1,len(edge)),np.array([[.01],[.48]])))
    m.tube(GOLD,edge,.052,10)
    for x in [-3.58,-2.02]:
        m.tube(RED,[[x,4.82,-8.91],[x,5.15,-7.92],[x,5.16,-7.29]],[.089,.075,.052],9)
    for x in [-4.70,-3.05,-1.48,0,1.48,3.05,4.70]:
        for z in [cz-2.77,cz+2.77]:
            for mat,profile in [(STONE,[(3.14,.24),(3.23,.28),(3.32,.22)]),(RED,[(3.31,.154),(3.49,.174),(5.64,.148),(5.72,.19)]),(GOLD,[(3.34,.177),(3.39,.177),(3.405,.17)])]:
                turned(m,mat,x,z,profile,22)
            for k in range(3):
                box(m,TIMBER,x,5.69+k*.10,z,.41+.19*k,.11,.28+.13*k,.018)
    for z in [cz-2.77,cz+2.77]:box(m,RED,0,5.97,z,10.3,.29,.35,.025)
    for z,normal in [(cz+2.957,1),(cz-2.957,-1)]:
        points=np.array([[[-5.13,5.81,z],[5.13,5.81,z]],[[-5.13,6.07,z],[5.13,6.07,z]]])
        m.grid(FRIEZE,points,np.array([[[0,.48],[6.4,.48]],[[0,.04],[6.4,.04]]]),reverse=normal<0)
    for x in [-4.7,4.7]:box(m,RED,x,5.97,cz,.31,.28,6.,.025)
    for j,x in enumerate(np.linspace(-3.8,3.8,7)):
        # Three open bays let the light fall off across the depth of the hall.
        z=cz-1.41 if j in [1,3,5] else cz+1.43
        box(m,TIMBER,x,4.39,z,1.23,2.52,.19,.02)
        box(m,FRIEZE if j in [2,4] else LIGHT,x,4.54,z+.103,1.025,1.62,.016,.003)
        for k in range(5):box(m,RED,x+(k-2)*.22,4.54,z+.124,.037,1.66,.034,.004)
        for k in range(5):box(m,RED,x,4.54+(k-2)*.32,z+.132,1.05,.036,.034,.004)
    for x in [-3.03,1.48,3.05]:
        z=cz+2.78
        m.tube(BRASS,[[x,5.80,z],[x,5.40,z]],.018,7)
        profile=[(4.85,.08),(4.91,.16),(5.04,.203),(5.19,.206),(5.32,.155),(5.38,.071)]
        turned(m,LIGHT,x,z,profile,27)
        for y,radius in [profile[0],profile[-1]]:turned(m,GOLD,x,z,[(y-.016,radius),(y+.018,radius+.012)],20)
        for a in np.arange(8)*TAU/8:
            m.tube(RED,[[x+r*np.cos(a),y,z+r*np.sin(a)] for y,r in profile],.009,6)
        m.tube(RED,[[x,4.85,z],[x,4.64,z]],.018,8)
    for side in [-1,1]:box(m,TIMBER,side*4.4,4.39,cz,.20,2.52,3.03)
    roof(m,0,cz,6.02,5.85,3.66,1.70)
    box(m,RED,0,7.39,cz,7.5,1.35,3.62,.035)
    for x in np.linspace(-3.30,3.30,7):
        box(m,TIMBER,x,7.53,cz+1.83,.81,.70,.075)
        for k in range(4):box(m,GOLD,x+(k-1.5)*.16,7.53,cz+1.88,.032,.56,.029)
    roof(m,0,cz,8.05,4.61,2.53,1.50)
    for x in [-4.86,4.86]:
        for z in np.linspace(cz-3.34,cz+3.34,7):turned(m,STONE,x,z,[(3.14,.092),(3.76,.075),(3.81,.103)],12)
        box(m,TIMBER,x,3.62,cz,.086,.094,6.7)
    for side in [-1,1]:
        for x in np.linspace(1.99,4.82,4)*side:turned(m,STONE,x,cz+3.47,[(3.14,.09),(3.75,.085),(3.80,.11)],14)
        box(m,TIMBER,side*3.42,3.63,cz+3.47,2.83,.085,.085)
    return m

def crag(m,c,radii,height,seed,platform=False):
    rng=np.random.default_rng(seed)
    a=np.linspace(0,TAU,37)[None,:];v=np.linspace(0,1,14)[:,None]
    phases=rng.uniform(0,TAU,5)
    coast=.12*np.cos(3*a+phases[0])+.08*np.sin(7*a+phases[1])+.045*np.cos(13*a+phases[2])
    if platform:coast*=.48
    taper=np.interp(v[:,0],[0,.16,.48,.78,.91,1.],[1.12,1.,.89,.84,.72,.49] if not platform else [1.12,1.05,1.,.96,.94,.88])[:,None]
    warped=a+.07*np.sin(v*5+phases[3])
    rr=taper*(1+coast)+.034*np.sin(11*warped+5*v)+.022*np.sin(18*warped-9*v)
    lift=(.15*np.cos(a*3+phases[3])+.08*np.sin(6*a+phases[1]))*(.40 if platform else 1)
    y=c[1]+v*height+height*lift*v
    points=np.stack(np.broadcast_arrays(c[0]+radii[0]*rr*np.cos(warped)+(.12 if platform else rng.uniform(-.48,.53))*v*radii[0],
              y,c[2]+radii[1]*rr*np.sin(warped)),axis=-1)
    shade=.79+.16*np.sin(9*a+3*v+phases[1])*.5+.08*v
    m.grid(CLIFF,points,uv(a*radii[0]*.72,-y*.69),shade.reshape(-1,1),reverse=True)
    rim=points[-1];mid=np.mean(rim,axis=0);mid[1]=c[1]+height+(.015 if platform else height*.125)
    rings=np.linspace(.001,1,9)[:,None,None];top=mid+rings*(rim-mid)
    if not platform:top[:,:,1]+=.11*height*np.sin(rings[:,:,0]*np.pi)*np.sin(3*a+phases[2])
    m.grid(CLIFF,top,uv(top[:,:,0]*.53,top[:,:,2]*.53),reverse=False)

def islands():
    m=Geometry();rng=np.random.default_rng(908)
    crag(m,[0,-1.3,-13.3],[6.6,5.4],4.03,9,True)
    profiles=[(-8,-13,2.55,2.7,6.1),(-10.2,-14.8,1.71,2.4,7.1),(-11.6,-12.8,1.65,1.7,3.8),
              (-9.6,-16.9,1.29,1.6,8.6),(6.3,-12.1,2.2,2.1,4.7),
              (-3.9,-33,4.2,5.8,12.9),(-3.2,-36.5,4.8,6.2,14.1),(2.8,-34.7,4.1,5.1,12.4),
              (-6.2,-30.6,3.0,3.7,10.2),(-9.1,-33.8,2.7,3.7,6.7),(-14,-27.2,2.1,2.1,3.7),
              (13.3,-23.9,3.25,4.5,8.1),(16.7,-26.1,2.85,4.0,12.6),(19.7,-23.6,3.2,4.2,9.2)]
    for i,(x,z,w,d,h) in enumerate(profiles):crag(m,[x,-1.,z],[w,d],h,i+50)
    for xx,zz in [(-31,-43),(32,23),(-43,36),(39,-48)]:
        for i in range(8):
            crag(m,[xx+rng.uniform(-8,8),-1.6,zz+rng.uniform(-3.,3.)],
                 [rng.uniform(1.6,3.9),rng.uniform(1.8,4.4)],rng.uniform(2.1,8.1),i+int(abs(xx)))
    for i in range(42):
        x=rng.uniform(-19,16);z=rng.uniform(-17,13)
        if -8<x<5 and z>-9:continue
        crag(m,[x,-.36,z],[rng.uniform(.32,1.4),rng.uniform(.39,1.64)],rng.uniform(.42,1.73),i+401)
    return m

def foreland():
    m=Geometry();rng=np.random.default_rng(386)
    crag(m,[-1.9,-1.5,10.0],[4.0,3.1],2.47,43,True)
    for i,(x,z,w,d,h) in enumerate([(2.1,9.3,1.08,1.19,3.95),(3.6,10.4,.91,1.14,4.7),
               (2.4,10.95,.76,1.27,3.1),(.93,8.89,.65,.81,2.6)]):
        crag(m,[x,-1.,z],[w,d],h,i+102)
    for i in range(36):
        a=rng.uniform(0,TAU);x=-1.9+3.66*np.cos(a);z=10.+2.58*np.sin(a)
        crag(m,[x,-.40+rng.uniform(-.14,.18),z],[rng.uniform(.22,.72),rng.uniform(.28,.80)],rng.uniform(.6,1.47),i+934)
    return m

def fern():
    m=Geometry();rng=np.random.default_rng(32)
    leaf="Shore fern"
    MATS[leaf]=([.12,.21,.115],"environment/penglai_basalt.jpg",.87,None)
    for branch in range(13):
        a=branch*2.40;f=np.array([np.cos(a),0,np.sin(a)]);across=np.array([-f[2],0,f[0]])
        length=rng.uniform(.27,.67);t=np.linspace(0,1,18)
        stem=t[:,None]*f*length+np.stack([0*t,.50*np.sin(t*1.96)*length,0*t],-1)
        m.tube(BARK,stem,np.linspace(.006,.001,len(t)),5)
        for j in range(2,17):
            r=np.sin(t[j]*np.pi)**.75*length*.25
            for side in [-1,1]:
                start=stem[j];end=start+side*across*r+f*r*.76+[0,r*.25,0]
                m.face(leaf,[start,start+across*side*r*.39+f*r*.49,end,start+across*side*r*.48+f*r*.18],[0,1,0])
    return m

def pine():
    m=Geometry();rng=np.random.default_rng(772)
    trunk=curve([[0,0,0],[.18,.73,.08],[-.18,1.36,-.07],[-.46,2.04,0],[-.34,2.71,.09],[-.90,3.30,.08],[-1.24,3.64,.13]],np.linspace(0,1,57))
    m.tube(BARK,trunk,np.linspace(.22,.027,len(trunk)),11)
    for i in range(15):
        level=.28+.67*i/14;start=trunk[int((len(trunk)-1)*level)]
        angle=i*2.4+.8;length=(1.48+.55*np.sin(i*2.1))*(1.25-.54*level)
        direction=np.array([np.cos(angle),0,np.sin(angle)])
        end=start+length*direction+[0,.31+.23*np.sin(angle),0]
        m.tube(BARK,[start,start+direction*length*.39+[0,-.064,0],end],[.083,.061,.028],8)
        cross=np.array([-direction[2],0,direction[0]])
        for j in range(6):
            base=start+(end-start)*(.40+.11*j)
            twig=base+direction*.39+cross*(j%2-.5)*rng.uniform(.50,1.31)+[0,.24,0]
            m.tube(BARK,[base,(base+twig)/2+[0,.07,0],twig],[.036,.025,.009],6)
            for k in range(11):
                ang=rng.uniform(0,TAU);axis=np.array([np.cos(ang),rng.uniform(-.13,.40),np.sin(ang)])
                wide=np.array([-axis[2],rng.uniform(.27,.72),axis[0]])*rng.uniform(.22,.38)
                root=twig+axis*rng.uniform(-.34,.21);tip=root+axis*rng.uniform(.47,.82)
                m.grid(NEEDLES,np.array([[root-wide*.66,tip-wide],[root+wide*.66,tip+wide]]),np.array([[[0,0],[1,0]],[[0,1],[1,1]]]))
    return m

def boat():
    m=Geometry()
    z,u=np.meshgrid(np.linspace(-2.63,2.63,67),np.linspace(0,1,13))
    taper=np.maximum(.025,1-(abs(z)/2.65)**2.25)**.68
    rim=.59+.34*(abs(z)/2.65)**3
    for side in [-1,1]:
        x=side*(.29+.59*u**.73)*taper;y=-.24+u*(rim+.24)
        p=np.stack([x,y,z],-1)
        m.grid(TIMBER,p,uv(z*.78,u*1.22))
        m.grid(TIMBER,p-[side*.05,0,0],uv(z*.78,u*1.22),reverse=True)
        for row in [4,8,12]:m.tube(BRASS if row==12 else TIMBER,p[row],.031 if row==12 else .018,7)
    for zz in np.linspace(-2.38,2.38,28):
        width=1.41*max(.035,1-(abs(zz)/2.50)**2.15)**.75
        box(m,TIMBER,0,.28,zz,width,.075,.172,.009)
    for zz in [-.35,.11,.56,1.02]:
        a=np.linspace(0,np.pi,23)
        m.tube(TIMBER,np.stack([.704*np.cos(a),.65+.81*np.sin(a),0*a+zz],-1),.028,7)
    a,z=np.meshgrid(np.linspace(.08,np.pi-.08,43),np.linspace(-.40,1.08,17))
    p=np.stack([.725*np.cos(a),.66+.82*np.sin(a),z],-1)
    m.grid(LINEN,p,uv(a/np.pi*3,z*2.1))
    for zz in [-1.56,-1.11,1.42]:
        x=.29 if zz<0 else -.31
        turned(m,GLAZE,x,zz,[(.32,.105),(.38,.16),(.56,.185),(.67,.10),(.69,.112)],20)
        turned(m,TIMBER,x,zz,[(.68,.107),(.71,.112)],18)
    box(m,TIMBER,0,.76,-1.64,1.16,.054,.68,.024)
    for side in [-1,1]:
        m.tube(TIMBER,[[side*.60,.61,-2.13],[side*.78,.69,.31]],.029,9)
    for zz in [-1.93,1.93]:
        turned(m,TIMBER,-.40,zz,[(.57,.068),(.66,.078),(.80,.054),(.83,.089)],18)
        a=np.linspace(0,TAU*2.15,63)
        m.tube(CORD,np.stack([-.40+.068*np.sin(a),.688+.045*a/a[-1],zz+.068*np.cos(a)],-1),.014,8)
    # Two narrow sweeps rest across the gunwale, with flattened, tapered blades.
    for zz in [.22,.56]:
        start=np.array([-.38,.86,zz]);end=np.array([1.31,.20,zz-.49])
        m.tube(TIMBER,[start,end],[.024,.031],10)
        tip=end+np.array([.49,-.16,-.15]);mid=(end+tip)*.5
        wing=np.array([.024,0,.086])
        m.face(TIMBER,[end-wing*.22,mid-wing,tip-wing*.49,tip+wing*.52,mid+wing,end+wing*.22],[0,1,0])
    return m

def moorings():
    # Coordinates about the berth. Both inboard ends wrap real cleats on the hull.
    m=Geometry();t=np.linspace(0,1,37)[:,None]
    for end_z,post_x in [(1.93,-7.20),(-1.93,-2.93)]:
        boat=np.array([-end_z,.73,-.33])
        post=np.array([post_x+5.58,1.04,-3.94+2.85+.13])
        path=(1-t)*boat+t*post
        path[:,1]-=.23*4*t[:,0]*(1-t[:,0])
        m.tube(CORD,path,.022,9)
    return m

def landing():
    m=Geometry()
    # Stone-faced, level landing in contact with the real lower stair and the boat.
    for j in range(6):
        left,right=-4.76,4.58
        cuts=[left]+[left+(i+(.39 if j%2 else 0))*.85+.071*np.sin(1.37*i+.83*j) for i in range(1,11)]+[right]
        for i,(start,end) in enumerate(zip(cuts,cuts[1:])):
            box(m,STONE,(start+end)*.5,.61,-7.34+j*.60,end-start-.004,.68,.598,.012,.75+.045*((j+3*i)%4))
    box(m,CLIFF,-.1,.085,-5.87,9.32,.71,3.65,.09)
    for x in [-4.48,-2.93,2.90,4.34]:
        turned(m,TIMBER,x,-3.94,[(.01,.118),(1.14,.132),(1.22,.151)],14)
    x,z=-2.68,-6.10
    box(m,TIMBER,x,1.88,z,1.65,.095,.83,.025)
    for side in [-1,1]:
        box(m,TIMBER,x+side*.68,1.23,z,.061,.085,.69,.009)
        for end in [-1,1]:box(m,TIMBER,x+side*.69,1.39,z+end*.31,.087,.92,.087,.01)
    for side in [-1,1]:box(m,BRASS,x+side*.80,1.83,z,.028,.10,.84)
    # An isolated dolphin keeps the stern off the rocks without a broad jetty in front of it.
    turned(m,TIMBER,-7.2,-3.94,[(-.86,.145),(.11,.153),(1.14,.130),(1.22,.146)],18)
    for dx,dz in [(-.18,-.13),(.17,-.16)]:
        m.tube(TIMBER,[[-7.2+2*dx,-.47,-3.94+2*dz],[-7.2+dx,.93,-3.94+dz]],[.080,.071],10)
    for i in range(15):
        angle=i*2.39996
        crag(m,[-7.2+.71*np.cos(angle),-.52,-4.12+.51*np.sin(angle)],
             [.24+.12*np.cos(i)**2,.27+.20*np.sin(i)**2],.65+.24*np.cos(i*1.83),310+i)
    # The west walk descends from the side door toward the two charts and quay.
    for i in range(9):
        top=1.035+i*.125
        box(m,STONE,-5.34,(top+.17)*.5,-6.70-.35*i,2.72,top-.17,.361,.015)
    box(m,STONE,-6.60,1.07,-9.79,2.80,1.95,1.26,.053)
    # Brazier beside the survey table, on three feet below the bowl.
    bx,bz=-2.03,-7.71
    for a in np.arange(3)*TAU/3:
        m.tube(BRASS,[[bx+.21*np.cos(a),.95,bz+.21*np.sin(a)],[bx+.16*np.cos(a),1.40,bz+.16*np.sin(a)]],[.037,.049],9)
    turned(m,BRASS,bx,bz,[(1.33,.139),(1.39,.20),(1.46,.26),(1.65,.30),(1.70,.32),(1.72,.28),(1.59,.24)],31)
    for xx,zz in [(-4.15,-4.60),(-4.54,-4.46),(-4.38,-4.93)]:
        turned(m,GLAZE,xx,zz,[(.95,.14),(1.01,.18),(1.28,.26),(1.47,.20),(1.51,.137),(1.55,.148)],27)
        turned(m,TIMBER,xx,zz,[(1.55,.148),(1.59,.153)],23)
    for xx in [-7.20,-2.93]:
        a=np.linspace(0,TAU*2.25,79)
        m.tube(CORD,np.stack([xx+.134*np.sin(a),1.04+.065*a/a[-1],-3.94+.134*np.cos(a)],-1),.019,8)
    for center,level,radius in [((-2.03,-7.71),1.69,.29),((-2.53,-9.32),3.98,.36),((2.53,-9.32),3.98,.36)]:
        cx,cz=center
        a=np.linspace(0,TAU,39)
        for side in [-1,1]:
            m.tube(BRASS,np.stack([cx+side*(radius+.025+.064*np.sin(a)),level+.073+.105*np.cos(a),np.full_like(a,cz)],-1),.023,8)
        for i in range(15):
            a=i*2.39996
            ellipsoid(m,CLIFF,[cx+.71*radius*np.cos(a),level-.054,cz+.67*radius*np.sin(a)],[.068,.039,.055],10)
    for xx in [-2.53,2.53]:
        turned(m,BRASS,xx,-9.32,[(3.14,.19),(3.19,.27),(3.31,.14),(3.73,.105),(3.76,.27),(3.92,.38),(4.00,.37),(3.98,.33)],27)
    return m

def chart(signed):
    m=Geometry();x,z=np.meshgrid(np.linspace(-.54,.54,42),np.linspace(-.315,.315,30))
    y=.013+.034*(abs(x)/.54)**9+.004*np.cos(4*z+5*x)+.002*np.sin(13*z-3*x)
    m.grid(SIGNED if signed else PAGE,np.stack([x,y,z],-1),uv(x/1.08+.5,z/.63+.5),reverse=True)
    for side in [-1,1]:
        m.tube(BRASS,[[side*.525,.06,-.305],[side*.525,.06,.305]],.020,12)
    return m

def treasure():
    m=Geometry();rng=np.random.default_rng(120)
    group=m
    for x,z,w,d,h,opened in [(-.59,.09,.86,.53,.47,True),(.47,-.46,1.09,.64,.61,True),(1.30,.17,.72,.48,.47,False)]:
        m=Geometry()
        box(m,TIMBER,x,.052,z,w,.095,d,.015)
        for side in [-1,1]:
            box(m,TIMBER,x+side*(w/2-.024),h/2,z,.055,h,d)
            box(m,TIMBER,x,h/2,z+side*(d/2-.020),w,h,.05)
            for yy in [.064,h-.025]:box(m,BRASS,x,yy,z+side*d/2,w+.024,.051,.022,.005)
            for k in [-.32,.32]:box(m,BRASS,x+k*w,h/2,z+side*(d/2+.012),.046,h,.023,.004)
        lid=Geometry()
        # A coopered barrel lid, bound in chased metal. The inside is visible when hinged open.
        a,u=np.meshgrid(np.linspace(0,np.pi,39),np.linspace(-.5,.5,9))
        rise=.35*d
        y=.027+rise*np.sin(a);length=d*(.5-.5*np.cos(a))
        for inner in [False,True]:
            yy=y-(.032 if inner else 0)
            lid.grid(TIMBER,np.stack([u*w,yy,length],-1),uv(u*1.8,a*.88),reverse=inner)
        for side in [-1.,1.]:
            yy=y[0];zz=length[0];xx=np.full_like(zz,side*w*.5)
            lid.face(TIMBER,np.stack([xx,yy,zz],-1),[side,0,0])
        for off in [-.465,-.29,.29,.465]:
            for flip in [-1,1]:
                blade=np.linspace(0,np.pi,36)
                path=np.stack([np.full_like(blade,off*w),.027+rise*np.sin(blade)+(.006 if flip==1 else -.035),d*(.5-.5*np.cos(blade))],-1)
                lid.grid(GOLD,np.stack([path-[.016,0,0],path+[.016,0,0]]),uv(blade/np.pi,np.array([[0.],[1.]])),reverse=flip<0)
            for deg in [28,72,112,157]:
                b=np.deg2rad(deg)
                ellipsoid(lid,BRASS,[off*w,.034+rise*np.sin(b),d*(.5-.5*np.cos(b))],[.012,.009,.010],10)
        for zz in [0,d]:
            box(lid,BRASS,0,.013,zz,w+.026,.053,.027,.006)
        tilt=-2.05 if opened else 0.
        pivot=np.array([x,h,z-d/2])
        rot=np.array([[1,0,0],[0,np.cos(tilt),-np.sin(tilt)],[0,np.sin(tilt),np.cos(tilt)]])
        for mat,parts in lid.parts.items():
            for a,n,tex,c,f in parts:m.parts[mat].append((a@rot.T+pivot,n@rot.T,tex,c,f))
        for off in [-.32,.32]:
            for yy in [.09,h*.52,h-.045]:
                ellipsoid(m,GOLD,[x+off*w,yy,z+d/2+.028],[.014,.014,.009],10)
        box(m,GOLD,x,h*.73,z+d/2+.036,.099,.117,.025,.012)
        handle=np.linspace(0,TAU,24)
        m.tube(BRASS,np.stack([x+.034*np.cos(handle),h*.70+.043*np.sin(handle),z+d/2+.056+.008*np.cos(handle)],-1),.008,8)
        if opened:
            box(m,GOLD,x,h-.077,z,w-.093,.065,d-.071,.025)
            for k in range(49):
                cx=x+rng.uniform(-.41,.41)*w;cz=z+rng.uniform(-.35,.35)*d
                level=h-.055+rng.uniform(.012,.11);r=rng.uniform(.046,.081)
                turned(m,COPPER,cx,cz,[(level,r*.93),(level+.012,r)],12)
                a=np.linspace(0,TAU,14);p=np.column_stack([cx+r*np.cos(a),a*0+level+.013,cz+r*np.sin(a)])
                m.face(COPPER,p,[0,1,0],np.stack([.5+.5*np.cos(a),.5+.5*np.sin(a)],-1))
            # A few heaped strings and ingots rise above the rim and can be seen from the far bank.
            for k in range(12):
                cx=x+rng.uniform(-.33,.33)*w;cz=z+rng.uniform(-.25,.25)*d
                y=h+.045+.045*np.cos((cx-x)*4.)
                turned(m,GOLD,cx,cz,[(y,.049),(y+.021,.062),(y+.040,.039)],14)
            t=np.linspace(0,1,41)
            line=np.stack([x+w*(-.29+.35*t),h+.04-.17*np.sin(np.pi*t),z+d/2+.022+.008*np.sin(t*TAU)],-1)
            m.tube(GOLD,line,.010,7)
            for point in line[::3]:ellipsoid(m,COPPER,point,[.014,.015,.014],10)
        angle=-.66 if x<0 else (-1.69 if opened else -.24)
        center=np.array([x,0,z])
        rot=np.array([[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]])
        for material,parts in m.parts.items():
            for vertices,normals,uvs,colors,indices in parts:
                group.parts[material].append(((vertices-center)@rot.T+center,normals@rot.T,uvs,colors,indices))
    m=group
    for k in range(38):
        x,z=rng.normal(-.04,.35),rng.uniform(.41,.90)
        radius=rng.uniform(.032,.058);y=.012+rng.uniform(0,.013)
        turned(m,COPPER,x,z,[(y,radius),(y+.013,radius)],14)
        a=np.linspace(0,TAU,16)
        m.face(COPPER,np.column_stack([x+radius*np.cos(a),a*0+y+.013,z+radius*np.sin(a)]),[0,1,0],
               np.stack([.5+.5*np.cos(a),.5+.5*np.sin(a)],-1))
    return m

if __name__=="__main__":
    textures()
    for name,shape in [("temple",temple),("islands",islands),("foreland",foreland),("fern",fern),("pine",pine),("boat",boat),("moorings",moorings),("landing",landing),("chart",lambda:chart(False)),("signed",lambda:chart(True)),("chests",treasure)]:
        export_mesh(MODELS/("penglai_"+name+".glb"),shape(),MATS,alpha_cutoffs={NEEDLES:.30},metallic={GOLD:.39,BRASS:.42,COPPER:.56,GLAZE:.22})
