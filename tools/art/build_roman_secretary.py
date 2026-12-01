"""Build the seated scribe's wool mantle, articulated writing arm and sealed correspondence."""
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from gltf_mesh import Geometry, export_mesh, normalized
from witness_mouth import build_mouth

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
TAU = 2*np.pi
WOOL, TUNIC, SKIN, NAIL, INSET = "Undyed wool", "Woven tunic", "Skin", "Nail bed", "Cuff shadow"
PAPER, EDGE, WAX, CORD = "Papyrus", "Cut fibres", "Oxblood wax", "Twisted flax"
AMBER, PALE_PAPER = "Ochre wax", "Pale papyrus"
LETTER_TRAVEL = .132
MATERIALS = {
    WOOL: ([.62,.58,.51],"environment/roman_toga.jpg",.94,None),
    TUNIC: ([.24,.21,.18],"environment/grain_robe.jpg",.93,None),
    SKIN: ([.94,.86,.82],"environment/roman_hand.jpg",.76,None),
    NAIL: ([.56,.318,.234],None,.64,None),
    INSET: ([.13,.099,.072],"environment/grain_robe.jpg",.93,None),
    PAPER: ([.89,.82,.68],"environment/roman_papyrus.jpg",.87,None),
    EDGE: ([.41,.30,.17],None,.93,None),
    WAX: ([.29,.045,.027],None,.53,None),
    AMBER: ([.49,.235,.044],None,.56,None),
    PALE_PAPER: ([.77,.72,.62],"environment/roman_papyrus.jpg",.90,None),
    CORD: ([.34,.23,.12],None,.93,None),
    "Upper eyelid": ([.91,.93,.96],"environment/roman_clerk_skin.jpg",.86,None),
    "Lid margin": ([.081,.047,.035],None,.79,None),
    "Dark waves": ([.075,.050,.034],None,.77,None),
    "Leather": ([.24,.13,.08],"materials/tooling.png",.74,None),
}


def sections(mesh, material, centers, widths, heights, count=40, folds=None, tint=1.):
    centers=np.asarray(centers)
    tangents=normalized(np.gradient(centers,axis=0))
    # Keep the palm and the cuff aligned across the forearm throughout the reach.
    side=normalized(np.cross(np.broadcast_to([0.,1.,0.],centers.shape),tangents))
    vertical=normalized(np.cross(tangents,side))
    angle=np.linspace(0,TAU,count+1)
    t=np.linspace(0,1,len(centers))[:,None]
    r=1. if folds is None else folds(t,angle)
    points=(centers[:,None,:]+side[:,None,:]*(np.asarray(widths)[:,None]*r*np.cos(angle))[:,:,None]
            +vertical[:,None,:]*(np.asarray(heights)[:,None]*r*np.sin(angle))[:,:,None])
    uv=np.stack(np.broadcast_arrays(angle[None,:]/TAU*2.,t*2.),-1)
    mesh.grid(material,points,uv,tint=tint)
    return points


def curve(controls, t):
    """Interpolate garment sections with a smooth tangent at the elbow."""
    knots=np.asarray(controls)
    u=np.clip(t*(len(knots)-1),0,len(knots)-1)
    i=np.minimum(u.astype(int),len(knots)-2)
    s=(u-i)[:,None]
    a,b,c,d=knots[np.maximum(i-1,0)],knots[i],knots[i+1],knots[np.minimum(i+2,len(knots)-1)]
    return .5*((2*b)+(-a+c)*s+(2*a-5*b+4*c-d)*s*s+(-a+3*b-3*c+d)*s**3)


def wool_folds(t,a):
    bend=np.exp(-((t-.51)/.24)**2)
    return 1.+.057*np.cos(7*a+3*t)+.029*np.sin(12*a-5*t)+bend*.061*np.sin(32*t+2.2*np.cos(a))


def sleeve(mesh, controls, wrist_width):
    t=np.linspace(0,1,42)
    path=curve(controls,t)
    widths=np.interp(t,[0,.19,.49,.75,.89,1],[.050,.075,.071,.057,wrist_width+.004,wrist_width])
    ring=sections(mesh,WOOL,path,widths,widths*1.08,56,wool_folds)
    rim=ring[-1];inner=path[-1]+(rim-path[-1])*.90
    grid=np.stack([rim,inner,inner-(path[-1]-path[-3])*.65])
    uv=np.stack(np.broadcast_arrays(np.linspace(0,2,57)[None,:],np.array([0,.05,.11])[:,None]),-1)
    mesh.grid(WOOL,grid[:2],uv[:2])
    mesh.grid(INSET,grid[1:],uv[1:])
    mesh.tube(WOOL,(rim+inner)*.5,.0019,6)


