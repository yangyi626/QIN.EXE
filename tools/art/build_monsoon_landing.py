"""Model the fourth chapter's cargo skiff, berth lines and river-worn bank blocks."""
from pathlib import Path
import numpy as np

from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
PI = np.pi
MATERIALS = {
    "Oiled topsides": ([.72,.62,.48],"environment/grain_elm.jpg",.62,None),
    "Wetted elm": ([.45,.40,.33],"environment/grain_elm.jpg",.31,None),
    "Tarred garboard": ([.36,.32,.25],"environment/grain_elm.jpg",.43,None),
    "Scrubbed planks": ([.82,.72,.56],"environment/grain_elm.jpg",.84,None),
    "Bamboo ribs": ([.48,.40,.28],"environment/grain_elm.jpg",.58,None),
    "Woven awning": ([.66,.65,.53],"environment/monsoon_split_reed.jpg",.88,None),
    "Hemp": ([.25,.20,.14],"environment/grain_elm.jpg",.90,None),
    "Riverstone": ([.63,.62,.54],"environment/monsoon_basalt.jpg",.70,None),
}


def hull(u, v, side):
    """Curved sections measured between the keel and sheer; local y=0 is the waterline."""
    form=np.maximum(0,np.sin(PI*u))**.70
    keel=-.152+.245*(1-form)**2
    sheer=.243+.145*(1-form)**1.4
    x=.006+form*(.025+.318*np.sin(v*PI*.5)**.79)
    return np.stack((side*x,keel+(sheer-keel)*v,(u-.5)*2.86),axis=-1)


def batten(geo, surface, path, radius, sides=8):
    geo.tube(surface,np.asarray(path),radius,sides)


def skiff():
    mesh=Geometry()
    u=np.linspace(0,1,57)
    # Individual overlapping strakes follow the turns of the bilge.
    for side in [-1,1]:
        for band,(lo,hi) in enumerate(zip([0,.19,.36,.51,.67,.83],[.19,.36,.51,.67,.83,1])):
            keel=hull(u,np.zeros_like(u),side)[:,1]
            sheer=hull(u,np.ones_like(u),side)[:,1]
            # Rain and small waves leave a feathered wet line just above the water.
            high_water=.047+.009*np.sin(8*np.pi*u)+.005*np.sin(13*np.pi*u+side)
            cut=np.clip((high_water-keel)/(sheer-keel),lo,hi)
            dry_material="Tarred garboard" if band<2 else "Oiled topsides"
            for lower,upper,mat in [(lo,cut,"Wetted elm"),(cut,hi,dry_material)]:
                if np.all(np.asarray(upper)-lower<1e-7):
                    continue
                height=np.broadcast_arrays(lower,(lower+upper)*.5,upper,u)[0:3]
                height=np.stack(height)
                along=np.broadcast_to(u,height.shape)
                p=hull(along,height,side)
                v=(height-lo)/(hi-lo)
                lip=.006*np.maximum(1-2*v,0)-.002*np.maximum(2*v-1,0)
                p[:,:,0]+=side*lip*np.sin(PI*along)
                tex=np.stack((along*2.2,.19*band+(height-lo)*.82),-1)
                damp=np.clip((p[:,:,1]+.012)/.057,0,1)
                tint=.78+.10*np.sin(2.7*band)**2+.10*damp
                mesh.grid(mat,p,tex,tint=tint.reshape(-1,1),reverse=side>0)
            top=hull(u,np.full_like(u,lo),side)
            outer=top.copy();outer[:,0]+=side*.006*np.sin(PI*u)
            inner=top.copy();inner[:,0]-=side*.003*np.sin(PI*u)
            uv=np.stack(np.meshgrid(u*2.2,[.19*band,.19*band+.008]),-1)
            mesh.grid(dry_material,np.stack([outer,inner]),uv,reverse=side>0)
        along,height=np.meshgrid(u,np.linspace(.03,.985,9))
        inner=hull(along,height,side);inner[:,:,0]*=.922
        mesh.grid("Scrubbed planks",inner,np.stack((along*2.4,height),-1),reverse=side<0)
        batten(mesh,"Oiled topsides",hull(u,np.ones_like(u),side),.016)
    # Closed keel and fine pointed stems extend below the surface.
    bottom=hull(u,np.zeros_like(u),1)
    mesh.grid("Tarred garboard",np.stack((bottom*[-1,1,1],bottom)),
              np.stack(np.meshgrid(u,[0,1]),-1),reverse=True)
    for end in [0,1]:
        section=hull(np.full(12,end),np.linspace(0,1,12),1)
        batten(mesh,"Oiled topsides",section*[0,1,1],.012)
    for t in np.linspace(.09,.91,11):
        v=np.linspace(.975,.075,8)
        rib=np.concatenate((hull(np.full_like(v,t),v,-1),hull(np.full_like(v,t),v[::-1],1)))
        rib[:,0]*=.895
        batten(mesh,"Oiled topsides",rib,.009)
    # Open floor boards stay inside the narrowing bow and stern.
    for x in np.linspace(-.162,.162,7):
        length=2.20-.69*(abs(x)/.162)**1.6
        mesh.box("Scrubbed planks",(x,.038,-.008),(.051,.031,length),.004)
    for z in [-.94,-.36,.54,.92]:
        half=hull(np.array((z/2.86+.5)),np.array(.72),1)[0]*.89
        mesh.box("Scrubbed planks",(0,.158,z),(2*half,.026,.082),.004)
    # Narrow panels have bound edges on both ends and hoops under the woven roof.
    for a,b in zip([-.73,-.45,-.16,.13],[-.44,-.15,.14,.44]):
        angle,z=np.meshgrid(np.linspace(0,PI,31),np.linspace(a,b,9))
        width=.291-.017*(z+.15)**2
        p=np.stack((np.cos(angle)*width,.208+.364*np.sin(angle)+.008*np.cos((z-a)/(b-a)*PI*2)*np.sin(angle),z),-1)
        weathering=.63+.32*np.sin(angle)**.52+.04*np.cos(5*angle+8*z)
        mesh.grid("Woven awning",p,np.stack((angle/PI*3.1,(z-a)*3.6),-1),tint=weathering.reshape((*angle.shape,1)).reshape(-1,1))
    for z in [-.735,-.447,-.157,.133,.445]:
        angle=np.linspace(0,PI,33)
        arc=np.stack((.294*np.cos(angle),.208+.373*np.sin(angle),np.full_like(angle,z)),-1)
        batten(mesh,"Bamboo ribs",arc,.012)
        for side in [-1,1]:
            for y in [.18,.194,.208]:
                a=np.linspace(0,2*PI,13)
                tie=np.stack((side*(.287+.017*np.cos(a)),y+.003*a/(2*PI),z+.017*np.sin(a)),-1)
                batten(mesh,"Hemp",tie,.0025,5)
    # The transport slip rests on this bale at the existing interactable point.
    for x in [-.087,.086]:
        mesh.box("Woven awning",(x,.111,.634),(.167,.109,.22),.015)
        for z in [.571,.697]:
            batten(mesh,"Hemp",[(x-.083,.056,z),(x-.083,.155,z),(x-.073,.167,z),
                                (x+.073,.167,z),(x+.083,.156,z),(x+.083,.056,z)],.004)
    for z in [-1.15,.91]:
        x,y,_=hull(np.array(z/2.86+.5),np.array(1.),1)
        batten(mesh,"Oiled topsides",[(x-.015,y-.018,z),(x-.015,y+.034,z)],.012)
    return mesh


