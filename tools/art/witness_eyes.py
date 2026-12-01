"""Build eye apertures, a curved globe for each eye, and articulated upper lids."""
from dataclasses import dataclass

import numpy as np

from gltf_mesh import Geometry, export_mesh

EYES = "Witness eyes"
EYE_MATERIAL = ([1,1,1],"materials/brown_iris.png",.28,None)


@dataclass(frozen=True)
class Eye:
    inner: float
    outer: float
    inner_row: float
    outer_row: float
    upper: float
    lower: float
    iris: float

    def outline(self,u):
        arc=np.sin(np.pi*np.clip(u,0,1))**.80
        center=self.inner_row+(self.outer_row-self.inner_row)*u
        return center-self.upper*arc,center+self.lower*arc


def cut_face(mesh, material, points, uv, angle, row, x, eyes, additional_cuts=None):
    """Clip the regular surface where the eyelid curves cut its triangles."""
    cols=points.shape[1]
    first=np.arange((points.shape[0]-1)*cols).reshape(-1,cols)[:,:-1].ravel()
    faces=np.concatenate((np.stack([first,first+cols,first+1],-1),
                          np.stack([first+1,first+cols,first+cols+1],-1)))
    margin=np.full_like(row,100.)
    for sign,eye in eyes.items():
        distance=sign*x
        u=(distance-eye.inner)/(eye.outer-eye.inner)
        top,bottom=eye.outline(u)
        signed=np.maximum.reduce([eye.inner-distance,distance-eye.outer,top-row,row-bottom])
        margin=np.minimum(margin,np.where(np.abs(angle)<np.pi/2,signed,100))
    if additional_cuts is not None:
        margin=np.minimum(margin,additional_cuts)
    distance=margin.ravel()
    keep=distance[faces]>=0
    positions=list(points.reshape(-1,3))
    texcoords=list(uv.reshape(-1,2))
    kept=faces[keep.all(axis=1)].tolist()
    intersections={}
    for triangle in faces[keep.any(axis=1)&~keep.all(axis=1)]:
        polygon=[]
        for index,a in enumerate(triangle):
            b=triangle[(index+1)%3]
            if distance[a]>=0:polygon.append(a)
            if (distance[a]<0)==(distance[b]<0):continue
            edge=tuple(sorted((a,b)))
            if edge not in intersections:
                t=distance[a]/(distance[a]-distance[b])
                intersections[edge]=len(positions)
                positions.append(positions[a]+t*(positions[b]-positions[a]))
                texcoords.append(texcoords[a]+t*(texcoords[b]-texcoords[a]))
            polygon.append(intersections[edge])
        kept.extend([polygon[0],polygon[i],polygon[i+1]] for i in range(1,len(polygon)-1))
    used,triangles=np.unique(kept,return_inverse=True)
    mesh.add(material,np.asarray(positions)[used],triangles.reshape(-1,3),np.asarray(texcoords)[used])


def build_globes(mesh, patch, eyes, meters_per_pixel):
    u,v=np.meshgrid(np.linspace(-.035,1.035,53),np.linspace(0,1,25))
    clamped=np.clip(u,0,1)
    for sign,eye in eyes.items():
        top,bottom=eye.outline(clamped)
        x=sign*(eye.inner+(eye.outer-eye.inner)*u)
        # Recess the corners. The pad under the aperture overlaps the cut by one millimeter.
        row=top-.95+(bottom-top+1.9)*v
        sphere=patch(x,row,globe_depth(clamped,v))
        center_x=sign*(eye.inner+(eye.outer-eye.inner)*eye.iris)
        center_y=eye.outline(eye.iris)[0]+(eye.upper+eye.lower)*.30
        uv=atlas_uv(x, row, center_x, center_y, meters_per_pixel)
        mesh.grid(EYES,sphere,uv,reverse=sign>0)

def globe_depth(u,v):
    arc=np.sin(np.pi*np.clip(u,0,1))**.82
    arch=np.sin(np.pi*np.clip(v,0,1))**.84*arc
    return -.0012+.0039*arch


def atlas_uv(x,row,cx,cy,meters_per_pixel):
    # UVs specify the visible front of the existing brown eye atlas. Runtime
    # gaze moves the iris along the globe while the shaded edges remain fixed.
    extent=.115/.00665*meters_per_pixel
    return np.stack([.707+(x-cx)*extent,.298+(row-cy)*extent],-1)


def build_lids(study, source_center, source_scale, patch, eyes, model_folder, prefix,
               texture_prefix, sample, image, fit_globes=False):
    u,v=np.meshgrid(np.linspace(-.011,1.011,55),np.linspace(0,1,20))
    p=np.clip(u,0,1)
    arc=np.sin(np.pi*p)**.80
    uv=np.stack([np.clip(u,0,1),v],-1)
    for sign,eye in eyes.items():
        side="left" if sign<0 else "right"
        x=sign*(eye.inner+(eye.outer-eye.inner)*u)
        top,bottom=eye.outline(p)
        brow=top-(1.2+.40*eye.upper)*arc-.42
        open_row=brow+(top+.52-brow)*v
        shut_row=brow+(bottom+1.07-brow)*v
        # The extra curve at the moving edge keeps the lid in front of the
        # iris halfway through its shape key as well as at full closure.
        closed_depth=.0011+(.0021*np.sin(np.pi*v)**.6+.0049*v*v)*arc
        opened=Geometry()
        opened.grid("Lid",patch(x,open_row,.0008+.0009*v*arc),uv,reverse=sign>0)
        poses={}
        for name,amount in ([("Blink",1.),("MidBlink",.5)] if fit_globes else [("Blink",1.)]):
            row=open_row+(shut_row-open_row)*amount
            depth=closed_depth
            if fit_globes:
                latitude=(row-top+.95)/(bottom-top+1.9)
                depth=np.maximum(.00055+.00028*arc,globe_depth(p,latitude)+.00045)
            shape=Geometry()
            shape.grid("Lid",patch(x,row,depth),uv,reverse=sign>0)
            poses[name]=shape
        palette=sample(study,source_center+source_scale*x,open_row-.60-.80*v)
        tint=1-.14*np.exp(-((v-.995)/.16)**2)*arc
        if fit_globes:
            skin=sample(study,source_center+source_scale*x,top-1.5-(2+7.8*(1-v))*arc)
            blend=.33*np.sin(np.pi*v)**.75*arc
            palette=palette*(1-blend[...,None])+skin*blend[...,None]
        texture=f"{texture_prefix}_{side}_blink.jpg"
        image(texture,palette*tint[...,None])
        export_mesh(model_folder/f"{prefix}_{side}_lid.glb",opened,
                    {"Lid":([1,1,1],f"materials/{texture}",.79,None)},
                    poses=poses)