def skin_texture():
    from PIL import Image, ImageOps, ImageEnhance
    source=Image.open(MODELS.parents[1]/"docs/art/roman-secretary-letter.jpg").convert("RGB")
    w,h=source.size
    # Sample the dorsal skin between the thumb and the cuff, using the study's own light and colour.
    patch=source.crop((int(w*.283),int(h*.675),int(w*.312),int(h*.729))).resize((192,192),Image.Resampling.LANCZOS)
    patch=ImageOps.colorize(ImageOps.autocontrast(patch.convert("L"),cutoff=2),"#9b6952","#cd9d7e")
    tile=Image.new("RGB",(384,384))
    tile.paste(patch,(0,0));tile.paste(ImageOps.mirror(patch),(192,0))
    tile.paste(ImageOps.flip(tile.crop((0,0,384,192))),(0,192))
    tile.save(MODELS/"environment/roman_hand.jpg",quality=93)
    face=Image.open(MODELS/"environment/roman_scrivener_face.jpg").convert("RGB")
    fw,fh=face.size
    # Replace the photographed irises in the face colour with surrounding skin. The eyes
    # and upper lids each have their own geometry, including when viewed from the side.
    pixels=np.asarray(face,dtype=float).copy()
    for cx,cy in [(394,387),(604,386)]:
        for x in range(cx-66,cx+67):
            u=(x-cx)/66
            arch=np.sqrt(max(0.,1-u*u))
            upper=cy-22*arch-2*u
            lower=cy+17*arch-2*u
            yy=np.arange(max(0,int(upper)-5),min(fh,int(lower)+6))
            phase=np.clip((yy-upper)/max(1.,lower-upper),0,1)[:,None]
            pigment=(1-phase)*np.median(pixels[int(upper)-10:int(upper)-4,x],axis=0)+phase*np.median(pixels[int(lower)+5:int(lower)+11,x],axis=0)
            weight=np.clip(np.minimum(yy-upper+4,lower+4-yy)/7,0,1)*min(1.,(1-abs(u))*12)
            pixels[yy,x]=pixels[yy,x]*(1-weight[:,None])+pigment*weight[:,None]
    clean=Image.fromarray(np.uint8(np.clip(pixels,0,255)))
    ImageEnhance.Color(clean).enhance(.91).save(MODELS/"environment/roman_clerk_skin.jpg",quality=94)
    eye=Image.open(MODELS/"materials/brown_iris.png").convert("RGB")
    rgb=np.asarray(eye,dtype=float)/255
    yy,xx=np.indices(rgb.shape[:2]);xx=(xx+.5)/eye.width;yy=(yy+.5)/eye.height
    radius=np.minimum(np.hypot(xx-.291,yy-.705),np.hypot(xx-.708,yy-.296))
    luminance=rgb@np.array([.35,.46,.19])
    iris=np.stack([luminance*.98+.15,luminance*.82+.109,luminance*.62+.078],-1)
    pupil=np.clip((radius-.036)/.012,0,1)[:,:,None]
    iris=iris*pupil+np.array([.022,.017,.015])*(1.-pupil)
    mask=np.clip((.123-radius)/.014,0,1)[:,:,None]
    eye_color=rgb*(1-mask)+iris*mask
    Image.fromarray(np.uint8(np.clip(eye_color,0,1)*255)).save(MODELS/"environment/roman_hazel.jpg",quality=96)



