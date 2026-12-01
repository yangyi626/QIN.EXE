"""Build the open oak arch doors and the council hall's bronze fire bowl."""
from pathlib import Path

import numpy as np

from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
ARCH_X, ARCH_Z, SPRING, RADIUS = -3.96, -5.35, 2.16, 1.11
TAU = 2*np.pi
MATERIALS = {
    "Aged oak": ([.41,.375,.326], "environment/roman_oiled_oak.jpg", .88, None),
    "Oak rails": ([.32,.289,.242], "environment/roman_oiled_oak.jpg", .87, None),
    "Hinge iron": ([.145,.141,.128], "materials/tooling.png", .82, None),
    "Iron pins": ([.23,.191,.143], None, .76, None),
    "Stair limestone": ([.59,.57,.51], "environment/roman_column.jpg", .93, None),
    "Spandrel stone": ([.59,.57,.54], "environment/roman_wall.jpg", .91, None),
    "Patinated bronze": ([.29,.172,.092], "materials/tooling.png", .74, None),
    "Burnished bronze": ([.43,.246,.116], "materials/tooling.png", .64, None),
    "Charcoal": ([.069,.045,.034], None, .97, None),
    "Embers": ([.52,.116,.023], None, .88, None),
}


def build_leaf(mesh, side, angle):
    inward=-side
    hinge=np.array([ARCH_X+side*(RADIUS-.035),0.,ARCH_Z-.055])
    along=np.array([inward*np.cos(angle),0.,-np.sin(angle)])
    forward=np.array([inward*np.sin(angle),0.,np.cos(angle)])
    up=np.array([0.,1.,0.])

    def at(u,y,z):
        return hinge+u*along+y*up+z*forward

    def prism(material, lo, hi, bottom, top_left, top_right, depth, thickness, tone=1.):
        front=depth+thickness*.5
        back=depth-thickness*.5
        profile=[(lo,bottom),(hi,bottom),(hi,top_right),(lo,top_left)]
        outside=[at(u,y,front) for u,y in profile]
        inside=[at(u,y,back) for u,y in profile]
        uv=np.asarray([(u/.29,y/1.9) for u,y in profile])
        mesh.face(material,outside,forward,uv=uv,tint=tone)
        mesh.face(material,inside,-forward,uv=uv,tint=tone*.89)
        normals=(-up,along,up,-along)
        for index,normal in enumerate(normals):
            nxt=(index+1)%len(profile)
            mesh.face(material,[outside[index],outside[nxt],inside[nxt],inside[index]],normal,tint=tone*.72)

    def arch_height(u):
        offset=RADIUS-.035-u
        return SPRING+np.sqrt(max(0.,RADIUS**2-offset**2))-.045

    rng=np.random.default_rng(185+side)
    boards=[0.,.128,.274,.421,.564,.716,.852,1.066]
    for left,right in zip(boards[:-1],boards[1:]):
        left+=.0012
        right-=.0012
        depth=rng.uniform(-.0047,.0047)
        tone=.82+.16*rng.random()
        prism("Aged oak",left,right,.035,arch_height(left),arch_height(right),depth,.094,tone)
        # Bevels at the board edges take light while the grooves between them stay dark.
        for x in [left,right-.004]:
            prism("Oak rails",x,x+.0036,.043,arch_height(x)-.009,arch_height(x+.0036)-.009,
                  depth+.046,.0045,tone*.94)
    for y in [.42,1.27,2.16]:
        prism("Oak rails",.023,1.042,y-.055,y+.055,y+.055,.057,.031)
        prism("Hinge iron",-.035,.832,y-.025,y+.025,y+.022,.078,.011)
        mesh.tube("Hinge iron",[at(-.021,y-.071,.084),at(-.021,y+.070,.084)],.029,11)
        for x in [.051,.203,.361,.506,.662,.797]:
            mesh.tube("Iron pins",[at(x,y-.001,.084),at(x,y,.092)],.010,8)
    prism("Oak rails",.988,1.054,.049,arch_height(.988)-.026,arch_height(1.054)-.026,.057,.035)
    if side>0:
        center=np.linspace(0,TAU,31)
        ring=[at(.897+.035*np.sin(theta),1.065+.053*np.cos(theta),.102) for theta in center]
        mesh.tube("Hinge iron",ring,.0072,7)
        prism("Hinge iron",.863,.930,1.104,1.171,1.171,.080,.013)


