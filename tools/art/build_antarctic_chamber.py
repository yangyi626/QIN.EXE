"""The Antarctic archive. Model coordinates are metres; the porthole opens to the west."""
from pathlib import Path
from itertools import combinations
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from gltf_mesh import Geometry,export_mesh,normalized
from build_paradox_court import box,turned
from build_council_witnesses import uv,MATS as CLOTH,BELT
ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models";ENV=MODELS/"environment"
TAU=2*np.pi
SHELL,RIB,SEAL,FROST,ICE,FLOOR,JADE,STONE,WOOD,BRASS,TEXT,PAPER="Cabin plates","Bronze ribs","Rubber seal","Accreted rime","Fractured ice","Tread plate","Memory conduit","Stone plinth","Oiled case","Worn brass","Time stamp","Bamboo"
MATS={
 SHELL:([.88,.87,.84],"environment/antarctic_shell.jpg",.61,"environment/antarctic_grain_n.jpg"),
 RIB:([.79,.70,.59],"environment/antarctic_rib.jpg",.52,"environment/antarctic_grain_n.jpg"),
 SEAL:([.07,.073,.071],"environment/grain_canvas.jpg",.89,None),
 FROST:([.84,.91,.98],"environment/antarctic_rime.jpg",.88,None),
 ICE:([.87,.96,1.],"environment/antarctic_ice.jpg",.55,"environment/antarctic_grain_n.jpg"),
 FLOOR:([.69,.73,.76],"environment/antarctic_rib.jpg",.54,None),
 JADE:([.50,.88,.72],None,.42,None),
 STONE:([.7,.72,.72],"environment/core_basalt.jpg",.81,None),
 WOOD:([.19,.19,.20],"environment/antarctic_rib.jpg",.58,None),
 BRASS:([.88,.74,.52],"environment/antarctic_shell.jpg",.45,None),
 TEXT:([1.,.94,.84],"environment/antarctic_epoch.jpg",.65,None),
 PAPER:([.81,.71,.50],"environment/yumen_dressed_elm.jpg",.81,None)
}
RIM="Frost-weathered bronze"
MATS[RIM]=([.56,.55,.53],"environment/antarctic_rim.jpg",.78,None)