def human_hand(mesh,push):
    # The project already contains the CC0 MakeHuman hand in the court model.
    raw=(MODELS/"court_young.glb").read_bytes()
    length=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+length]);blob=raw[28+length:]
    node=next(n for n in doc["nodes"] if n["name"]=="LeftArm")
    primitive=next(p for p in doc["meshes"][node["mesh"]]["primitives"] if doc["materials"][p["material"]]["name"]=="Skin")
    def read(index):
        a=doc["accessors"][index];v=doc["bufferViews"][a["bufferView"]]
        width=3 if a["type"]=="VEC3" else 1
        fmt={5126:"<f4",5123:"<u2",5125:"<u4"}[a["componentType"]]
        return np.frombuffer(blob,fmt,a["count"]*width,v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,width)
    source=read(primitive["attributes"]["POSITION"]);indices=read(primitive["indices"]).reshape(-1,3)
    axes=np.array([[.136009,.987495,.079716],[-.523518,.139950,-.840442],[.841089,-.072575,-.536006]])
    along,across,depth=((source-[-.11436,-.661682,.081830])@axes.T).T
    faces=indices[(along[indices]<.113).all(1)]
    kept,remap=np.unique(faces,return_inverse=True);faces=remap.reshape(-1,3)
    along,across,depth=along[kept],across[kept],depth[kept]
    x=-across*.88-.018
    z=-(along+.062)*1.065
    y=-depth*.88+.093+.030*np.clip((along+.038)/.143,0,1)
    # Seat the finger pads individually against the outside winding. The shorter little finger
    # follows the retreating side of the cylinder rather than penetrating it.
    distal=np.clip((-along+.003)/.056,0,1)
    for lo,hi in [(-.075,-.046),(-.046,-.022),(-.022,.003),(.003,.039)]:
        digit=(x>=lo)&(x<hi)&(along<-.023)&(abs(z)<.030)
        if not np.any(digit):continue
        roll_y,roll_z=papyrus_section()
        top=[]
        for slice_z in z[digit]:
            a,b=roll_z[:-1],roll_z[1:]
            crossed=(np.minimum(a,b)<=slice_z)&(np.maximum(a,b)>=slice_z)
            fraction=(slice_z-a[crossed])/(b[crossed]-a[crossed])
            top.append(np.max(roll_y[:-1][crossed]+fraction*np.diff(roll_y)[crossed]))
        correction=np.min((y[digit]-top-.00035)/distal[digit])
        mask=(x>=lo)&(x<hi)
        y[mask]-=distal[mask]*correction
    points=np.stack([x,y,z+push],-1)
    uv=np.stack([x*7+z*1.3,z*7-x*1.1],-1)
    shade=.86+.14*np.clip((y-.075)/.050,0,1)
    mesh.add(SKIN,points,faces,uv,shade[:,None])
    # Fit each nail to the dorsal triangle surface so the plates stay flush as the hand moves.
    tris=points[faces].copy();tris[:,:,2]-=push
    def dorsum(xz):
        a=tris[:,0,[0,2]];u=tris[:,1,[0,2]]-a;v=tris[:,2,[0,2]]-a
        det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        valid=np.abs(det)>1e-9;det=np.where(valid,det,1)
        delta=xz-a
        s=(delta[:,0]*v[:,1]-delta[:,1]*v[:,0])/det
        t=(u[:,0]*delta[:,1]-u[:,1]*delta[:,0])/det
        inside=valid&(s>=0)&(t>=0)&(s+t<=1)
        if not inside.any():return None
        hits=tris[:,0,1]+s*(tris[:,1,1]-tris[:,0,1])+t*(tris[:,2,1]-tris[:,0,1])
        return hits[inside].max()
    for lo,hi in [(-.075,-.046),(-.046,-.022),(-.022,.003),(.003,.039)]:
        finger=np.where((x>=lo)&(x<hi)&(along<-.020))[0]
        if not len(finger):continue
        tip_z=z[finger].max()
        near=finger[(z[finger]>tip_z-.009)&(z[finger]<tip_z-.003)]
        if not len(near):continue
        cx=(x[near].max()+x[near].min())*.5;cz=tip_z-.008
        width=min(.005,(x[near].max()-x[near].min())*.33)
        rings=[]
        for radius in [.02,.48,.95]:
            ring=[]
            for a in np.linspace(0,TAU,21):
                px=cx+width*radius*np.cos(a);pz=cz+.0058*radius*np.sin(a)
                py=dorsum([px,pz])
                if py is None:break
                ring.append([px,py+.00038+.00042*(1-radius**2),pz+push])
            if len(ring)!=21:break
            rings.append(ring)
        if len(rings)==3:
            nails=np.asarray(rings)
            mesh.grid(NAIL,nails,nails[:,:,[0,2]],reverse=True)


def writing_arm(value):
    # Coordinates are in the desk's horizontal frame. The red roll lies along +X.
    mesh=Geometry()
    push=value*LETTER_TRAVEL
    shift=np.array([0.,0.,push])
    shoulder=np.array([.204,.361,-.422])
    elbow=np.array([.047-.020*value,.174+.026*value,-.321+.056*value])
    cuff=np.array([-.008,.126,-.151])+shift
    sleeve(mesh,[shoulder,[.150,.327,-.394],elbow,(elbow+cuff)*.5+[0,-.011,0],cuff],.047)
    human_hand(mesh,push)
    return mesh


