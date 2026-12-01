"""Rebuild the Yumen cliff returns and the two working bridge states. Requires NumPy and Pillow."""
import json
from math import cos, pi, sin
from pathlib import Path
import struct
import re
import numpy as np

from gltf_mesh import Geometry, export_mesh, normalized

MODELS=Path(__file__).resolve().parents[2]/"assets/models"
STONE="Sandstone"
OAK="Adzed elm"
HEMP="Hemp binding"
BREAK="Torn heartwood"
PATCH="Sawed repair"
ROCKS={STONE:([1,1,1],"environment/strata.jpg",.94,"environment/strata_n.jpg")}
WOOD={
    OAK:([.97,.92,.86],"environment/yumen_trestle_elm.jpg",.86,None),
    PATCH:([.80,.69,.53],"environment/yumen_dressed_elm.jpg",.89,None),
    BREAK:([.85,.67,.47],"environment/grain_elm.jpg",.94,None),
    HEMP:([.81,.66,.47],"environment/grain_burlap.jpg",.95,None)}
# The 42-row front surveys are the original artist's registered control meshes.
# Keep their measured colour UVs and skyline. New flank geometry is regenerated.
COLUMNS={"pass_left_face":147,"pass_right_spur":112,
         "pass_roadstone":84,
         "pass_foreledge":105,"pass_curtain_base":84}


def front_surveys(path):
    raw=path.read_bytes()
    header=struct.unpack_from("<I",raw,12)[0]
    doc=json.loads(raw[20:20+header])
    binary=raw[28+header:]
    def read(key):
        a=doc["accessors"][key];view=doc["bufferViews"][a["bufferView"]]
        size={"VEC3":3,"VEC2":2,"SCALAR":1}[a["type"]]
        return np.frombuffer(binary,dtype="<f4" if a["componentType"]==5126 else "<u4",
                             count=a["count"]*size,offset=view.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,size)
    fronts={}
    for prim in doc["meshes"][0]["primitives"]:
        name=doc["materials"][prim["material"]]["name"]
        if name not in COLUMNS:continue
        count=42*COLUMNS[name]
        fields=[read(prim["attributes"][k])[:count] for k in ["POSITION","NORMAL","TEXCOORD_0","COLOR_0"]]
        indices=read(prim["indices"]).reshape(-1,3)
        fronts[name]=(*fields,indices[np.all(indices<count,axis=1)])
    assert set(fronts)==set(COLUMNS)
    return fronts


def bedrock(m, rng, x,z,base, height, rx,rz, *, angle=0, sides=48, beds=5, shade=1.0, saddle=False):
    """A buttress with jointed faces, recessed bedding planes, a tilted crown and a buried foot."""
    phase=rng.uniform(0,2*pi,8)
    t=np.linspace(0,2*pi,sides+1)
    # A few large planar joints and coves dominate each outline, rather than a circular footprint.
    noise=.087*np.sin(3*t+phase[0])+.064*np.cos(5*t+phase[1])+.045*np.sin(9*t+phase[2])
    rough=.025*np.sin(14*t+phase[3])+.016*np.cos(19*t+phase[4])
    u=np.sign(np.cos(t))*abs(np.cos(t))**.78
    v=np.sign(np.sin(t))*abs(np.sin(t))**.78
    crown=.073*np.sin(2*t+phase[5])+.057*np.cos(3*t+phase[4])+.029*np.sin(8*t+phase[6])
    joints=np.zeros_like(t)
    for theta in rng.uniform(0,2*pi,rng.integers(3,7)):
        joints+=np.exp(-((np.sin((t-theta)/2))/.077)**2)
    intervals=np.r_[0,np.cumsum(rng.uniform(.45,1.45,beds))]
    intervals/=intervals[-1]
    rows=[];colors=[]
    def layer(level, radius, dark):
        f=np.clip(level,0,1)
        outline=radius*(1+noise+rough*(.5+.5*f))-.060*joints*(.34+.66*f)
        ox=rx*u*outline+.065*rx*f*sin(phase[1]);oz=rz*v*outline
        y=base+height*(level+.046*(u*cos(phase[0])+v*sin(phase[0]))*f+crown*f**1.8)
        rows.append(np.stack((x+ox*cos(angle)-oz*sin(angle),y,z+ox*sin(angle)+oz*cos(angle)),-1))
        tone=shade*(dark-.053*np.minimum(joints,1)+.018*np.sin(5*t+phase[7]))
        colors.append(np.stack((tone,tone*.97,tone*.94),-1))
    layer(-.17,1.06,.78)
    for lo,hi in zip(intervals,intervals[1:]):
        r=1.02-.23*lo
        layer(lo+.018*(hi-lo),r-.044,.77)
        layer(lo+.15*(hi-lo),r+.008,.91)
        layer(hi-.10*(hi-lo),r-.014,1.0)
        layer(hi,r-.050,.95)
    layer(1.013,.62,1.0);layer(1.027,.25,.99)
    points=np.array(rows)
    if saddle:
        # The eastern defile cuts through the inner tips of these four spurs.
        # Its fall follows the valley floor beneath the distant gate sightline.
        xx,yy,zz=points.transpose(2,0,1)
        center=16.8+(-zz-20.)*.47+1.05*np.sin((zz+20.)*.14)
        dip=(2.6+np.clip((-zz-20.)*.055,0.,2.1))*np.exp(-((xx-center)/9.3)**4)
        yy-=dip*np.clip((yy-base)/height,0.,1.32)
    uv=np.stack(np.broadcast_arrays(t[None,:]*max(rx,rz)*.25,-points[:,:,1]*.47),-1)
    m.grid(STONE,points,uv,np.array(colors).reshape(-1,3),reverse=True)
    # Close the crown explicitly so the orbit can see the top.
    m.face(STONE,points[-1,:-1],[0,1,0],tint=shade)


