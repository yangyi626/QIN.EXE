"""Dazexiang's pegged seed cart, millet sacks and household register, in metres."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from gltf_mesh import Geometry, export_mesh, normalized
from build_council_witnesses import ellipsoid, uv
from build_roman_secretary import curve

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
ENV=MODELS/"environment"
TAU=2*np.pi
ELM,IRON,HEMP,TWINE,MILLET,BAMBOO,INSCRIBED,TITLE="Cart elm","Hammered iron","Coarse hemp","Hemp rope","Millet","Split bamboo","Household entries","Bound report"
MATS={
    ELM:([.83,.79,.73],"environment/daze_elm.jpg",.58,"environment/daze_elm_n.png"),
    IRON:([.61,.63,.66],"environment/daze_iron.jpg",.49,"environment/daze_iron_n.png"),
    HEMP:([.91,.83,.70],"environment/daze_hemp.jpg",.96,None),
    TWINE:([.65,.55,.40],"environment/daze_hemp.jpg",.94,None),
    MILLET:([.52,.34,.115],None,.68,None),
    BAMBOO:([.83,.67,.44],"environment/yumen_dressed_elm.jpg",.83,None),
    INSCRIBED:([1.,.98,.92],"environment/daze_register.jpg",.84,None),
    TITLE:([1.,.98,.92],"environment/daze_total.jpg",.84,None),
}

THATCH,MUD,STONE,PLASTER,LAMP,INK="Reed roof","Rain-soaked earth","Lane stones","Rammed earth","Oiled lantern","Ink jar"
MATS.update({
    THATCH:([.45,.38,.29],"environment/monsoon_thatch.jpg",.91,None),
    MUD:([.35,.31,.27],"environment/penglai_basalt.jpg",.48,None),
    STONE:([.44,.46,.43],"environment/penglai_basalt.jpg",.57,None),
    PLASTER:([.35,.34,.28],"environment/europe_old_lime.jpg",.91,None),
    LAMP:([1.,.63,.22],None,.70,None),INK:([.13,.12,.11],"environment/core_bronze.jpg",.28,None)
})

SEALED="Restricted register"
MATS[SEALED]=([.65,.84,.86],"environment/daze_seal.jpg",.73,None)

def textures():
    plate=Image.open(ROOT/"docs/art/daze-wet-materials.jpg").convert("RGB")
    w,h=plate.size
    for i,name in enumerate(["elm","iron","hemp","mud"]):
        x,y=(i%2)*w//2,(i//2)*h//2
        tile=plate.crop((x+6,y+6,x+w//2-6,y+h//2-6)).resize((512,512),Image.Resampling.LANCZOS)
        patch=Image.new("RGB",(1024,1024));patch.paste(tile);patch.paste(ImageOps.mirror(tile),(512,0))
        patch.paste(ImageOps.flip(patch.crop((0,0,1024,512))),(0,512))
        patch.save(ENV/("daze_"+name+".jpg"),quality=94)
        if name!="hemp":
            value=np.asarray(patch.convert("L"),float)/255
            dy,dx=np.gradient(value)
            n=normalized(np.stack([-2.1*dx,2.1*dy,np.ones_like(dx)],-1))
            Image.fromarray(np.uint8((n*.5+.5)*255)).save(ENV/("daze_"+name+"_n.png"))
    font_file=str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf")
    wood=Image.open(ENV/"daze_elm.jpg").convert("L")
    for name,entries in [("register",["大澤鄉戶籍","種粟逐戶記","戶主田成","家口凡四","欠粟二斗","戶主季禾","家口凡三","待領種粟","戶主鄉嫗","家口凡二","失種待補","倉吏覆核","書手具名","公示於鄉"]),("total",["御史總報","地方無事","按期輸糧","封存候命"]),("seal",["二〇七六","封區整編","封區整編","鄉籍入封"])]:
        image=Image.new("RGB",(len(entries)*72,520))
        for j,col in enumerate(entries):
            slip=ImageOps.colorize(wood.resize((520,72)).rotate(90,expand=True),"#94704e","#d7b986")
            image.paste(slip,(j*72,0))
        d=ImageDraw.Draw(image);font=ImageFont.truetype(font_file,46)
        for j,col in enumerate(reversed(entries)):
            for k,glyph in enumerate(col):
                d.text((j*72+36,91+k*61),glyph,font=font,anchor="mm",fill="#39291e")
        image.save(ENV/("daze_"+name+".jpg"),quality=96)

def timber(m,begin,end,width,depth,material=ELM):
    """A lengthwise-hewn timber with worn arrises and slightly uneven thickness."""
    begin,end=np.asarray(begin,float),np.asarray(end,float)
    axis=normalized(end-begin)
    across=normalized(np.cross([0.,1.,0.] if abs(axis[1])<.92 else [0.,0.,1.],axis))
    up=np.cross(axis,across)
    corners=np.array([[-.43,-.5],[.43,-.5],[.5,-.40],[.5,.40],[.43,.5],[-.43,.5],[-.5,.40],[-.5,-.40],[-.43,-.5]])
    length=np.linalg.norm(end-begin)
    t=np.linspace(0,1,9)[:,None,None]
    profile=corners[:,0,None]*width*across+corners[:,1,None]*depth*up
    points=begin+t*(end-begin)+(1+.018*np.sin(t*8.4+np.arange(9)[None,:,None]))*profile
    m.grid(material,points,uv(t[:,:,0]*length*.94,np.linspace(0,.93,9)))
    m.face(material,points[0,:-1],-axis);m.face(material,points[-1,:-1],axis)

def cart():
    m=Geometry()
    for x in [-.37,.37]:
        timber(m,[x,.54,-.78],[x,.57,.79],.13,.145)
        timber(m,[x,.585,.53],[x+.08*np.sign(x),.47,2.24],.089,.103)
        for z in [.69,.73,.77,.81]:
            a=np.linspace(0,TAU,27)
            m.tube(TWINE,np.stack([x+.06*np.cos(a),.569+.072*np.sin(a),0*a+z],-1),.009,6)
    for z in [-.64,-.27,.05,.37,.68]:
        timber(m,[-.465,.62,z],[.465,.62,z],.086,.108)
    for i in range(7):
        x=(i-3)*.131
        timber(m,[x,.71,-.75],[x,.715,.72],.128,.039)
    for side in [-1,1]:
        for h in range(4):
            y=.75+h*.109;x=side*(.465+h*.021)
            timber(m,[x,y,-.783],[x,y+.009,.72],.053,.10)
            z=side*(.748+h*.012)
            timber(m,[-(.46+h*.022),y,z],[(.46+h*.022),y+.004,z],.052,.101)
        for z in [-.735,-.10,.68]:
            timber(m,[side*.48,.61,z],[side*.562,1.16,z],.070,.075)
            for y in [.76,1.066]:
                r=.020;x=side*(.52+.12*(y-.75))
                m.tube(IRON,[[x,y,z],[x+side*.021,y,z]],r,10)
        for x in [-.34,.34]:
            timber(m,[x,.66,side*.762],[x,1.15,side*.822],.066,.066)
    m.tube(ELM,[[-.70,.464,-.10],[.70,.464,-.10]],.068,18)
    for x in [-.41,.41]:
        m.box(ELM,[x,.512,-.10],[.14,.168,.225],.017)
    # A removable prop takes the shaft load when the clerk parks the laden cart.
    timber(m,[.35,.02,1.20],[.39,.54,1.14],.065,.066)
    return m

def wheel():
    m=Geometry();a=np.linspace(0,TAU,89)
    for material,profile in [(ELM,[(-.05,.370),(-.06,.398),(-.054,.449),(.054,.449),(.06,.399),(.05,.370),(-.05,.370)]),
                             (IRON,[(-.055,.444),(-.056,.459),(-.043,.466),(.043,.466),(.056,.459),(.055,.444)])]:
        x,r=np.array(profile).T
        points=np.stack(np.broadcast_arrays(x[:,None],r[:,None]*np.sin(a),r[:,None]*np.cos(a)),axis=-1)
        m.grid(material,points,uv(a*1.5,np.linspace(0,1,len(x))[:,None]))
    for j in range(8):
        angle=j*TAU/8;ray=np.array([0.,np.sin(angle),np.cos(angle)])
        timber(m,.081*ray,.408*ray,.055,.048)
        m.tube(IRON,[ray*.465,ray*.472],.015,9)
    for side in [-1,1]:
        m.tube(ELM,[[0,0,0],[side*.096,0,0]], [.11,.09],22)
        m.face(ELM,np.stack([a*0+side*.096,.09*np.sin(a),.09*np.cos(a)],-1),[side,0,0])
        m.tube(IRON,[[side*.078,0,0],[side*.124,0,0]],.049,14)
        m.face(IRON,np.stack([a*0+side*.124,.049*np.sin(a),.049*np.cos(a)],-1),[side,0,0])
    return m

def sack(opened):
    m=Geometry();rng=np.random.default_rng(873+opened);a,t=np.meshgrid(np.linspace(0,TAU,65),np.linspace(0,1,29))
    u=[0,.07,.19,.40,.65,.80,.89,.95,1.]
    rad=np.interp(t,u,[.17,.23,.244,.232,.198,.184,.159,.169,.158] if opened else [.17,.23,.245,.229,.183,.135,.06,.048,.084])
    folds=(.042+.068*t**3)*np.sin(11*a+2*t)+.035*np.sin(5*a-5*t)
    y=.52*t+(.010 if opened else .025)*t**5*np.cos(7*a)
    x=rad*(1+folds)*np.cos(a)+.028*t*t;z=.87*rad*(1+folds)*np.sin(a)
    skin=np.stack([x,y,z],-1)
    m.grid(HEMP,skin,uv(a/TAU*4,t*2),reverse=True)
    rim=skin[-1]
    if opened:
        m.tube(HEMP,rim,.018,8)
        center=np.mean(rim,axis=0);center[1]=.508
        inner=center+(rim-center)*[.92,.40,.92];inner[:,1]-=.03
        m.grid(HEMP,np.stack([rim,inner]),uv(a[0]/TAU,np.array([[0.],[.15]])))
        m.face(MILLET,inner,[0,1,0])
        for i in range(275):
            angle=rng.uniform(0,TAU);radius=np.sqrt(rng.random())*.143
            pos=center+[radius*np.cos(angle),.020*(1-(radius/.143)**2)-.019,.82*radius*np.sin(angle)]
            # Small grains are individually visible in the open sack at the inspection camera.
            ray=np.array([np.sin(angle),0,np.cos(angle)])
            side=np.array([ray[2],0,-ray[0]])
            w=rng.uniform(.0035,.0057);h=w*.73
            rim=np.array([pos+ray*w*1.3,pos+side*w,pos-ray*w*1.3,pos-side*w])
            for k in range(4):m.face(MILLET,[rim[k],rim[(k+1)%4],pos+[0,h,0]],[0,1,0],tint=rng.uniform(.70,1.))
    else:
        a=np.linspace(0,2.3*TAU,70)
        m.tube(TWINE,np.stack([.026+.066*np.cos(a),.472+.018*a/a[-1],.055*np.sin(a)],-1),.010,8)
        m.tube(TWINE,curve([[.061,.48,.037],[.095,.52,.074],[.131,.505,.057],[.080,.482,.041],[.123,.446,.068],[.139,.392,.079]],np.linspace(0,1,35)),.010,8)
    return m

def register(tied,cover=TITLE):
    m=Geometry();count=4 if tied else 14;width=.034;length=.386
    if tied:m.box(BAMBOO,[0,.033,0],[count*width,.066,length],.007)
    for i in range(count):
        x=(i-(count-1)/2)*width;y=.075 if tied else .014+.005*np.cos(i*.57)
        m.box(BAMBOO,[x,y,0],[width-.0015,.013,length],.0025)
        faces=np.array([[[x-width*.46,y+.007,-length*.49],[x+width*.46,y+.007,-length*.49]],
                        [[x-width*.46,y+.007,length*.49],[x+width*.46,y+.007,length*.49]]])
        m.grid(cover if tied else INSCRIBED,faces,uv(np.array([i/count,(i+1)/count]),np.array([[0.],[1.]])),reverse=True)
    for z in [-.145,.146]:
        x=np.linspace(-count*width*.51,count*width*.51,44)
        y=.084+0*x if tied else .023+.005*np.cos((x/width+(count-1)/2)*.57)
        m.tube(TWINE,np.stack([x,y+.001*np.sin(x/width*TAU),z+0*x],-1),.003,7)
        if tied:
            for side in [-1,1]:m.tube(TWINE,[[side*count*width*.51,.084,z],[side*count*width*.51,.002,z]],.004,7)
    return m

def canopy(m,cx,cz,width,depth,height):
    rng=np.random.default_rng(502)
    for j in range(2):
        sign=1 if j==0 else -1
        x,t=np.meshgrid(np.linspace(-.5,.5,29),np.linspace(0,1,13))
        z=cz+sign*depth*.5*t
        y=height+.78*(1-t)-.047*np.sin(t*np.pi)+.044*np.cos(x*17)*t
        top=np.stack([cx+width*x,y,z],-1)
        m.grid(THATCH,top,uv(x*3.6,t*2.4),reverse=j==0)
        edge=top[-1]
        m.grid(THATCH,np.stack([edge,edge-[0,.12,0]]),uv(x[0]*3.6,np.array([[.1],[.4]])))
        for i in range(int(width*54)):
            xx=cx+rng.uniform(-.5,.5)*width
            zz=cz+sign*(depth*.5+rng.uniform(-.018,.13))
            yy=height-.02+.044*np.cos((xx-cx)/width*17)
            m.tube(THATCH,[[xx-.012,yy+.02,zz-sign*.17],[xx,yy-.03,zz],[xx+.019,yy-rng.uniform(.095,.21),zz+sign*.058]],[.009,.009,.003],5)
    for x in np.linspace(cx-width*.46,cx+width*.46,7):
        for sign in [-1,1]:
            timber(m,[x,height+.66,cz],[x,height-.17,cz+sign*depth*.48],.076,.104)
    timber(m,[cx-width*.48,height+.61,cz],[cx+width*.48,height+.61,cz],.12,.15)

def stall():
    m=Geometry()
    for x in [.04,2.66]:
        for z in [-1.25,.87]:
            timber(m,[x-.036,0,z],[x+.025,2.69,z+.026],.116,.131)
            for side in [-1,1]:
                timber(m,[x,2.16,z],[x+side*.37,2.61,z],.068,.093)
    for z in [-1.25,.87]:timber(m,[-.20,2.61,z],[2.88,2.61,z],.15,.14)
    canopy(m,1.33,-.20,3.60,2.83,2.73)
    for i in range(5):
        z=-.39+i*.174
        timber(m,[.18,.882,z],[2.50,.887,z],.17,.067)
    for x in [.32,2.35]:
        for z in [-.35,.27]:timber(m,[x-.028,.014,z],[x,.85,z],.094,.091)
        timber(m,[x,.40,-.44],[x,.40,.36],.057,.071)
    for z in [-.34,.25]:timber(m,[.33,.74,z],[2.34,.74,z],.069,.126)
    # A waist-low bench receives the public copy outside the roof.
    for z in [-.23,.05]:
        timber(m,[1.58,.45,1.13+z],[2.54,.45,1.13+z],.261,.06)
    for x in [1.68,2.43]:
        for z in [.95,1.21]:timber(m,[x,.02,z],[x,.44,z],.068,.064)
    # Brush stand and water pot beside the open ledger.
    m.lathe(INK,2.24,-.17,[(.057,.919),(.085,.935),(.090,1.003),(.053,1.047),(.054,1.060)],21)
    for i in range(5):
        root=np.array([2.23+.017*np.cos(i),1.02,-.17+.017*np.sin(i)])
        tip=root+[.044*np.cos(2*i),.24+.029*np.sin(i),.048*np.sin(2*i)]
        m.tube(BAMBOO,[root,tip],.007,7)
    for z in [-.07,.28]:m.box(IRON,[.71,.94,z],[.029,.029,.23],.008)
    # A cylindrical lantern hangs from a real lintel.
    x,z=2.15,.62
    m.tube(TWINE,[[x,2.89,z],[x,2.49,z]],.01,7)
    profile=[(.085,2.17),(.136,2.205),(.151,2.296),(.140,2.419),(.093,2.461)]
    m.lathe(LAMP,x,z,profile,32)
    for r,y in [profile[0],profile[-1]]:m.lathe(IRON,x,z,[(r+.02,y-.015),(r+.02,y+.015)],22)
    for a in np.arange(8)*TAU/8:m.tube(ELM,[[x+r*np.cos(a),y,z+r*np.sin(a)] for r,y in profile],.005,5)
    return m

def cottage():
    m=Geometry()
    m.box(PLASTER,[0,1.04,0],[3.4,2.06,2.38],.095)
    for x in [-1.61,-.59,.58,1.61]:
        timber(m,[x,.01,1.24],[x+.026,2.16,1.24],.10,.105)
    m.box(ELM,[.33,.87,1.232],[.86,1.73,.067],.014)
    for x in [-1.14,1.24]:
        m.box(ELM,[x,1.12,1.25],[.67,.67,.051],.012)
        for j in range(5):m.box(BAMBOO,[x+(j-2)*.127,1.12,1.28],[.031,.66,.033],.004)
    # Split purlins, infill and damp sill boards describe a timber gable under the roof.
    for side in [-1,1]:
        x=side*1.67
        m.face(PLASTER,[[x,2.04,-1.17],[x,2.04,1.17],[x,2.86,0]],[side,0,0],tint=.50)
        for z in [-1.11,-.66,0,.62,1.12]:
            timber(m,[x+side*.026,.01,z],[x+side*.024,2.78-.62*abs(z),z+.014],.082,.093)
        for z in [-.84,.81]:
            timber(m,[x+side*.038,2.05,z],[x+side*.04,2.77,.02],.055,.064)
        for j in range(5):
            m.box(ELM,[x+side*.044,.084+j*.143,0],[.034,.127,2.30],.007,tint=.56+.04*(j%2))
    canopy(m,0,0,3.96,2.97,2.16)
    for material,value in [(PLASTER,[.43,.42,.39]),(THATCH,[.56,.58,.55]),(BAMBOO,[.61,.60,.52])]:
        for _,_,_,colors,_ in m.parts[material]:colors*=value
    return m

def yard():
    m=Geometry();rng=np.random.default_rng(807)
    x,z=np.meshgrid(np.linspace(-12,12,97),np.linspace(-19,14,119))
    y=.016*np.sin(x*1.72+z*.63)+.012*np.cos(z*2.24-x*.78)
    for xx in [-1.98,-.82]:y-=.034*np.exp(-((x-xx-.12*np.sin(z*.53))/.089)**2)
    # The cart and the table are set over the compacted, level part of the forecourt.
    y*=np.clip((abs(x+.03)+abs(z)-2.5)*.60,0,1)
    m.grid(MUD,np.stack([x,y-.016,z],-1),uv(x*.65,z*.65),reverse=True)
    for i in range(152):
        xx,zz=rng.uniform(-7.8,6.7),rng.uniform(-10.,5.6)
        if abs(xx)<2.8 and abs(zz)<1.35:continue
        size=rng.uniform(.026,.14)
        ellipsoid(m,STONE,[xx,-.019,zz],[size*1.24,size*.42,size*.84],10)
    # Muddy ruts collect loose chaff and broken reeds, with denser litter toward the yard edges.
    for i in range(415):
        xx,zz=rng.uniform(-7.8,7.1),rng.uniform(-8.4,6.3)
        if 0<xx<2.55 and -.55<zz<.51:continue
        size=rng.uniform(.031,.153);angle=rng.uniform(0,TAU)
        pos=np.array([xx,.007+.014*np.sin(xx*1.72+zz*.63),zz])
        ray=size*np.array([np.cos(angle),.03,np.sin(angle)])
        side=.0051*np.array([-ray[2]/size,0,ray[0]/size])
        m.face(THATCH,[pos-side,pos+side,pos+ray+side*.34,pos+ray-side*.4],[0,1,0])
    # Wattle panels and split stakes close the field behind the shelter.
    for x,z,span in [(4.6,2.4,3.1),(5.5,-2.9,2.4),(-4.8,-1.8,1.8),(-5.8,3.3,2.6)]:
        for j in range(7):
            zz=z+span*(j/6-.5)
            m.tube(ELM,[[x,.006,zz],[x+.056*np.sin(j),.85+.12*np.cos(j),zz+.04]],[.035,.024],8)
        for j in range(8):
            q=np.linspace(-.52,.52,37)
            m.tube(THATCH,np.stack([x+.06*np.sin(q*TAU*6+.5*(j%2)),.11+.085*j+.025*np.cos(q*6),z+span*q],-1),.016,6)
    a,v=np.meshgrid(np.linspace(0,TAU,181),np.linspace(0,1,12))
    radius=10.+32.*v
    rise=np.maximum(0.,v-.28)**1.6*(4.1+1.7*np.sin(4*a)+1.25*np.cos(7*a))
    ground=np.stack([radius*np.cos(a),-.25+rise,radius*np.sin(a)],-1)
    m.grid(MUD,ground,uv(ground[:,:,0]*.45,ground[:,:,2]*.45))
    return m

if __name__=="__main__":
    textures()
    for name,geometry in [("seed_cart",cart()),("cart_wheel",wheel()),("seed_sack",sack(False)),("open_millet",sack(True)),("household_slips",register(False)),("bound_report",register(True)),("sealed_roll",register(True,SEALED)),("stall",stall()),("cottage",cottage()),("yard",yard())]:
        export_mesh(MODELS/("daze_"+name+".glb"),geometry,MATS,metallic={IRON:.53})