def garment():
    mesh=Geometry()
    # The tunic falls over the seated knees. Lower legs and shoes remain visible from the aisle.
    t=np.linspace(0,1,79);a=np.linspace(0,TAU,81)
    rows=[]
    for u in t:
        y=.14+u*1.124
        w=np.interp(y,[.14,.55,.76,.94,1.15,1.225,1.264],[.214,.244,.204,.163,.212,.198,.077])
        d=np.interp(y,[.14,.54,.73,.92,1.14,1.264],[.144,.171,.145,.124,.124,.080])
        front=.095*np.exp(-((y-.53)/.25)**2)
        fl=.005*np.cos(10*a+u*4)+.004*np.cos(15*a-4*u)
        collar=.066*max(0,(u-.85)/.15)**1.13*np.maximum(0,np.cos(a))**2.8
        rows.append(np.stack([(w+fl)*np.sin(a),y-collar,front+(d+fl)*np.cos(a)],-1))
    cloth=np.asarray(rows);uv=np.stack(np.broadcast_arrays(a[None,:]/TAU*3.,t[:,None]*3.),-1)
    mesh.grid(TUNIC,cloth,uv)
    mesh.tube(TUNIC,cloth[-1],.0034,7)
    for sign in [-1,1]:
        rows=[]
        # Each strip runs up the chest, over the shoulder and down the back in one piece.
        # The inner edge rests below the clavicle; the broad outer edge breaks over the sleeve.
        profile=curve([[.18,.208,.094,.235],[.50,.269,.085,.252],[.79,.179,.083,.231],
                       [1.06,.146,.084,.218],[1.19,.123,.079,.225],[1.254,.066,.072,.238],
                       [1.270,-.008,.075,.244],[1.244,-.078,.070,.235],[1.15,-.121,.043,.217],
                       [.91,-.148,.021,.212],[.53,-.160,.014,.240],[.28,-.133,.026,.229]],t)
        v=np.linspace(0,1,51)
        for u,(height,depth,inner,outer) in zip(t,profile):
            shoulder=np.exp(-((u-.55)/.114)**2)
            front=1. if u<.54 else -1.
            fold_phase=19*v+2.8*u+.82*np.sin(5.3*u+sign*.7)
            pleat=.0105*np.cos(fold_phase)+.0032*np.cos(39*v-5.1*u+sign*.87)
            x=sign*(inner+(outer-inner)*v+pleat*.55)
            y=height-shoulder*(.049*v**1.55)+shoulder*pleat*.65
            z=depth-front*(.072*v**2.2)+pleat*np.cos(np.pi*(u-.175))
            rows.append(np.stack([x,y+np.zeros_like(v),z],-1))
        cloth=np.asarray(rows)
        uv=np.stack(np.broadcast_arrays(np.linspace(0,1.7,51)[None,:],t[:,None]*4.),-1)
        mesh.grid(WOOL,cloth,uv,reverse=sign<0)
        mesh.tube(WOOL,cloth[:,0],.0025,7)
        z=np.linspace(.09,.365,14)
        sections(mesh,"Leather",np.stack([np.full_like(z,sign*.103),.061+.008*np.cos(z*11),z],-1),
                 .063*np.sin(np.linspace(.03,3.11,14))**.4,.048*np.sin(np.linspace(.03,3.11,14))**.55,24)
    sleeve(mesh,[[.130,1.212,-.015],[.172,1.171,-.024],[.224,1.053,.003],
                 [.228,.966,.062],[.218,.893,.121]],.051)
    resting=Geometry()
    human_hand(resting,0.)
    for material,parts in resting.parts.items():
        for p,_,uv,tint,triangles in parts:
            hand=p*[-1,1,1]+[.194,.769,.270]
            hand[:,1]=np.maximum(hand[:,1],.843)
            mesh.add(material,hand,triangles[:,::-1],uv,tint)
    return mesh


def eyelids(blink):
    mesh=Geometry()
    # Measured rim of the visible eyeball in the MakeHuman head's local coordinates.
    x=np.linspace(.0244,.0554,37)
    survey=np.arange(.026,.0541,.002)
    lower=np.interp(x,survey,[.1548,.1544,.154,.154,.154,.154,.1544,.1544,.1544,.1544,.1544,.1548,.1556,.1572,.1592])
    upper=np.interp(x,survey,[.1564,.1596,.1612,.162,.1624,.1628,.1632,.1636,.1636,.1636,.1632,.1628,.162,.1612,.16])
    depth=np.interp(x,survey,[.1036,.1048,.1054,.1055,.105,.1044,.1041,.104,.1042,.1047,.1052,.105,.1044,.1034,.1019])
    breadth=np.sin(np.pi*np.linspace(0,1,len(x)))**.6
    edge=(1-blink)*(upper+.0004)+blink*(lower-.0006)
    for side in [-1,1]:
        rows=[];uv=[]
        for t in np.linspace(0,1,10):
            y=(1-t)*(upper+.0065*breadth)+t*edge
            z=depth+.0006+.0022*breadth+.0011*np.sin(t*np.pi)
            rows.append(np.stack([side*x,y,z],-1))
            # Keep the texture on the lid as it unfolds across the eye.
            source_y=upper+.0009+(1-t)*.006
            photo_y=np.interp(source_y,[.116,.160,.188,.231],[687,507,424,273])/1199
            uv.append(np.stack([(654+side*x*3680)/1312,photo_y],-1))
        rows=np.asarray(rows)
        mesh.grid("Upper eyelid",rows,np.asarray(uv),reverse=side>0)
        mesh.tube("Lid margin",rows[-1],.00015+.00032*breadth,6)
    return mesh