def close_survey(m,name,parts):
    pos=parts[0].reshape(42,COLUMNS[name],3)
    crest,foot=pos[0].copy(),pos[-1].copy()
    if name=="pass_left_face":sweep=np.array([-4.1,.5,-1.6])
    elif name=="pass_right_spur":sweep=np.array([3.4,-3.9,-4.7])
    else:sweep=np.array([-.35,.01,-.78])
    t=np.linspace(0,1,len(crest))
    rows=[crest]
    for u in np.linspace(.055,1,17):
        pts=crest+sweep*u
        pts[:,1]+=(.16*np.sin(9*t+.5)+.105*np.sin(23*t)+.055*np.cos(41*t))*np.sin(pi*u)*min(1.8,np.linalg.norm(sweep)*.22)
        pts[:,1]-=.17*np.linalg.norm(sweep)*u*u
        rows.append(pts)
    rim=rows[-1]
    reach=.75
    for u in np.linspace(.06,1,15):
        pts=rim.copy()+sweep*(u**1.35*reach)
        pts[:,1]=rim[:,1]*(1-u)+np.minimum(foot[:,1]-2.0,-1.8)*u
        rows.append(pts)
    points=np.array(rows)
    uv=np.stack((points[:,:,0]*.37+points[:,:,2]*.26,-points[:,:,1]*.43),-1)
    mat=STONE
    m.grid(mat,points,uv,reverse=np.cross(points[0,1]-points[0,0],points[1,0]-points[0,0])[1]<0)
    # The bottom of a painted mountain in the master view often ends well above the
    # river. Continue it to the valley floor so a side view never sees sky beneath it.
    apron=[]
    for u in np.linspace(0,1,15):
        pts=foot.copy()
        pts[:,0]+=(.10+.06*np.sin(17*t))*u
        pts[:,2]+=u*.23
        pts[:,1]=foot[:,1]*(1-u)+np.minimum(foot[:,1]-1.0,-4.1)*u
        apron.append(pts)
    apr=np.array(apron)
    m.grid(mat,apr,np.stack((apr[:,:,0]*.35,-apr[:,:,1]*.4),-1))
    # Ground contact and the end faces also need stone if the camera comes round behind.
    for i in (0,-1):
        edge=points[:,i]
        m.face(mat,np.vstack((foot[i]-[0,.46,0],crest[i],edge[1:])),[-1 if i==0 else 1,0,0])


def edge_colours():
    # The original photo crops include foreground cliffs at their far edges.
    # Continue the unobstructed distant strata around those otherwise hidden edges.
    from PIL import Image
    wood=np.asarray(Image.open(MODELS/"environment/grain_elm.jpg").convert("RGB"),dtype=float)
    grain=.27*wood[:,:,0]+.60*wood[:,:,1]+.13*wood[:,:,2]
    worn=np.stack((grain*.98+27,grain*.91+23,grain*.80+19),-1)
    Image.fromarray(np.uint8(np.clip(worn,0,255))).save(MODELS/"environment/yumen_trestle_elm.jpg",quality=94)
    color=np.stack((.92*grain+61,.85*grain+49,.73*grain+37),-1)
    Image.fromarray(np.uint8(np.clip(color,0,255))).save(MODELS/"environment/yumen_dressed_elm.jpg",quality=94)
    original=Image.open(MODELS.parents[1]/"docs/art/western-pass.jpg").convert("RGB")
    crop=original.crop(tuple(round(k*original.width/1672) for k in (539,244,728,333)))
    crop.save(MODELS/"environment/yumen_distant_rock.jpg",quality=94)
    for name,(left,right) in {"pass_far_range":(.13,.83),"pass_middle_range":(.17,.83),"pass_inner_valley":(.19,.90)}.items():
        im=np.asarray(Image.open(MODELS/("environment/"+name+".jpg")).convert("RGB"))
        xx=np.arange(im.shape[1]);a=int(left*len(xx));b=int(right*len(xx))
        src=np.where(xx<a,2*a-xx,np.where(xx>b,2*b-xx,xx)).clip(0,len(xx)-1)
        Image.fromarray(im[:,src]).save(MODELS/("environment/yumen_"+name+".jpg"),quality=94)


