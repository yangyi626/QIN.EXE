class_name LogisticsActors
extends Node3D
## Models follow the accepted command history. ExpeditionMission owns every quantity.
var board
var convoy: Node3D
var wagon_bodies: MultiMeshInstance3D
var wheels: MultiMeshInstance3D
var sacks: MultiMeshInstance3D
var horses: MultiMeshInstance3D
var horse_legs: MultiMeshInstance3D
var transfers: MultiMeshInstance3D
var lost_cargo: MultiMeshInstance3D
var escort: Dictionary={}
var crews: Dictionary={}
var state: Dictionary={}
var selected:="convoy"
var from:=Vector3.ZERO
var to:=Vector3.ZERO
var travel:=1.0
var duration:=1.0
var landing_path: Array[Vector3]=[]
var landing_distances:=PackedFloat32Array()
var landing_index:=0
var elapsed:=0.0
var prepare_target:=""
var dispatch:=""
var dispatch_from:=Vector3.ZERO
var dispatch_to:=Vector3.ZERO
var dispatch_age:=1.0
var transfer_age:=1.0
var transfer_kind:=""
var wheel_phase:=0.0
var carts_settled := false
var selection_ring: MeshInstance3D
var route: Array[Vector3]=[]
var cargo_delta:=0
var people_delta:=0
const SCALE:=.78
const CART_SPACING:=2.8
var field_scale := 1.0
var wagon_scale := SCALE

func build(owner_board,definition: Dictionary,value: Dictionary) -> void:
 board=owner_board;state=value.duplicate(true)
 field_scale = 1.0 if seafaring() else 0.44
 wagon_scale = YumenPass.WAGON_TRACK/1.44 if board.western_pass else SCALE*field_scale
 convoy=Node3D.new();convoy.name="GrainConvoy";add_child(convoy)
 wagon_bodies=batch("harbor_sailing_junk" if definition["id"]=="americas" else "wagon",4,self)
 wheels=batch("wheel",16,self);sacks=batch("sack",16,self)
 horses=batch("horse",4,self);horse_legs=batch("horse_leg",16,self)
 transfers=batch("sack",4,self);transfers.multimesh.visible_instance_count=0
 lost_cargo=batch("sack",4,self);lost_cargo.multimesh.visible_instance_count=0
 pick_box(convoy,"convoy",Vector3(0,.65,0),Vector3(2.0,1.8,2.5))
 escort=formation("soldier",12,"escort");escort["root"].scale=Vector3.ONE*.73*field_scale
 if seafaring():
  var barge:=MeshInstance3D.new();barge.mesh=FieldAssets.mesh("skiff");barge.scale=Vector3(1.3,.7,1.5);barge.position=Vector3(0,-.47,.98);escort["root"].add_child(barge)
 var i:=0
 for id in value["loadout"]:
  var mesh_id: String={"builders":"worker","guard":"soldier","medicine":"medic","ropes":"porter"}[id]
  crews[id]=formation(mesh_id,3,id)
  crews[id]["offset"]=Vector3(-1.9 if i==0 else 1.9,0,-.2)*field_scale
  crews[id]["root"].scale=Vector3.ONE*.85*field_scale
  if definition["id"]=="americas":
   var tender:=MeshInstance3D.new();tender.mesh=FieldAssets.mesh("skiff");tender.scale=Vector3(1.15,.60,.61);tender.position=Vector3(0,-.41,0);crews[id]["root"].add_child(tender)
  pick_box(crews[id]["root"],id,Vector3(0,.8,.5),Vector3(1.9,1.9,2.2));i+=1
 selection_ring=MeshInstance3D.new();var ring:=TorusMesh.new();ring.inner_radius=.8;ring.outer_radius=.85;ring.rings=24;ring.ring_segments=6;selection_ring.mesh=ring
 var mat:=StandardMaterial3D.new();mat.albedo_color=Color("#d9bd7e");mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED;selection_ring.material_override=mat;add_child(selection_ring)
 var approach := Vector3(5.0,0,.7) if seafaring() else Vector3(-2.5,0,4.1)*field_scale
 if definition["id"] == "steppe":approach = SteppeCamp.STAGING_OFFSET
 route.append(board.node_position("start") + approach)
 var last_id: String=""
 for id in value["trail"]:
  route.append_array(eastern_approach(last_id,id))
  route.append(board.node_position(id))
  last_id=id
 from=board.node_position(value["node"]);to=from;convoy.position=from
 var ahead: Vector3=board.node_position("fork")-board.node_position("start") if route.size()<2 else route[-1]-route[-2]
 convoy.rotation.y=atan2(-ahead.x,-ahead.z)
 refresh_quantities();animate(0,false)

