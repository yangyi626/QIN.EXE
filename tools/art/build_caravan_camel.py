"""Loft a standing pack camel from the measured profile on the caravan study."""
from pathlib import Path

import numpy as np
from PIL import Image
from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
SCALE = 480.0
TAU = 2*np.pi
STRIDE = .69
SAMPLES = 12
STANCE = 2/3
MATS = {
    "Coat and cargo": ([.91,.86,.79], "environment/caravan_camel_study.jpg", .92, None),
    "Saddle wood": ([.53,.38,.26], "surfaces/timber.jpg", .85, None),
    "Hemp": ([.52,.35,.18], "environment/grain_burlap.jpg", .93, None),
}

def position(x,u,v):
    return np.stack(np.broadcast_arrays(x, (968-v)/SCALE, (680-u)/SCALE),-1)

def loft(mesh,rows,side=0,vertical=False,swatch=None,edge_inset=.10):
    """Each station has two profile tangencies and a measured half breadth."""
    stations,low,high,radius=np.array(rows,dtype=float).T
    step=np.arange(len(stations))
    t=np.linspace(0,len(step)-1,2*len(step)-1)
    stations,low,high,radius=[np.interp(t,step,a)[:,None] for a in (stations,low,high,radius)]
    angle=np.linspace(0,TAU,41)[None,:]
    cross=(low+high)/2+(high-low)/2*np.sin(angle)
    axis=np.broadcast_to(stations,cross.shape)
    u,v=(cross,axis) if vertical else (axis,cross)
    x=side+radius/SCALE*np.cos(angle)
    points=position(x,u,v)
    if swatch:
        left,top,width,height=swatch
        s=left+width*(u-u.min())/max(1,float(np.ptp(u)))
        k=top+height*(v-v.min())/max(1,float(np.ptp(v)))
    else:
        inner=(low+high)/2+(high-low)/2*np.sin(angle)*(1-edge_inset)
        s,k=(inner,v) if vertical else (u,inner)
    # On longitudinal sections a rising screen ordinate points down in world space.
    mesh.grid("Coat and cargo",points,np.stack((s/1536,k/1024),-1),reverse=vertical)

def cord(mesh,mat,points,radius):
    mesh.tube(mat,[position(x,u,v) for x,u,v in points],radius,8)