def textures():
    ref=Image.open(ROOT/"docs/art/antarctic-materials.jpg").convert("RGB")
    w,h=ref.size
    for j,name in enumerate(["shell","rib"]):
        x,y=j%2*w//2,j//2*h//2
        swatch=ref.crop((x+8,y+8,x+w//2-8,y+h//2-8)).resize((384,384),Image.Resampling.LANCZOS)
        tile=Image.new("RGB",(768,768));tile.paste(swatch);tile.paste(ImageOps.mirror(swatch),(384,0))
        tile.paste(ImageOps.flip(tile.crop((0,0,768,384))),(0,384))
        if name=="shell":tile=Image.blend(tile,tile.convert("L").convert("RGB"),.40)
        tile.save(ENV/("antarctic_"+name+".jpg"),quality=93)
        if name=="shell":
            dy,dx=np.gradient(np.asarray(tile.convert("L"),float)/255)
            norm=normalized(np.stack((-dx*.45,dy*.45,np.ones_like(dx)),-1))
            Image.fromarray(np.uint8(255*(.5+.5*norm))).save(ENV/"antarctic_grain_n.jpg",quality=94)
    study=Image.open(ROOT/"docs/art/antarctic-fracture-frost.jpg").convert("RGB")
    w,h=study.size
    for col,row,name in [(0,0,"ice"),(1,0,"cleavage"),(0,1,"rime"),(1,1,"rim")]:
        x,y=col*w//2,row*h//2
        swatch=study.crop((x+3,y+3,x+w//2-3,y+h//2-3)).resize((512,512),Image.Resampling.LANCZOS)
        tile=Image.new("RGB",(1024,1024));tile.paste(swatch);tile.paste(ImageOps.mirror(swatch),(512,0))
        tile.paste(ImageOps.flip(tile.crop((0,0,1024,512))),(0,512))
        tile.save(ENV/("antarctic_"+name+".jpg"),quality=94)
    plate=Image.open(ENV/"antarctic_shell.jpg").crop((58,99,698,355))
    d=ImageDraw.Draw(plate);d.rounded_rectangle((13,13,627,243),radius=17,outline="#b9a282",width=4)
    font=ImageFont.truetype(str(ROOT/"assets/fonts/NotoSansCJKsc-Regular.otf"),161)
    d.text((321,122),"2076",font=font,anchor="mm",fill="#312b23");d.text((319,120),"2076",font=font,anchor="mm",fill="#c6b08d")
    plate.save(ENV/"antarctic_epoch.jpg",quality=95)

def barrel(x,angle,r):
    return np.stack(np.broadcast_arrays(x,1.27+r*np.cos(angle),r*np.sin(angle)),-1)

def frost_rim(m, center, rng):
    # Drifts collect inside the lower lip; the overhanging crown retains isolated fans.
    for start,end,depth in [(-2.92,-.14,.102),(.15,.93,.039),(1.04,2.64,.047),(2.78,3.06,.029)]:
        a=np.linspace(start,end,int((end-start)*94)+2)
        across=np.linspace(0,1,8)[:,None]
        taper=np.minimum(1,np.sin(np.linspace(0,np.pi,len(a))) * 8)
        teeth=.66+.18*np.sin(27*a)+.12*np.sin(52*a+.9)+.08*np.cos(116*a)
        width=depth*taper*teeth
        radius=.893-across*width
        x=.094+.046*np.sin(np.pi*across)**.72+.029*across+.005*np.sin(59*a+across*3)*np.sin(across*np.pi)
        points=np.stack(np.broadcast_arrays(x,radius*np.sin(a),radius*np.cos(a)),-1)+center
        m.grid(FROST,points,uv(a*1.3,across*.15),.86)
    # Rimed shards are rooted in the inner seal and overlap at different angles.
    for i in range(183):
        a=rng.uniform(-2.85,3.0)
        if np.sin(a)>0 and np.sin(7*a)<-.42:continue
        radial=np.array([0.,np.sin(a),np.cos(a)])
        tangent=np.array([0.,np.cos(a),-np.sin(a)])
        base=center+[.091,0,0]+radial*rng.uniform(.869,.906)
        length=rng.uniform(.013,.053)*(.72 if np.sin(a)>0 else 1.28)
        tip=base-radial*length+tangent*rng.uniform(-.021,.006)+[.008,-.009,0.]
        half=rng.uniform(.003,.012)
        ridge=base+np.array([.008,0,0])
        left,right=base-half*tangent,base+half*tangent
        m.face(FROST,[left,ridge,tip],[1,0,0],tint=.9)
        m.face(FROST,[ridge,right,tip],[1,0,0],tint=.76)

def chamber():
    m=Geometry();rng=np.random.default_rng(2076)
    # Individual cold-formed panels around the hull; leave a real cut-out for the hatch.
    spans=np.linspace(-1.31,1.72,13);angles=np.linspace(-2.48,2.48,31);radius=1.73
    for ix,(l,r) in enumerate(zip(spans,spans[1:])):
        for j,(a,b) in enumerate(zip(angles,angles[1:])):
            mid=(a+b)/2
            if -.58<(l+r)/2<.85 and mid>.97:continue
            backing=barrel(np.array([[l-.002,r+.002]]),np.linspace(a-.002,b+.002,4)[:,None],radius+.017)
            m.grid(SEAL,backing,uv(backing[:,:,0],backing[:,:,1]))
            t=np.linspace(a+.002,b-.002,6)[:,None];x=np.linspace(l+.002,r-.002,3)[None,:]
            points=barrel(x,t,radius)
            m.grid(SHELL,points,uv(x*1.8,t*2.),rng.uniform(.82,1.05))
        if ix in [0,3,7,11]:
            for lo,hi in ([(-2.48,.94)] if -.58<l<.85 else [(-2.48,2.48)]):
                t=np.linspace(lo,hi,87)
                for offset in [-.021,.021]:
                    m.tube(RIB,barrel(l+offset,t,radius-.021),.019,9)
    # End faces are annuli. Daylight and ice geometry are visible through the west opening.
    for x,aperture in [(-1.30,.92),(1.71,.001)]:
        # The ring is offset toward the archive end, returning to the barrel at its outer flange.
        base=np.array([x,1.27,0.])
        offset=np.array([.19,.41,-.54]) if x<0 else np.zeros(3)
        center=base+offset
        a=np.linspace(0,TAU,113)
        radii=np.array([aperture,1.04,1.22,1.45,1.77]) if x<0 else np.linspace(aperture,1.77,5)
        for ring_index in range(len(radii)-1):
            r=radii[ring_index:ring_index+2,None]
            blend=np.clip((1.77-r)/.73,0,1)
            points=np.stack(np.broadcast_arrays(x+blend*offset[0],base[1]+blend*offset[1]+r*np.sin(a),blend*offset[2]+r*np.cos(a)),-1)
            m.grid(RIM if x<0 else SHELL,points,uv(points[:,:,2],points[:,:,1]),.93-.035*(ring_index%2))
        if x<0:
            for protrusion,r,thick,mat in [(.003,.93,.077,RIB),(.10,.94,.042,RIB),(.113,.899,.027,SEAL),(.022,1.04,.023,RIM)]:
                m.tube(mat,center+[protrusion,0,0]+np.stack([np.zeros_like(a),r*np.sin(a),r*np.cos(a)],-1),thick,13)
            # The socket has a continuous inner reveal. Snow adheres to the lower and
            # windward faces; a blackened bronze flange closes the outside of the ring.
            lip=np.linspace(0,1,17)[:,None]
            radius=.861+.024*lip+.006*np.cos(15*a+lip*3)+.003*np.sin(43*a+lip*6)
            reveal=np.stack(np.broadcast_arrays(-.18+.288*lip,radius*np.sin(a),radius*np.cos(a)),-1)+center
            m.grid(FROST,reveal,uv(a*1.05,lip*.27),.78)
            flange_r=.91+.115*lip
            flange=np.stack(np.broadcast_arrays(.109-.039*lip,flange_r*np.sin(a),flange_r*np.cos(a)),-1)+center
            m.grid(RIM,flange,uv(a*.9,lip*.24),.82)
            for ang in np.arange(36)*TAU/36:
                bolt=center+[.095,.996*np.sin(ang),.996*np.cos(ang)]
                box(m,BRASS,*bolt,.018,.023,.023,.006)
            frost_rim(m,center,rng)
    for i in range(9):
        for j in range(7):
            box(m,FLOOR,-1.53+i*.382,-.050,-1.18+j*.382,.377,.099,.378,.009,rng.uniform(.83,.98))
    # Rounded doorway in the opposite end of the shot. The opening is backed by an ice passage.
    arc=np.linspace(np.pi,0,59)
    for z in [1.43,1.54]:
        path=np.array([[-.574,.006,z],[-.574,1.52,z],*[[.135+.709*np.cos(t),1.52+.63*np.sin(t),z] for t in arc[1:-1]],[.844,1.52,z],[.844,.006,z]])
        m.tube(RIB,path,.074,14);m.tube(SEAL,path+[0,0,-.055],.018,8)
    box(m,RIB,.135,.013,1.50,1.51,.05,.24)
    for side in [-1,1]:
        x=.135+side*.733
        box(m,SEAL,x,1.12,1.54,.083,2.24,.18)
    box(m,SHELL,-.711,2.27,1.56,.37,.63,.12)
    box(m,SHELL,.978,2.27,1.56,.30,.63,.12)
    for x in [-.88,1.14]:
        box(m,SHELL,x,1.01,1.55,.47,2.09,.18,.026)
    box(m,SHELL,.134,2.39,1.40,1.63,.53,.15,.035)
    for x in [-.68,.95]:
        for y in [.19,.53,.93,1.34,1.74]:
            box(m,BRASS,x,y,1.414,.035,.035,.027,.010)
    for j in range(30):
        a,b=np.linspace(0,np.pi,31)[j:j+2]
        x0=.135+.709*np.cos(a);x1=.135+.709*np.cos(b)
        y0=1.52+.63*np.sin(a);y1=1.52+.63*np.sin(b)
        m.face(SHELL,[[x0,y0,1.52],[x1,y1,1.52],[x1,2.51,1.52],[x0,2.51,1.52]],[0,0,-1])
    mount=casework()
    angle=-.20
    rot=np.array([[np.cos(angle),0,np.sin(angle)],[0,1,0],[-np.sin(angle),0,np.cos(angle)]])
    pivot=np.array([.40,0,-.63])
    for key,parts in mount.parts.items():
        for points,normals,tex,color,faces in parts:
            m.parts[key].append((((points-pivot)*[1.40,1.,1.])@rot.T+pivot+[0,.165,0],normalized(normals/[1.40,1.,1.])@rot.T,tex,color,faces))
    # The recessed travel tray receives the independent original on the truth route.
    tray_x,tray_z=-.89,1.18
    box(m,WOOD,tray_x,.217,tray_z,.56,.43,.37,.022)
    for side in [-1,1]:
        box(m,BELT,tray_x+side*.164,.22,tray_z-.192,.031,.40,.015)
        box(m,BRASS,tray_x+side*.164,.35,tray_z-.204,.041,.064,.016,.005)
        box(m,WOOD,tray_x+side*.268,.459,tray_z,.028,.063,.37,.006)
        box(m,WOOD,tray_x,.459,tray_z+side*.172,.55,.063,.028,.006)
    turned(m,BRASS,-.507,.001,[(.012,.073),(.026,.093),(.038,.079),(.052,.092),(.090,.134),(.099,.138),(.096,.123),(.064,.090)],45)
    # Stamp in the tread immediately between the open chest and the hatch.
    bx,bz=.145,.04
    box(m,BRASS,bx,.007,bz,.31,.016,.135,.008)
    quad=np.array([[[bx-.144,.016,bz-.059],[bx+.144,.016,bz-.059]],[[bx-.144,.016,bz+.059],[bx+.144,.016,bz+.059]]])
    m.grid(TEXT,quad,np.array([[[0.,0.],[1,0]],[[0,1],[1,1]]]),reverse=True)
    return m

def casework():
    m=Geometry()
    box(m,RIM,.40,.1175,-.63,1.28,.565,.77,.041)
    box(m,RIB,.40,.414,-.63,1.32,.043,.80,.015)
    box(m,WOOD,.40,.479,-.63,1.17,.083,.64,.018)
    for side in [-1,1]:
        box(m,WOOD,.40+side*.56,.625,-.63,.050,.265,.64,.012)
        box(m,WOOD,.40,.625,-.63+side*.302,1.15,.265,.040,.009)
        box(m,BRASS,.40,.747,-.63+side*.302,1.17,.017,.048,.004)
        for end in [-1,1]:
            box(m,RIB,.40+end*.54,.609,-.63+side*.326,.062,.27,.017,.006)
    box(m,WOOD,.40,.587,-.63,.52,.141,.365,.012)
    box(m,RIB,.40,.663,-.63,.53,.018,.371,.009)
    for x in [.01,.79]:
        for y in [.57,.604,.638]:
            for k in range(12):
                xx=x+(k-5.5)*.019
                box(m,PAPER,xx,y,-.64,.018,.022,.287,.004,.89+.10*((k%3)/2))

        for z in [-.745,-.535]:box(m,BELT,x,.649,z,.243,.006,.015,.003)
    for side in [-1,1]:
        for x in [-.093,.402,.889]:
            for y in [.531,.714]:
                box(m,BRASS,x,y,-.63+side*.329,.016,.016,.010,.005)
    for x in [.04,.76]:
        m.tube(BRASS,[[x-.050,.760,-.944],[x+.050,.760,-.944]],.014,12)
    return m


def lid():
    m=Geometry()
    box(m,WOOD,0,.030,.307,1.173,.059,.643,.016)
    for x in [-.546,.546]:
        box(m,RIB,x,.063,.306,.065,.014,.632)
        box(m,BRASS,x,.007,.620,.069,.056,.026)
    for z in [.013,.611]:box(m,RIB,0,-.002,z,1.14,.018,.024)
    box(m,WOOD,0,-.002,.308,1.060,.016,.54,.008,.76)
    for side in [-1,1]:
        for j in range(7):
            box(m,RIB,-.48+j*.16,-.014,.307+side*.244,.010,.007,.011,.003)
    for x in [-.49,.49]:
        for z in [.045,.563]:box(m,BRASS,x,-.012,z,.021,.009,.021,.005)
    return m

def conduit():
    m=Geometry()
    from build_roman_secretary import curve
    # One lead loops around the plinth to its wall feed; the second branches at
    # the lamp and crosses the stamped floor on its way into the passage.
    runs=[
        [(-.635,-1.116),(-.839,-.886),(-.88,-.53),(-.691,-.37),(.175,-.188),
         (1.209,.048),(1.52,.020),(1.636,-.150),(1.681,-.35)],
        [(-.82,-.48),(-.687,-.39),(-.161,-.111),(.276,.209),(.628,.474),(1.187,.721),(1.54,1.09)]]
    for run in runs:
        path=curve([[x,.010,z] for x,z in run],np.linspace(0,1,117))
        m.tube(JADE,path,.0075,9)
    return m

def calved_block(mesh,center,extent,azimuth,pitch,rng):
    # Intersect pressure fractures. Neighbouring faces share their broken perimeter,
    # while the exposed face keeps its own normal and a few centimetres of relief.
    normals=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]
    limits=[1,1,1,1,1,1]
    for side in [-1,1]:
        for end in [-1,1]:
            normals.append(normalized(np.array([side*rng.uniform(.53,.93),rng.uniform(.11,.57),end*rng.uniform(.56,1.)])))
            limits.append(rng.uniform(.86,1.15))
    for side in [-1,1]:
        normals.append(normalized(np.array([side*rng.uniform(.55,.9),1.,rng.uniform(-.38,.38)])))
        limits.append(rng.uniform(.80,1.06))
    n=np.asarray(normals,float);d=np.asarray(limits)
    triples=np.array(list(combinations(range(len(d)),3)))
    full=triples[np.abs(np.linalg.det(n[triples]))>1e-6]
    corners=np.linalg.solve(n[full],d[full,...,None])[...,0]
    corners=corners[np.all(corners@n.T<d+1e-6,axis=1)]
    ca,sa=np.cos(azimuth),np.sin(azimuth)
    cp,sp=np.cos(pitch),np.sin(pitch)
    rot=np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]])@np.array([[cp,-sp,0],[sp,cp,0],[0,0,1]])
    salt=rng.uniform(0,6)
    def project(local):
        v=(local*extent)@rot.T
        # A continuous displacement field keeps adjacent faces watertight.
        return v+center+.021*np.stack([np.sin(7*v[...,1]+3*v[...,2]+salt),np.sin(5*v[...,0]-4*v[...,2]+salt),np.cos(4*v[...,0]+6*v[...,1]+salt)],-1)
    for plane,limit in zip(n,d):
        face=corners[np.abs(corners@plane-limit)<1e-5]
        if len(face)<3:continue
        mid=face.mean(axis=0)
        tangent=normalized(np.cross(plane,np.eye(3)[np.argmin(np.abs(plane))]))
        delta=face-mid
        face=face[np.argsort(np.arctan2(delta@np.cross(plane,tangent),delta@tangent))]
        # Six samples per edge reveal irregular chips in silhouette without rounding the planes.
        steps=np.linspace(0,1,5,endpoint=False)
        rim=(face[:,None,:]+(np.roll(face,-1,axis=0)-face)[:,None,:]*steps[None,:,None]).reshape(-1,3)
        rim=np.vstack([rim,rim[0]])
        rings=np.array([.0001,.39,.74,.91,1.])[:,None,None]
        pts=project(mid+rings*(rim-mid))
        world_n=normalized(rot@(plane/extent))
        wear=np.minimum(1.,(1.-rings)*9.)
        ripple=.026*np.sin(7*pts[:,:,0:1]-2*pts[:,:,2:3]+salt)+.018*np.cos(8*pts[:,:,1:2]+3*pts[:,:,2:3])
        pts+=world_n*wear*(.045+ripple)
        mesh.grid(ICE,pts,uv(pts[:,:,0]+pts[:,:,2],pts[:,:,1]),rng.uniform(.85,1.0),reverse=True)

