"""Build the forested watershed from the three monsoon valley studies (NumPy and Pillow)."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from gltf_mesh import Geometry, export_mesh

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
ART = ROOT / "docs/art"
TAU = 2*np.pi
ENV = MODELS / "environment"

# Survey rows on the original 1672 x 941 northern study before its sky was cropped.
NORTH = [
    [424,402,405,383,371,343,350,350,332,315,326,325,316,326,318,298,292,268,275,275,256,254,247,227,230,226,209,205,210,185,166,169,185],
    [505,513,518,511,493,481,468,476,477,464,446,444,420,410,407,414,424,410,391,387,397,389,384,357,349,342,318,298,276,249,226,195,183],
    [586,591,584,584,583,598,605,610,619,616,590,572,554,550,552,552,550,541,523,504,494,486,486,494,486,459,453,424,403,383,369,381,353],
]
# Top, middle ridge and near shoulder traced in equal horizontal intervals of each 2172 x 724 study.
WEST = [
    [103,73,65,90,138,180,179,227,205,200,153,132,157,181,149,141,110,82,123,155,208,237,229,193],
    [244,239,254,279,310,281,299,345,348,270,227,228,204,181,185,163,148,137,173,216,254,299,277,229],
    [303,314,351,350,401,481,483,478,495,483,480,488,527,561,543,536,506,431,424,388,408,405,421,447],
]
EAST = [
    [92,108,78,89,116,94,108,125,113,135,141,163,203,196,212,243,250,247,253,227,208,211,164,176],
    [136,134,152,164,153,149,177,191,221,235,271,306,325,332,352,360,324,303,267,238,218,214,175,188],
    [211,219,190,195,219,234,259,283,313,333,376,417,449,451,489,505,476,439,406,369,321,309,280,266],
]


def smooth(lo, hi, x):
    t = np.clip((x-lo)/(hi-lo),0,1)
    return t*t*(3-2*t)


class Survey:
    def __init__(self, path, heading, span, rows, north=False):
        image = Image.open(path).convert("RGB")
        self.color = np.array(image)
        broad = np.asarray(image.filter(ImageFilter.GaussianBlur(10)),dtype=float)/255
        tone = broad @ [.28,.55,.17]
        self.forest_relief = np.clip(2.2*(.39-tone)+3.4*(broad[:,:,1]-broad[:,:,2]),-.85,.85)
        self.height, self.width = self.color.shape[:2]
        self.heading = heading
        self.span = span
        self.north = north
        x = np.linspace(0,1,self.width)
        contours = [np.interp(x,np.linspace(0,1,len(row)),row) for row in rows]
        if north:
            contours = [(row/941*864-134)/730*(self.height-1) for row in contours]
        # Find the local sky-to-forest value drop inside the hand-traced skyline.
        lum = np.array(image.convert("L"),dtype=float)
        search = np.arange(-23,24)[:,None] + contours[0].astype(int)
        search = np.clip(search,4,self.height-6)
        columns = np.arange(self.width)
        contrast = lum[search-4,columns]-lum[search+4,columns]
        skyline = search[np.argmax(contrast,axis=0),columns]+3
        self.top = np.median(np.array([np.roll(skyline,i) for i in range(-2,3)]),axis=0).astype(int)
        contours[0] = self.top
        for i in range(1,len(contours)):
            contours[i] = np.maximum(contours[i],contours[i-1]+14)
        self.ridges = [c/(self.height-1) for c in contours]
        # Sightline through the existing front reference and level-camera side surveys.
        self.horizon = ((668/941*864-134)/730) if north else .79
        self.vertical = (730/864*941/(470.5/np.tan(np.deg2rad(22.5)))*.92) if north else .62

    def local(self,angle):
        return (np.rad2deg(angle)-self.heading+180)%360-180

    def coverage(self,angle):
        # Each neighbouring pair shares a 12-degree overlap at its boundary.
        return 1-smooth(self.span/2-6,self.span/2+6,np.abs(self.local(angle)))

    def x(self,angle):
        offset = self.local(angle)
        if self.north:
            u = .5 + np.tan(np.deg2rad(np.clip(offset,-39,39)))*.679
        else:
            u = .5 + offset/(self.span+12)
        return np.clip(u,.001,.999)*(self.width-1)

    def slope(self,v):
        return (self.horizon-v)*self.vertical


SURFACE = "Forested watershed"
SIZE = (4096,768)
HIGH, LOW = .55, -.18


def crest(surveys,angle,layer):
    slope=np.zeros_like(angle)
    for view in surveys:
        v=np.interp(view.x(angle),np.arange(view.width),view.ridges[layer])
        slope += view.coverage(angle)*view.slope(v)
    return slope


# x at the upper and lower ends of each surveyed feature, upper/lower
# picture row, horizontal half-width and depth in world metres. Positive
# depth cuts a ravine behind the face. Negative depth projects a spur.
CUTS = {
    -108:[(.33,.17,.32,.81,.039,4.1),(.44,.28,.33,.76,.036,-3.5),
          (.66,.51,.39,.82,.045,4.4),(.75,.64,.15,.75,.064,-5.7),(.79,.91,.24,.73,.036,3.6)],
    108:[(.13,.28,.26,.69,.058,-4.2),(.24,.39,.22,.65,.027,3.1),
         (.40,.51,.35,.76,.041,3.9),(.67,.57,.43,.77,.040,4.8),
         (.91,.77,.30,.74,.054,-3.6)],
    0:[(.20,.04,.37,.75,.051,-3.2),(.53,.29,.45,.81,.053,3.7),
       (.69,.54,.20,.59,.043,-3.6),(.91,.74,.34,.78,.046,3.8)]
}


def forest_depth(surveys,angle,elevation):
    relief=np.zeros_like(elevation)
    for view in surveys:
        x=view.x(angle)
        u=x/(view.width-1)
        v=view.horizon-elevation/view.vertical
        y=np.clip(v*(view.height-1),0,view.height-1).astype(int)
        depth=-2.65*view.forest_relief[y,x.astype(int)]
        for high,low,top,bottom,width,amplitude in CUTS[view.heading]:
            along=np.clip((v-top)/(bottom-top),0,1)
            center=high+(low-high)*along+.009*np.sin(along*1.7*np.pi)
            envelope=smooth(top-.04,top+.07,v)*(1-smooth(bottom-.05,bottom+.08,v))
            depth+=amplitude*envelope*np.exp(-((u-center)/width)**2)
        relief+=view.coverage(angle)*depth
    return relief


def material_atlas(surveys):
    width,height=SIZE
    angle=(np.arange(width)+.5)*TAU/width-np.pi
    elevation=HIGH-(HIGH-LOW)*(np.arange(height)[:,None]+.5)/height
    rgb=np.zeros((height,width,3))
    for view in surveys:
        x=view.x(angle).astype(int)
        y=((view.horizon-elevation/view.vertical)*(view.height-1)).astype(int)
        y=np.clip(np.maximum(y,view.top[x]+2),0,view.height-1)
        rgb+=view.coverage(angle)[None,:,None]*view.color[y,x]
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))


def mountain(mesh,surveys,layer):
    angle,t=np.meshgrid(np.linspace(-np.pi,np.pi,641),np.linspace(0,1,32))
    peak=crest(surveys,angle,layer)
    foot=crest(surveys,angle,layer+1)-.095 if layer<2 else -.12
    elevation=(1-t)*peak+t*foot
    # Two-sided ridgelines with branching spurs running down into real ravines.
    phase=angle+.045*np.sin(3*angle-.8*layer)
    radial=(88,70,52)[layer]-(21,19,18)[layer]*t
    spur=(2.4*np.sin(4*phase+layer)+1.6*np.cos(7*angle+.58*t)
          +.42*np.sin(19*phase+1.9*t))
    radius=radial+spur+forest_depth(surveys,angle,elevation)
    height=.87+radius*elevation
    # The reverse face gives the crest thickness in off-axis and elevated views.
    reverse=np.linspace(1,0,8)[:-1,None]
    back_r=radius[:1]+reverse*(9.8+1.5*np.cos(5*angle[:1]+layer))
    back_h=height[:1]+(-3.1-height[:1])*reverse**1.18
    radius=np.concatenate((back_r,radius))
    height=np.concatenate((back_h,height))
    a=angle[:1]-.30
    xyz=np.stack((.82+radius*np.sin(a),height,10.30-radius*np.cos(a)),-1)
    uv_y=(HIGH-(height-.87)/radius)/(HIGH-LOW)
    uv=np.stack((np.broadcast_to((angle[:1]+np.pi)/TAU,height.shape),np.clip(uv_y,0,1)),-1)
    mesh.grid(SURFACE,xyz,uv,reverse=True)


def foothill_tree():
    """A small group of broadleaf crowns sharing a rooted fork. Used only beyond the roads."""
    mesh=Geometry()
    rng=np.random.default_rng(431)
    bark="Wet branchwood"
    leaf="Hill forest canopy"
    mesh.tube(bark,[[0,-.40,0],[.012,.51,.007],[-.018,.86,.035],[.067,1.13,.07]],
              [.115,.084,.068,.039],8)
    for i in range(8):
        a=i*2.4
        spread=(.50+.11*np.sin(i)) if i<6 else .24
        end=np.array([spread*np.cos(a),1.1+.10*i+.07*np.sin(a),spread*np.sin(a)])
        mesh.tube(bark,[[0,.64+.04*i,0],[end[0]*.60,end[1]-.24,end[2]*.60],end],
                  [.056,.039,.015],6)
        # Curved leaf sprays cross at each fork, fixed in world space. Their
        # scalloped edges stay legible when seen from either side or from above.
        u,v=np.meshgrid(np.linspace(0,1,6),np.linspace(0,1,4))
        for k in range(2):
            az=a+.94*k+.23*np.sin(i)
            right=np.array([np.cos(az),0,np.sin(az)])
            front=np.array([-np.sin(az),0,np.cos(az)])
            span=rng.uniform(.87,1.18)
            rise=span*rng.uniform(.54,.71)
            points=(end+(u[:,:,None]-.5)*right*span
                    +front*(.18*np.sin(u*np.pi)*np.sin(v*np.pi)+.19*v-.075)[:,:,None])
            points[:,:,1]+=(v-.42)*rise+.09*np.sin(np.pi*u)+.035*np.cos(az)*u
            x0,x1=(.007,.557) if (i+k)%2 else (.568,.995)
            tex=np.stack((x0+(x1-x0)*u,.98-.95*v),-1)
            mesh.grid(leaf,points,tex,tint=.91+.08*rng.random())
            # Leaf normals follow each crown's rounded upper envelope. The two
            # sides of a spray receive similar diffuse skylight through the leaves.
            pos,norm,uv,tint,indices=mesh.parts[leaf][-1]
            radial=pos-end
            radial[:,1]=.63+.32*v.ravel()
            norm=radial/np.linalg.norm(radial,axis=1,keepdims=True)
            mesh.parts[leaf][-1]=(pos,norm,uv,tint,indices)
    materials={leaf:([.94,.99,.92],"environment/monsoon_leaf_crowns.png",.94,None),
               bark:([.51,.44,.36],"environment/europe_trunk.jpg",.91,None)}
    export_mesh(MODELS/"monsoon_foothill_tree.glb",mesh,materials,alpha_cutoffs={leaf:.41})


def build():
    foothill_tree()
    surveys=[Survey(ENV/"monsoon_ridges.jpg",0,72,NORTH,True),
             Survey(ART/"monsoon-eastern-tributary.jpg",108,144,EAST),
             Survey(ART/"monsoon-western-saddle.jpg",-108,144,WEST)]
    mesh=Geometry()
    for layer in range(3):
        mountain(mesh,surveys,layer)
    texture="environment/monsoon_watershed.jpg"
    material_atlas(surveys).save(MODELS/texture,quality=94,subsampling=0,optimize=True)
    export_mesh(MODELS/"monsoon_forest_ranges.glb",mesh,{SURFACE:([1,1,1],texture,.98,None)})


if __name__=="__main__":
    build()