func batch(id: String,count: int,parent: Node3D) -> MultiMeshInstance3D:
 var item:=MultiMeshInstance3D.new();var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=FieldAssets.mesh(id);mm.instance_count=count
 item.multimesh=mm;parent.add_child(item);return item

func formation(mesh_id: String,count: int,id: String) -> Dictionary:
 var root:=Node3D.new();root.name="Formation_"+id;add_child(root)
 return {"root":root,"bodies":batch(mesh_id,count,root),"legs":batch("soldier_leg",count*2,root),"count":count,"id":id}

func pick_box(parent: Node3D,id: String,at: Vector3,size: Vector3) -> void:
 var area:=Area3D.new();area.collision_layer=4;area.collision_mask=0;area.set_meta("unit",id);area.position=at;parent.add_child(area)
 var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=size;shape.shape=box;area.add_child(shape)

func refresh_quantities() -> void:
 var carts:=clampi(ceili(float(state["cargo"])/100),0,4)
 wagon_bodies.multimesh.visible_instance_count=carts;wheels.multimesh.visible_instance_count=0 if seafaring() else carts*4
 sacks.multimesh.visible_instance_count=clampi(ceili(float(state["cargo"])/25),0,16)
 horses.multimesh.visible_instance_count=0 if seafaring() else carts;horse_legs.multimesh.visible_instance_count=0 if seafaring() else carts*4
 var alive:=clampi(ceili(12.0*float(state["people"])/100),0,12)
 escort["bodies"].multimesh.visible_instance_count=alive;escort["legs"].multimesh.visible_instance_count=alive*2

func seafaring() -> bool:return board.definition["id"]=="americas"

# The bridge branches on land. The history uses the same bends on reload,
# so the rear wagons finish following the planks after the leader has turned.
func eastern_approach(origin_id: String,end_id: String) -> Array[Vector3]:
 var result: Array[Vector3]=[]
 if not board.western_pass:return result
 var outward:=origin_id=="bridge" and end_id in ["water","goal"]
 var inward:=end_id=="bridge" and origin_id in ["water","goal"]
 if not (outward or inward):return result
 var centre: Vector3=board.node_position("bridge")
 var direction:=Vector3.RIGHT.rotated(Vector3.UP,YumenPass.BRIDGE_ANGLE)
 var exit: Vector3=board.node_position(end_id if outward else origin_id)
 var corner:=centre+direction*4.82
 var end_bearing:=Vector3(exit.x-corner.x,0,exit.z-corner.z).normalized()
 for i in range(5):
  var t:=float(i)/4.
  result.append((corner-direction*.75).bezier_interpolate(corner,corner,corner+end_bearing*.75,t))
 if inward:result.reverse()
 return result