def ranges(m,surfaces):
    """Loft a continuous mountain floor through the three measured ridges."""
    ridges=json.loads(Path(__file__).with_name("yumen_ridgelines.json").read_text())
    xs=np.linspace(-118,118,345)
    rng=np.random.default_rng(4621)
    crests=[]
    regions=[("pass_inner_valley",(.289,.152,.544,.321)),
             ("pass_middle_range",(.273,.119,.554,.229)),("pass_far_range",(.274,.079,.612,.165))]
    for j,(name,_) in enumerate(regions):
        p=np.array(ridges[name]);p=p[np.argsort(p[:,0])]
        distance=np.maximum.reduce([p[0,0]-xs,xs-p[-1,0],np.zeros_like(xs)])
        wing=smooth(0,18,distance)
        z=np.interp(xs,p[:,0],p[:,2])+wing*(3.2*np.sin(xs*.14+j)+2.6*np.sin(xs*.32-.6*j))
        h=np.interp(xs,p[:,0],p[:,1])*(1-wing)+(6.3+j*3.3)*wing
        for spacing,amplitude in [(16.3,4.3),(6.8,1.65),(2.4,.79),(1.1,.32)]:
            knots=np.arange(-138,140,spacing)
            h+=wing*amplitude*np.interp(xs,knots,rng.uniform(-1,1,len(knots)))
        h+=wing*1.7*np.maximum(0,np.sin(xs*.24+j))**2.6
        crests.append((z,h))
    previous_z=np.full_like(xs,-20.);previous_y=np.full_like(xs,-5.)
    for j,((name,_),(top_z,top_y)) in enumerate(zip(regions,crests)):
        plate={"pass_inner_valley":(289,152,544,349),"pass_middle_range":(273,119,554,257),"pass_far_range":(274,79,612,193)}[name]
        mat="Valley horizon "+str(j)
        surfaces[mat]=([1,1,1],"environment/yumen_"+name+".jpg",.96,None)
        t=np.linspace(0,1,45)[:,None];zz=previous_z*(1-t)+top_z*t
        folds=(.24*np.cos(xs*.65+zz*.44)+.62*np.sin(.43*xs+.19*zz)+.76*np.sin(.15*xs-.4*zz))
        buttresses=np.maximum(0,np.cos(.49*xs+.074*zz+.44*np.sin(.31*zz)))**2.4
        h=previous_y+(top_y-previous_y)*t**(.93+.27*np.sin(.22*xs)[None,:])
        local=xs[None,:]+2.1*np.sin(zz*.14+j)+1.4*np.sin(zz*.33+xs[None,:]*.12)
        washes=np.maximum(0,np.cos(local*.68)+.19*np.cos(zz*.4+local*.31))**3
        seams=np.maximum(0,np.cos(1.71*local+.24*zz+np.sin(.53*zz)))**5
        gullies=np.minimum(1.6,.81*washes+.24*seams)
        h+=(folds+2.4*buttresses-1.85*gullies)*np.sin(pi*t)
        X=np.broadcast_to(xs,zz.shape);p=np.stack((X,h,zz),-1)
        # Project the original illustration onto the surveyed mountains only where it has coverage.
        # The texture coordinates are left unclamped; the shader fades out cropped edges.
        f=288/np.tan(np.deg2rad(21));q=p-np.array([-.8,2.58,20.15])
        sn,cs=np.sin(np.deg2rad(5)),np.cos(np.deg2rad(5))
        d=-q[:,:,1]*sn-q[:,:,2]*cs
        u=512+f*q[:,:,0]/d;v=288+f*(-q[:,:,1]*cs+q[:,:,2]*sn)/d
        a,b,c,e=plate
        uv=np.stack(((u-a)/(c-a),(v-b)/(e-b)),-1)
        visibility=np.ones_like(h)
        for step in [2,4,7,12]:
            neighbor=np.roll(h,step,axis=1)
            visibility=np.minimum(visibility,1-.32*np.clip((neighbor-h)/(.52*step),0,1))
        m.grid(mat,p,uv,np.repeat(visibility[:,:,None],3,axis=2).reshape(-1,3))
        previous_z=top_z;previous_y=top_y
    back=np.array([np.stack((xs,previous_y-g*14,previous_z-g*15),-1) for g in np.linspace(0,1,9)])
    m.grid("Mesa haze",back,back[:,:,[0,2]]*.23)