def glacier():
    m=Geometry();rng=np.random.default_rng(726)
    # Overlapping icefall benches step back from the window. The stagger leaves
    # deep fissures between the tilted plates. Each front is a different scale.
    for x,elevation,depth,rise,narrow in [(-2.53,.20,.58,.50,.62),(-3.86,.58,.86,.97,.92),(-5.85,1.05,1.12,1.55,1.13),(-8.14,1.83,1.38,2.13,1.48)]:
        z=-8.
        while z<6.:
            width=narrow*rng.uniform(.53,1.38)
            calved_block(m,[x+rng.uniform(-.25,.06),elevation+rng.uniform(-.27,.17),z],
                         [depth*rng.uniform(.67,1.02),rise*rng.uniform(.61,1.21),width],
                         rng.uniform(-.53,.46),rng.uniform(-.54,.29),rng)
            z+=width*rng.uniform(1.45,1.85)
    # The talus below the pressure face breaks the regular horizontal snow line.
    for i in range(36):
        calved_block(m,[rng.uniform(-3.32,-2.35),rng.uniform(-.11,.11),rng.uniform(-6.5,3.8)],
                     [rng.uniform(.12,.37),rng.uniform(.13,.43),rng.uniform(.16,.49)],
                     rng.uniform(-2.,2.),rng.uniform(-.85,.85),rng)
    for side in [-1,1]:
        z=2.8
        while z<9.:
            x=rng.uniform(2.37,2.95)*side-.33*(z-1.64)
            calved_block(m,[x,1.,z],[rng.uniform(.52,.84),rng.uniform(1.44,2.08),rng.uniform(.60,1.20)],
                         rng.uniform(-.35,.35),rng.uniform(-.30,.30),rng)
            z+=rng.uniform(.74,1.18)
    angle=np.linspace(0,np.pi,31)[None,:]
    z=np.linspace(1.64,9.3,30)[:,None]
    width=1.02+.22*np.sin(z*1.54)+.15*np.cos(4*angle+z*.60)
    roof=np.stack(np.broadcast_arrays(.13-.33*(z-1.64)+width*np.cos(angle)+.12*np.sin(.87*z),
              .10+(2.29+.23*np.sin(z*1.42+angle*6))*np.sin(angle)**.58,z),-1)
    m.grid(ICE,roof,uv(angle/np.pi*2,z*.84))
    for x in [-7.1,-5.3,-3.4,-1.9,.1,1.8]:
        calved_block(m,[x,1.63+rng.uniform(-.36,.35),11.+rng.uniform(-.3,.3)],
                     [1.06,2.42+rng.uniform(0,.62),1.03],rng.uniform(-.38,.48),rng.uniform(-.36,.12),rng)
    u,z=np.meshgrid(np.linspace(-11,5,68),np.linspace(-7,10,69))
    level=-.136+.043*np.sin(2.3*u+.8*z)+.023*np.cos(3.6*z-.76*u)+.014*np.sin(4.9*u+2*z)
    m.grid(FROST,np.stack((u,level,z),-1),uv(u*.72,z*.72),reverse=True)
    return m

if __name__=="__main__":
    MATS[BELT]=CLOTH[BELT]
    textures()
    for name,build in [("antarctic_hull",chamber),("antarctic_chest_lid",lid),("antarctic_conduits",conduit),("antarctic_glacier",glacier)]:
        export_mesh(MODELS/(name+".glb"),build(),MATS,metallic={SHELL:.27,RIB:.45,BRASS:.55,FLOOR:.36})