def portal():
    mesh=Geometry()
    # The leaves swing outward and leave standing delegates clear of the jamb.
    build_leaf(mesh,-1,1.41)
    build_leaf(mesh,1,1.02)
    for center,width in [(-4.714,.68),(-3.956,.829),(-3.209,.640)]:
        mesh.box("Stair limestone",(center,.010,ARCH_Z-.035),(width,.038,.566),.012)
    spandrels(mesh)
    return mesh


def spandrels(mesh):
    # Keep the joints staggered across the opening and fill the inner corners above the arch.
    radius=RADIUS+.025
    roof=3.724
    wall_min,wall_max=ARCH_X-radius,ARCH_X+radius
    material="Spandrel stone"

    def curve(x):
        return SPRING+np.sqrt(np.maximum(0.,radius**2-(x-ARCH_X)**2))

    x=np.linspace(wall_min,wall_max,97)
    backing=np.stack([np.stack([x,curve(x),np.full_like(x,ARCH_Z-.199)],-1),
                      np.stack([x,np.full_like(x,roof),np.full_like(x,ARCH_Z-.199)],-1)])
    mesh.grid(material,backing,backing[:,:,:2]*.63,tint=.78)
    rng=np.random.default_rng(93)
    for course,bottom in enumerate(np.arange(SPRING-.009,roof,.257)):
        top=min(bottom+.252,roof+.006)
        span=np.sqrt(max(0.,radius**2-(top-SPRING)**2))
        runs=[(wall_min,ARCH_X-span),(ARCH_X+span,wall_max)] if span else [(wall_min,wall_max)]
        offset=(course%2)*.232
        for first,last in runs:
            joints=[first,*[x for x in np.arange(wall_min+offset,wall_max,.468)
                             if first+.012<x<last-.012],last]
            for a,b in zip(joints[:-1],joints[1:]):
                if b-a<.007:
                    continue
                x=np.linspace(a+.002,b-.002,8)
                low=np.clip(curve(x),bottom+.002,top-.0007)
                depth=ARCH_Z+.243+rng.uniform(-.001,.001)
                front=np.stack([np.stack([x,low,np.full_like(x,depth)],-1),
                                np.stack([x,np.full_like(x,top),np.full_like(x,depth)],-1)])
                mesh.grid(material,front,front[:,:,:2]*.63,tint=rng.uniform(.83,1.0))


def brazier():
    mesh=Geometry()
    mesh.lathe("Patinated bronze",0.,0.,[(.221,.004),(.244,.026),(.241,.052),(.187,.069),
        (.154,.102),(.125,.135),(.082,.188),(.071,.252),(.056,.371),(.056,.601),
        (.072,.745),(.088,.801),(.109,.827),(.153,.852),(.191,.891),
        (.237,.932),(.282,1.036),(.289,1.070),(.274,1.092),(.248,1.094),
        (.235,1.063),(.206,1.019),(.157,.977),(.018,.950)],68,3)
    for y,radius,tube in [(.055,.230,.009),(.175,.084,.010),(.242,.074,.0075),
                          (.718,.066,.008),(.829,.110,.012),(.952,.247,.010),
                          (1.080,.274,.012), (1.183,.257,.0095)]:
        theta=np.linspace(0,TAU,81)
        points=np.stack([radius*np.sin(theta),np.full_like(theta,y),radius*np.cos(theta)],-1)
        mesh.tube("Burnished bronze",points,tube,8)
    for angle in np.linspace(0,TAU,21,endpoint=False):
        sin,cos=np.sin(angle),np.cos(angle)
        mesh.tube("Patinated bronze",[(.272*sin,1.078,.272*cos),
            (.265*sin,1.142,.265*cos),(.256*sin,1.199,.256*cos)], [.0082,.0080,.0088],7)
    rng=np.random.default_rng(98)
    for index in range(29):
        angle=rng.uniform(0,TAU)
        radius=.225*np.sqrt(rng.uniform())
        loc=[radius*np.sin(angle),.975+rng.uniform(-.008,.016),radius*np.cos(angle)]
        scale=rng.uniform(.035,.057)
        mesh.box("Charcoal" if index%4 else "Embers",loc,(scale,.047,scale*.90),.014)
    return mesh


if __name__ == "__main__":
    metal={"Hinge iron":.29,"Iron pins":.41,"Patinated bronze":.40,"Burnished bronze":.49}
    export_mesh(MODELS/"roman_open_portal.glb",portal(),MATERIALS,metallic=metal)
    export_mesh(MODELS/"roman_bronze_brazier.glb",brazier(),MATERIALS,metallic=metal)