def cropped_hair():
    mesh=Geometry()
    rng=np.random.default_rng(7451)
    def scalp(theta,t,extra=0.):
        # Follow the original scalp over the hairline; the crown parts to the scribe's left.
        base=.84+.67*(1.-np.cos(theta))+.38*np.abs(np.sin(theta))**5
        temple=.12*np.exp(-((np.abs(theta)-.90)/.21)**2)
        phi=(base-temple)*(1.-t)+.016*t
        gain=.004*np.sin(4*theta+2.2*t)+.003*np.cos(7*theta-4*t)
        volume=.002+.010*np.exp(-((theta+.37)/1.0)**2)*np.sin(np.pi*t)**.7+extra
        volume-=.007*np.sin(theta)**2*(1.-t)**2
        return np.stack([(.114+gain+volume)*np.sin(phi)*np.sin(theta)-.010*t,
                         .153+(.147+volume)*np.cos(phi),
                         -.004+(.136+gain+volume)*np.sin(phi)*np.cos(theta)],axis=-1)
    for course,(low,high,count) in enumerate([(-.023,.47,67),(.20,.76,57),(.50,.992,43)]):
        for i in range(count):
            start=-np.pi+TAU*(i+rng.uniform(-.21,.21))/count
            finish=rng.uniform(low-.018,low+.06)
            top=rng.uniform(high-.052,high)
            width=rng.uniform(.060,.097)*(1.+.5*course)
            wave=rng.uniform(.017,.045);phase=rng.uniform(0,TAU)
            t=np.linspace(0,1,23)[:,None];v=np.linspace(-1,1,9)[None,:]
            sweep=.37+.32*np.cos(start+.72)
            theta=start+sweep*(t-.19)+wave*np.sin(8*t+phase)
            envelope=np.sin(np.clip(t,0,1)*np.pi)**.58
            curl=.0008+.005*envelope*(1.-v*v)+.0008*np.cos(v*11+3*t)
            angles=theta+width*(.06+.94*envelope)*v
            levels=np.clip(finish+(top-finish)*t+.028*np.sin(3.1*t+start)*v,0,1)
            points=scalp(angles,levels,curl)
            uv=np.stack(np.broadcast_arrays(.5+.48*v,2.*t),axis=-1)
            shade=rng.uniform(.69,1.14)*(.85+.15*np.cos(4*v+2*t))
            mesh.grid("Dark waves",points,uv,tint=np.broadcast_to(shade[:,:,None],points.shape).reshape(-1,3))
    return mesh


def papyrus_section():
    a=np.linspace(-.2*np.pi,4.58*np.pi,155)
    r=np.linspace(.028,.040,len(a))
    return .040+r*np.sin(a),r*np.cos(a)


def sealed_roll(amber=False):
    m=Geometry()
    y,z=papyrus_section()
    half_width=.161 if amber else .145
    rows=np.stack([np.stack([np.full_like(y,x),y,z],-1) for x in np.linspace(-half_width,half_width,10)])
    uv=np.stack(np.broadcast_arrays(np.linspace(0,2,len(z))[None,:],np.linspace(0,1,10)[:,None]),-1)
    m.grid(PALE_PAPER if amber else PAPER,rows,uv)
    for row in [rows[0],rows[-1]]:m.tube(EDGE,row,.0007,5)
    angle=np.linspace(0,TAU,49)
    for turn in [-.0025,.0025]:
        x=.066+turn+.0014*np.sin(angle*2)
        m.tube(CORD,np.stack([x,.04+.0406*np.sin(angle),.0406*np.cos(angle)],-1),.0014,6)
    for dx in [-.009,.010]:
        m.tube(CORD,[[.066,.052,.039],[.066+dx,.033,.045],[.068+dx*1.63,.013,.049]],[.0017,.0015,.0008],7)
    # The seal faces the reader. A recessed field and raised rim catch different highlights.
    rows=[]
    for radius,depth in [(.89,.034),(1.,.041),(.94,.046),(.81,.047),(.73,.0435),(.02,.0435)]:
        outline=radius*(1.+.035*np.cos(angle*5)+.028*np.sin(angle*8))
        rows.append(np.stack([.066+.020*outline*np.cos(angle),.048+.021*outline*np.sin(angle),np.full_like(angle,depth)],-1))
    wax=AMBER if amber else WAX
    disk=np.asarray(rows);m.grid(wax,disk,disk[:,:,[0,1]]*12)
    if amber:
        diamond=[[.066,.059,.0454],[.078,.048,.0454],[.066,.036,.0454],
                 [.054,.048,.0454],[.066,.059,.0454]]
        m.tube(wax,diamond,.00117,6)
        for dy in [-.0047,0.,.0047]:
            m.tube(wax,[[.061,.048+dy,.0454],[.071,.048+dy,.0454]],.00072,5)
        return m
    for side in [-1,1]:
        m.tube(WAX,[[.066,.038,.044],[.066+side*.006,.045,.045],[.066+side*.009,.054,.045]],.0009,5)
        for j in range(3):
            x=.066+side*(.004+.002*j);y=.044+.003*j
            m.tube(WAX,[[x,y,.045],[x+side*.003,y+.0005,.045],[x+side*.004,y+.002,.045]],.0007,5)
    return m


