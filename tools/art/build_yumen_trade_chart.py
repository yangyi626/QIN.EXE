"""Lay out the merchants' waybill using the campaign's western road network."""
import json
from pathlib import Path

import numpy as np

from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MATERIALS = {
    "Bark paper": ([.92,.79,.59],"environment/grain_robe.jpg",.94,None),
    "Lampblack": ([.124,.075,.036],None,.95,None),
    "Cinnabar route": ([.36,.125,.069],None,.90,None),
    "Wax": ([.37,.090,.055],None,.88,None),
}


def paper(u,v,offset=0.):
    # The vertical sheet is pinned over the dark side of the survey cart.
    x=(u-.5)*.357+.0028*np.sin(15*v+4*u)
    y=(v-.5)*.228+.0026*np.sin(18*u+2*v)
    edge=np.maximum(0.,abs(2*u-1)-.82)
    z=-.006-.043*edge**2-.0019*np.sin(9*u+6*v)-offset
    return np.stack([x,y,z],-1)


def build():
    game=json.loads((ROOT/"data/expedition_play.json").read_text())
    west=game["chapters"]["west"]
    locations={node["id"]:np.array([.083+.82*node["pos"][0],.09+.80*(1-node["pos"][1])])
               for node in west["nodes"]}
    mesh=Geometry()
    u,v=np.meshgrid(np.linspace(0,1,49),np.linspace(0,1,37))
    tint=.94+.06*np.sin(9*u+10*v)*np.cos(13*v)
    mesh.grid("Bark paper",paper(u,v),np.stack([u,v],-1),tint=tint.ravel()[:,None],reverse=True)
    merchant_road={"fork:ridge","ridge:market","market:watch","watch:goal"}
    for start,end in west["edges"]:
        origin,destination=locations[start],locations[end]
        t=np.linspace(0,1,15)
        route=origin+(destination-origin)*t[:,None]
        route[:,1]+=.023*np.sin(np.pi*t)
        primary=f"{start}:{end}" in merchant_road
        mesh.tube("Cinnabar route" if primary else "Lampblack",
                  paper(*route.T,.0011),.0013 if primary else .00075,6)
    t=np.linspace(0,2*np.pi,25)
    for u,v in locations.values():
        mesh.tube("Lampblack",paper(u+.011*np.sin(t),v+.017*np.cos(t),.0012),.00076,6)
    for row in range(6):
        u=.104+row*.027
        path=paper(np.array([u,u+.011,u+.018]),np.array([.813,.855,.821]),.0012)
        mesh.tube("Lampblack",path,.00082,6)
    mesh.box("Wax",paper(.852,.167,.0024),(.027,.024,.003),.003)
    for u in (.034,.963):
        mesh.box("Wax",paper(u,.911,.0018),(.010,.009,.003),.001)
    export_mesh(ROOT/"assets/models/yumen_trade_chart.glb",mesh,MATERIALS)


if __name__=="__main__":
    build()
