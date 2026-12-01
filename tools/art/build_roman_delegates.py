"""Build the two standing Roman witnesses with distinct clothed listening poses."""
from pathlib import Path

import numpy as np

from build_roman_secretary import MATERIALS, TAU, curve, human_hand, sections
from gltf_mesh import Geometry, export_mesh, normalized

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
WRIST = np.array([-.008,.126,-.151])
MATERIALS = {**MATERIALS,
    "Blue mantle": ([.098,.168,.196],"environment/grain_robe.jpg",.93,None),
    "Claret mantle": ([.40,.117,.087],"environment/grain_robe.jpg",.95,None),
    "Blue edging": ([.174,.220,.22],"environment/grain_burlap.jpg",.96,None),
    "Claret edging": ([.35,.201,.154],"environment/grain_canvas.jpg",.95,None),
    "Ochre linen": ([.40,.32,.218],"environment/roman_toga.jpg",.94,None),
    "Undyed linen": ([.65,.55,.40],"environment/roman_toga.jpg",.94,None),
    "Cuff linen": ([.51,.42,.30],"environment/grain_canvas.jpg",.93,None),
    "Wrapped belt": ([.328,.213,.13],"materials/tooling.png",.92,None),
    "Fastener": ([.44,.251,.108],"materials/tooling.png",.65,None),
}
COLORS = {
    "blue":("Blue mantle","Blue edging","Ochre linen"),
    "red":("Claret mantle","Claret edging","Undyed linen"),
}


def robe(mesh, color):
    mantle,edge,linen=COLORS[color]
    y=np.linspace(.125,1.527,83)
    a=np.linspace(0,TAU,86)
    h,theta=np.meshgrid(y,a,indexing="ij")
    levels=[.125,.45,.75,1.01,1.24,1.43,1.49,1.527]
    w=np.interp(h,levels,[.211,.226,.212,.168,.172,.205,.146,.067])
    d=np.interp(h,levels,[.134,.151,.163,.133,.119,.115,.103,.064])
    drape=(1-np.exp(-((h-1.007)/.130)**2))*.011
    fold=drape*(.63*np.cos(9*theta+1.7*h)+.32*np.sin(15*theta-3.9*h))
    hip=(-.021 if color=="blue" else .014)*np.sin(np.pi*(h-.125)/1.402)
    neck=np.maximum(0,np.cos(theta))**3*np.clip((h-1.436)/.091,0,1)**2*.042
    body=np.stack([hip+(w+fold)*np.sin(theta),h-neck,(d+fold)*np.cos(theta)+.013],-1)
    uv=np.stack([theta/TAU*2.4,h*2.7],-1)
    mesh.grid(linen,body,uv)
    mesh.tube("Cuff linen",body[-1],.0026,6)
    for sign in (-1,1):
        level,u=np.meshgrid(np.linspace(.132,1.523,88),np.linspace(0,1,53),indexing="ij")
        open_line=.48+.12*np.sin(3*level+sign*.65)+.15*np.exp(-((level-1.02)/.14)**2)
        if color=="red" and sign<0:
            open_line-=.22*np.exp(-((level-1.325)/.21)**2)
        turn=open_line+(np.pi+.008-open_line)*u
        width=np.interp(level,levels,[.237,.244,.237,.191,.206,.237,.177,.078])
        depth=np.interp(level,levels,[.164,.173,.180,.154,.139,.142,.121,.074])
        waves=.010*np.sin(turn*8.1+level*5+sign*.4)+.004*np.cos(18*turn-2.9*level)
        sweep=.012*np.sin(3.3*level)*np.sin(np.pi*u)
        p=np.stack([sign*(width+waves)*np.sin(turn)+np.interp(level,y,hip[:,0]),
                    level+sweep, (depth+waves)*np.cos(turn)+.018],-1)
        mesh.grid(mantle,p,np.stack([u*2.25,level*3.2],-1),reverse=sign<0)
        mesh.tube(edge,p[:,0],.0025,6)
        mesh.tube(edge,p[0],.0015,6)
    a,v=np.meshgrid(np.linspace(0,TAU,74),np.linspace(0,1,15))
    waist=1.001+.055*v+.008*np.sin(a+.53)
    belt_w=.184+.008*np.sin(np.pi*v)
    belt_d=.143+.004*np.sin(5*np.pi*v+2*a)
    band=np.stack([belt_w*np.sin(a),waist,belt_d*np.cos(a)+.018],-1)
    mesh.grid("Wrapped belt",band,np.stack([a/TAU*2,v],-1))
    mesh.box("Fastener",(.031 if color=="red" else -.038,1.026,.166),(.036,.022,.012),.004)
    for sign in (-1,1):
        forward=.029*sign if color=="blue" else -.041*sign
        t=np.linspace(0,1,26)
        z=forward-.082+.247*t
        x=sign*(.104+.026*t)
        y=.046-.012*t
        width=np.interp(t,[0,.10,.34,.72,.90,1],[.003,.040,.049,.057,.046,.002])
        height=np.interp(t,[0,.12,.49,.73,.94,1],[.004,.034,.037,.022,.014,.003])
        sections(mesh,"Leather",np.stack([x,y,z],-1),width,height,26)
        mesh.box("Leather",(sign*.114,.012,forward+.032),(.094,.021,.215),.009)