def shape_face():
    # The source topology is shared with the court portrait; keep the eyelids on the eyeballs.
    path=MODELS/"roman_secretary.glb"
    raw=path.read_bytes();length=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+length]);binary=bytearray(raw[28+length:])
    if doc.get("extras",{}).get("councilPortrait"):return
    def accessor(index,width):
        a=doc["accessors"][index];view=doc["bufferViews"][a["bufferView"]]
        fmt={5126:"<f4",5123:"<u2",5125:"<u4"}[a["componentType"]]
        return np.frombuffer(binary,fmt,a["count"]*width,view["byteOffset"]+a.get("byteOffset",0)).reshape(-1,width)
    head=next(n for n in doc["nodes"] if n["name"]=="Head")
    for prim in doc["meshes"][head["mesh"]]["primitives"]:
        mat=doc["materials"][prim["material"]]
        if mat["name"] not in ["Head Scribe skin","Head Scribe neck"]:continue
        att=prim["attributes"];p=accessor(att["POSITION"],3);x,y,z=p.T.copy()
        jaw=np.exp(-((y-.052)/.033)**2)*np.clip((z+.045)/.074,0,1)
        p[:,0]+=np.sign(x)*.008*jaw*np.clip(abs(x)/.056,0,1)
        chin=np.exp(-((y-.029)/.022)**2-(x/.042)**2)*np.clip((z-.032)/.049,0,1)
        nose=np.exp(-((y-.120)/.032)**2-(x/.019)**2)*np.clip((z-.068)/.04,0,1)
        brow=np.exp(-((y-.181)/.014)**2-((abs(x)-.040)/.034)**2)*np.clip((z-.060)/.042,0,1)
        p[:,2]+=.006*chin+.005*nose+.003*brow
        p[:,1]-=.003*chin
        a=doc["accessors"][att["POSITION"]];a.update(min=p.min(0).tolist(),max=p.max(0).tolist())
        f=accessor(prim["indices"],1).reshape(-1,3)
        area=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
        # OBJ texture seams have coincident vertices; accumulate on the geometric surface.
        _,group=np.unique(np.round(p,6),axis=0,return_inverse=True)
        smooth=np.zeros((group.max()+1,3))
        for corner in range(3):np.add.at(smooth,group[f[:,corner]],area)
        n=accessor(att["NORMAL"],3);new=normalized(smooth)[group]
        live=np.linalg.norm(new,axis=1)>.5
        n[live]=new[live]
        if mat["name"]=="Head Scribe skin":
            mat["pbrMetallicRoughness"]["baseColorFactor"]=[.92,.96,.98,1.]
    doc.setdefault("extras",{})["councilPortrait"]=True
    write_glb(path,doc,binary)


