"""Sample registered front, side and back views onto a closed head or garment. """
import numpy as np

def project(study,x,y,side_px,a,front_mid,back_mid,back_y=None):
    def sample(xx,yy):
        xx=np.clip(xx,0,study.shape[1]-1.01);yy=np.clip(yy,0,study.shape[0]-1.01)
        ix=xx.astype(int);iy=yy.astype(int);u=(xx-ix)[:,:,None];v=(yy-iy)[:,:,None]
        return ((1-u)*study[iy,ix]+u*study[iy,ix+1])*(1-v)+((1-u)*study[iy+1,ix]+u*study[iy+1,ix+1])*v
    front=sample(front_mid+.97*x,y);back=sample(back_mid-.97*x,y if back_y is None else back_y);side=sample(side_px,y)
    cos=np.cos(a);fw=np.maximum(0,cos)**3.8;bw=np.maximum(0,-cos)**3.8;sw=np.abs(np.sin(a))**3.8
    total=(fw+bw+sw)[:,:,None]
    return (front*fw[:,:,None]+back*bw[:,:,None]+side*sw[:,:,None])/total