def canyon():
    path=MODELS/"yumen_canyon.glb"
    originals=front_surveys(path)
    surfaces={**ROCKS,"Mesa haze":([.83,.73,.67],"environment/strata.jpg",.99,None)}
    rng=np.random.default_rng(7316)
    m=Geometry()
    for name,parts in originals.items():
        m.parts[name].append(parts)
        texture=name+".jpg"
        surfaces[name]=([1,1,1],"environment/"+texture,.97,None)
        close_survey(m,name,parts)
    ranges(m,surfaces)
    # The west wall retreats in shelves at the high-road turn. Each tongue is behind the road.
    masses=[
        (-13.7,4.2,-.6,9.05,3.3,4.2,-.32),(-13.1,8.7,-.7,7.15,3.7,3.2,.37),
        (-13.8,5.6,-.8,8.3,4.6,6.5,.32),(-12.9,-1.8,-1.1,7.0,4.1,4.5,-.29),
        (-12.50,-7.0,-.6,4.30,2.45,3.1,.42),(-11.95,-8.55,-.3,2.60,1.50,1.85,.18),
        (-15.7,-7.8,-1.8,6.7,5.3,5.0,.32),(-18.9,-16,-2.0,7.0,6.0,8.9,-.36),
        (-23,-23,-2.5,9.0,5.8,8.4,.32),(-30,-33,-3,9.7,10.5,10,.4),
        (-38,-52,-4,11.7,12,16,.32),(-48,-68,-6,15,14,16.5,-.4),
        (-17.2,14.4,-1,6.1,6.7,6.7,.34),(-20.1,22,-2,4.7,8.4,7.4,.64),
        (20,1.6,-1,5.9,5.9,7.6,.4),(19.5,-10.5,-1.4,6.4,6.9,8.4,-.45),
        (23,-21,-1.8,8.7,8,8.4,.25),(29,-34,-2.3,9.4,8.3,11,.4),
        (37,-46,-2,12.6,10.4,12.5,-.43),(41,-64,-4.4,14.8,13.3,17,.04),
        (24,15,-1.1,5.0,7.0,7.5,.4)]
    for j,(x,z,base,h,rx,rz,angle) in enumerate(masses):
        bedrock(m,rng,x,z,base,h,rx,rz,angle=angle,shade=rng.uniform(.82,1),saddle=x>20 and z<=-20)
        # Talus tongues follow the foot; keep the routes and the sightline through the gate open.
        inward=1 if x<0 else -1
        for k in range(8):
            zz=z+rng.uniform(-.76,.76)*rz
            xx=x+inward*rx*rng.uniform(.68,.98)
            if -10.6<xx<13 and -14<zz<12:continue
            radius=rng.uniform(.30,1.25)
            bedrock(m,rng,xx,zz,base+.45,radius*rng.uniform(.8,1.7),radius,radius*.78,
                    angle=rng.uniform(0,pi),sides=12,beds=2,shade=.88)
    # The far skyline spans the full orbit, including both ends of the surveyed distant faces.
    angle=np.linspace(0,2*pi,541);rng=np.random.default_rng(3281)
    for level,(radius,ybase,thickness) in enumerate([(94,6.7,13),(124,10.0,17)]):
        phases=rng.uniform(0,2*pi,6)
        ridges=sum(a*np.sin(angle*f+p) for a,f,p in zip([2.5,1.45,1.6,.87,.46,.24],[3,7,12,23,41,73],phases))
        profile=ybase+ridges+2.9*np.abs(np.sin(4*angle+phases[2]))
        southern=np.maximum(0,np.cos(angle-.16))**18
        profile+=(-4.7+level*1.65)*southern
        rows=[];tones=[]
        for g in np.linspace(0,1,35):
            radial=radius-26+g*(26+thickness)
            r=radial+2.1*np.sin(5*angle+g*.9)
            az=angle*radius+.77*np.sin(angle*11+radial*.25)+1.18*np.sin(radial*.14)
            gullies=np.maximum(0,np.cos(az*.61)+.12*np.sin(radial*.35))**3
            ridge=np.maximum(0,np.cos(az*.25+.31*np.sin(radial*.4)))**2
            y=-8+(profile+8)*g**1.5+(2.4*ridge-2.5*gullies+.46*np.sin(az*.72-radial*.62))*np.sin(pi*g)
            rows.append(np.stack((r*np.sin(angle),y,r*np.cos(angle)),-1))
            tones.append(np.clip(.90+.10*g-.16*gullies*np.sin(pi*g),.67,1))
        p=np.array(rows);uv=np.stack((np.broadcast_to(angle*19,p.shape[:2]),-p[:,:,1]*.18),-1)
        m.grid("Mesa haze",p,uv,np.repeat(np.array(tones)[:,:,None],3,axis=2).reshape(-1,3),reverse=True)
    export_mesh(path,m,surfaces)

def timber(m, surface, start,end,width,depth,seed, *, wet=False):
    """Hewn octagonal cross section, a slight swept axis and end grain."""
    rng=np.random.default_rng(seed)
    a,b=np.array(start),np.array(end)
    axis=normalized(b-a);length=np.linalg.norm(b-a)
    ref=[0,1,0] if abs(axis[1])<.83 else [0,0,1]
    across=normalized(np.cross(axis,ref));up=normalized(np.cross(across,axis))
    outline=np.array([[-.37,-.5],[.37,-.5],[.5,-.34],[.5,.34],[.36,.5],[-.37,.5],[-.5,.35],[-.5,-.35],[-.37,-.5]])
    shape=outline*rng.uniform(.96,1.04,outline.shape);shape[-1]=shape[0]
    shift=rng.uniform(0,1,2);rows=[];hues=[]
    for t in [0,.022,.18,.41,.68,.94,1]:
        neck=.96 if t in (0,1) else 1
        mid=a+(b-a)*t+across*min(.019,width*.047)*sin(pi*t)
        rings=mid+across[None,:]*shape[:,:1]*width*neck+up[None,:]*shape[:,1:]*depth*neck
        rows.append(rings)
        if wet:
            world_z=1.84-rings[:,0]*sin(.32)+rings[:,2]*cos(.32)
            damp=np.clip((rings[:,1]-channel(world_z)[2]+.035)*3.7,0,1)
        else:damp=np.ones(len(rings))
        value=(.53+.47*damp)*(1-.11*(1-t)*t)*rng.uniform(.97,1)
        hues.append(np.repeat(value[:,None],3,axis=1))
    points=np.array(rows)
    du=np.linspace(0,1.8*(width+depth),9)
    uv=np.stack((np.broadcast_to((np.array([0,.022,.18,.41,.68,.94,1])*length*.58+shift[0])[:,None],points.shape[:2]),
                 np.broadcast_to(du[None,:]+shift[1],points.shape[:2])),-1)
    for side in range(8):
        span=slice(side,side+2)
        m.grid(surface,points[:,span],uv[:,span],np.array(hues)[:,span].reshape(-1,3),reverse=True)
    for idx,n in [(0,-axis),(-1,axis)]:m.face(BREAK,points[idx,:-1],n,outline[:-1]*.45+shift,tint=.86)