def write_glb(path,doc,binary):
    header=json.dumps(doc,separators=(",",":")).encode();header+=b" "*(-len(header)%4)
    data=b"glTF"+struct.pack("<II",2,28+len(header)+len(binary))+struct.pack("<I4s",len(header),b"JSON")+header+struct.pack("<I4s",len(binary),b"BIN\0")+binary
    if path.is_file() and path.read_bytes()==data:return
    temporary=path.with_suffix(".glb.tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def scribe_mouth():
    # The portrait's front UVs are registered to the retained MakeHuman head.
    # Sample the actual triangle plane at each lip vertex so the animated panel follows the face.
    raw=(MODELS/"roman_secretary.glb").read_bytes()
    size=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+size])
    payload=raw[28+size:]

    def read(index,width):
        item=doc["accessors"][index]
        view=doc["bufferViews"][item["bufferView"]]
        fmt={5126:"<f4",5123:"<u2",5125:"<u4"}[item["componentType"]]
        offset=view.get("byteOffset",0)+item.get("byteOffset",0)
        return np.frombuffer(payload,fmt,item["count"]*width,offset).reshape(-1,width)

    head=next(m for m in doc["meshes"] if m["name"]=="Head")
    skin=next(p for p in head["primitives"] if doc["materials"][p["material"]]["name"]=="Head Scribe skin")
    faces=read(skin["indices"],1).reshape(-1,3)
    uv=read(skin["attributes"]["TEXCOORD_0"],2)[faces]*[1000,914]
    positions=read(skin["attributes"]["POSITION"],3)[faces]
    inside=(uv[:,:,0].min(1)<598)&(uv[:,:,0].max(1)>402)&(uv[:,:,1].min(1)<663)&(uv[:,:,1].max(1)>602)
    a,b,c=uv[inside].transpose(1,0,2)
    e,f=b-a,c-a
    det=e[:,0]*f[:,1]-e[:,1]*f[:,0]
    valid=np.abs(det)>.000001
    a,e,f,det=a[valid],e[valid],f[valid],det[valid]
    triangles=positions[inside][valid]

    def sample_plane(picture):
        d=picture[:,None,:]-a
        s=(d[:,:,0]*f[:,1]-d[:,:,1]*f[:,0])/det
        t=(e[:,0]*d[:,:,1]-e[:,1]*d[:,:,0])/det
        weights=np.stack([1-s-t,s,t],-1)
        margin=weights.min(-1)
        pts=np.einsum("ijk,jkl->ijl",weights,triangles)
        score=np.where(margin>=-1e-5,pts[:,:,2]+1,margin)
        index=score.argmax(1)
        return pts[np.arange(len(index)),index],margin.max(1)>=-1e-5

    def project(x,row,depth):
        picture=np.stack([x+501,row],-1)
        samples=picture.reshape(-1,2)
        selected,found=sample_plane(samples)
        if not found.all():
            # The donor has a slight gap at the lip seam. Bridge it from the nearby lip planes.
            top,top_found=sample_plane(samples[~found]-[0,5])
            bottom,bottom_found=sample_plane(samples[~found]+[0,5])
            if not (top_found & bottom_found).all():
                raise ValueError("The fitted lip extends beyond the donor mouth.")
            selected[~found]=(top+bottom)*.5
        selected=selected.reshape(x.shape+(3,))
        selected[...,2]+=depth
        return selected,picture/[1000,914]

    def bounds(x):
        u=np.clip(x/86.,-1,1)
        arc=(1-u*u)**1.13
        mid=628.8+5.4*u*u+.6*u
        return mid,arc,mid-3.5-15.0*arc,mid+3.2+25.0*arc

    build_mouth(MODELS/"roman_scribe_mouth.glb","environment/roman_clerk_skin.jpg",86.,
                bounds,project,(6.0,23.0),(.00108,.00145),(.92,.96,.98))


def detach_letters():
    # The two originals are separate props; leave the charter and its ink on the shared table.
    path=MODELS/"roman_writing_table.glb"
    raw=path.read_bytes()
    length=struct.unpack_from("<I",raw,12)[0];doc=json.loads(raw[20:20+length])
    flags=doc.setdefault("extras",{})
    if flags.get("detachedCorrespondence"):return
    binary=bytearray(raw[28+length:])
    def data(index):
        item=doc["accessors"][index];view=doc["bufferViews"][item["bufferView"]]
        dtype={5126:"<f4",5125:"<u4",5123:"<u2"}[item["componentType"]]
        width=3 if item["type"]=="VEC3" else 1
        return np.frombuffer(binary,dtype,item["count"]*width,view.get("byteOffset",0)+item.get("byteOffset",0)).reshape(-1,width)
    keep=[]
    for prim in doc["meshes"][0]["primitives"]:
        points=data(prim["attributes"]["POSITION"])
        indices=data(prim["indices"]).reshape(-1,3)
        x,y,z=points[indices].mean(axis=1).T
        name=doc["materials"][prim["material"]]["name"]
        removed=np.zeros(len(indices),dtype=bool)
        if name in ["Parchment","Papyrus edge","Seal cord","Amber seal","Wax mark"]:
            removed|=((abs(x-.18)<.20)&(abs(z-.12)<.054)|(abs(x-.86)<.23)&(abs(z-.39)<.061))&(y>.838)
        if not flags.get("detachedLetter"):
            removed|=(abs(x-.48)<.19)&(abs(z-.29)<.054)&(y>.838)
        remaining=indices[~removed].copy().ravel()
        if len(remaining):
            indices.ravel()[:len(remaining)]=remaining
            item=doc["accessors"][prim["indices"]];item["count"]=len(remaining)
            if "min" in item:item.update(min=[int(remaining.min())],max=[int(remaining.max())])
            keep.append(prim)
    doc["meshes"][0]["primitives"]=keep
    flags.update(detachedCorrespondence=True,detachedLetter=True)
    for mat in doc["materials"]:
        pbr=mat["pbrMetallicRoughness"]
        if mat["name"]=="Court oak":pbr.update(baseColorFactor=[.54,.50,.47,1.],roughnessFactor=.67)
        if mat["name"]=="Parchment":pbr["baseColorFactor"]=[.83,.78,.70,1.]
    write_glb(path,doc,binary)