func apply(value: Dictionary,kind: String,target: String,unit: String) -> void:
 var previous: String=state["node"]
 cargo_delta=int(value["cargo"])-int(state["cargo"]);people_delta=int(value["people"])-int(state["people"])
 state=value.duplicate(true);lost_cargo.multimesh.visible_instance_count=0
 if kind=="move" and previous!=value["node"]:
  from=convoy.position;to=board.node_position(value["node"])
  landing_path=eastern_approach(previous,value["node"])
  landing_index=0
  landing_distances.clear()
  if not landing_path.is_empty():
   landing_path.push_front(from)
   landing_path.append(to)
   landing_distances.append(0.)
   for i in range(1,landing_path.size()):
    landing_distances.append(landing_distances[-1]+landing_path[i-1].distance_to(landing_path[i]))
  duration=clampf(from.distance_to(to)*.32,1.5,3.2);travel=0;carts_settled=false
 elif kind=="prepare" and crews.has(unit):
  dispatch=unit;prepare_target=target;dispatch_age=0
  dispatch_from=crews[unit]["root"].position;dispatch_to=board.node_position(target)+Vector3(.85,0,.65)
 elif kind in ["trade","rest"]:
  transfer_kind=kind;transfer_age=0
  transfers.multimesh.visible_instance_count=4 if kind=="trade" else 0
 else:refresh_quantities()

func moving() -> bool:return travel<1 or dispatch_age<1 or transfer_age<1

func point_behind(distance: float) -> Transform3D:
 var points: Array[Vector3]=route.duplicate()
 if travel<1:points.append(convoy.position)
 var cursor: Vector3=points[-1]
 var toward: Vector3=board.node_position("fork")-board.node_position("start")
 for i in range(points.size()-2,-1,-1):
  var length:=Vector2(cursor.x,cursor.z).distance_to(Vector2(points[i].x,points[i].z))
  if length<.001:continue
  toward=cursor-points[i]
  if distance<=length:
   cursor=cursor.lerp(points[i],distance/length);distance=0;break
  distance-=length;cursor=points[i]
 if distance>0:cursor-=toward.normalized()*distance
 cursor.y=board.surface_height(cursor.x,cursor.z)
 var angle:=atan2(-toward.x,-toward.z)
 if seafaring():
  cursor.x=clampf(cursor.x,-10.3,10.3);cursor.z=clampf(cursor.z,-5.8,5.8)
  cursor.y=HarborCoast.surface_y(cursor,board.time)-.05
 var frame := Transform3D(Basis(Vector3.UP,angle).scaled(Vector3.ONE*(.64 if seafaring() else wagon_scale)),cursor)
 if board.western_pass:frame=YumenPass.guide_wagon(frame,board.node_position("bridge"))
 return frame

