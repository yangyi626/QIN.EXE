"""Build the two-storey port galleries in street coordinates, including the return beyond the gate."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2] / "assets/models"
MATERIALS = {
    "Wall": ([.93,.84,.70],"environment/souk_limestone.jpg",.9,None),
    "Cut stone": ([1.,.89,.73],"environment/souk_limestone.jpg",.87,None),
    "Plaster": ([.72,.65,.54],"environment/souk_limestone.jpg",.94,None),
    "Vault": ([.54,.46,.37],"environment/souk_limestone.jpg",.94,None),
    "Cedar": ([.45,.32,.22],"surfaces/timber.jpg",.82,None),
    "Curtain": ([.66,.61,.50],"environment/grain_canvas.jpg",.97,None),
    "Terracotta": ([.56,.36,.22],"environment/grain_burlap.jpg",.91,None),
}
def limestone():
    worn=np.asarray(Image.open(ROOT/"environment/souk_ashlar.jpg").convert("L").resize((512,512)),float)
    grain=np.asarray(Image.open(ROOT/"environment/guild_ashlar.jpg").convert("L").resize((512,512)),float)
    value=np.clip(182+.57*(worn-worn.mean())+.48*(grain-grain.mean()),120,226)
    joints=Image.new("L",(512,512),0)
    mason=ImageDraw.Draw(joints)
    for row in range(8):
        y=row*64
        mason.line((0,y,512,y),fill=35,width=3)
        offset=(row%2)*64
        for col in range(5):
            x=col*128+offset
            mason.line((x,y,x,y+64),fill=35,width=3)
    value-=np.asarray(joints.filter(ImageFilter.GaussianBlur(1.0)),float)
    Image.fromarray((value[:,:,None]*np.array([1.,.90,.76])).astype(np.uint8)).save(ROOT/"environment/souk_limestone.jpg",quality=92)

def box(mesh,mat,center,size,tint=1.0):
    # Plain cut faces keep small gallery details inexpensive at street distance.
    c=np.asarray(center)
    v=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*np.array(size)/2+c
    for idx in [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[3,7,6,2],[0,1,5,4]]:
        f=v[idx]
        mesh.face(mat,f,f.mean(0)-c,tint=tint)

def arch(mesh,width,base,foot,rise,top,z,thickness):
    # Wedge blocks rise radially from the springing line and have joint gaps on the face.
    r=width*.384
    t=np.linspace(-np.pi/2,np.pi/2,19)
    x=r*np.sin(t)
    y=base+foot+rise*(np.cos(t)-.13*np.abs(np.sin(2*t)))
    rim=np.stack((x,y),-1)
    for i,(a,b) in enumerate(zip(rim,rim[1:])):
        for plane,n in [(z,[0,0,1]),(z-thickness,[0,0,-1])]:
            mesh.face("Wall",[(a[0],a[1],plane),(b[0],b[1],plane),(b[0],top,plane),(a[0],top,plane)],n)
        mesh.face("Vault",[(a[0],a[1],z),(b[0],b[1],z),(b[0],b[1],z-thickness),(a[0],a[1],z-thickness)],[0,-1,0])
        gap=(b-a)*.028
        normal=np.array([a[1]-b[1],b[0]-a[0]])
        normal*=.064/np.linalg.norm(normal)
        block=np.array([a+gap,b-gap,b-gap+normal,a+gap+normal])
        mesh.face("Cut stone",[(u,h,z+.013) for u,h in block],[0,0,1],tint=.73+.18*np.sin(i*2.1)**2)
    pier=width*.5-r
    for sign in (-1,1):
        center=sign*(r+pier/2)
        box(mesh,"Wall",(center,(top+base)/2,z-thickness/2),(pier,top-base,thickness))
        box(mesh,"Cut stone",(center,base+foot-.019,z-thickness/2),(pier+.023,.045,thickness+.045))
        box(mesh,"Cut stone",(center,base+.04,z-thickness/2),(pier+.021,.08,thickness+.035))
    return x,y

def balustrade(mesh,w,y,roof=False):
    mat="Cut stone" if roof else "Cedar"
    dims=(.086,.060) if roof else (.034,.025)
    for h in ([.026,.159] if roof else [.04,.13,.24]):
        box(mesh,mat,(0,y+h,0),(w,dims[1],dims[0]))
    count=8 if roof else 10
    for i in range(count):
        x=((i+.5)/count-.5)*w
        thick=.038 if roof else .014
        box(mesh,mat,(x,y+(.09 if roof else .14),.002),(thick,.15 if roof else .23,thick*1.2))

def bay(w,h,index):
    m=Geometry()
    depth=.90+(index%4)*.075
    floors=[0,h*.49,h]
    # Outer wall beyond recessed doorways. Its overlap closes the curved bay joints.
    box(m,"Wall",(0,h*.5,-depth-.26),(w+.25,h,.15))
    for j in range(2):
        base,ceiling=floors[j:j+2]
        tall=ceiling-base
        r=w*.384
        xx,yy=arch(m,w,base,.48*tall,.40*tall,ceiling,0,.19)
        # Inside only the crown is vaulted. Keep the inner envelope well above heads.
        for i in range(len(xx)-1):
            a,b=xx[i:i+2]
            l,v=yy[i:i+2]+.032
            m.face("Vault",[(a,l,-.19),(b,v,-.19),(b,v,-depth),(a,l,-depth)],[-.1,-1,0],tint=.85)
        back=-depth-.05
        opening=.17*w if (index+j)%3 else .24*w
        offset=.065*w*np.sin(index*3+j)
        sill=base+(.18 if j else .01)
        lintel=base+tall*(.66 if j else .82)
        for low,high in [(-w/2,offset-opening),(offset+opening,w/2)]:
            box(m,"Plaster",((low+high)/2,base+tall/2,back),(high-low+.09,tall,.085))
        for lo,hi in [(base,sill),(lintel,ceiling)]:
            box(m,"Plaster",(offset,(lo+hi)/2,back),(opening*2,hi-lo,.085))
        box(m,"Cut stone",(offset,lintel+.012,back+.020),(opening*2+.052,.036,.10))
        # Shop door, recess with shelf, or shuttered window behind the public gallery.
        shade="Curtain" if (index+j)%3==0 else "Cedar"
        box(m,shade,(offset,(sill+lintel)/2,back-.112),(opening*2+.012,lintel-sill,.054),tint=.77)
        if j:
            for k in range(3):
                box(m,"Cedar",(offset+(k-1)*opening*.53,(sill+lintel)/2,back+.008),(.012,lintel-sill,.024))
            box(m,"Cut stone",(offset,sill,back+.034),(opening*2+.053,.035,.112))
        else:
            for k in range(3):
                rad=.032+.012*((k+index)%3)
                x=(k-1)*.12+offset
                m.lathe("Terracotta",x,-.45,[(.65*rad,.10),(.97*rad,.14),(rad,.20),(.61*rad,.229),(.62*rad,.24)],12)
            box(m,"Cut stone",(0,.057,-.47),(w*.56,.10,.19))
        box(m,"Plaster",(0,base-.013,-depth/2),(w,.045,depth+.09))
        for side in [-1,1]:
            box(m,"Plaster",(side*(r+.022),base+tall*.36,-.40),(.066,tall*.72,.16))
    balustrade(m,w*.975,floors[1])
    for y,width,height in [(floors[1]-.034,.19,.063),(h-.07,.18,.049),(h-.021,.23,.046)]:
        box(m,"Cut stone",(0,y,-.039),(w+.023,height,width))
    balustrade(m,w*.99,h,True)
    if index%2==0:
        for s in (-1,1):
            box(m,"Cut stone",(s*w*.465,h+.092,0),(.068,.22,.11))
    return m

def wing(whole,start,end,count,height,serial,curve=0):
    a=np.array(start,dtype=float)
    b=np.array(end,dtype=float)
    direction=b-a
    normal=np.array([-direction[1],direction[0]])/np.linalg.norm(direction)
    t=np.linspace(0,1,count+1)
    spine=a+direction*t[:,None]+normal*curve*np.sin(np.pi*t)[:,None]
    for i,(left,right) in enumerate(zip(spine,spine[1:])):
        along=right-left
        w=np.linalg.norm(along)
        unit=along/w
        turn=np.array([[unit[0],0,-unit[1]],[0,1,0],[unit[1],0,unit[0]]])
        m=bay(w,height,serial+i)
        center=(left+right)/2
        for mat,parts in m.parts.items():
            for p,n,uv,color,tri in parts:
                whole.parts[mat].append((p@turn.T+[center[0],0,center[1]],n@turn.T,uv,color,tri))

def build():
    limestone()
    galleries=Geometry()
    wing(galleries,(-3.55,-1.35),(-1.47,-13.58),10,2.10,0,.20)
    wing(galleries,(-1.47,-13.58),(1.76,-13.58),4,2.10,10)
    wing(galleries,(4.49,-13.58),(8.06,-13.58),4,2.10,14)
    wing(galleries,(8.06,-13.58),(6.57,-10.30),4,2.08,18)
    wing(galleries,(5.54,-4.55),(5.12,-1.45),3,2.08,22)
    # The lane continues past the convoy destination. Its offset arch frames a second court.
    wing(galleries,(2.35,-17.25),(2.90,-22.18),4,1.82,25)
    wing(galleries,(2.90,-22.18),(7.26,-22.18),5,1.82,29)
    export_mesh(ROOT/"caravanserai_galleries.glb",galleries,MATERIALS)

if __name__=="__main__":
    build()