def pack_scribe(parts):
    """Export a complete character, retaining only referenced surfaces, textures and binary data."""
    path=MODELS/"roman_secretary.glb"
    doc={key:[] for key in ["nodes","meshes","materials","images","textures","accessors","bufferViews"]}
    binary=bytearray()

    def append_mesh(source,name,head_only=False):
        raw=source.read_bytes();size=struct.unpack_from("<I",raw,12)[0]
        original=json.loads(raw[20:20+size]);payload=raw[28+size:]
        views={};accessors={};materials={}
        def accessor(old):
            if old in accessors:return accessors[old]
            acc=original["accessors"][old].copy()
            key=acc["bufferView"]
            if key not in views:
                view=original["bufferViews"][key].copy()
                offset=view.get("byteOffset",0)
                binary.extend(b"\0"*(-len(binary)%4))
                view.update(buffer=0,byteOffset=len(binary))
                binary.extend(payload[offset:offset+view["byteLength"]])
                views[key]=len(doc["bufferViews"]);doc["bufferViews"].append(view)
            acc["bufferView"]=views[key]
            accessors[old]=len(doc["accessors"]);doc["accessors"].append(acc)
            return accessors[old]
        def texture(info,uri=None):
            old=original["textures"][info["index"]]["source"]
            image={"uri":uri or original["images"][old]["uri"]}
            if image not in doc["images"]:
                doc["textures"].append({"source":len(doc["images"])});doc["images"].append(image)
            return {**info,"index":doc["images"].index(image)}
        def material(index):
            if index in materials:return materials[index]
            mat=original["materials"][index]
            pbr=mat["pbrMetallicRoughness"]
            uri=None
            if mat["name"]=="Head Scribe eyes":
                uri="environment/roman_hazel.jpg";pbr["roughnessFactor"]=.38
            if mat["name"]=="Head Scribe skin":uri="environment/roman_clerk_skin.jpg"
            if "baseColorTexture" in pbr:pbr["baseColorTexture"]=texture(pbr["baseColorTexture"],uri)
            if "normalTexture" in mat:mat["normalTexture"]=texture(mat["normalTexture"])
            materials[index]=len(doc["materials"]);doc["materials"].append(mat)
            return materials[index]
        mesh=next(m for m in original["meshes"] if m["name"]=="Head") if head_only else original["meshes"][0]
        surfaces=[]
        for prim in mesh["primitives"]:
            if head_only and original["materials"][prim["material"]]["name"] not in [
                    "Head Scribe eyes","Head Scribe skin","Head Scribe neck","Head Curled hair"]:continue
            surface={**prim,"indices":accessor(prim["indices"]),"material":material(prim["material"]),
                     "attributes":{k:accessor(v) for k,v in prim["attributes"].items()}}
            if "targets" in prim:
                surface["targets"]=[{k:accessor(v) for k,v in target.items()} for target in prim["targets"]]
            surfaces.append(surface)
        doc["meshes"].append({**mesh,"primitives":surfaces,"name":name})
        doc["nodes"].append({"name":name,"mesh":len(doc["meshes"])-1})

    append_mesh(path,"Head",True)
    for name in ["Mantle","Hair","Lids","WritingArm"]:append_mesh(parts/(name+".glb"),name)
    doc["nodes"][0].update(translation=[0,1.25,0],children=[2,3])
    # Convert the desk frame into the seated person's coordinates; the arm stays with the actor.
    def yaw(angle):
        c,s=np.cos(angle),np.sin(angle)
        return np.array([[c,0,s],[0,1,0],[-s,0,c]])
    seal=np.array([.14,0,-.22])+yaw(-.16)@np.array([.48*.78,.842,.29])
    local=yaw(.57)@(seal-np.array([.845,0,-.18]))
    doc["nodes"][4].update(translation=local.tolist(),rotation=[0,np.sin(.41/2),0,np.cos(.41/2)])
    binary.extend(b"\0"*(-len(binary)%4))
    doc.update(asset={"version":"2.0","generator":"Qin environment workshop"},scene=0,
               scenes=[{"nodes":[1,0,4]}],buffers=[{"byteLength":len(binary)}],extras={"councilPortrait":True})
    write_glb(path,doc,binary)


if __name__=="__main__":
    shape_face()
    skin_texture()
    with TemporaryDirectory() as temp:
        parts=Path(temp)
        export_mesh(parts/"WritingArm.glb",writing_arm(0),MATERIALS,poses={"Present":writing_arm(1)})
        export_mesh(parts/"Mantle.glb",garment(),MATERIALS)
        export_mesh(parts/"Lids.glb",eyelids(0),MATERIALS,poses={"Blink":eyelids(1)})
        export_mesh(parts/"Hair.glb",cropped_hair(),MATERIALS)
        pack_scribe(parts)
    scribe_mouth()
    export_mesh(MODELS/"roman_sealed_letter.glb",sealed_roll(),MATERIALS)
    export_mesh(MODELS/"roman_ochre_letter.glb",sealed_roll(amber=True),MATERIALS)
    detach_letters()