def tie(m,center,axis,width,height,seed):
    x,y,z=center
    for n in range(3):
        t=np.linspace(0,2*pi,19)
        u=np.sign(np.cos(t))*abs(np.cos(t))**.64*width
        v=np.sign(np.sin(t))*abs(np.sin(t))**.64*height
        travel=.014*n+.0043*t+.006*np.cos(2*t+seed)
        if axis=="z":points=np.stack((x+u,y+v,z+travel),-1)
        else:points=np.stack((x+u,y+travel,z+v),-1)
        m.tube(HEMP,points,.009,6)


PROFILE=(MODELS.parents[1]/"scripts/terrain/yumen_pass.gd").read_text()
STATIONS,CENTRES,WIDTHS=(json.loads(re.search(r"const "+name+r" := (\[.*?\])",PROFILE).group(1))
                         for name in ["RIVER_STATIONS","RIVER_CENTRE","WET_WIDTH"])


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


CHUTE_FOOT,CHUTE_HEAD=(float(re.search(r"const "+name+r" := ([0-9.]+)",PROFILE).group(1))
                       for name in ["CHUTE_FOOT","CHUTE_HEAD"])


BEND=tuple(float(v) for v in re.search(r"const UPPER_BEND := Vector3\((.*?)\)",PROFILE).group(1).split(","))


def channel(z):
    c=np.interp(z,STATIONS,CENTRES)-.46*np.exp(-((z-2)/3.7)**2)-BEND[2]*np.exp(-((z-BEND[0])/BEND[1])**2)
    w=np.interp(z,STATIONS,WIDTHS)*(1+.48*np.exp(-((z-1.25)/4.7)**2))
    run=(z-CHUTE_FOOT)/(CHUTE_HEAD-CHUTE_FOOT)
    depth=1.43*(1.-.46*smooth(.02,.47,run)-.54*smooth(.53,.99,run))
    water=-.57-np.maximum(0,1.4-z)*.028-depth
    return c,w,water,depth


def ground(x,z):
    c,w,water,depth=channel(z);u=np.abs(x-c)/w
    ripple=np.sin(x*2.7+.34*np.sin(z))*np.cos(z*1.8)*.036+np.sin(x*.65+z*.39)*.089
    bank=np.where(x>c,.63+.032*x-.030*z,.21+.34*np.exp(-((x+4)/3.8)**2-((z-4)/6)**2))+ripple
    bed=np.where(u<1,-.57-.35*np.maximum(0,1-u**1.7),-.57+(bank+.57)*smooth(1,1.91,u))
    fall=np.maximum(0,1.4-z)*(.028+(.29*np.exp(-((x+4)/10.5)**2)-.028)*smooth(.90,1.80,u))
    natural=(bed-fall-depth*(1-smooth(.77,1.61,u))+
            4.6*np.exp(-((x+10.7)/2.6)**2-((z+7.2)/4)**2)+.72*np.exp(-((x+7.85)/1.85)**2-((z+10.42)/3.1)**2)+
            .84*np.exp(-((x+2.5+.60*(z-3))/2.1)**2)*smooth(3,9,z)*(1-smooth(11,15,z)))
    along=x*cos(.32)-(z-1.84)*sin(.32)
    side=x*sin(.32)+(z-1.84)*cos(.32)
    fill=smooth(2.85,3.16,along)*(1-smooth(3.38,4.55,along))*(1-smooth(.86,1.27,np.abs(side)))
    return natural+fill*(.38+.042*along-natural)


