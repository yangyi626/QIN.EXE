"""Make the scout's paper tracing of the two lines of tracks outside the camp."""
from pathlib import Path

import numpy as np

from gltf_mesh import Geometry, export_mesh

MODELS = Path(__file__).resolve().parents[2] / "assets/models"
MATERIALS = {
    "Mounted tracing": ([.56,.38,.24],"environment/grain_elm.jpg",.94,None),
    "Fiber sheet": ([.94,.86,.68],"environment/grain_robe.jpg",.98,None),
    "Soot impression": ([.115,.083,.065],None,.97,None),
    "Red direction": ([.45,.148,.087],None,.95,None),
}


def sheet(x,z,above=0.):
    crease=.0012*np.sin(61*x+18*z)+.0018*np.cos(51*z-11*x)
    corner=.008*np.maximum(0,abs(x)-.145)/.027
    return np.stack([x,.015+crease+corner+above,z],-1)


def trace(mesh,x,z,heading,mark):
    theta=np.linspace(.27,np.pi*1.80,57)
    radius=.020+.0014*np.cos(4*theta+mark)+.001*np.sin(13*theta)
    local=np.stack([radius*np.cos(theta),radius*1.22*np.sin(theta)],-1)
    rotation=np.array([[np.cos(heading),np.sin(heading)],[-np.sin(heading),np.cos(heading)]])
    points=local @ rotation + [x,z]
    thickness=(.0015+.00046*np.cos(10*theta+mark))*(np.sin(np.linspace(0,np.pi,len(theta)))**.6+.15)
    mesh.tube("Soot impression",sheet(*points.T,.0016),thickness,6)
    for i in range(10,49,7):
        px,pz=points[i]
        mesh.box("Soot impression",sheet(px,pz,.0017),(.0033,.0012,.0032),.0004)


def build():
    m=Geometry()
    m.box("Mounted tracing",(0,.0045,0),(.37,.009,.245),.004)
    u,v=np.meshgrid(np.linspace(-1,1,51),np.linspace(-1,1,35))
    x=u*(.174+.0030*np.sin(9*v+.7*u))
    z=v*(.113+.0028*np.cos(11*u))
    paper=sheet(x,z)
    tone=.96+.043*np.sin(u*17+v*25)*np.cos(u*11-v*14)
    m.grid("Fiber sheet",paper,np.stack([(u+1)*.5,(v+1)*.5],-1),
           tint=tone.ravel()[:,None],reverse=True)
    for number,(x,z) in enumerate([(-.125,.068),(-.075,.044),(-.015,.029),(.119,-.069),(.063,-.060),(.004,-.038)]):
        trace(m,x,z, .72 if number<3 else -2.02,number)
    for stroke in [[(-.129,.034),(-.068,.006),(-.025,.002),(-.039,.017)],
                   [(.127,-.039),(.081,-.025),(.032,-.014),(.053,-.003)]]:
        path=np.array(stroke)
        m.tube("Red direction",sheet(*path.T,.0018),.00127,6)
    export_mesh(MODELS/"steppe_track_rubbing.glb",m,MATERIALS)


if __name__=="__main__":
    build()