func animate(delta: float,paused: bool) -> void:
 if not is_instance_valid(convoy):return
 if not paused:
  if not board.reduced_motion:elapsed+=delta
  if travel<1:
   travel=minf(1,travel+delta/duration)
   var fraction:=smoothstep(0,1,travel)
   var line:=from.lerp(to,fraction)
   var toward:=Vector3(to.x-from.x,0,to.z-from.z)
   if not landing_path.is_empty():
    var distance:=landing_distances[-1]*fraction
    while landing_index+2<landing_path.size() and distance>=landing_distances[landing_index+1]:
     landing_index+=1
     route.append(landing_path[landing_index])
    var t:=inverse_lerp(landing_distances[landing_index],landing_distances[landing_index+1],distance)
    line=landing_path[landing_index].lerp(landing_path[landing_index+1],t)
    toward=landing_path[landing_index+1]-landing_path[landing_index]
   line.y=board.surface_height(line.x,line.z)
   wheel_phase+=convoy.position.distance_to(line)/(.34*(wagon_scale if board.western_pass else SCALE));convoy.position=line
   if toward.length()>.01:convoy.rotation.y=atan2(-toward.x,-toward.z)
   if travel>=1:
    convoy.position=to;convoy.position.y=board.surface_height(to.x,to.z);route.append(to);refresh_quantities();show_losses()
  if dispatch_age<1:
   var before:=dispatch_age;dispatch_age=minf(1,dispatch_age+delta/3.2)
   var crew_root: Node3D=crews[dispatch]["root"]
   var working: bool=dispatch_age>=.4 and dispatch_age<.65
   var fraction:=smoothstep(0,1,dispatch_age/.4) if dispatch_age<.4 else 1.0 if working else 1-smoothstep(0,1,(dispatch_age-.65)/.35)
   var location:=dispatch_from.lerp(dispatch_to,fraction);location.y=.2 if seafaring() else board.surface_height(location.x,location.z)
   crew_root.position=location
   var toward:=dispatch_to-dispatch_from
   if toward.length()>.01:crew_root.rotation.y=atan2(-toward.x,-toward.z)+(PI if dispatch_age>=.65 else 0)
   if before<.65 and dispatch_age>=.65:board.preparation_finished(prepare_target)
  if transfer_age<1:
   transfer_age=minf(1,transfer_age+delta/1.6)
   for i in range(4):
    var t:=clampf(transfer_age*1.5-i*.13,0,1)
    var start: Vector3=board.node_position(state["node"])+Vector3(1.0,.4,-.8)
    var end:=convoy.position+Vector3(0,.65,0)
    var location:=start.lerp(end,t)+Vector3(0,sin(t*PI)*.8,0)
    transfers.multimesh.set_instance_transform(i,Transform3D(Basis().scaled(Vector3.ONE*.75),location))
   if transfer_age>=1:transfers.multimesh.visible_instance_count=0;refresh_quantities()
 pose_carts()
 var escort_root: Node3D=escort["root"]
 if seafaring():
  pose_skiff(escort_root,2.8,1.62)
 else:
  escort_root.position=convoy.position+convoy.basis*Vector3(-2.15,0,2.4)*field_scale
  escort_root.position.x=clampf(escort_root.position.x,-9.65,9.65)
  escort_root.position.z=clampf(escort_root.position.z,-5.0,5.0)
  escort_root.position.y=board.surface_height(escort_root.position.x,escort_root.position.z)
  escort_root.rotation.y=convoy.rotation.y
 pose_formation(escort,travel<1)
 for id in crews:
  var group: Dictionary=crews[id]
  if id!=dispatch or dispatch_age>=1:
   if seafaring():
    pose_skiff(group["root"],0.4 if id==state["loadout"][0] else 4.35,-1.6)
   else:
    group["root"].position=convoy.position+convoy.basis*group["offset"]
    group["root"].position.y=board.surface_height(group["root"].position.x,group["root"].position.z)
    group["root"].rotation.y=convoy.rotation.y
  pose_formation(group,travel<1 or id==dispatch and (dispatch_age<.4 or dispatch_age>.65 and dispatch_age<1))
 var focus: Node3D=convoy if selected=="convoy" or not crews.has(selected) else crews[selected]["root"]
 selection_ring.position=focus.position+Vector3(0,.045,0)
 selection_ring.scale=Vector3(1.1,1,1.1) if selected=="convoy" else Vector3(.85,1,.85)

func pose_skiff(root: Node3D,distance_astern: float,flank: float) -> void:
 var keel := point_behind(distance_astern)
 var heading := keel.basis.orthonormalized()
 root.position = keel.origin + heading.x*flank + Vector3.UP*0.38
 root.position.x=clampf(root.position.x,-10.4,10.4)
 root.position.z=clampf(root.position.z,-5.9,5.9)
 # Extract yaw from the actual bow, including courses that point aft.
 root.rotation.y = atan2(heading.z.x,heading.z.z)

# Fit both axles to the ground, including the repaired bridge surface.
func fit_wagon(heading: Transform3D) -> Transform3D:
 var x_axis := heading.basis.x
 var z_axis := heading.basis.z
 var right := heading.origin+x_axis*0.72
 var left := heading.origin-x_axis*0.72
 var front := -z_axis*0.65
 var back := z_axis*0.65
 var rf: float = board.surface_height(right.x+front.x,right.z+front.z)
 var lf: float = board.surface_height(left.x+front.x,left.z+front.z)
 var rb: float = board.surface_height(right.x+back.x,right.z+back.z)
 var lb: float = board.surface_height(left.x+back.x,left.z+back.z)
 x_axis.y = (rf+rb-lf-lb)/(2.0*1.44)
 z_axis.y = (rb+lb-rf-lf)/(2.0*1.30)
 var up := z_axis.cross(x_axis).normalized()
 var rear := x_axis.normalized().cross(up)
 heading.basis = Basis(x_axis.normalized(),up,rear).scaled(Vector3.ONE*wagon_scale)
 heading.origin.y = (rf+lf+rb+lb)*0.25
 return heading