def creek():
    rng=np.random.default_rng(896)
    m=Geometry();wet_stones=[]
    z=np.linspace(-13.5,8.1,151);c,w,water,_=channel(z)
    for side in [-1,1]:
        outer=c+side*w*(1.77+.058*np.sin(1.46*z+.32*side))
        top=ground(outer,z)-.07
        rows=[];tones=[]
        for t in np.linspace(0,1,32):
            # Inclined joints cut across the bedding and leave small undercut shelves.
            joints=np.maximum(0,np.cos(2.62*z+2.6*t+.44*np.sin(1.32*z)))**12
            bed=np.sin(2*pi*(3.12*t+.065*z+.14*np.sin(1.06*z)))
            inset=(.036*bed+.052*np.maximum(0,bed)**4+.086*joints)*np.sin(pi*t)
            x=c+side*w*(.62+1.15*t**1.77+inset)
            y=(water-.41)*(1-t)+top*t+.065*np.sin(pi*t)*np.sin(1.75*z+t)
            rows.append(np.stack((x,y,z),-1))
            tone=np.clip(.75+.22*smooth(-.13,.40,y-water)-.16*joints*np.sin(pi*t),.47,1)
            tones.append(np.stack((tone,tone*.97,tone*.92),-1))
        pts=np.array(rows);uv=np.stack((pts[:,:,2]*.43+.077*pts[:,:,1],-pts[:,:,1]*.56+.027*pts[:,:,2]),-1)
        m.grid(STONE,pts,uv,np.array(tones).reshape(-1,3),reverse=side<0)
        for j in range(90):
            zz=rng.uniform(-12.8,7.6);cc,ww,wl,dep=channel(zz);radius=rng.uniform(.09,.38)
            rim=rng.uniform(1.61,2.12) if j%3 else rng.uniform(.50,.85)
            xx=cc+side*ww*rim;yy=ground(xx,zz)
            if rim<1:
                yy=wl-radius*rng.uniform(.50,.90)
                wet_stones.append((xx,zz,radius*.71))
            bedrock(m,rng,xx,zz,yy-radius*.16,radius*rng.uniform(.58,1.15),radius,radius*rng.uniform(.56,1.12),
                    angle=rng.uniform(0,pi),sides=12,beds=2,shade=rng.uniform(.72,.96))
        for j in range(17):
            zz=rng.uniform(-8,4.2);cc,ww,wl,_=channel(zz);t=rng.uniform(.30,.78)
            radius=rng.uniform(.22,.61)
            xx=cc+side*ww*(.66+1.04*t**1.6)
            yy=wl+(ground(cc+side*ww*1.69,zz)-wl)*t
            bedrock(m,rng,xx+side*radius*.64,zz,yy-radius*.48,radius*.85,radius,radius*1.17,
                    angle=rng.uniform(0,pi),sides=13,beds=2,shade=rng.uniform(.79,.95))
    # A gravel shoal and a few broad tops break the water surface under the bridge.
    for j in range(34):
        zz=rng.uniform(-8.2,3.2);cc,ww,wl,_=channel(zz)
        xx=cc+ww*rng.uniform(-.73,.73);r=rng.uniform(.044,.19)
        wet_stones.append((xx,zz,r*.85))
        bedrock(m,rng,xx,zz,wl-r*.34,r*.71,r,r*.78,angle=rng.uniform(0,pi),sides=9,beds=1,shade=.67)
    # Low shoals steer the flow at the head of the chute and along the outer bank.
    for j in range(58):
        zz=rng.uniform(4.45,14.7)
        cc,ww,wl,_=channel(zz)
        side=1 if j%3 else -1
        across=rng.uniform(.58,.99) if j%6 else rng.uniform(.08,.47)
        xx=cc+side*ww*across
        radius=rng.uniform(.095,.285)*(.84+across*.33)
        wet_stones.append((xx,zz,radius*.84))
        base=ground(xx,zz)-.06
        bedrock(m,rng,xx,zz,base,max(.08,wl+radius*.20-base),radius,radius*.60,
                angle=rng.uniform(0,pi),sides=12,beds=2,shade=.76)
    # Broken shelves are rooted in the channel bed. Gaps across each lip leave
    # a route for the current rather than a continuous dam across the pass.
    for zz,stations in [(4.23,[-.94,-.65,-.37,.46,.72]),(5.92,[-.75,-.55,.04,.23,.89])]:
        for fraction in stations:
            z0=zz+rng.uniform(-.18,.18)
            cc,ww,wl,_=channel(z0)
            x0=cc+ww*fraction
            base=ground(x0,z0)-.11
            radius=rng.uniform(.23,.43)
            wet_stones.append((x0,z0,radius*.84))
            bedrock(m,rng,x0,z0,base,max(.17,wl-base+rng.uniform(.025,.095)),radius,radius*.65,
                    angle=rng.uniform(-.4,.4),sides=15,beds=3,shade=.73)
    # The viewpoint stands on the shelf north of the bridge. Fractured plates
    # follow its edge; their buried bases leave the east wheel approach alone.
    shelves=[(2.49,-2.85,.38,.72,.43,.32),(2.62,-2.28,.27,.57,.49,-.29),
             (2.38,-1.77,.22,.51,.39,.21),(3.02,-2.66,.17,.48,.32,-.12),
             (2.78,-3.32,.17,.61,.32,.38),(2.11,-1.50,.17,.40,.30,-.47)]
    for x0,z0,high,radius,depth,angle in shelves:
        slab=Geometry()
        base=ground(x0,z0)-.125
        bedrock(slab,rng,x0,z0,base,high,radius,depth,angle=angle,
                sides=13,beds=2,shade=rng.uniform(.76,.91))
        drift=rng.uniform(-.082,.082)
        for points,_,uv,colours,faces in slab.parts[STONE]:
            p=points.copy()
            rise=np.clip((p[:,1]-base)/high,0,1)
            p[:,1]+=rise*(drift+.19*(p[:,0]-x0)-.16*(p[:,2]-z0))
            p[:,0]+=.084*rise
            m.add(STONE,p,faces,uv,colours)
    for _ in range(48):
        x0=rng.uniform(2.3,3.91)
        z0=rng.uniform(-3.80,-1.49)
        radius=rng.uniform(.044,.122)
        bedrock(m,rng,x0,z0,ground(x0,z0)-.023,radius*.69,radius,radius*.73,
                angle=rng.uniform(0,pi),sides=9,beds=1,shade=rng.uniform(.73,.94))
    # A baked flow map follows stones in this very mesh. Channels store the contact
    # shadow, broken water just upstream, and the curved wake below each stone.
    from PIL import Image
    xz=np.meshgrid(np.linspace(-5,10,540),np.linspace(-13,16,1044))
    x,zgrid=xz;shadow=np.zeros_like(x);foam=shadow.copy();wake=shadow.copy()
    for xx,zz,r in wet_stones:
        dx=(x-xx)/r;dz=(zgrid-zz)/r
        radial=np.sqrt(dx*dx+(dz/.81)**2)
        shadow=np.maximum(shadow,np.exp(-.67*radial**2))
        rim=np.exp(-((radial-1.10)/.32)**2)*(.51+.49*np.clip(dz,0,1))
        tail=np.exp(-((np.abs(dx)-(.60-.13*dz))/.42)**2)*np.exp(-((dz+1.9)/1.8)**2)
        foam=np.maximum(foam,.86*rim+.55*tail)
        wake=np.maximum(wake,np.exp(-((dz+2.5)/2.5)**2-(dx/1.6)**2))
    packed=np.stack((shadow,foam,wake),-1)
    Image.fromarray(np.uint8(255*np.clip(packed,0,1))).save(MODELS/"environment/yumen_shoal.png",optimize=True)
    dressed=Geometry()
    wet_rock="Water-worn sandstone"
    for points,normals,uv,tints,faces in m.parts[STONE]:
        heights=points[:,1]-channel(points[:,2])[2]
        damp=1.-smooth(-.02,.25,heights)
        shade=tints*(1.-damp[:,None]*[.37,.32,.27])
        below=heights[faces].mean(1)<.12
        for material,subset in [(STONE,faces[~below]),(wet_rock,faces[below])]:
            if not len(subset):continue
            used,remap=np.unique(subset.ravel(),return_inverse=True)
            dressed.parts[material].append((points[used],normals[used],uv[used],shade[used],remap.reshape(-1,3)))
    texture="environment/yumen_sandstone.jpg"
    export_mesh(MODELS/"yumen_gorge.glb",dressed,{STONE:([.94,.91,.86],texture,.91,None),
                                                 wet_rock:([.89,.90,.89],texture,.39,None)})