def cuff_and_hand(mesh, sleeve_color, controls, fingers, hand, side):
    points=curve(controls,np.linspace(0,1,42))
    t=np.linspace(0,1,len(points))
    radius=np.interp(t,[0,.21,.44,.64,.84,1.],[.045,.078,.069,.059,.054,.046])
    def wrinkles(t,a):
        gathered=np.exp(-((t-.62)/.29)**2)
        return 1.+.053*np.sin(5*a-4*t)+gathered*.052*np.cos(26*t+1.6*np.sin(a))
    sleeve=sections(mesh,sleeve_color,points,radius,radius*1.05,46,wrinkles)
    wrist=points[-1]
    rim=sleeve[-1]
    inner=wrist+(rim-wrist)*.85
    mesh.grid("Cuff linen",np.stack([rim,inner]),np.stack(np.meshgrid(np.linspace(0,2,len(rim)),[0,.11]),-1))
    direction=normalized(np.array(fingers))
    near=normalized(np.array([0.,0.,1.])-direction*direction[2])
    thumb=normalized(np.cross(near,direction))
    transform=np.column_stack([thumb*side,near,direction])*.88
    for material, parts in hand.parts.items():
        for p,_,uv,tint,faces in parts:
            q=(p-WRIST)@transform.T+wrist
            index=faces[:,::-1] if side<0 else faces
            mesh.add(material,q,index,uv,tint)


def witness(color, amount, hand):
    mesh=Geometry()
    robe(mesh,color)
    if color=="blue":
        # Opposed wrists sit at different depths; the right hand rests over the left fingers.
        cuff_and_hand(mesh,COLORS[color][0],[[.146,1.466,-.03],[.215,1.358,-.005],
            [.243,1.151,.049],[.155,1.064,.178],[.081-.027*amount,1.048+.014*amount,.211]],
            [-.92,-.35,.30],hand,1)
        cuff_and_hand(mesh,COLORS[color][0],[[-.148,1.465,-.027],[-.209,1.350,-.016],
            [-.216,1.143,.056],[-.161,1.043,.195],[-.106,.993,.261]],
            [.96,-.074,-.09],hand,-1)
    else:
        # One arm falls by the hip while the other gathers the cloak high on the chest.
        cuff_and_hand(mesh,COLORS[color][0],[[.146,1.464,-.034],[.213,1.351,-.020],
            [.239,1.143,.017],[.215,1.047,.057],[.211,1.018,.109]],
            [-.05,-.97,.25],hand,1)
        cuff_and_hand(mesh,COLORS[color][0],[[-.143,1.476,-.020],[-.211,1.342,.018],
            [-.245,1.179,.092],[-.146,1.213,.152],[-.091+.018*amount,1.260+.022*amount,.192]],
            [.82,.48,-.19],hand,-1)
    return mesh


if __name__=="__main__":
    hand=Geometry()
    human_hand(hand,0.)
    for color in COLORS:
        export_mesh(MODELS/f"roman_delegate_{color}_pose.glb",witness(color,0.,hand),MATERIALS,
                    poses={"React":witness(color,1.,hand)},metallic={"Fastener":.42})
