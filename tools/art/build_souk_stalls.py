"""Build the two close market stalls from the caravanserai street composition."""
from math import pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
TAU = 2 * pi
MATERIALS = {
    "Madder wool": ([.67, .54, .46], "environment/souk_knotted_wool.jpg", .98, None),
    "Indigo wool": ([.34, .51, .64], "environment/souk_knotted_wool.jpg", .95, None),
    "Flax": ([.42, .28, .14], None, .94, None),
    "Cedar": ([.47, .34, .24], "surfaces/timber.jpg", .88, None),
    "Canopy": ([.75, .52, .43], "environment/souk_silk.jpg", .95, None),
    "Clay": ([.29, .16, .085], "surfaces/dry.jpg", .92, None),
    "Brass": ([.60, .335, .112], "environment/souk_spun_metal.jpg", .34, None),
    "Tin": ([.42, .375, .299], "environment/souk_spun_metal.jpg", .39, None),
    "Patina": ([.20, .115, .065], None, .58, None),
}

def textures():
    rng = np.random.default_rng(3846)
    w, h = 512, 768
    panel = Image.new("RGB", (w, h), "#723e35")
    ink = ImageDraw.Draw(panel)
    def lozenge(x, y, a, b, color):
        ink.polygon([(x-a,y), (x,y-b), (x+a,y), (x,y+b)], fill=color)
    for y in range(-64, h + 64, 64):
        for x in range(0, w + 72, 72):
            x += 36 if y % 128 else 0
            lozenge(x,y,29,24,"#be9661")
            lozenge(x,y,24,19,"#3c4241")
            lozenge(x,y,14,13,"#a35b41")
            lozenge(x,y,7,5,"#cfac7a")
            for side in [-1, 1]:
                ink.line([(x+side*13,y-14),(x+side*21,y-22),(x+side*16,y-26)], fill="#c2a27a",width=3)
    for x in (0, w-55):
        ink.rectangle((x,0,x+54,h), fill="#353c3f")
        for dx in (2,8,46,52):
            ink.line((x+dx,0,x+dx,h), fill="#ae8659", width=2)
        for y in range(0,h+40,32):
            lozenge(x+27,y,15,14,"#ab7856")
            lozenge(x+27,y,9,8,"#653b38")
            lozenge(x+27,y,3,3,"#c4a677")
    yy, xx = np.mgrid[:h,:w]
    grain = (1 + .075*np.cos(yy*pi) + .075*np.cos(xx*TAU/3+yy*pi/2)
             + rng.normal(0,.052,(h,w)) + .036*np.sin(xx*.09+np.cos(yy*.02)))
    Image.fromarray(np.clip(np.asarray(panel)*grain[:,:,None],0,255).astype('uint8')).save(
        MODELS/"environment/souk_knotted_wool.jpg", quality=93)
    yy, xx = np.mgrid[:192,:256]
    marks = (205 + 8*np.cos(yy*1.8+.7*np.sin(xx*.09)) + 8*np.sin(xx*.14+np.cos(yy*.13))
             + 15*np.cos(xx*.07+yy*.10) + rng.normal(0,4,yy.shape))
    Image.fromarray(np.uint8(np.clip(marks,0,255))).convert("RGB").save(MODELS/"environment/souk_spun_metal.jpg",quality=89)

def surface(mesh, mat, u, v, x, h, depth, uv=None, reverse=False, tint=1):
    points = np.stack(np.broadcast_arrays(x,h,-depth), -1)
    mesh.grid(mat,points,np.stack(uv or (u,v),-1),tint=tint,reverse=reverse)

def beam(mesh, mat, points, radius, sides=8):
    mesh.tube(mat,[(x,h,-d) for x,h,d in points],radius,sides)