def bridge():
    m=Geometry()
    def deck(x):return .38+.042*x
    for side,(start,end) in enumerate([(-3.19,-1.026),(-.414,3.19)]):
        stakes=[-3.08,-2.23,-1.40] if side==0 else [-.29,.67,1.57,2.45,3.08]
        for edge in [-1,1]:
            z=edge*.785
            for j,x in enumerate(stakes):
                timber(m,OAK,(x,deck(x)-.12,z),(x+.014*sin(7*x),deck(x)+.56,z),.095,.10,80+j)
                tie(m,(x,deck(x)+.16,z),"y",.061,.059,j)
            for j,h in enumerate([.19,.43]):
                timber(m,OAK,(start,deck(start)+h,z),(end,deck(end)+h,z),.059,.080,113+j)
            for x in [start+.15,end-.15]:
                m.tube(HEMP,[(x,deck(x)+.15,z),(x+.015,deck(x)+.10,z+.014),(x+.026,deck(x)+.06,z+.01)], [.01,.008,.003],5)
        for j,z in enumerate([-.61,0,.61]):
            timber(m,OAK,(start,deck(start)-.13,z),(end,deck(end)-.13,z),.21,.20,342+9*side+j)
    # One older cross-span tie remains below the broken road surface. Repair keeps
    # it in place and fits the new deck stringers above it.
    timber(m,OAK,(-1.71,deck(-1.71)-.305,.29),(.21,deck(.21)-.298,.38),.135,.153,453,wet=True)
    for x in [-1.48,-.14]:
        tie(m,(x,deck(x)-.31,.30),"y",.085,.094,36)
    for j,x in enumerate([-2.65,-1.44,1.52,2.81]):
        y=deck(x)
        for edge in [-1,1]:
            z=edge*.60
            timber(m,OAK,(x+.045,-4.21,z+edge*.07),(x,y-.32,z),.235,.25,518+j,wet=True)
            toward=-1 if x>0 else 1
            timber(m,OAK,(x,y-1.49,z),(x+.48*toward,y-.26,z),.112,.147,379+j,wet=True)
            tie(m,(x,y-1.23,z),"y",.135,.14,112+j)
        timber(m,OAK,(x,y-.29,-.90),(x,y-.29,.90),.275,.20,696+j)
        for z in [-.79,.78]:tie(m,(x,y-.27,z),"z",.144,.124,20+j)
        # Cross-bracing is visible below the deck rather than obscuring the road.
        timber(m,OAK,(x,-1.05,-.58),(x,y-.36,.61),.118,.134,712+j)
    # Battered sandstone cheeks retain the raised approach beside the running boards.
    rng=np.random.default_rng(795)
    for side in [-1,1]:
        for level in range(4):
            for j in range(4):
                x=3.06+.29*j+.08*(level%2)
                z=side*(.91+.13*(x-3.06)+.045*(3-level))
                y=deck(x)-.22*(4-level)
                bedrock(m,rng,x,z,y,.24,.21,.16,angle=rng.uniform(-.35,.35),sides=9,beds=1,shade=.85)
    export_mesh(MODELS/"yumen_bridge_abutments.glb",m,{**WOOD,STONE:([.84,.78,.69],"environment/yumen_sandstone.jpg",.95,None)})

    m=Geometry()
    for j,z in enumerate([-.61,0,.61]):
        timber(m,PATCH,(-1.24,deck(-1.24)-.13,z),(-.23,deck(-.23)-.13,z),.209,.199,806+j)
        for x in [-1.18,-.31]:
            tie(m,(x,deck(x)-.13,z),"y",.12,.12,22+j)
    for z in [-.785,.785]:
        for j,h in enumerate([.19,.43]):
            timber(m,PATCH,(-1.04,deck(-1.04)+h,z),(-.40,deck(-.40)+h,z),.062,.079,825+j)
        timber(m,PATCH,(-.76,deck(-.76)-.1,z),(-.75,deck(-.75)+.57,z),.094,.10,833)
    export_mesh(MODELS/"yumen_bridge_splice.glb",m,WOOD)

    rng=np.random.default_rng(517)
    m=Geometry()
    for x,direction in [(-1.026,1),(-.414,-1)]:
        for z,h,r in [(-.61,-.13,.083),(0,-.13,.08),(.61,-.13,.083),(-.785,.43,.031),(.785,.43,.031),(-.785,.19,.027),(.785,.19,.027)]:
            for _ in range(7):
                point=np.array([x,deck(x)+h+rng.uniform(-r,r),z+rng.uniform(-r,r)])
                tip=point+[direction*rng.uniform(.065,.23),rng.uniform(-.081,.026),rng.uniform(-.04,.04)]
                m.tube(BREAK,[point,(point+tip)*.5+[0,-.008,.003],tip],[r*.31,r*.21,.0015],5)
        # A broken plank pinned to the far stringer slumps into the opening.
        p=np.array([x-direction*.055,deck(x)-.015,.61])
        timber(m,OAK,p,p+[direction*.16,-.31,-.66],.135,.057,750 if direction>0 else 728)
        # A retained wedge of a split board lies lower than the undamaged floor.
        for i,z in enumerate([-.36,.15,.45]):
            tip=np.array([x+direction*(.106+.023*i),deck(x)-.085-.045*i,z-.033])
            stump=np.array([x-direction*.073,deck(x)-.034,z])
            timber(m,BREAK,stump,tip,.064-.01*i,.025,920+i+8*int(direction>0))
        for z in [-.78,.78]:
            t=np.linspace(0,1,19)
            line=np.stack((x+direction*(.027+.09*np.sin(t*2.7)),deck(x)+.19-.48*t,z+.056*np.sin(2.6*t)),-1)
            m.tube(HEMP,line,np.linspace(.012,.005,len(t)),7)
            for j in [-1,0,1]:
                m.tube(HEMP,[line[-3],line[-1],line[-1]+[j*.022,-.06,.006*j]],[.004,.003,.001],4)
    export_mesh(MODELS/"yumen_bridge_break.glb",m,WOOD)

    m=Geometry()
    timber(m,OAK,(0,0,-.852),(0,0,.852),.168,.068,629)
    # Square dowels attach each board to the outside stringers.
    for z in [-.61,.61]:m.box(BREAK,(0,.034,z),(.027,.004,.025),.002,.64)
    export_mesh(MODELS/"yumen_deck_board.glb",m,WOOD)