func wagon_frame(index: int) -> Transform3D:
 var spacing:=CART_SPACING*(wagon_scale/SCALE if board.western_pass else field_scale)
 var frame:=point_behind(index*spacing)
 return frame if seafaring() else fit_wagon(frame)

func wheel_frame(wagon: Transform3D,index: int) -> Transform3D:
 var axle:=Vector3(-.72 if index%2==0 else .72,.37,-.65 if index<2 else .65)
 return wagon*Transform3D(Basis(Vector3.RIGHT,wheel_phase),axle)

func pose_carts() -> void:
 if carts_settled and travel>=1.0 and not seafaring():return
 carts_settled = travel>=1.0
 for i in range(4):
  var basis_transform:=wagon_frame(i)
  wagon_bodies.multimesh.set_instance_transform(i,basis_transform)
  if seafaring():
   for j in 4:
    var stow:=Vector3((j%2)*.45-.225,.74,-.5+int(j/2)*.7)
    sacks.multimesh.set_instance_transform(i*4+j,basis_transform*Transform3D(Basis(),stow))
   continue
  var horse_transform:=basis_transform*Transform3D(Basis().scaled(Vector3.ONE*.82),Vector3(0,0,-2))
  if not seafaring():horse_transform.origin.y=board.surface_height(horse_transform.origin.x,horse_transform.origin.z)
  horses.multimesh.set_instance_transform(i,horse_transform)
  for j in range(4):
   var side: float=-1 if j%2==0 else 1
   wheels.multimesh.set_instance_transform(i*4+j,wheel_frame(basis_transform,j))
   var phase: float=sin(elapsed*9+j*PI*.5)*(.35 if travel<1 and not board.reduced_motion else 0)
   horse_legs.multimesh.set_instance_transform(i*4+j,horse_transform*Transform3D(Basis(Vector3.RIGHT,phase),Vector3(side*.17,.72,-.37 if j<2 else .34)))
   var cargo_at:=Vector3((j%2)*.45-.225,.74,-.5+int(j/2)*.7)
   sacks.multimesh.set_instance_transform(i*4+j,basis_transform*Transform3D(Basis(),cargo_at))

func show_losses() -> void:
 var count:=clampi(ceili(float(-cargo_delta)/25),0,4)
 lost_cargo.multimesh.visible_instance_count=count
 for i in range(count):
  var p:=convoy.position+Vector3(.75+i*.3,0,.5-i*.22);p.y=board.surface_height(p.x,p.z)
  lost_cargo.multimesh.set_instance_transform(i,Transform3D(Basis.from_euler(Vector3(.7,i*.9,.3)).scaled(Vector3.ONE*.7),p))

func pose_formation(group: Dictionary,walking: bool) -> void:
 var root: Node3D=group["root"]
 if board.definition["id"]=="markets":Caravanserai.align_formation(root)
 if is_instance_valid(board.upper_crossing):board.upper_crossing.center_formation(root)
 for i in range(group["count"]):
  var pos:=Vector3((i%3-1)*.58,0,int(i/3)*.78)
  var stature:=.48 if seafaring() else 1.0
  if seafaring():
   pos.x*=.60
   pos.z*=.83
  var at: Vector3=root.to_global(pos)
  pos.y=.08 if seafaring() else (board.surface_height(at.x,at.z)-root.position.y)/root.scale.y
  var gait: float=sin(elapsed*8+i*1.7)*(.38 if walking and not board.reduced_motion and not seafaring() else 0)
  group["bodies"].multimesh.set_instance_transform(i,Transform3D(Basis.from_scale(Vector3.ONE*stature),pos))
  for side in range(2):
   var hip:=pos+Vector3(-.097 if side==0 else .097,.82,0)*stature
   group["legs"].multimesh.set_instance_transform(i*2+side,Transform3D(Basis(Vector3.RIGHT,gait if side==0 else -gait).scaled(Vector3.ONE*stature),hip))