def canopy(mesh, side):
    # The front and rear corners take tension. The lower seam sags between them.
    outer = 1.7*side
    def sail(u,v):
        depth = 1.02+2.03*v
        edge = (.59-.20*v+.028*np.sin(pi*v))*side
        x = outer+(edge-outer)*u
        height = (1.54+.92*v-.20*u-.20*np.sin(pi*v)*u-.16*np.sin(pi*u)
                  + .024*np.sin(8*pi*v+.65*u)*np.sin(pi*u))
        if side>0:
            x += .44
            height += .065
        return x,height,depth
    u,v=np.meshgrid(np.linspace(0,1,27),np.linspace(0,1,47))
    surface(mesh,"Canopy",u,v,*sail(u,v),uv=(v*1.8,u*.9))
    for t in np.linspace(0,1,7):
        path=[sail(a,t) for a in np.linspace(0,1,19)]
        beam(mesh,"Canopy",path,.009)
    edge=[sail(1,t) for t in np.linspace(0,1,51)]
    beam(mesh,"Flax",edge,.006)
    for t in np.linspace(.01,.99,75):
        x,h,d=sail(1,t)
        beam(mesh,"Flax",[(x,h,d),(x+.004*side,h-.020-.006*sin(37*t),d+.003)],.0027,4)
    for t in (0,1):
        x,h,d=sail(1,t)
        if t == 0:
            beam(mesh,"Cedar",[(x+.036*side,-.05,d),(x+.019*side,h*.63,d+.012),(x,h+.048,d)], [.027,.023,.020],11)
        else:
            beam(mesh,"Cedar",[(outer,1.65,d),(x,h-.030,d)], [.037,.021],9)
        base=sail(0,t)
        beam(mesh,"Cedar",[(base[0],-.04,d),base],.039,10)
        beam(mesh,"Cedar",[(base[0],base[1]-.027,d),(x,h-.028,d)],.025,10)
        for i in range(3):
            loop=[(x+.029*np.cos(a),h-.015+i*.012,d+.029*np.sin(a)) for a in np.linspace(0,TAU,14)]
            beam(mesh,"Flax",loop,.006,5)

def rug_roll(mesh, center, axis, length, radius, mat):
    # Sheet winding and its exposed cut edges share a spiral, including the loose lip.
    origin=np.array(center)*[1,1,-1]
    along=np.asarray(axis,dtype=float)*[1,1,-1]
    along/=np.linalg.norm(along)
    side=np.cross(along,[0,1,0])
    side/=np.linalg.norm(side)
    up=np.cross(side,along)
    t,u=np.meshgrid(np.linspace(0,1,86),np.linspace(0,1,10))
    angle=TAU*3.25*t-.55
    rad=radius*(.095+.90*t)
    ray=side*np.cos(angle[:,:,None])+up*np.sin(angle[:,:,None])
    points=(origin+along*((u-.5)*length+.004*np.sin(3*angle))[:,:,None]
            +ray*(rad*(1+.014*np.sin(u*19)))[:,:,None])
    mesh.grid(mat,points,np.stack([u,3.5*t],-1))
    for k in (0,-1):
        face=points[k]
        outside=face-ray[k]*radius*.047
        inside=face-ray[k]*radius*.276
        turns=np.linspace(0,3.25,len(face))
        uv=np.stack([np.stack([np.full(len(face),u),turns],-1) for u in (.06,.12)])
        mesh.grid("Flax",np.stack([face,outside]),uv,tint=.50)
        mesh.grid(mat,np.stack([outside,inside]),uv,tint=.60)
    # A light and dark edge where one layer lifts away from the next.
    mesh.tube(mat,points[:,-1],.004,6)

def fabric(mesh,x,depth,width,top,drop,mat):
    # Display rug spills toward the viewer, with a tighter bend over the table lip.
    profile=np.array([(.34,0),(.18,.004),(.04,0),(.006,-.008),(-.014,-.028),(-.023,-drop*.42),(-.036,-drop)])
    u,v=np.meshgrid(np.linspace(0,1,27),np.arange(len(profile)))
    d=depth+profile[v,0]+.010*np.sin(u*5*pi+.5)*v/6
    y=top+profile[v,1]+.009*np.cos(u*5*pi)*(.4+v/8)
    surface(mesh,mat,u,v,x+(u-.5)*width,y,d,uv=(u,v/6))
    for t in np.linspace(.012,.988,38):
        xx=x+(t-.5)*width
        yy=top-drop+.010*np.cos(t*5*pi)
        dd=depth-.036+.010*np.sin(t*5*pi+.5)
        beam(mesh,"Flax",[(xx,yy,dd),(xx+.003*sin(t*30),yy-.021-.009*abs(sin(54*t)),dd-.004)],.0028,4)

