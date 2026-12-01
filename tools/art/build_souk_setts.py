"""Prepare the square paving study and a periodic normal map for the market."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"assets/models/environment"

def match_edges(image, band):
    # Blend the endpoints only, preserving the large stones inside the tile.
    weights=.5*(.5+.5*np.cos(np.linspace(0,np.pi,band)))
    for axis in (0,1):
        view=np.swapaxes(image,0,axis)
        lo=view[:band].copy()
        hi=view[-band:][::-1].copy()
        blend=weights[:,None,None]
        view[:band]=lo*(1-blend)+hi*blend
        view[-band:]=(hi*(1-blend)+lo*blend)[::-1]
    return image

def build():
    art=Image.open(ROOT/"docs/art/souk-paving-study.jpg").convert("RGB")
    tile=art.crop((0,4,art.width,1183)).resize((1024,1024),Image.Resampling.LANCZOS)
    rgb=match_edges(np.asarray(tile,dtype=float),29)
    rgb*=np.array([.93,.94,.946])
    output=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    output.save(OUT/"souk_setts.jpg",quality=94)
    lum=np.asarray(output.convert("L"),dtype=float)/255.
    macro=np.asarray(output.convert("L").filter(ImageFilter.GaussianBlur(7.0)),dtype=float)/255
    relief=1.03*(lum-macro)+.17*macro
    dx=(np.roll(relief,1,1)-np.roll(relief,-1,1))*.5
    dy=(np.roll(relief,-1,0)-np.roll(relief,1,0))*.5
    normal=np.stack((dx*3.2,dy*3.2,np.ones_like(dx)),-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray(np.uint8((normal*.5+.5)*255)).save(OUT/"souk_setts_n.jpg",quality=95)

if __name__=="__main__":
    build()