def upstream_ranges():
    """Build the valley returns seen beyond the timber uprights from the creek."""
    ranges=Geometry()
    rows=[
        (27.,5.1,[.79,.72,.67],[0,1.3,3.85,5.37,4.92,3.32,4.36,5.8,5.2,0]),
        (41.,7.3,[.76,.71,.70],[0,1.0,3.90,5.09,6.87,6.32,5.95,7.1,6.7,0]),
        (58.,8.8,[.70,.68,.74],[0,1.54,4.3,7.0,8.5,7.81,8.73,9.2,9.38,0]),
    ]
    stations=[.6,3.2,5.3,7.5,9.2,12.7,15.7,18.4,26.9,39.]
    mats={}
    for row,(station,spread,tint,heights) in enumerate(rows):
        name=f"Upstream range {row+1}"
        mats[name]=(tint,"environment/yumen_distant_rock.jpg",.98,None)
        x,t=np.meshgrid(np.linspace(stations[0],stations[-1],157),np.linspace(-1.78,1.78,63))
        z=station+spread*t+.35*np.sin(.41*x+row)+1.13*np.cos(.16*x-row)
        shoulder=x+1.3*t+.26*np.sin(2.2*t)
        crest=np.interp(shoulder,stations,heights)
        profile=np.maximum(0.,1.-abs(t)*(.60+.08*np.cos(x*.19+row)))**1.29
        joints=np.abs(np.sin(.59*x+.43*t+row))**4
        flutes=(.13*np.cos(x*2.09+.72*t)-.43*joints+.19*np.sin(.91*x+t))
        tapered=smooth(stations[0],2.9,x)*(1.-smooth(32,39,x))
        y=-.82+tapered*profile*(crest+flutes)
        tone=np.clip(.97-.16*joints+.084*np.sin(1.3*z-.3*x),.67,1.)
        p=np.stack([x,y,z],-1)
        ranges.grid(name,p,np.stack([x*.17,z*.17],-1),tint=tone.ravel()[:,None],reverse=True)
    export_mesh(MODELS/"yumen_upstream_ranges.glb",ranges,mats)


if __name__=="__main__":
    edge_colours()
    canyon()
    creek()
    bridge()
    upstream_ranges()
