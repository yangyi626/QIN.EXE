"""Author the Qin adjudication chamber and its evidence in metres. NumPy and Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from gltf_mesh import Geometry, export_mesh

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
ENV=MODELS/"environment"
TAU=2*np.pi
STONE,FLOOR,PILLAR,BRASS,EDGE,WOOD,LACQUER,BAMBOO,INK,CORE="Hewn blocks","Flagstone","Polished column","Cast bronze","Worn rims","Elm grain","Black lacquer","Bamboo","Inscribed slips","Luminous charge"
MATERIALS={
 STONE:([.48,.57,.65],"environment/core_basalt.jpg",.88,None),
 FLOOR:([.62,.69,.74],"environment/core_paving.jpg",.83,None),
 PILLAR:([.69,.77,.81],"environment/core_basalt.jpg",.48,None),
 BRASS:([.67,.50,.30],"environment/core_bronze.jpg",.47,None),
 EDGE:([.85,.65,.36],"environment/core_bronze.jpg",.36,None),
 WOOD:([.59,.49,.39],"environment/yumen_trestle_elm.jpg",.80,None),
 LACQUER:([.145,.14,.15],"environment/roman_oiled_oak.jpg",.37,None),
 BAMBOO:([.82,.67,.42],"environment/yumen_dressed_elm.jpg",.71,None),
 INK:([.98,.91,.79],"environment/core_register.jpg",.74,None),
 CORE:([.28,.79,.52],None,.49,None),
}


def textures():
    ref=Image.open(ROOT/"docs/art/core-return.jpg").convert("RGB")
    # Keep individual blocks and joints in the mesh. Samples carry only surface detail.
    for file,box,lo,hi in [("core_basalt",(593,75,704,111),"#384148","#555f64"),
            ("core_paving",(1020,796,1138,857),"#3d454a","#555e63"),
            ("core_bronze",(944,521,959,542),"#716151","#baaa89")]:
        swatch=ref.crop(box).resize((180,180),Image.Resampling.LANCZOS)
        if file in ("core_paving","core_basalt"):
            grain=Image.open(ENV/("xianyang_slate.jpg" if file=="core_paving" else "harbor_basalt.jpg")).convert("L").resize(swatch.size)
            swatch=Image.blend(grain,swatch.convert("L"),.12)
        swatch=ImageOps.colorize(ImageOps.autocontrast(swatch.convert("L"),cutoff=2),lo,hi)
        tile=Image.new("RGB",(360,360));tile.paste(swatch);tile.paste(ImageOps.mirror(swatch),(180,0))
        tile.paste(ImageOps.flip(tile.crop((0,0,360,180))),(0,180))
        tile.save(ENV/(file+".jpg"),quality=94)
    rng=np.random.default_rng(2076)
    row_height=600
    y,x=np.indices((row_height*3,1024))
    fibre=4*np.sin(x*.46+.24*np.sin(y*.019))+rng.normal(0,2.5,x.shape)
    pigment=np.array([177,145,95])+fibre[:,:,None]
    atlas=Image.fromarray(np.uint8(np.clip(pigment,0,255)));d=ImageDraw.Draw(atlas)
    font=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),25)
    # Rows map to separate evidence objects, leaving the bamboo joints to real geometry.
    records=[["制書","軍令授權","先定其事","地方調度","再定其期","資財分配","具名為憑","通行談判","奉令而行","限期覆核","逾期再議","逐次登記","待人具名","可隨時撤回"],
             ["會簽","覆核與撤權","承辦具名","分段覆核","限事而行","保留原件","不得代簽","有疑申訴","具名為憑","逐項記錄","執行有據","覆議有期","撤回有門","令出有人"],
             ["封存","南極時標","二〇七六","封存原件","異時同證","共同比對","獨立保管","按期驗封","比對留痕","轉交具名","核其先後","書其本末","守望後人","見證留名"]]
    for row,labels in enumerate(records):
        for j,line in enumerate(labels):
            stave=28-2*j
            x=(stave+.5)*1024/31
            for k,char in enumerate(line):
                d.text((x,76+row*row_height+40*k),char,font=font,fill="#34281f",anchor="mt")
            foot=row*row_height+461
            d.line((x-5,foot,x+5,foot),fill="#75634b",width=2)
            for tally in range(1+j%3):
                d.line((x-5+tally*5,foot+9,x-5+tally*5,foot+20),fill="#665541",width=2)
    atlas.save(ENV/"core_register.jpg",quality=95)


def box(m,mat,x,y,z,w,h,d,cut=.012,tint=1.):
    m.box(mat,(x,y,z),(w,h,d),cut,tint)


def ring(m,mat,center,radius,thick,segments=59):
    a=np.linspace(0,TAU,segments)
    m.tube(mat,np.stack([center[0]+radius*np.sin(a),np.full_like(a,center[1]),center[2]+radius*np.cos(a)],-1),thick,7)


def turned(m, mat, x, z, height_radius, sides, repeats=1.):
    m.lathe(mat,x,z,[(radius,height) for height,radius in height_radius],sides,repeats)


def architecture():
    m=Geometry();rng=np.random.default_rng(486)
    for row in range(16):
        z=-7.35+.82*row;left=-5.0
        while left<4.999:
            width=min(rng.uniform(1.02,1.79),5.-left)
            if width>.015:box(m,FLOOR,left+width/2,-.062+rng.uniform(-.005,.004),z,width-.012,.12,.81,.014,rng.uniform(.79,1.02))
            left+=width
    # Staggered masonry, with the archive alcove recessed into the east wall.
    for side in [-1,1]:
        for row in range(11):
            y=.26+row*.52;start=-7.8
            while start<5.44:
                w=min(rng.uniform(.82,1.58),5.45-start)
                if w<.025:break
                z=start+w/2
                recess=side==1 and -2.5<z<1.25 and row in range(1,5)
                box(m,STONE,side*(5.05+(.43 if recess else 0)+rng.uniform(-.017,.018)),y,z,.49,.513,w-.009,.014,rng.uniform(.74,1.02))
                start+=w
    for end in [-7.58,5.42]:
        for row in range(11):
            start=-5.16
            while start<5.15:
                w=min(rng.uniform(.94,1.64),5.16-start)
                if w<.025:break
                box(m,STONE,start+w/2,.26+row*.52,end,w-.012,.513,.46,.014,rng.uniform(.72,1.))
                start+=w
    box(m,STONE,0,5.83,-1.,10.45,.37,13.25,.03)
    for z in [-5.7,-1.7,2.65]:
        box(m,PILLAR,0,5.21,z,10.02,.47,.55,.035)
        for x in [-3.53,3.53]:
            profile=[(.006,.35),(.078,.39),(.155,.385),(.19,.342),(.28,.323),(.34,.319),(.38,.30),
                     (1.02,.274),(2.36,.263),(3.86,.267),(4.77,.29),(4.84,.34),(4.92,.376),(5.0,.379)]
            turned(m,PILLAR,x,z,profile,48,3.)
            for y,r in [(.17,.351),(.30,.323),(.40,.295),(4.83,.341)]:ring(m,STONE,(x,y,z),r,.009,49)
    turned(m,PILLAR,-.91,-4.40,profile,48,3.)
    # Entrance behind the sovereign, including a sill, paired leaves and bronze bosses.
    for i in range(3):box(m,FLOOR,0,.065+i*.12,4.05+i*.36,3.75-i*.14,.13,.42,.02)
    for x in [-1.52,1.52]:box(m,PILLAR,x,1.93,5.08,.42,3.58,.65,.03)
    box(m,PILLAR,0,3.65,5.03,3.69,.49,.76,.044)
    for side in [-1,1]:
        for j in range(7):box(m,WOOD,side*(.105+.186*j),1.93,4.99,.181,2.99,.15,.006,.79+.024*j)
        for y in [.55,1.77,3.30]:box(m,BRASS,side*.65,y,4.89,1.29,.082,.045,.006)
        for x in [.05,1.27]:box(m,BRASS,side*x,1.92,4.89,.073,2.8,.045)
        for j in range(7):
            for y in [.55,1.77,3.30]:box(m,EDGE,side*(.09+j*.18),y,4.86,.026,.026,.018,.009)
        a=np.linspace(0,TAU,28);m.tube(BRASS,np.stack([side*.21+.077*np.cos(a),1.82+.084*np.sin(a),np.full_like(a,4.81)],-1),.012,7)
    # Raised empty dais at the opposite end gives the over-shoulder shot its depth.
    for i in range(3):box(m,FLOOR,.44,.071+i*.14,-6.35-i*.35,4.65-i*.15,.141,1.52-i*.25,.016)
    return m


def table(m,x,z,w,d,top):
    box(m,LACQUER,x,top-.047,z,w,.094,d,.018)
    for side in [-1,1]:
        box(m,EDGE,x,top-.072,z+side*(d/2-.004),w-.024,.009,.01,.003)
        box(m,LACQUER,x,top-.141,z+side*(d/2-.075),w-.11,.135,.076)
        for end in [-1,1]:
            xx=x+end*(w/2-.092);zz=z+side*(d/2-.089)
            box(m,LACQUER,xx,(top-.15)/2,zz,.102,top-.09,.104)
            box(m,BRASS,xx,.051,zz,.111,.085,.112)
            # Stepped cloud-pattern corner brackets inlaid in the apron.
            path=[[xx,top-.19,zz+side*.046],[xx+end*.029,top-.19,zz+side*.046],
                  [xx+end*.029,top-.121,zz+side*.046],[xx-end*.14,top-.121,zz+side*.046]]
            m.tube(EDGE,path,.0048,5)


def scroll(m,x,y,z,w,d,row):
    # Each stave has a rounded writing face and a matching piece of the inscription.
    n=31;step=w/n
    for i in range(n):
        xx=x-w/2+step*(i+.5);r=step*.47
        bottom=y+.007+.002*np.cos(i*.92)
        # One closed stave with a single crowned writing face. No overlapping top caps.
        along=np.array([-.48,-.37,0,.37,.48])*step
        ridge=np.array([.0036,.0078,.0081,.0078,.0036])
        top=np.zeros((2,5,3));top[:,:,0]=xx+along;top[:,:,1]=bottom+ridge
        top[:,:,2]=z+np.array([[-d/2],[d/2]])
        uv=np.zeros((2,5,2));uv[:,:,0]=(i+.5+along/step)/n
        uv[:,:,1]=(row+np.array([[.015],[.965]]))/3
        m.grid(INK,top,uv,reverse=True)
        base=top[:,[0,-1]].copy();base[:,:,1]=bottom-.007
        m.face(BAMBOO,[*base[0],*base[1,::-1]],[0,-1,0])
        for index,outward in [(0,-1),(-1,1)]:
            m.face(BAMBOO,[*top[index],base[index,1],base[index,0]],[0,0,outward])
            m.face(BAMBOO,[top[0,index],top[1,index],base[1,index],base[0,index]],[outward,0,0])
    for side in [-1,1]:
        zz=z+side*d*.31
        m.tube(LACE,[ (x-w*.51,y+.014,zz),(x,y+.018,zz),(x+w*.51,y+.014,zz)],.0023,5)
        # Many rolled edges are visible around the wooden spindle.
        xx=x+side*(w*.5+.026);axis=np.linspace(z-d*.52,z+d*.52,13)
        m.tube(BAMBOO,np.stack([np.full_like(axis,xx),np.full_like(axis,y+.037),axis],-1),.037,25)
        for ang in np.arange(13)*TAU/13:
            m.tube(EDGE,[(xx+np.cos(ang)*.037,y+.037+.037*np.sin(ang),axis[0]),(xx+np.cos(ang)*.037,y+.037+.037*np.sin(ang),axis[-1])],.00075,4)


LACE="Silken thread"
MATERIALS[LACE]=([.17,.13,.105],"environment/grain_canvas.jpg",.91,None)


def fittings():
    m=Geometry();table(m,0,0,1.55,.96,.805)
    scroll(m,.145,.805,.045,.48,.289,0)
    box(m,BRASS,-.40,.862,.073,.191,.105,.171)
    box(m,EDGE,-.40,.923,.073,.18,.023,.156)
    # Throne, away from the desk edge; open underside is visible from the reverse station.
    box(m,LACQUER,-.34,.565,.77,.64,.10,.58)
    for x in [-.61,-.07]:
        box(m,LACQUER,x,.296,.77,.08,.56,.53)
        box(m,BRASS,x,.074,.77,.092,.082,.54)
        box(m,LACQUER,x,.73,.77,.068,.27,.45)
    box(m,LACQUER,-.34,.805,1.04,.64,.50,.076,.024)
    for x in [-.632,-.048]:box(m,EDGE,x,.81,.994,.009,.42,.014,.004)
    box(m,BRASS,-.34,1.046,.992,.61,.012,.016)
    table(m,-2.48,-2.80,1.80,.74,.775);scroll(m,-2.43,.775,-2.71,.50,.275,1)
    for j in range(3):
        xx=-3.08+j*.60
        box(m,BRASS,xx,.82,-3.01,.09,.075,.081);box(m,EDGE,xx,.87,-3.01,.046,.031,.037)
    table(m,3.59,-.55,1.82,.72,.75)
    box(m,WOOD,3.59,.791,-.55,.72,.082,.41)
    for side in [-1,1]:
        box(m,WOOD,3.59+side*.34,.885,-.55,.042,.17,.41)
        box(m,BRASS,3.59,.89,-.55+side*.197,.72,.18,.025)
        for end in [-1,1]:box(m,EDGE,3.59+side*.254,.87,-.55+end*.213,.029,.20,.011)
    table(m,-1.28,-5.53,1.74,.85,.91)
    # A high-backed seat behind Meng, plus three docket tables along the eastern aisle.
    table(m,-2.50,-3.29,.56,.44,.52)
    for x in [-2.75,-2.25]:
        box(m,LACQUER,x,.86,-3.50,.045,.81,.048)
    box(m,WOOD,-2.50,1.18,-3.50,.52,.081,.052)
    for j in range(6):box(m,LACQUER,-2.69+j*.076,.864,-3.50,.034,.56,.031)
    for i,z in enumerate([1.27,2.28,3.29]):
        x=2.31+.03*i
        table(m,x,z,.85,.93,.671)
        scroll(m,x-.07,.671,z+.075,.28,.187,1)
        box(m,LACQUER,x+.18,.722,z-.21,.13,.10,.15)
        box(m,BRASS,x+.18,.775,z-.21,.136,.013,.158)
        table(m,x+.62,z,.39,.45,.38)
        for end in [-1,1]:box(m,LACQUER,x+.806,.65,z+end*.18,.033,.58,.041)
        for h in [.68,.905]:box(m,WOOD,x+.806,h,z,.044,.055,.40)
    # Cast fire bowls on tripod feet, set away from the playable route.
    for x,z in LAMPS:
        turned(m,BRASS,x,z,[(.01,.21),(.065,.225),(.10,.13),(.16,.095),(.73,.052),(.79,.107),(.825,.099),
                           (.86,.155),(.94,.256),(1.025,.284),(1.05,.271),(1.012,.247),(.95,.191)],40)
        for j in range(9):
            a=j*TAU/9;rr=.078+(j%2)*.045
            box(m,LACQUER,x+rr*np.sin(a),1.013+(j%3)*.008,z+rr*np.cos(a),.065,.043,.059,.019,.72)
    return m


LAMPS=[(-1.77,-4.81),(-4.40,-3.96),(4.23,-3.92),(-2.52,4.62),(2.49,4.62)]
def oil_flames():
    m=Geometry()
    for j in range(8):
        rr=0. if j==0 else .097
        phase=j*TAU/7
        x=rr*np.cos(phase);z=rr*np.sin(phase)
        height=.217 if j==0 else .105+.057*(.5+.5*np.sin(j*5.1))
        a=np.linspace(0,TAU,17)[None,:];t=np.linspace(0,1,12)[:,None]
        radius=(.031 if j==0 else .023)*np.maximum(.010,np.sin(np.pi*(.11+.89*t))**.83)*(1-.54*t)
        xx=x+radius*np.cos(a)+.019*np.sin(3.5*t+phase)*t
        zz=z+radius*np.sin(a)+.015*np.cos(5*t+phase)*t
        m.grid(CORE,np.stack((xx,.021+height*t+0*a,zz),-1),np.stack(np.broadcast_arrays(a/TAU,t),-1),.3+.08*j)
    return m


def instrument():
    m=Geometry()
    turned(m,BRASS,0,0,[(.0,.194),(.05,.205),(.10,.205),(.131,.181),(.30,.169),(.68,.146),(.704,.168),
            (.74,.170),(.765,.157),(.79,.177),(.841,.176),(.863,.144),(.907,.142),(.922,.133)],72)
    for y,r in [(.106,.20),(.16,.178),(.697,.169),(.773,.164),(.865,.145),(.912,.142)]:ring(m,EDGE,(0,y,0),r,.0058)
    for j in range(5):
        a=j*TAU/5+.35;x=.129*np.sin(a);z=.129*np.cos(a)
        box(m,BRASS,x,1.163,z,.019,.519,.020,.005)
        for y in [.93,1.399]:box(m,EDGE,x,y,z,.026,.028,.026,.005)
    turned(m,BRASS,0,0,[(1.404,.136),(1.417,.144),(1.46,.145),(1.473,.155),(1.503,.159),(1.524,.153),(1.539,.124),(1.547,.002)],72)
    for y,r in [(1.41,.139),(1.474,.156),(1.51,.158)]:ring(m,EDGE,(0,y,0),r,.0045)
    # Engraved returns follow the bronze collar all round the tube.
    for j in range(32):
        t=j*TAU/32
        poly=[]
        for dt,y in [(0,.807),(.032,.807),(.032,.828),(.107,.828),(.107,.813),(.074,.813)]:
            poly.append((.178*np.sin(t+dt),y,.178*np.cos(t+dt)))
        m.tube(EDGE,poly,.0016,5)
    return m


def switchbed():
    m=Geometry()
    box(m,WOOD,0,-.028,0,1.50,.054,.736,.021)
    box(m,LACQUER,0,-.005,0,1.455,.014,.695,.014)
    for side in [-1,1]:
        box(m,BRASS,0,.002,side*.351,1.47,.012,.011,.004)
        box(m,BRASS,side*.73,.002,0,.012,.012,.698,.004)
        for end in [-1,1]:
            x,z=side*.684,end*.306
            box(m,EDGE,x,.006,z+end*.023,.071,.009,.014,.003)
            box(m,EDGE,x+side*.029,.006,z,.013,.009,.058,.003)
    return m


def lid():
    m=Geometry()
    box(m,WOOD,0,.021,.195,.716,.05,.396,.014)
    for x in [-.263,.263]:box(m,BRASS,x,.049,.195,.036,.012,.388,.003)
    for z in [.015,.376]:box(m,BRASS,0,.051,z,.70,.016,.021,.003)
    box(m,EDGE,0,.028,.398,.063,.062,.010,.003)
    return m


if __name__=="__main__":
    textures()
    for name,build in [("council_oil_flames",oil_flames),("core_chamber",architecture),("core_furnishings",fittings),("core_memory_column",instrument),("core_archive_lid",lid),("core_switchbed",switchbed)]:
        export_mesh(MODELS/(name+".glb"),build(),MATERIALS,metallic={BRASS:.43,EDGE:.45})
    original=Geometry();scroll(original,0,0,0,.41,.22,2)
    export_mesh(MODELS/"core_original.glb",original,MATERIALS)
