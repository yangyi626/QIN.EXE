"""Sculpt the emperor's seated court dress and bare hands in actor-local metres."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from gltf_mesh import Geometry, export_mesh, normalized
from build_roman_secretary import curve

ROOT=Path(__file__).resolve().parents[2]
MODELS=ROOT/"assets/models"
MAT=MODELS/"materials"
TAU=2*np.pi
INK,DRAGON,HEM,GOLD,LINING="Ink silk","Couched dragon","Woven border","Gilt wire","Cuff lining"
MATERIALS={
    INK:([.055,.063,.074],"materials/silk_weave.png",.86,None),
    DRAGON:([.96,.92,.87],"materials/imperial_couched_dragon.jpg",.73,"materials/imperial_couching_n.jpg"),
    HEM:([.9,.80,.63],"materials/core_robe_border.jpg",.68,None),
    GOLD:([.65,.42,.17],None,.43,None),
    LINING:([.095,.084,.08],"materials/silk_weave.png",.87,None),
    "Court hand":([.92,.84,.80],"materials/core_emperor_hand.jpg",.78,None),
    "Crown lacquer":([.076,.066,.070],"materials/silk_weave.png",.45,None),
}
DESK=1.125
EDGE=.28

def textures():
    plate=np.asarray(Image.open(ROOT/"docs/art/core-emperor-hand.jpg").convert("RGB")).copy()
    known=plate[:,:,0].astype(float)-plate[:,:,2]>44
    known=np.asarray(Image.fromarray(np.uint8(known)*255).filter(ImageFilter.MinFilter(9)))>0
    # Extend the warm skin beyond the cut edge for filtered UVs and distant mip levels.
    for _ in range(18):
        for axis,step in [(0,-1),(1,1),(0,1),(1,-1)]:
            grow=np.roll(known,step,axis)&~known
            plate[grow]=np.roll(plate,step,axis)[grow]
            known[grow]=True
    plate[~known]=[171,125,99]
    Image.fromarray(plate).save(MAT/"core_emperor_hand.jpg",quality=94)
    source=np.asarray(Image.open(MAT/"imperial_couched_dragon.jpg").convert("L"),float)/255.
    dy,dx=np.gradient(source)
    normals=normalized(np.stack((-dx*.95,dy*.95,np.ones_like(dx)),-1))
    Image.fromarray(np.uint8((normals*.5+.5)*255)).save(MAT/"imperial_couching_n.jpg",quality=94)
    y,x=np.indices((96,512))
    u=(x+.5)/512*8;v=(y+.5)/96
    # Interlocking angular meanders and paired running stitches inside both selvedges.
    a=np.abs(np.remainder(u,1)-.5);b=np.abs(v-.5)
    fret=(np.abs(a-.32)<.027)&(b<.26) | (np.abs(b-.26)<.035)&(a<.32)
    fret|=(np.abs(b-.09)<.026)&(a<.18) | ((a<.033)&(v>.24)&(v<.61))
    seam=(abs(b-.42)<.023)|(abs(b-.36)<.009)
    warp=.82+.18*np.sin(x*2.6+y*.72)
    color=np.where((fret|seam)[:,:,None],np.array([200,151,78])*warp[:,:,None],np.array([35,34,33])*warp[:,:,None])
    Image.fromarray(np.uint8(color)).save(MAT/"core_robe_border.jpg",quality=95)


def coords(u,v):
    return np.stack(np.broadcast_arrays(u,v),-1)


def torso(m):
    # Width, depth and shoulder height are measured from the project's court performer.
    rows=np.array([[.85,.183,.13],[.95,.172,.122],[1.09,.161,.111],[1.20,.173,.112],
                   [1.31,.204,.131],[1.39,.226,.135],[1.45,.219,.116],[1.49,.165,.094],
                   [1.513,.110,.078],[1.533,.078,.064]])
    t=np.linspace(0,1,73);y,rx,rz=curve(rows,t).T
    for lo,hi,back in [(-np.pi/2,np.pi/2,True),(np.pi/2,3*np.pi/2,False)]:
        a=np.linspace(lo,hi,101)[None,:]
        level=y[:,None]-.022*np.sin(a)**2*np.exp(-((y[:,None]-1.46)/.072)**2)
        gathers=.006*np.sin(8*a+y[:,None]*7)*np.exp(-((y[:,None]-1.16)/.14)**2)
        blade=.010*np.cos(6*a)*np.exp(-((y[:,None]-1.385)/.084)**2)
        points=np.stack(((rx[:,None]+gathers)*np.sin(a),level,
                         -.008-(rz[:,None]+gathers+blade)*np.cos(a)),axis=-1)
        uv=coords((a-lo)/(hi-lo),np.clip((1.518-level)/.415,0.005,.995)) if back else coords(a/TAU,level*2)
        m.grid(DRAGON if back else INK,points,uv,reverse=True)
    # Stand collar wraps behind the neck and opens across the chest.
    a=np.linspace(-np.pi,np.pi,121)[None,:];v=np.linspace(0,1,10)[:,None]
    collar_y=1.515+.064*v-.027*np.maximum(0,-np.cos(a))
    collar=np.stack(((.093-.014*v)*np.sin(a),collar_y, -.012-(.081-.010*v)*np.cos(a)),axis=-1)
    m.grid(HEM,collar,coords(a/TAU*2.,1-v),reverse=True)
    for u in [0,-1]:m.tube(GOLD,collar[u],.0013,6)
    # Diagonal silk lapel has a rolled edge and separate woven facing.
    for x0,x1,y0,y1 in [(-.071,.125,1.53,1.17),(.067,-.055,1.527,1.37)]:
        u=np.linspace(0,1,38)
        xx=x0+(x1-x0)*u
        yy=y0+(y1-y0)*u
        zz=-.008+np.interp(yy,rows[:,0],rows[:,2])*np.sqrt(1-(xx/np.interp(yy,rows[:,0],rows[:,1]))**2)+.007
        pos=np.stack((xx,yy,zz),-1)
        seam=np.stack([pos+[-.014,0,-.001],pos+[0,0,.001],pos+[.014,0,-.001]],1)
        m.grid(HEM,seam,coords(u[:,None]*1.4,np.linspace(0,1,3)[None,:]))
    a=np.linspace(0,TAU,97)[None,:];v=np.linspace(0,1,9)[:,None]
    y=1.047+v*.056+.009*np.cos(a)
    belt=np.stack((.173*np.sin(a)+0*v,y,-.009-.119*np.cos(a)+0*v),axis=-1)
    m.grid(HEM,belt,coords(a/TAU*4,1-v))


def sleeve(m,side):
    # Drop the elbow behind the desk, then spread the lower cloth gently onto the edge.
    controls=[[side*.171,1.421,-.025,.094],[side*.220,1.386,-.024,.114],
              [side*.277,1.303,.018,.103],[side*.322,1.222,.085,.090],
              [side*.325,1.200,.150,.086],[side*.327,1.172,.232,.075],
              [side*.338,1.161,.289,.059],[side*.345,1.157,.322,.055]]
    if side>0:
        for k,row in enumerate(controls):
            row[0]-=.058*k/(len(controls)-1)
    t=np.linspace(0,1,83)
    samples=curve(controls,t);path=samples[:,:3];radius=samples[:,3]
    tangent=normalized(np.gradient(path,axis=0))
    radial=normalized(np.array([side*.81,.36,-.54])-tangent*(tangent@np.array([side*.81,.36,-.54]))[:,None])
    cross=np.cross(tangent,radial)
    def cloth(times,angles,scale=1.):
        a=angles[None,:];k=times[:,None];u=t[k]
        folds=(.039*np.sin(7*a+u*2.7)+.026*np.cos(3*a-u*9)+
               np.exp(-((u-.50)/.17)**2)*.095*np.sin(17*u+3*a))
        ray=radial[k]*np.cos(a)[:,:,None]+cross[k]*np.sin(a)[:,:,None]
        p=path[k]+ray*(radius[k]*(1+folds)*scale)[:,:,None]
        # Contact is continuous over the rolled lacquer lip.
        weight=np.clip((p[:,:,2]-EDGE+.018)/.018,0,1)
        p[:,:,1]+=np.maximum(0,DESK+.001-p[:,:,1])*weight
        return p
    idx=np.arange(len(t))
    for lo,hi,outer in [(-np.pi*.62,np.pi*.62,True),(np.pi*.62,np.pi*1.38,False)]:
        a=np.linspace(lo,hi,67)
        surf=cloth(idx,a)
        uv=coords((a[None,:]-lo)/(hi-lo),np.clip(t[:,None]/.81,0,.998)) if outer else coords(a[None,:]/TAU,t[:,None])
        m.grid(DRAGON if outer else INK,surf,uv)
    a=np.linspace(-np.pi,np.pi,113)
    band=idx[t>.822];surf=cloth(band,a,1.012)
    m.grid(HEM,surf,coords(a[None,:]/TAU*2.2,(t[band,None]-t[band[0]])/(1-t[band[0]])))
    for row in [surf[0],surf[-1]]:m.tube(GOLD,row,.00135,7)
    inner=cloth(idx[-4:],a,.80)
    m.grid(LINING,np.stack([surf[-1],inner[-1],inner[0]]),coords(a[None,:]/TAU,np.linspace(0,1,3)[:,None]))


def hand(m,side):
    """Join the palm, five digits and webbing along the actual dorsal silhouette."""
    source=np.asarray(Image.open(ROOT/"docs/art/core-emperor-hand.jpg").convert("RGB"),float)
    height,width=source.shape[:2]
    # Sample along shared edges so finger webs remain a closed surface, even at grazing angles.
    gx=np.linspace(0,width-1,123);gy=np.linspace(0,height-1,183)
    raw=source[:,:,0]-source[:,:,2]>25
    clean=Image.fromarray(np.uint8(raw)*255).filter(ImageFilter.MedianFilter(5))
    raw=np.asarray(clean)>0
    boundary=raw & (np.asarray(clean.filter(ImageFilter.MinFilter(3)))==0)
    contour=np.stack(np.nonzero(boundary)[::-1],axis=-1)[::2]
    coords2=np.stack(np.meshgrid(gx,gy),-1).reshape(-1,2)
    distance=np.empty(len(coords2))
    for i in range(0,len(coords2),256):
        pts=coords2[i:i+256]
        distance[i:i+len(pts)]=np.sqrt(np.min((pts[:,0:1]-contour[:,0])**2+(pts[:,1:2]-contour[:,1])**2,axis=1))
    inside=raw[np.rint(coords2[:,1]).astype(int),np.rint(coords2[:,0]).astype(int)]
    mask=np.where(inside,distance+.1,-distance-.1)
    mask=np.minimum(mask,height-1.2-coords2[:,1])
    dist=np.maximum(0,mask)
    nx=len(gx);ids=np.arange(len(mask)-nx).reshape(-1,nx)[:,:-1].ravel()
    triangles=np.concatenate((np.stack([ids,ids+1,ids+nx+1],1),np.stack([ids,ids+nx+1,ids+nx],1)))
    # Keep exact edge points and interpolate only where a triangle crosses the outline.
    interior=np.flatnonzero(mask>0)
    vertices=list(coords2[interior]);depths=list(dist[interior])
    mapped=np.full(len(mask),-1,int);mapped[interior]=np.arange(len(interior))
    solid=np.all(mask[triangles]>0,axis=1)
    faces=mapped[triangles[solid]].tolist()
    cuts={}
    for tri in triangles[(~solid)&np.any(mask[triangles]>0,axis=1)]:
        polygon=[]
        for j in range(3):
            a,b=tri[j-1],tri[j]
            if (mask[a]>0)!=(mask[b]>0):
                key=(min(a,b),max(a,b))
                if key not in cuts:
                    cuts[key]=len(vertices)
                    vertices.append(coords2[a]+(coords2[b]-coords2[a])*mask[a]/(mask[a]-mask[b]))
                    depths.append(0.)
                polygon.append(cuts[key])
            if mask[b]>0:polygon.append(mapped[b])
        for j in range(1,len(polygon)-1):faces.append([polygon[0],polygon[j],polygon[j+1]])
    xy=np.asarray(vertices)
    u=xy[:,0]/width;v=xy[:,1]/height
    distance=np.asarray(depths)
    # Distal pads flatten against the desk; the knuckles and wrist stay raised.
    thumb=np.clip((.31-u)/.11,0,1)*np.clip((.62-v)/.16,0,1)
    pinky=np.clip((u-.73)/.055,0,1)
    near=np.clip((.63-u)/.16,0,1)*np.clip((u-.385)/.09,0,1)
    start=(.07-.055*near)*(1-pinky)+.22*pinky
    start=start*(1-thumb)+.355*thumb
    progress=np.clip((v-start)/np.maximum(.14,.52-start),0,1)
    center=np.interp(progress,[0,.12,.28,.52,.74,1],[.0065,.0073,.010,.016,.019,.025])
    center+=np.interp(v,[0,.57,.70,.86,1],[0,0,.003,.009,.011])
    depth=np.interp(v,[0,.33,.51,.65,.82,1],[.009,.010,.014,.020,.020,.018])
    radius=np.interp(v,[0,.30,.47,.59,.75,1],[57,65,79,120,174,179])
    shape=np.sqrt(np.maximum(0,1-np.maximum(0,1-distance/radius)**2))
    # Subtle dorsal ridges follow the four metacarpals toward the wrist.
    ridge=np.zeros_like(u)
    for rootx in [.356,.515,.665,.81]:
        axis=rootx+(.51-rootx)*np.clip((v-.47)/.39,0,1)*.78
        ridge+=np.exp(-((u-axis)/.021)**2)*np.exp(-((v-.58)/.17)**2)
    top=center+depth*shape+.0017*ridge*shape
    bottom=np.maximum(.0007,center-depth*shape)
    x=(u-.517)*.137
    z=(.878-v)*.219
    wrist=side*(.345 if side<0 else .287)
    yaw=side*(.28 if side<0 else .17)
    def posed(elevation):
        return np.stack([wrist+side*x*np.cos(yaw)+z*np.sin(yaw),DESK+elevation,
                         .312-side*x*np.sin(yaw)+z*np.cos(yaw)],-1)
    faces=np.asarray(faces)
    if side<0:faces=faces[:,::-1]
    uv=coords(u,v)
    m.add("Court hand",posed(top),faces,uv)
    wrap=np.clip(distance/37,0,1)[:,None]
    wrap=wrap**2*(3-2*wrap)
    lower_uv=uv*(1-wrap)+coords(u*.20+.41,.88+v*.075)*wrap
    m.add("Court hand",posed(bottom),faces[:,::-1],lower_uv)
    # Both surfaces turn around the same silhouette with a continuous side normal.
    top_norm=m.parts["Court hand"][-2][1]
    lower_norm=m.parts["Court hand"][-1][1]
    edge=np.array(list(cuts.values()))
    common=normalized(top_norm[edge]+lower_norm[edge])
    top_norm[edge]=common
    lower_norm[edge]=common


def regalia():
    mesh=Geometry()
    torso(mesh)
    for side in [-1,1]:
        sleeve(mesh,side)
    return mesh


def inhaled(garment):
    raised=Geometry()
    for material,parts in garment.parts.items():
        for points,normals,uv,color,triangles in parts:
            v=points.copy()
            strength=np.clip((v[:,1]-1.13)/.25,0,1)*np.clip((.245-v[:,2])/.15,0,1)
            strength=strength**2*(3-2*strength)
            v[:,0]+=.0016*strength*np.clip(v[:,0]/.14,-1,1)
            v[:,1]+=.0032*strength
            v[:,2]+=.0038*strength*np.clip(v[:,2]/.09,-1,1)
            raised.add(material,v,triangles,uv,color)
    return raised


def coronet():
    m=Geometry()
    angles=np.linspace(-np.pi,np.pi,101)
    def level(a,y):
        # Tall flared crest. The band closes over the swept hair at the base.
        rise=y-.249
        return np.stack(((.071+.074*rise)*np.sin(a),y,-.016-(.084+.034*rise)*np.cos(a)),axis=-1)
    v=np.linspace(0,1,25)[:,None]
    top=.406+.033*np.cos(angles)**2-.012*np.cos(angles)
    yy=.246+v*(top-.246)
    crown=level(angles[None,:],yy)
    m.grid("Crown lacquer",crown,coords(angles[None,:]/TAU,1-v))
    m.tube(GOLD,crown[-1],.0017,7)
    inner=crown.copy()
    inner[:,:,0]*=.96
    inner[:,:,2]=-.016+(inner[:,:,2]+.016)*.96
    m.grid(LINING,inner,coords(angles[None,:]/TAU,v))
    m.grid(GOLD,np.stack((crown[-1],inner[-1])),coords(angles[None,:]/TAU,np.array([[0.],[1.]])))
    for a in np.linspace(-np.pi,np.pi,17)[:-1]:
        y=np.linspace(.279,.406+.033*np.cos(a)**2-.012*np.cos(a),20)
        m.tube(GOLD,level(a+np.zeros_like(y),y),.0022,7)
    band=level(angles[None,:],.247+np.zeros_like(angles)+v*.031)
    band[:,:,0]*=1.045
    band[:,:,2]=-.016+(band[:,:,2]+.016)*1.045
    m.grid(HEM,band,coords(angles[None,:]/TAU*2.,1-v))
    for i in [0,-1]:m.tube(GOLD,band[i],.00165,7)
    # Raised paired scrolls on each quarter and a transverse retaining pin.
    for mid in np.arange(8)*TAU/8:
        for side in [-1,1]:
            u=np.linspace(0,1,39)
            theta=mid+side*(.19*np.sin(u*np.pi*1.7)*np.sin(u*np.pi)+.033*u)
            yy=.276+.046*u
            scroll=level(theta,yy)
            scroll[:,0]*=1.04
            scroll[:,2]=-.016+(scroll[:,2]+.016)*1.04
            m.tube(GOLD,scroll,.0017*(1-.63*u),7)
    m.tube(GOLD,[[-.112,.265,-.018],[-.089,.265,-.018],[.082,.265,-.018],[.102,.265,-.018]],
           [.0011,.0026,.0024,.0007],10)
    loop=np.linspace(0,TAU,31)
    m.tube(GOLD,np.stack((-.098+.006*np.cos(loop),.265+.005*np.sin(loop),np.full_like(loop,-.018)),axis=-1),.0013,7)
    return m


if __name__=="__main__":
    textures()
    cloth=regalia()
    export_mesh(MODELS/"core_seated_vestments.glb",cloth,MATERIALS,
                poses={"Inhale":inhaled(cloth)},metallic={GOLD:.47})
    hands=Geometry()
    for side in [-1,1]:hand(hands,side)
    export_mesh(MODELS/"core_court_hands.glb",hands,MATERIALS)
    export_mesh(MODELS/"core_court_coronet.glb",coronet(),MATERIALS,metallic={GOLD:.47})
