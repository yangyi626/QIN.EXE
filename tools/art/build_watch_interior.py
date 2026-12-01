"""Model the opening side felt and the small writing kit inside the winter field tent."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from gltf_mesh import Geometry, export_mesh, normalized

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT/"assets/models"
WOOL = "environment/watch_roll_wool.jpg"
MATERIALS = {
    "Weathered felt": ([.83,.73,.66],WOOL,.98,None),
    "Selvedge": ([.44,.335,.262],WOOL,.97,None),
    "Snow-damp hem": ([.64,.58,.51],WOOL,.96,None),
    "Linen lash": ([.53,.435,.317],"environment/grain_burlap.jpg",.92,None),
    "Birch": ([.69,.54,.39],"environment/yumen_trestle_elm.jpg",.89,None),
    "Larch trim": ([.44,.34,.254],"surfaces/timber.jpg",.90,None),
    "Cast rings": ([.26,.20,.129],"materials/tooling.png",.67,None),
    "Oiled leather": ([.23,.140,.087],"materials/tooling.png",.87,None),
    "Cowhide": ([.37,.277,.197],"environment/watch_tent_felt.jpg",.93,None),
    "Fleece": ([.75,.65,.51],"environment/wool_felt.jpg",.99,None),
    "Folded paper": ([.73,.63,.48],"environment/roman_papyrus.jpg",.97,None),
    "Ink horn": ([.144,.110,.073],"materials/tooling.png",.83,None),
}


def fabric():
    reference=Image.open(ROOT/"docs/art/steppe-watch-reverse.jpg").convert("RGB")
    sample=reference.crop((106,89,132,154)).resize((512,512),Image.Resampling.LANCZOS)
    residual=np.asarray(sample,dtype=float)-np.asarray(sample.filter(ImageFilter.GaussianBlur(17)),dtype=float)
    y,x=np.indices(residual.shape[:2])
    fibers=1.8*np.cos(x*1.42+.65*np.sin(y*.63))+1.7*np.sin(y*1.51+.45*np.sin(x*.60))
    fibers+=np.random.default_rng(91).normal(0,1.6,fibers.shape)
    wool=np.array([135,102,82])+.74*residual+fibers[...,None]
    Image.fromarray(np.uint8(np.clip(wool,0,255))).save(MODELS/WOOL,quality=94)


def felt_leaf(opened):
    """A single felt sheet rolls away from the doorway around its fixed top rail."""
    mesh=Geometry()
    u,t=np.meshgrid(np.linspace(0,1,61),np.linspace(0,1,42))
    d=.14+1.54*u
    top=1.402+.012*np.sin(np.pi*u)-.011*np.cos(4.4*u)
    folds=(.028*np.sin(7.4*np.pi*u+.7*t)+.014*np.sin(15*np.pi*u-3.*t))*np.sin(np.pi*t)**.65
    if opened:
        # At the stop, the layered roll hangs outside the rail and above the sightline.
        wrap=2.7*np.pi*t
        rad=.035+.028*t+.004*np.sin(10*u+wrap)
        x=-.083-rad*np.sin(wrap)
        y=top+.075+.093*np.sin(np.pi*u)**2-rad*(1-np.cos(wrap))*.68
        d=d+.019*np.sin(15*u+wrap)*t
        # The rear tail stays on its own tie, away from the lifted part of the opening.
        tail=np.clip((u-.555)/.165,0,1)
        tail=tail*tail*(3-2*tail)
        y-=.93*tail*t**.80
        x+=.023*np.sin(18*u+5*t)*tail*t
        d+=.081*tail*t
    else:
        x=-.033+folds-.038*t
        y=(1-t)*top+t*(.026+.016*np.sin(11*u+.4))
        d=d+.021*np.sin(2*np.pi*u)*t
    points=np.stack([x,y,-d],-1)
    tex=np.stack([u*2.17,t*1.62],-1)
    mesh.grid("Weathered felt",points[:-3],tex[:-3],reverse=True)
    mesh.grid("Snow-damp hem",points[-4:],tex[-4:],reverse=True)
    for col in [0,-1]:
        mesh.tube("Selvedge",points[:,col],.0079,7)
    mesh.tube("Selvedge",points[-1],.0094,8)
    for col in [6,30,54]:
        # The fixed ties still wrap the rail after the lower edge has moved.
        p=points[1,col].copy()
        if opened:
            p[0]=-.108
            p[1]=top[0,col]+.027
        a=np.linspace(0,4*np.pi,37)
        radius=.057 if opened else .032
        loop=p+np.stack([radius*np.sin(a),radius*np.cos(a),a*.0021],-1)
        mesh.tube("Linen lash",loop,.0065,7)
        hang=np.array([loop[-1],loop[-1]+[.006,-.055,.012],loop[-1]+[.013,-.096,.013]])
        mesh.tube("Linen lash",hang,[.007,.006,.004],6)
    return mesh


def chest(mesh):
    x,z=.185,-1.353
    mesh.box("Larch trim",(x,.156,z),(.272,.276,.476),.023)
    for i in range(4):
        mesh.box("Birch",(x,.109+.039*i,z+.246),(.274,.038,.021),.005,tint=.80+.07*np.cos(i*2.6))
        mesh.box("Birch",(x+.144,.109+.039*i,z),(.019,.037,.472),.005)
    mesh.box("Birch",(x,.296,z),(.305,.078,.509),.016)
    for zz in [z-.161,z+.155]:
        mesh.box("Oiled leather",(x,.339,zz),(.308,.020,.066),.006)
        mesh.box("Oiled leather",(x+.157,.231,zz),(.018,.213,.070),.006)
        mesh.box("Cast rings",(x+.169,.237,zz),(.015,.048,.056),.006)
    for h,lean in [(.412,.07),(.532,-.12)]:
        a=np.linspace(0,2*np.pi,34)
        roll=[]
        for d,r in [(-.197,.061),(-.185,.077),(-.149,.084),(.154,.084),(.187,.075),(.198,.061)]:
            roll.append(np.stack([x+r*np.sin(a)+lean*d,h+r*.80*np.cos(a),z+d+np.zeros_like(a)],-1))
        roll=np.asarray(roll)
        mesh.grid("Weathered felt",roll,roll[:,:,[0,2]]*3.1,reverse=True)
        for row in [roll[0],roll[-1]]:
            mesh.face("Selvedge",row[:-1],[0,0,1 if row[0,2]>z else -1])
        for e in [z-.125,z+.144]:
            tie=np.stack([x+.086*np.sin(a),h+.073*np.cos(a),np.full_like(a,e)],-1)
            mesh.tube("Linen lash",tie,.0067,6)


def bench(mesh):
    x,z=.243,-.772
    for i in range(6):
        center=z+(i-2.5)*.080
        mesh.box("Birch",(x,.670+.002*np.cos(i*3.1),center),(.455,.065,.077),.008,
                 tint=.82+.13*np.sin(i*3.43)**2)
    for side in [-1,1]:
        a=x+side*.160
        mesh.box("Larch trim",(a,.626,z),(.071,.070,.493),.009)
        for end in [-1,1]:
            low=np.array([a+side*.031,.027,z+end*.188])
            high=np.array([a,.621,z-end*.161])
            mesh.tube("Larch trim",[low,high],.023,9)
            mesh.box("Cast rings",(a+side*.022,.329,z),(.016,.035,.042),.004)
    # A folio and ink horn fill the writing kit; the three quest objects stay on their original table.
    for i in range(6):
        mesh.box("Folded paper",(x+.055,.706+i*.0034,z+.055),(.218,.0045,.235),.001,
                 tint=.87+.13*np.cos(i*2.1)**2)
    mesh.box("Oiled leather",(x+.055,.731,z+.054),(.224,.012,.247),.003)
    ribbon=np.array([[x+.012,.738,z-.081],[x-.009,.745,z-.027],
                     [x+.058,.743,z+.059],[x+.082,.731,z+.177]])
    mesh.tube("Linen lash",ribbon,.0083,7)
    mesh.lathe("Ink horn",x-.122,z-.147,[(.032,.706),(.038,.718),(.035,.75),
               (.026,.78),(.019,.799),(.024,.808),(.024,.816),(.014,.816),(.012,.791)],21)
    mesh.tube("Birch",[[x-.17,.710,z+.111],[x-.103,.718,z+.176],[x-.074,.722,z+.201]],.0064,6)


def hanging_kit(mesh):
    x,z=.119,-1.195
    tilt=np.array([.044,0,.032])
    a,t=np.meshgrid(np.linspace(0,2*np.pi,36),np.linspace(0,1,19))
    radius=.041+.031*np.sin(np.pi*t*.72)+.008*np.cos(a*3)*t
    base=np.array([x,.629,z])
    bag=base+np.stack([radius*np.cos(a),.419*t,radius*.75*np.sin(a)],-1)+t[...,None]*tilt
    mesh.grid("Cowhide",bag,np.stack([a/np.pi,t],-1))
    mesh.tube("Oiled leather",bag[-1],.010,8)
    mesh.tube("Oiled leather",bag[1],.008,7)
    for i in range(5):
        root=base+tilt*.78+[.026*np.sin(i*2.13),.337,.020*np.cos(i*2.13)]
        tip=root+[-.028+.017*np.sin(i),.319+.024*np.cos(i*4.01),.031+.019*np.cos(i)]
        mesh.tube("Birch",[root,tip],.0048,5)
        blade=np.stack([tip-[.007,.079,.013],tip-[.016,.033,.002],
                        tip+[.008,0,.007],tip-[.001,.068,.004]])
        mesh.face("Fleece",blade,[1,.1,-1])
    mesh.tube("Linen lash",[[x,.652,z+.047],[x+.130,.880,z+.075],
                             [x+.043,1.329,z+.081],[x-.020,1.387,z+.046]],.0106,8)


def ground_hide(mesh):
    x,z=np.meshgrid(np.linspace(-1,1,39),np.linspace(-1,1,47))
    span=.34*(1-.19*np.cos(z*4.2))+.017*np.sin(z*14)
    u=.45+x*span
    d=-1.58+.54*z+.028*np.sin(x*9+z*3)
    y=.026+.013*np.cos(x*2+z*7)**2+.004*np.sin(26*x-12*z)
    surface=np.stack([u,y,d],-1)
    uv=np.stack([x*.82,z*1.03],-1)
    mesh.grid("Fleece",surface,uv,reverse=True)
    for edge in [surface[0],surface[-1],surface[:,0],surface[:,-1]]:
        mesh.tube("Selvedge",edge,.0046,5)


def interior():
    mesh=Geometry()
    chest(mesh)
    bench(mesh)
    hanging_kit(mesh)
    ground_hide(mesh)
    return mesh


if __name__=="__main__":
    fabric()
    export_mesh(MODELS/"watch_side_flap.glb",felt_leaf(False),MATERIALS,poses={"Lift":felt_leaf(True)})
    export_mesh(MODELS/"watch_tent_interior.glb",interior(),MATERIALS,metallic={"Cast rings":.30})