def vessel(mesh,x,d,y,r,h,mat,kind):
    outlines = {
        "ewer":[(.48,0),(.57,.045),(.52,.09),(.79,.18),(1,.39),(.98,.54),(.84,.67),(.49,.78),(.35,.84),(.35,.94),(.48,.97),(.50,1)],
        "bowl":[(.40,0),(.51,.06),(.53,.15),(.78,.44),(.94,.79),(1,.96),(.99,1)],
        "urn":[(.58,0),(.68,.035),(.65,.11),(.88,.24),(1,.54),(.91,.70),(.68,.82),(.63,.90),(.72,.96),(.74,1)]
    }
    profile=outlines[kind]
    shell=[(a*r,y+b*h) for a,b in profile]
    shell += [(max(.003,a*r-.009),y+b*h-.002) for a,b in reversed(profile[1:])]
    shell += [(0,y+.032*h)]
    mesh.lathe(mat,x,-d,shell,48,tint=.93)
    for level in (2,-2):
        a,b=profile[level]
        points=[(x+r*a*np.cos(t),y+h*b,d+r*a*np.sin(t)) for t in np.linspace(0,TAU,49)]
        beam(mesh,mat,points,.006,6)
    if kind=="ewer":
        path=[(x+r*(.53+.74*np.sin(t*pi)),y+h*(.86-.57*t),d) for t in np.linspace(0,1,17)]
        beam(mesh,mat,path,.012,8)

def table(mesh,x,d,width,depth,h):
    mesh.box("Cedar",(x,h-.027,-d),(width,.054,depth))
    for side in (-1,1):
        for end in (-1,1):
            xp=x+side*(width*.5-.04)
            dp=d+end*(depth*.5-.05)
            beam(mesh,"Cedar",[(xp,-.04,dp),(xp,h-.04,dp)],.031)

def wicker(mesh,x,d,r,h):
    # Horizontal withies pass alternately inside and outside the uprights.
    def width(t):
        return r*(.78+.24*np.sin(t*1.7))
    angles=np.linspace(0,TAU,89)
    for t in np.linspace(.035,.98,18):
        radii=width(t)+.0024*np.cos(angles*11+round(t*18)*pi)
        path=list(zip(x+radii*np.cos(angles),np.full_like(angles,t*h),d+radii*np.sin(angles)))
        beam(mesh,"Flax",path,.0055,4)
    for a in angles[:-1:4]:
        beam(mesh,"Cedar",[(x+width(t)*np.cos(a),t*h,d+width(t)*np.sin(a)) for t in np.linspace(0,1,6)],.006,5)
    rim=[(x+width(1)*np.cos(a),h,d+width(1)*np.sin(a)) for a in angles]
    beam(mesh,"Flax",rim,.010,6)

def rug_stall(mesh):
    table(mesh,-.94,1.99,.93,1.25,.34)
    fabric(mesh,-.94,1.38,.94,.348,.26,"Indigo wool")
    fabric(mesh,-.80,1.37,.45,.358,.15,"Madder wool")
    rolls=[(-.84,.453,1.57,.102,.66,.73,.65),(-.91,.452,1.80,.102,.70,.75,.66),
           (-.87,.619,1.69,.092,.63,.84,.55),(-.96,.746,1.80,.071,.60,.87,.50),
           (-.85,.443,2.13,.084,.65,.69,.72)]
    for i,(x,y,d,r,l,a,b) in enumerate(rolls):
        rug_roll(mesh,(x,y,d),(-a,-.022,b),l,r,"Indigo wool" if i%3==1 else "Madder wool")
    rug_roll(mesh,(-.75,.52,1.35),(-.24,1,.31),1.08,.101,"Madder wool")
    vessel(mesh,-.56,2.60,0,.17,.39,"Clay","urn")
    wicker(mesh,-.75,2.97,.17,.36)

def copper_stall(mesh):
    table(mesh,1.39,2.53,1.00,1.05,.29)
    fabric(mesh,1.42,2.02,.84,.298,.20,"Indigo wool")
    for x,d,r,h,mat,kind in [
        (1.04,2.30,.118,.33,"Brass","ewer"),(1.35,2.27,.13,.20,"Tin","bowl"),
        (1.21,2.63,.15,.39,"Brass","urn"),(1.60,2.58,.14,.33,"Patina","ewer"),
        (1.51,2.87,.16,.20,"Tin","bowl")]:
        vessel(mesh,x,d,.30,r,h,mat,kind)
    vessel(mesh,1.04,2.04,0,.16,.31,"Brass","urn")
    vessel(mesh,1.61,1.93,0,.19,.27,"Clay","urn")
    wicker(mesh,.98,2.93,.14,.25)

def build():
    textures()
    for name,side,details,anchor in [("souk_carpet_shop",-1,rug_stall,(-.84,2.34)),("souk_coppersmith",1,copper_stall,(1.67,2.58))]:
        mesh=Geometry()
        canopy(mesh,side)
        details(mesh)
        for parts in mesh.parts.values():
            for positions,*_ in parts:
                positions-=np.array([anchor[0],0,-anchor[1]])
        export_mesh(MODELS/(name+".glb"),mesh,MATERIALS,metallic={"Tin":.68,"Brass":.64,"Patina":.35})

if __name__=="__main__":
    build()
