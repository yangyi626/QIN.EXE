"""Build the aqueduct, its supports and the limestone creek bed. Requires NumPy and Pillow."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
STONE, MORTAR = "Dressed travertine", "Recessed lime mortar"
SPAN, RADIUS, SPRING, OUTER = 3.08, 1.21, -2.36, 1.465
ALBEDO = "environment/europe_travertine.jpg"
NORMAL = "environment/europe_travertine_n.jpg"
MATERIALS = {
    STONE: ([.76,.76,.75], ALBEDO,.86,NORMAL),
    MORTAR: ([.57,.56,.51],"environment/aqua_limestone.jpg",.94,None),
    "Hydraulic plaster": ([.55,.37,.29],"environment/earthwall.jpg",.81,None),
    "Channel water": ([.18,.29,.24],None,.26,None),
    "Creek limestone": ([.70,.71,.66],"environment/europe_lichen_rock.jpg",.65,None),
    "Dry bank meadow": ([1.,1.,1.],None,.93,None),
}


def limestone_normal():
    image = Image.open(MODELS / ALBEDO).convert("L")
    small = np.asarray(image.filter(ImageFilter.GaussianBlur(1.2)),float)/255
    broad = np.asarray(image.filter(ImageFilter.GaussianBlur(3.3)),float)/255
    height = 1.6*small+1.4*broad
    dx = np.roll(height,-1,axis=1)-np.roll(height,1,axis=1)
    dy = np.roll(height,-1,axis=0)-np.roll(height,1,axis=0)
    normal = np.stack((-dx,dy,np.ones_like(dy)),-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.uint8((normal*.5+.5)*255)).save(MODELS/NORMAL,quality=94)


def finish_face(mesh, material, points, outward, tint, offset):
    points=np.asarray(points)
    axis=np.argmax(np.abs(outward))
    if axis==0:
        uv=points[:,[2,1]]*[.79,-.79]
    elif axis==1:
        uv=points[:,[0,2]]*.79
    else:
        uv=points[:,[0,1]]*[.79,-.79]
    mesh.face(material,points,outward,uv+offset,tint)


def ashlar(mesh, bounds, rng, shade=1., bevel=.009):
    x0,x1,y0,y1,z0,z1=bounds
    mid=np.array([(x0+x1)/2,(z0+z1)/2])
    half=np.array([x1-x0,z1-z0])*.5
    h=min(bevel,(y1-y0)*.18,min(half)*.25)
    # Each arris wears to a different depth. The stone still bears on two flat beds.
    chips=np.minimum(h*rng.uniform(.65,2.6,4),min(half)*.34)
    offset=rng.random(2)
    color=shade*rng.uniform(.83,1.02)*np.array([1,rng.uniform(.965,1.0),rng.uniform(.94,1.0)])
    wear=rng.uniform(-.004,.004,8)
    rings=[]
    for y,inset in [(y0,h),(y0+h,0),(y1-h,0),(y1,h)]:
        a,b=half-inset
        c,d,e,f=chips
        ring=mid+np.array([[-a+c,-b],[a-d,-b],[a,-b+d],[a,b-e],
                           [a-e,b],[-a+f,b],[-a,b-f],[-a,-b+c]])
        rings.append(np.column_stack((ring[:,0],y+wear,ring[:,1])))
    for lower,upper in zip(rings,rings[1:]):
        for i in range(8):
            j=(i+1)%8
            pts=np.array([lower[i],lower[j],upper[j],upper[i]])
            edge=lower[j]-lower[i]
            out=np.array([edge[2],0,-edge[0]])
            # A sheltered lower lip and irregular rain tracks give the return some depth.
            tide=np.clip((pts[:,1]-y0)/max(.001,y1-y0),0,1)
            stain=.90+.10*tide-.065*np.exp(-((pts[:,0]+.12*np.sin(8*pts[:,2])-.06)/.08)**2)
            finish_face(mesh,STONE,pts,out,stain[:,None]*color,offset)
    for r,up in [(rings[0],-1),(rings[-1],1)]:
        finish_face(mesh,STONE,r,[0,up,0],color,offset)


def courses(mesh,rng,width,depth,beds,pattern,shade=1.):
    for k,(y0,y1) in enumerate(zip(beds,beds[1:])):
        w=width+rng.uniform(-.012,.008)
        d=depth+rng.uniform(-.011,.013)
        # Alternate headers and stretchers around the corners, including the returns.
        along_x=k%2==0
        lengths=pattern[k%len(pattern)]
        edges=np.r_[-.5,np.cumsum(lengths)-.5]
        for a,b in zip(edges,edges[1:]):
            if along_x:
                box=(a*w+.003,b*w-.003,y0+.002,y1-.002,-d/2,d/2)
            else:
                box=(-w/2,w/2,y0+.002,y1-.002,a*d+.003,b*d-.003)
            ashlar(mesh,box,rng,shade)


def shaft():
    mesh=Geometry()
    mesh.box(MORTAR,(0,-.5,0),(.668,1.,.930),.003)
    courses(mesh,np.random.default_rng(213),.704,.969,[-1,-.761,-.508,-.243,0],
            [[.38,.62],[.62,.38],[1.],[.29,.42,.29]])
    return mesh


def pedestal():
    mesh=Geometry()
    rng=np.random.default_rng(288)
    mesh.box(MORTAR,(0,-.64,0),(1.096,1.30,1.413),.008)
    courses(mesh,rng,1.15,1.48,[-1.29,-.94,-.65,-.37,-.12,.012],
            [[.44,.56],[.32,.42,.26],[.60,.40],[.57,.43]],.79)
    for w,d,low,high,cuts in [(1.095,1.395,.007,.102,[-.5,-.04,.5]),
                              (.98,1.26,.100,.193,[-.5,.16,.5]),
                              (.853,1.133,.191,.281,[-.5,.5])]:
        for a,b in zip(cuts,cuts[1:]):
            ashlar(mesh,(a*w+.002,b*w-.002,low,high,-d/2,d/2),rng,.88)
    return mesh


def impost():
    mesh=Geometry();rng=np.random.default_rng(494)
    for w,d,low,high in [(.735,1.01,-.23,-.139),(.767,1.066,-.139,-.098),
                         (.806,1.108,-.098,-.059),(.841,1.156,-.059,.003)]:
        ashlar(mesh,(-w/2,w/2,low,high,-d/2,d/2),rng,.96,.010)
    return mesh


def polar(angle,radius,z):
    return np.array([SPAN*.5+radius*np.cos(angle),SPRING+radius*np.sin(angle),z])


def wedge(mesh,rng,a,b,z0,z1,keystone=False):
    inner=RADIUS+rng.uniform(-.006,.005)
    outer=OUTER+(.060 if keystone else rng.uniform(-.005,.008))
    # The beveled perimeter continues around the intrados and across each depth course.
    cut=.004
    section=[(a+cut,inner),(b-cut,inner),(b,inner+.012),(b,outer-.011),
             (b-cut,outer),(a+cut,outer),(a,outer-.011),(a,inner+.012)]
    offset=rng.random(2)
    shade=rng.uniform(.77,1.)*np.array([1,.977,.94])
    rings=[]
    for z,inset in [(z0,.006),(z0+.008,0),(z1-.008,0),(z1,.006)]:
        rings.append(np.array([polar(theta+np.sign((a+b)/2-theta)*inset/inner,
                                          r+np.sign((outer+inner)/2-r)*inset,z)
                               for theta,r in section]))
    for ring,sign in [(rings[0],-1),(rings[-1],1)]:
        finish_face(mesh,STONE,ring,[0,0,sign],shade,offset)
    for low,high in zip(rings,rings[1:]):
        for i in range(8):
            j=(i+1)%8
            points=np.array([low[i],low[j],high[j],high[i]])
            edge=low[j]-low[i]
            outward=np.array([edge[1],-edge[0],0])
            # Section traverses the inner arc first, clockwise around this wedge.
            outward=-outward
            if i==0:
                theta=np.array([a+cut,b-cut,b-cut,a+cut])
                uv=np.stack((theta*inner,-points[:,2]),axis=-1)*.86+offset
                mesh.face(STONE,points,outward,uv,shade*.94)
            else:
                finish_face(mesh,STONE,points,outward,shade,offset)


def spandrel_bottom(x):
    return SPRING+np.sqrt(np.maximum(0.,OUTER**2-(x-SPAN*.5)**2))


def spandrels(mesh,rng):
    beds=[SPRING,-2.121,-1.876,-1.616,-1.375,-1.126,-.904,-.690,-.478]
    for row,(lo,hi) in enumerate(zip(beds,beds[1:])):
        # Clip each horizontal masonry bed against the passing circular extrados.
        if hi<SPRING+OUTER:
            half_gap=np.sqrt(OUTER**2-(hi-SPRING)**2)
            ranges=[(0,SPAN*.5-half_gap),(SPAN*.5+half_gap,SPAN)]
        else:
            ranges=[(0,SPAN)]
        for left,right in ranges:
            edges=[left]
            while right-edges[-1]>.69:
                edges.append(edges[-1]+rng.uniform(.32,.58))
            edges.append(right)
            for x0,x1 in zip(edges,edges[1:]):
                if x1-x0<.014:continue
                xs=np.linspace(x0+.002,x1-.002,6)
                bottom=np.minimum(hi-.002,np.maximum(lo+.002,spandrel_bottom(xs)))
                offset=rng.random(2);tint=rng.uniform(.72,.95)
                for side in (-1,1):
                    face_z=.461+rng.uniform(-.005,.007)
                    y=np.stack((bottom,np.minimum(bottom+.010,hi-.002),np.maximum(hi-.014,bottom),np.full_like(xs,hi-.002)))
                    z=side*(face_z+np.array([-.008,0.,0.,-.009]))[:,None]
                    points=np.stack((np.broadcast_to(xs,y.shape),y,np.broadcast_to(z,y.shape)),axis=-1)
                    uv=np.stack((points[:,:,0],-points[:,:,1]),-1)*.81+offset
                    mesh.grid(STONE,points,uv,tint,reverse=side<0)
    # Recessed mortar supports the narrow joints on both faces and in the soffit.
    theta=np.linspace(0,np.pi,97)
    for side in [-1,1]:
        edge=np.array([polar(a,RADIUS+.027,side*.443) for a in theta])
        top=edge.copy();top[:,1]=-.464
        p=np.stack((edge,top))
        mesh.grid(MORTAR,p,p[:,:,[0,1]],reverse=side>0)
    for a,b in [(0,SPAN*.5-RADIUS-.025),(SPAN*.5+RADIUS+.025,SPAN)]:
        mesh.box(MORTAR,((a+b)*.5,(SPRING-.464)*.5,0),(b-a,-.464-SPRING,.887),.001)
    surface=np.array([[polar(a,RADIUS+.027,z) for a in theta] for z in [-.465,.465]])
    uv=np.stack(np.meshgrid(theta,[0,1]),-1)
    mesh.grid(MORTAR,surface,uv,reverse=True)


def arch():
    mesh=Geometry();rng=np.random.default_rng(117)
    spandrels(mesh,rng)
    for band,(z0,z1) in enumerate([(-.493,-.159),(-.156,.158),(.161,.493)]):
        divisions=np.linspace(0,np.pi,20)
        if band==1:
            divisions=np.r_[0,(divisions[:-1]+divisions[1:])*.5,np.pi]
        for i,(a,b) in enumerate(zip(divisions,divisions[1:])):
            wedge(mesh,rng,a+.0015,b-.0015,z0,z1,band!=1 and i==9)
    for row,(lo,hi,width) in enumerate([(-.49,-.39,.949),(-.39,-.324,1.016)]):
        edges=np.linspace(0,SPAN,6+row)
        for a,b in zip(edges,edges[1:]):
            ashlar(mesh,(a+.001,b-.001,lo,hi,-width/2,width/2),rng,.91,.010)
    mesh.box("Hydraulic plaster",(SPAN/2,-.286,0),(SPAN,.086,.874),.004)
    mesh.box("Channel water",(SPAN/2,-.235,0),(SPAN,.012,.596),.001)
    for side in [-1,1]:
        z=.385*side
        for a,b in [(0,.64),(.77,1.99),(2.12,SPAN)]:
            edges=np.linspace(a,b,1+int(np.ceil((b-a)/.58)))
            for x,y in zip(edges,edges[1:]):
                ashlar(mesh,(x+.002,y-.002,-.326,-.065,z-.097,z+.097),rng,.92)
        for a,b in zip(np.linspace(0,SPAN,7)[:-1],np.linspace(0,SPAN,7)[1:]):
            ashlar(mesh,(a+.001,b-.001,-.073,0,z-.122,z+.122),rng,.95,.008)
    return mesh


def river_rock(seed,flat):
    mesh=Geometry();rng=np.random.default_rng(seed)
    angle=np.linspace(0,2*np.pi,15,endpoint=False)
    radius=rng.uniform(.84,1.10,len(angle))
    outline=radius[:,None]*np.stack((.52*np.cos(angle),(.32 if flat else .43)*np.sin(angle)),axis=-1)
    rings=[]
    for size,y in [(.58,-.185),(.90,-.109),(1.,-.012),(.91,.071),(.74,.120),(.37,.158),(.023,.17)]:
        x,z=(outline*size).T
        level=y*(.70 if flat else 1.47)+.1*x-.093*z+.031*size*np.sin(3*angle+.8)
        rings.append(np.stack((x,level,z),-1))
    for a,b in zip(rings,rings[1:]):
        points=np.stack((a,b))
        points=np.concatenate((points,points[:,:1]),axis=1)
        uv=np.stack((points[:,:,0]*1.23+points[:,:,1]*.45,points[:,:,2]*1.17-points[:,:,1]*.78),-1)
        mesh.grid("Creek limestone",points,uv,reverse=True)
    mesh.face("Creek limestone",rings[-1],[0,1,0]);mesh.face("Creek limestone",rings[0],[0,-1,0])
    return mesh


def bank_grass(seed, flowering):
    mesh = Geometry()
    rng = np.random.default_rng(seed)
    material = "Dry bank meadow"
    for stem in range(26 if flowering else 39):
        angle = rng.uniform(0, 2*np.pi)
        direction = np.array([np.cos(angle), 0., np.sin(angle)])
        side = np.array([-direction[2], 0., direction[0]])
        origin = direction*rng.uniform(.008,.14)
        height = rng.uniform(.11,.39)
        reach = rng.uniform(.07,.24)
        width = rng.uniform(.005,.014)
        gold = flowering and stem%3 == 0
        pigment = np.array([.42,.30,.095]) if gold else np.array([.14,.18,.048])
        pigment *= rng.uniform(.64,1.32)
        if gold:
            height *= 1.45
            reach *= .46
            width *= .52
        path = []
        colors = []
        for t, spread in [(0.,.28),(.32,1.),(.70,.73),(1.,.04)]:
            center = origin + direction*(reach*t*t)+[0.,height*t*(1.36-.36*t)-.015,0.]
            path.append([center-side*width*spread,center+direction*width*spread*.48,center+side*width*spread])
            colors.append([pigment*(.40+.70*t),pigment*(.61+.70*t),pigment*(.51+.68*t)])
        points = np.asarray(path)
        mesh.grid(material,points,points[:,:,[0,1]],np.asarray(colors).reshape(-1,3))
        if gold:
            # Alternating spikelets lean away from the culm and narrow toward its tip.
            for k in range(7):
                start = points[-1,1]+[0.,k*.011,0.]
                lean = side*(1 if k%2 else -1)*(.016-.001*k)+direction*.008
                end = start+lean+[0.,.034-.002*k,0.]
                mid = start+(end-start)*.46
                mesh.face(material,[start,mid+direction*.005,end,mid-direction*.005],
                          side,tint=pigment*1.17)
    return mesh


if __name__=="__main__":
    limestone_normal()
    for name,mesh in [("aqueduct_arch",arch()),("aqueduct_pier",shaft()),("aqueduct_foot",pedestal()),
                      ("aqueduct_impost",impost()),("stream_boulder",river_rock(249,False)),
                      ("stream_slab",river_rock(673,True)),("bank_fescue",bank_grass(116,False)),
                      ("bank_seedgrass",bank_grass(972,True))]:
        export_mesh(MODELS/f"europe_{name}.glb",mesh,MATERIALS)
