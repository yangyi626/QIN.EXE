"""Build the fitted lips and recessed oral cavity for a speaking witness."""
import numpy as np

from gltf_mesh import Geometry, export_mesh


def mouth_cut(angle, x, y, half_width, bounds):
    _, _, top, bottom = bounds(x)
    cut = np.maximum.reduce([np.abs(x)-half_width, top-y, y-bottom])
    return np.where(np.abs(angle)<np.pi/2, cut, 100.)


def build_mouth(path, texture, half_width, bounds, project, opening, relief, tint=(1,1,1)):
    def pose(amount):
        margin = half_width+2
        x,v=np.meshgrid(np.linspace(-margin,margin,63),np.linspace(0,1,19))
        mid,arc,top,bottom=bounds(x)
        mesh=Geometry()
        gap_top=mid-(.52+opening[0]*amount)*arc
        gap_bottom=mid+(.54+opening[1]*amount)*arc
        for edge,inner,depth,reverse in [(top-.9,gap_top,relief[0],True),
                                         (bottom+.9,gap_bottom,relief[1],False)]:
            row=edge+(inner-edge)*v
            bulge=depth*np.sin(np.pi*v)**.8*arc+.00035
            points,uv=project(x,row,bulge)
            mesh.grid("Lips",points,uv,reverse=reverse)
        row=top+(bottom-top)*v
        points,_=project(x,row,-.005-.0016*np.sin(np.pi*v)*arc)
        mesh.grid("Mouth interior",points,np.stack([x/(margin*2)+.5,v],-1),reverse=True)
        return mesh

    materials={
        "Lips":(tint,texture,.83,None),
        "Mouth interior":([.036,.011,.009],None,.94,None),
    }
    export_mesh(path,pose(0),materials,poses={"Speak":pose(1)})
