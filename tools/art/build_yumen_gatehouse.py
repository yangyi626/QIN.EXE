"""Rebuild the hip roof and bracket gallery over the surveyed Yumen masonry."""
import numpy as np
from gltf_mesh import Geometry, export_mesh, normalized
from build_harbor_navigator import load_glb, array
from build_yumen_pass import MODELS
from PIL import Image

FORT = MODELS / "yumen_fort.glb"
WOOD = "Gallery elm"
TILE = "Fired grey tile"
CAP = "Weathered ridge cap"
UP = np.array([0., 1., 0.])
# Corners run round the eaves from the western end of the player-facing pitch.
EAVES = np.array([[6.829, 6.52, -4.961], [12.737, 6.79, -2.161],
                  [15.05, 6.36, -4.23], [9.0, 6.43, -6.95]])
RIDGE = np.array([[9.055, 7.60, -5.533], [12.751, 7.80, -3.876]])


def retain_fort(geo,source):
    doc, blob = load_glb(source)
    mats = {}
    def image_uri(texture):
        if texture is not None:
            return doc["images"][doc["textures"][texture["index"]]["source"]]["uri"]
    for primitive in doc["meshes"][0]["primitives"]:
        material = doc["materials"][primitive["material"]]
        name = material["name"]
        if name not in ("pass_gate_masonry", "Rammed earth", "Lintel", "Weathered wood"):
            continue
        pbr = material["pbrMetallicRoughness"]
        mats[name] = (pbr["baseColorFactor"][:3], image_uri(pbr.get("baseColorTexture")),
                      pbr["roughnessFactor"], image_uri(material.get("normalTexture")))
        vertices, normals, uv, colors = [array(doc, blob, primitive["attributes"][k])
                                         for k in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0")]
        faces = array(doc, blob, primitive["indices"]).reshape(-1, 3)
        if name == "Lintel":
            # Discard the first survey's four-corner roof sheet behind the new hips.
            tri=vertices[faces]
            # The original survey used the same thick piece for a door lintel
            # and for both mid-height rails. Keep the door; the rails are re-cut below.
            lower_rail=(tri[:,:,1].min(1)>5.25)&(tri[:,:,1].max(1)<5.41)
            faces=faces[(tri[:,:,1].max(1)<6.32)&~lower_rail]
        if name == "Weathered wood":
            tri = vertices[faces]
            # Retain the gate doors and the surveyed load-bearing columns.
            # Both standard poles are rebuilt with crosspieces matched to the painting.
            # The east pole stands against a wider column at the same height.
            # Only the narrow mast faces fit inside this footprint.
            east=(tri[:,:,0].min(1)>12.77)&(tri[:,:,0].max(1)<12.89)
            east&=(tri[:,:,2].min(1)>-2.09)&(tri[:,:,2].max(1)<-1.98)
            pole=(tri[:,:,0].max(1)<7.05)|east
            centers=tri.mean(1)
            extra_post=np.zeros(len(faces),dtype=bool)
            for x,z in [(8.52,-4.16),(10.0,-3.48)]:
                extra_post|=(abs(centers[:,0]-x)<.125)&(abs(centers[:,2]-z)<.17)&(tri[:,:,1].min(1)>5.0)
            faces = faces[(tri[:,:,1].max(1)<6.30)&~pole&~extra_post]
        used, indices = np.unique(faces, return_inverse=True)
        geo.parts[name].append((vertices[used], normals[used], uv[used], colors[used], indices.reshape(-1,3)))
    return mats


def beam(geo, start, end, width, height, shade=.9, material=WOOD):
    axis = normalized(end-start)
    side = normalized(np.cross(axis, UP))
    normal = np.cross(side, axis)
    cross = np.array([side*x*width/2 + normal*y*height/2 for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    for i in range(4):
        j = (i+1)%4
        uv = [[0,0],[0,width],[np.linalg.norm(end-start),width],[np.linalg.norm(end-start),0]]
        geo.face(material, [start+cross[i],start+cross[j],end+cross[j],end+cross[i]], cross[i]+cross[j], uv, shade)
    for point, direction in [(start,-axis),(end,axis)]:
        geo.face(material, point+cross, direction, tint=shade)


def pitch(geo, a, b, l, r, front):
    axis = normalized((b-a)*[1,0,1])
    width = np.dot(b-a, axis)
    left, right = np.dot(l-a, axis)/width, np.dot(r-a, axis)/width
    def station(u,v):
        edge = a + (b-a)*u
        lo, hi = left*v, 1-(1-right)*v
        t = np.divide(u-lo, np.maximum(hi-lo, 1e-8))
        foot = a + (b-a)*t
        top = l + (r-l)*t
        p = foot*(1-v)+top*v
        p[1] = edge[1]+(top[1]-edge[1])*v**1.38
        p[1] += .075*abs(2*t-1)**6*(1-v)**2
        return p
    count = max(10, round(width/.092))
    # Each lap has its own lower lip. Sample single intact clay tiles from the
    # existing tile sheet so the streaks follow the real roll on all four hips.
    samples=[(20,39),(51,61),(82,36),(112,54),(144,35),(173,55),(204,36),(233,57)]
    courses=7
    skew=.093 if front else 0.0
    for i in range(count):
        ss=np.array([0.,.11,.24,.50,.76,.89,1.])
        uu=(i+ss)/count
        limit=np.minimum.reduce([np.ones_like(uu),uu/max(.001,left-skew),(1-uu)/max(.001,1-right+skew)])
        for j in range(courses):
            if limit.max()<=j/courses:break
            strip,mapping=[],[]
            x0,y0=samples[(i*5+j*3)%len(samples)]
            for step in [0.,.09,.56,1.]:
                heights=np.minimum((j+step)/courses,limit)
                row=[];uv=[]
                for s,u,h in zip(ss,uu,heights):
                    p=station(u+skew*h,h)
                    arch=np.sqrt(max(0.,1.-((s-.5)/.42)**2))
                    p[1]+=.039*arch+.011*(1-step)+.004*np.sin(s*np.pi)**2
                    row.append(p)
                    uv.append([(x0+(s-.5)*29)/320,(y0+42*(1-np.clip(h*courses-j,0,1)))/320])
                strip.append(row);mapping.append(uv)
            points=np.asarray(strip)
            flip=np.cross(b-a,(l+r-a-b)*.5)[1]<0
            shade=.76+.18*np.cos(2.35*i+1.07*j)**2
            surface="Surveyed clay" if front else TILE
            # Charcoal pan interiors retain soot. The worn grey cover rolls have
            # a lighter shoulder, also visible as the sun traverses the facade.
            cover=np.sqrt(np.clip(1.-((ss-.50)/.42)**2,0,1))
            pigment=np.array([.19,.23,.27])+cover[:,None]*np.array([.91,.97,1.03])
            tint=np.clip(np.broadcast_to(pigment,points.shape).reshape(-1,3)*shade,0.,1.)
            geo.grid(surface,points,np.asarray(mapping),tint,reverse=flip)
            lip=points[0].copy()
            lip[:,1]-=.014
            geo.grid(surface,np.stack([lip,points[0]]),np.stack([mapping[0],mapping[0]]),shade*.81,reverse=flip)
        # The projecting lower edge is fired as a rounded terminal piece.
        center=station((i+.5)/count,0.)
        outward=normalized(np.cross(UP,axis))
        if np.dot(outward,(l+r-a-b)*.5)>0:outward=-outward
        tip=center+UP*.012+outward*.069
        angle=np.linspace(0,2*np.pi,13)
        disc=tip+.034*(axis*np.cos(angle)[:,None]+UP*np.sin(angle)[:,None])
        geo.tube("Tile noses",[center+UP*.012,tip],.034,12)
        geo.face("Tile noses",disc[:-1],outward,tint=.85+.13*np.cos(i*2.3)**2)
    rim = np.array([station(u,0) for u in np.linspace(0,1,17)])
    for start,end in zip(rim,rim[1:]):
        beam(geo,start-UP*.055,end-UP*.055,.105,.12)
    # Closed plank soffit seen from the gallery and on the return hip.
    below=[]
    for h in np.linspace(0,1,11):
        below.append([station(left*h+(1-h*(1-right+left))*t,h)-UP*.12 for t in np.linspace(0,1,7)])
    bottom=np.array(below)
    reverse=np.cross(bottom[0,1]-bottom[0,0],bottom[1,0]-bottom[0,0])[1]>0
    geo.grid(WOOD,bottom,bottom[:,:,[0,2]],.80,reverse=reverse)


def gallery(geo):
    along=normalized((EAVES[1]-EAVES[0])*[1,0,1])
    # Face normal points out over the road. The cross gallery is skewed in plan.
    out=np.array([-along[2],0.,along[0]])
    for back in [False,True]:
        a,b=(EAVES[3],EAVES[2]) if back else (EAVES[0],EAVES[1])
        outward=-out if back else out
        def eave(t):
            return a*(1-t)+b*t+UP*.075*abs(2*t-1)**6
        def under(t):
            return eave(t)-outward*.22-UP*.185
        # Full-length purlins and the enclosed tie-beam make a continuous dark
        # cornice. The gaps between bracket sets remain open behind the joinery.
        for t0,t1 in zip(np.linspace(0,1,17)[:-1],np.linspace(0,1,17)[1:]):
            beam(geo,under(t0),under(t1),.145,.18,.76)
        for i in range(54):
            t=(i+.5)/54.
            tip=eave(t)
            beam(geo,tip-outward*.49+UP*.045,tip+outward*.088-UP*.079,.063,.068,.94)
        for t in ([.01,.15,.31,.45,.63,.76,.92,.99] if back else [.01,.31,.63,.76,.92,.99]):
            post=np.array([7.77+5.03*t,6.135-.20*t,(-6.30 if back else -4.48)+2.46*t])
            head=under(t)
            # Short spreading arms are housed into a transverse saddle on each level.
            for h,reach in [(0.,.18),(.39,.25),(.76,.33)]:
                seat=post*(1-h)+head*h
                beam(geo,seat-along*reach,seat+along*reach,.175,.085,.95,"Oiled brackets")
                beam(geo,seat-outward*.18,seat+outward*.16,.11,.095,.84,"Oiled brackets")
                heel=seat+UP*.031
                cap=post*(1-min(1,h+.28))+head*min(1,h+.28)
                for side in [-1,1]:
                    beam(geo,heel+along*.068*side,cap+along*reach*side,.078,.073,.91)
            beam(geo,head-along*.30,head+along*.30,.17,.105,.76)
    # A level walking surface bridges the irregular rammed-earth core. Planks
    # bear on the long sleepers, with their end grain visible below the front rail.
    def walk(t,depth):
        return np.array([7.77+5.03*t,5.042+.16*t,-4.48+2.46*t-depth])
    count=41
    for i in range(count):
        t=(i+.5)/count
        beam(geo,walk(t,-.11),walk(t,1.89),.117,.052,.87+.09*np.cos(i*1.83),"Walk boards")
    for depth in [0.,1.82]:
        beam(geo,walk(0,depth)-UP*.077,walk(1,depth)-UP*.077,.15,.11,.79)
        beam(geo,walk(0,depth)+UP*.225,walk(1,depth)+UP*.225,.030,.032,.95,"Oiled brackets")
        beam(geo,walk(0,depth)+UP*.423,walk(1,depth)+UP*.423,.036,.044,1.,"Oiled brackets")
        for t in np.linspace(.05,.95,13):
            p=walk(t,depth)
            geo.box("Oiled brackets",p+UP*.221,[.035,.445,.037],.007)
    # A watch room occupies the two western bays. Its recessed doorway and
    # open eastern bays keep the view through to the opposite side of the walk.
    for t0,t1 in [(.018,.155),(.246,.355),(.84,.97)]:
        low0,low1=walk(t0,1.31),walk(t1,1.31)
        high0,high1=low0.copy(),low1.copy()
        high0[1]=6.19-.18*t0
        high1[1]=6.19-.18*t1
        wall=np.array([low0,low1,high1,high0])
        for depth,normal in [(0,out),(.065,-out)]:
            geo.face("Watch room clay",wall-out*depth,normal,[[0,1],[1,1],[1,0],[0,0]],.87)
        for lo,hi in [(low0,high0),(low1,high1)]:
            geo.face(WOOD,[lo,hi,hi-out*.065,lo-out*.065],along)
        beam(geo,high0,high1,.12,.095,.85)
        for height in [.14,.63]:
            beam(geo,low0+UP*height,low1+UP*height,.09,.054,.67)
    for end,other in [(RIDGE[0],RIDGE[1]),(RIDGE[1],RIDGE[0])]:
        outward=normalized((end-other)*[1,0,1])
        tip=end+UP*.105
        geo.box(CAP,tip,[.124,.203,.132],.022)
        beam(geo,tip-outward*.075+UP*.062,tip+outward*.088+UP*.096,.145,.075,1.,CAP)


def standard(geo,origin,phase,length_m,sweep,base):
    mast=origin+[0,0,-.022]
    geo.tube("Walk boards",[[mast[0],base,mast[2]],mast+[0,.20,0]],[.034,.023],12)
    geo.tube("Oiled brackets",[mast- [.105,0,0],mast+[.65,0,0]],[.023,.018],12)
    us=np.linspace(0,1,43);vs=np.linspace(0,1,22)
    u,v=np.meshgrid(us,vs)
    # Slits separate tails of unequal lengths. Width returns at the free edge,
    # where the cloth curls away from the gallery.
    length=np.interp(us,[0,.15,.24,.29,.43,.49,.54,.70,.78,.82,.95,1],
                         [.84,.99,.94,.69,.98,.89,.73,1.03,.90,.68,.93,.84])
    along=v*length[None]
    x=.52*u+sweep*along**1.7
    z=.020+.044*np.sin(13*u+3*along+phase)*(.15+along)+.13*along**2
    cloth=origin+np.stack([x,-length_m*along,z],-1)
    geo.grid("Gate standard",cloth,np.stack([u,v],-1))
    for at in [0,.25,.50,.75,1.]:
        center=origin+[.52*at,.006,.008]
        angle=np.linspace(0,2*np.pi,11)
        loop=center+np.stack([np.zeros_like(angle),.039*np.cos(angle),.038*np.sin(angle)],-1)
        geo.tube("Walk boards",loop,.007,6)


def banner_texture():
    # Sample the upper, intact panel of the existing western-pass painting.
    ref=Image.open(MODELS.parents[1]/"docs/art/western-pass.jpg").convert("RGB")
    u,v=np.meshgrid(np.linspace(0,1,192),np.linspace(0,1,384))
    x=1170+406+11*v+u*(21+6*v)
    y=65+11+v*48-3*u
    src=np.asarray(ref)
    paint=src[(y*ref.height/928).astype(int),(x*ref.width/1650).astype(int)].astype(float)
    # Leave the witness dye below the device plain and stitch a narrow woven border.
    field=np.array([99.,56.,47.])
    blend=np.clip((v-.62)/.20,0,1)[:,:,None]
    paint=paint*(1-blend)+field*blend
    weave=Image.open(MODELS/"materials/silk_weave.png").convert("L").resize((192,384))
    paint*=.91+.18*np.asarray(weave)[:,:,None]/255
    selvage=(np.abs(u-.027)<.007)|(np.abs(u-.973)<.007)
    paint[selvage]=.65*paint[selvage]+.35*np.array([174,128,85])
    Image.fromarray(np.uint8(np.clip(paint,0,255))).save(MODELS/"environment/yumen_gate_standard.jpg",quality=95)

def build(source=FORT):
    geo = Geometry()
    mats = retain_fort(geo,source)
    banner_texture()
    mats.update({"Watch room clay":([.40,.28,.17],"environment/yumen_sandstone.jpg",.94,None),
                 "Gate standard":([1.,1.,1.],"environment/yumen_gate_standard.jpg",.95,None),
                 "Walk boards":([.46,.36,.29],"environment/yumen_trestle_elm.jpg",.90,None),
                 "Oiled brackets":([.46,.30,.20],"environment/yumen_dressed_elm.jpg",.83,None),
                 "Tile noses":([.44,.39,.33],"environment/pantiles.jpg",.87,None),
                 WOOD:([.19,.145,.116],"environment/yumen_dressed_elm.jpg",.86,None),
                 "Surveyed clay":([.70,.81,.91],"environment/pantiles.jpg",.65,None),
                 TILE:([.39,.40,.41],"environment/pantiles.jpg",.80,None),
                 CAP:([.24,.24,.25],"environment/pantiles.jpg",.76,None)})
    for i,(l,r) in enumerate([(0,1),(1,1),(1,0),(0,0)]):
        a,b=EAVES[i],EAVES[(i+1)%4]
        pitch(geo,a,b,RIDGE[l],RIDGE[r],i==0)
        span = np.linspace(0,1,16)[:,None]
        hip = a*(1-span)+RIDGE[l]*span
        hip[:,1] = a[1]+(RIDGE[l,1]-a[1])*span[:,0]**1.38+.08*(1-span[:,0])**2
        geo.tube(CAP,hip+UP*.035,.066,9)
    geo.tube(CAP,RIDGE+UP*.065,.079,12)
    gallery(geo)
    standard(geo,np.array([6.32,7.38,-5.02]),.6,1.58,.19,5.13)
    standard(geo,np.array([12.83,7.67,-2.03]),1.8,1.34,.56,5.60)
    export_mesh(FORT,geo,mats)


if __name__ == "__main__":
    build()