def moorings():
    mesh=Geometry()
    for pile,stem in [(-.46,-1.15),(.96,.91)]:
        # The pier is turned across the veranda. Its outer row is at veranda z=2.44.
        z=.38
        angles=np.linspace(0,4*PI,31)
        coil=np.stack((pile+.045*np.cos(angles),-.777+.017*angles/(4*PI),z+.045*np.sin(angles)),-1)
        batten(mesh,"Hemp",coil,.0055)
        x,y,_=hull(np.array(stem/2.86+.5),np.array(1.),1)
        bollard=np.array([.38+.70*stem,-1.09+.70*(y+.013),.72-.70*(x-.015)])
        a=np.linspace(PI,3*PI,19)
        knot=bollard+np.stack((.011*np.cos(a),.006*a/(2*PI),.011*np.sin(a)),-1)
        t=np.linspace(0,1,25)[:,None]
        line=coil[-1]*(1-t)+knot[0]*t
        line[:,1]-=.044*np.sin(PI*t[:,0])
        batten(mesh,"Hemp",np.vstack((line,knot[1:])),.005)
    return mesh


def river_block(flat):
    mesh=Geometry()
    # Rounded corners on a fractured polygon. Adjacent bedding planes break at different points.
    polygon=np.array([[-.49,-.18],[-.35,-.34],[-.14,-.37],[.13,-.31],[.45,-.17],
                      [.48,.055],[.29,.23],[.13,.28],[-.18,.24],[-.45,.09]])
    if flat:
        polygon=polygon*np.array([1.08,.86])
    rim=[]
    for i,p in enumerate(polygon):
        rim.extend([.83*p+.17*polygon[i-1],p,.83*p+.17*polygon[(i+1)%len(polygon)]])
    rim=np.array(rim)
    x,z=rim.T
    phase=np.arctan2(z,x)
    low=-.13 if flat else -.19
    top=.105 if flat else .188
    rings=[]
    for radius,level in [(.57,low),(.86,low+.03),(1,low+.09),(.99,top-.084),
                         (.94,top-.058),(.97,top-.049),(.91,top-.019),(.77,top),(.39,top+.015),(.015,top+.009)]:
        angle=phase+.16*level
        y=level+.10*radius*x-.042*z+.024*np.cos(angle*3+.7)*radius
        radius=radius*(1+.032*np.sin(phase*4+level*13))
        rings.append(np.stack((x*radius,y,z*radius),-1))
    for i in range(len(rings)-1):
        rows=np.stack([rings[i],rings[i+1]])
        rows=np.concatenate((rows,rows[:,:1]),axis=1)
        uv=np.stack((rows[:,:,0]*1.6+rows[:,:,2]*.37,rows[:,:,2]*1.7-rows[:,:,1]*1.18),-1)
        mesh.grid("Riverstone",rows,uv,reverse=True)
    mesh.face("Riverstone",rings[-1],[0,1,0])
    mesh.face("Riverstone",rings[0],[0,-1,0])
    return mesh


if __name__=="__main__":
    for name,geometry in [("medicine_skiff",skiff()),("mooring_lines",moorings()),
                          ("bank_slab",river_block(True)),("bank_boulder",river_block(False))]:
        export_mesh(MODELS / f"monsoon_{name}.glb",geometry,MATERIALS)