def build():
    study=ROOT/"docs/art/caravan-pack-camel.jpg"
    img=Image.open(study).convert("RGB")
    img.resize((1152,768),Image.Resampling.LANCZOS).save(MODELS/"environment/caravan_camel_study.jpg",quality=92)
    m=Geometry()
    # Barrel, withers and brisket below the removable bags.
    loft(m,[(214,370,418,12),(236,323,473,78),(287,248,508,139),(370,198,486,147),
            (482,176,497,152),(605,132,534,170),(701,145,548,165),(825,191,521,155),
            (924,211,500,135),(997,257,456,112),(1047,309,432,53),(1054,360,399,12)],
         swatch=(1118,316,60,63))
    # The exposed S-curve of the neck merges into the throat below the jaw.
    loft(m,[(958,268,454,86),(1007,280,453,98),(1052,287,449,91),(1100,286,433,83),
            (1143,270,414,76),(1180,229,384,73),(1208,172,342,70),(1231,118,303,69),
            (1263,88,254,70),(1296,85,218,64),(1324,103,181,36)])
    loft(m,[(1226,108,146,20),(1254,69,164,48),(1280,50,178,58),(1310,44,183,61),
            (1355,55,171,58),(1390,68,160,50),(1420,73,163,38),(1457,82,163,34),
            (1484,99,153,28),(1494,129,147,9)])
    for side in (-1,1):
        loft(m,[(35,1259,1269,5),(42,1254,1284,11),(59,1253,1290,16),
                (74,1259,1292,15),(93,1272,1294,8)],side*.087,True)
    # Near and far strides have individual carpi, hocks, fetlocks and broad pads.
    legs=[
        (-.183,[(394,239,394,80),(478,218,374,73),(552,205,331,58),(636,172,266,37),(680,157,235,39),(718,164,218,32),(754,169,211,22),(861,163,195,19),(897,151,198,24),(920,150,208,28),(942,150,219,31)]),
        (.177,[(404,323,435,62),(498,321,407,53),(583,300,378,44),(658,277,351,32),(703,265,344,35),(740,284,345,28),(843,329,371,19),(896,342,387,26),(938,361,426,28)]),
        (-.179,[(395,813,959,81),(473,799,909,65),(552,783,870,42),(653,758,833,32),(692,754,829,37),(733,758,809,27),(834,744,784,20),(887,731,782,25),(913,732,792,29),(945,725,806,31)]),
        (.17,[(408,892,983,63),(487,878,949,50),(601,861,925,40),(682,846,912,37),(722,856,910,29),(838,882,920,20),(898,889,944,28),(944,900,976,30)])]
    leg_parts=[]
    for x,rows in legs:
        first=len(m.parts["Coat and cargo"])
        loft(m,rows,x,True,swatch=(764,708,23,107))
        _,back,front,_=rows[-1]
        toe=front+24
        for digit in (-1,1):
            loft(m,[(926,back+12,front-10,13),(940,back+1,front+4,18),(953,back-2,toe-3,19),
                    (963,back,toe,18),(966,back+5,toe-4,15)],x+digit*.033,True,swatch=(741,933,89,31))
        leg_parts.append(range(first,len(m.parts["Coat and cargo"])))
    loft(m,[(256,272,307,15),(329,213,248,21),(396,186,215,16),(483,169,199,15),
            (544,150,190,17),(595,136,176,19),(643,135,163,12),(670,139,144,2)],0,True,swatch=(155,545,14,84))
    # Blanket over the spine, constructed across its whole width and down both flanks.
    a,b=np.meshgrid(np.linspace(-1,1,31),np.linspace(0,1,25))
    u=549+241*b+7*np.sin(b*np.pi*2)*a*a
    v=96+294*np.abs(a)**2.5+12*np.cos(b*4)*a*a+5*np.sin(b*32)*a**8
    m.grid("Coat and cargo",position(.35*np.sin(a*np.pi*.47),u,v),np.stack((u/1536,v/1024),-1),reverse=True)
    for side in (-1,1):
        for middle in (417,897):
            low,high=middle-110,middle+106
            rows=[(199,middle-16,middle+13,8),(214,middle-68,middle+63,27),
                  (240,low+20,high-15,45),(265,low+13,high-8,49),(279,low+8,high-7,48),
                  (317,low+2,high-1,57),(384,low,high,55),(418,low+9,high-8,39),
                  (437,low+44,high-35,16),(441,middle-10,middle+8,3)]
            loft(m,rows,side*.294,True)
            cord(m,"Hemp",[(side*.29,middle,200),(side*.397,middle,266),
                           (side*.415,middle-7,352),(side*.394,middle-11,408),(side*.31,middle,437)],.008)
        for u,lean in [(447,23),(837,-15)]:
            cord(m,"Saddle wood",[(side*.30,u-lean,213),(side*.25,u,91),(side*.22,u+lean,46)],.026)
        cord(m,"Saddle wood",[(side*.305,302,191),(side*.31,592,189),(side*.315,944,198)],.023)
        for at in (1273,1384):
            cord(m,"Hemp",[(side*.065,at,70),(side*.120,at-13,113),(side*.101,at-26,158),(side*.044,at-37,177)],.008)
        cord(m,"Hemp",[(side*.097,1359,151),(side*.09,1332,243),(side*.19,1221,391),
                       (side*.21,1151,425),(side*.20,1076,409),(side*.29,989,335)],.009)
    loft(m,[(485,67,91,13),(503,37,101,34),(532,25,106,39),(594,26,103,42),(710,22,109,43),
            (769,19,108,41),(793,27,102,32),(806,51,87,17)])
    export_mesh(MODELS/"caravan_camel.glb",m,MATS)
    poses={f"Walk_{i:02}": walking_pose(m,leg_parts,i/SAMPLES) for i in range(SAMPLES)}
    poses["Rest"] = walking_pose(m,leg_parts,None)
    export_mesh(MODELS/"caravan_camel_pace.glb",m,MATS,poses=poses)

def walking_pose(source,leg_parts,cycle):
    pose=Geometry()
    legs={part:leg for leg,parts in enumerate(leg_parts) for part in parts}
    for material,parts in source.parts.items():
        for i,(positions,normals,uv,tint,tri) in enumerate(parts):
            x,y,z=positions.T
            changed=positions.copy()
            nose=np.clip((-z-.65)/.73,0,1)**1.65
            if cycle is None:
                # The halter and throat move with the head while the four feet stay planted.
                changed[:,1]-=.10*nose
                changed[:,2]+=.058*nose
            else:
                leg=legs.get(i) if material=="Coat and cargo" else None
                body=.027*np.cos(2*TAU*cycle)
                if leg is None:
                    changed[:,1]+=body+.06*np.sin(TAU*cycle+.65)*nose
                    changed[:,2]+=.032*np.sin(TAU*cycle)*nose
                else:
                    # Near and far side pace in pairs, with the hind pad touching first.
                    phase=(cycle+[0,.5,1/12,7/12][leg])%1
                    ground=STRIDE*(phase-STANCE/2)
                    lift=0.
                    if phase>=STANCE:
                        swing=(phase-STANCE)/(1-STANCE)
                        ground=STRIDE*STANCE*(.5-swing*swing*(3-2*swing))
                        lift=(.175 if leg<2 else .145)*np.sin(np.pi*swing)
                    lower=np.clip(1-y/1.13,0,1)
                    # Full translation at the pad, a gradually bending hock and a quiet shoulder.
                    reach=lower**.77
                    changed[:,2]+=reach*ground
                    changed[:,1]+=lower*lift+np.clip((y-.32)/.72,0,1)*body
            pose.add(material,changed,tri,uv,tint)
    return pose

if __name__=="__main__":
    build()
