class_name MonsoonValley
extends Node3D
## The infirmary veranda, intake landing and transport berth share the same bank in both modes.
const EYE := Vector3(2.36,.87,12.0)
const AIM := Vector3(-.98,.91,2.35)
const FOV := 45.0
const WATERLINE := -.30
const VERANDA := Vector3(-1.76,.79,4.96)
const HOUSE_ANGLE := .90
const JETTY_CENTER := Vector3(.24,-.81,2.14)
const SKIFF_CENTER := Vector3(.38,WATERLINE-VERANDA.y,2.78)
const SKIFF_SCALE := .70
const DOCK_TALLY := Vector3(.45,-.559,2.24)
const REFLECTION_LAYER := 2
const BANK_CANES := ["monsoon_cane_mature","monsoon_cane_green","monsoon_cane_arching"]
const TRIAGE := Vector3(-4.59,.313,8.62)
const TRIAGE_BEARING := .90
const TRIAGE_SCALE := .63
var physician: MonsoonPhysician
var mirror_view: SubViewport
var mirror_camera: Camera3D
var bank_stone := ShaderMaterial.new()
const LENS_MARGIN := 1.45
var river: ShaderMaterial
var orbit_heights := PackedFloat32Array()
var lens_obstacles: Dictionary[Vector2i,Array]={}

static func on_veranda(x: float,y: float,z: float) -> Vector3:
	return VERANDA+Vector3(x,y,z).rotated(Vector3.UP,HOUSE_ANGLE)

static func on_skiff(local_point: Vector3) -> Vector3:
	var p:=SKIFF_CENTER+local_point.rotated(Vector3.UP,PI*.5)*SKIFF_SCALE
	return on_veranda(p.x,p.y,p.z)

static func at_triage(local_point: Vector3) -> Vector3:
	return TRIAGE+local_point.rotated(Vector3.UP,TRIAGE_BEARING)*TRIAGE_SCALE

static func triage_grade(x: float,z: float,bank: float) -> float:
	if absf(x-TRIAGE.x)>2.6 or absf(z-TRIAGE.z)>2.6:return bank
	var local: Vector2=(Vector2(x,z)-Vector2(TRIAGE.x,TRIAGE.z)).rotated(TRIAGE_BEARING)/TRIAGE_SCALE
	var across:=smoothstep(-2.48,-1.92,local.x)*(1.0-smoothstep(1.91,2.55,local.x))
	var along:=smoothstep(-2.24,-1.43,local.y)*(1.0-smoothstep(2.76,3.63,local.y))
	var channel:=absf(local.x-(1.78+.094*sin(local.y*.93)))
	var runoff:=(1.0-smoothstep(.08,.24,channel))*smoothstep(-1.79,-1.47,local.y)*(1.0-smoothstep(2.87,3.24,local.y))
	var pad:=TRIAGE.y-.008-.096*runoff
	return lerpf(bank,pad,across*along)

static func at_level(board: TerrainBoard,model: String,position_3d: Vector3,size_3d: float,yaw: float) -> void:
	var frame:=Transform3D(Basis(Vector3.UP,yaw).scaled(Vector3.ONE*size_3d),position_3d)
	board.static_models.get_or_add(model,[]).append(frame)

static func station(board: TerrainBoard,model: String,at: Vector3,yaw: float,scale_value: float) -> void:
	at.y=board.height_at(at.x,at.z)+.24*scale_value
	at_level(board,model,at,scale_value,yaw)

func build(board: TerrainBoard) -> void:
	name="MonsoonRiverValley"
	bank_stone.shader = preload("res://shaders/monsoon_riverstone.gdshader")
	bank_stone.set_shader_parameter("water_level", WATERLINE)
	bank_stone.set_shader_parameter("basalt", preload("res://assets/models/environment/monsoon_basalt.jpg"))
	bank_stone.set_shader_parameter("loam", preload("res://assets/models/environment/monsoon_bank.jpg"))
	bank_stone.set_shader_parameter("relief", preload("res://assets/models/environment/monsoon_bank_n.jpg"))
	at_level(board,"monsoon_clinic_house",VERANDA,1.0,HOUSE_ANGLE)
	at_level(board,"monsoon_landing_stair",on_veranda(0,-.79,1.84),1.0,HOUSE_ANGLE+PI)
	at_level(board,"monsoon_jetty",on_veranda(JETTY_CENTER.x,JETTY_CENTER.y,JETTY_CENTER.z),1.0,HOUSE_ANGLE+PI*.5)
	at_level(board,"monsoon_medicine_skiff",on_skiff(Vector3.ZERO),SKIFF_SCALE,HOUSE_ANGLE+PI*.5)
	at_level(board,"monsoon_examination_desk",on_veranda(-1.23,.006,.39),1.0,HOUSE_ANGLE)
	at_level(board,"monsoon_sample_table",on_veranda(.315,-.808,2.24),.85,HOUSE_ANGLE)
	at_level(board,"monsoon_transport_tally",on_veranda(DOCK_TALLY.x,DOCK_TALLY.y,DOCK_TALLY.z),.91,HOUSE_ANGLE+.21)
	at_level(board,"monsoon_transport_tally",on_skiff(Vector3(.03,.167,.63)),.74,HOUSE_ANGLE+PI*.5)
	at_level(board,"monsoon_mooring_lines",on_veranda(.0,0,2.06),1.0,HOUSE_ANGLE)
	# A second boat unloads beside the upstream supply station, below the open road crossing.
	var upstream_z:=-6.12
	var shore:=board.river_x(upstream_z)+ExpeditionLandscape.river_width("monsoon",upstream_z)*1.04
	at_level(board,"monsoon_jetty",Vector3(shore,-.04,upstream_z),1.05,PI*.5)
	var upstream_center:=Vector3(shore-.64,WATERLINE,upstream_z-.78)
	var upstream_yaw:=.19
	var upstream_scale:=1.12
	at_level(board,"monsoon_medicine_skiff",upstream_center,upstream_scale,upstream_yaw)
	station(board,"monsoon_transit_store",Vector3(-8.58,0,3.20),-.11,.62)
	station(board,"monsoon_filter_shed",Vector3(-6.70,0,-5.42),.83,.60)
	station(board,"monsoon_transit_store",Vector3(4.10,0,-6.06),-.58,.65)
	station(board,"monsoon_filter_shed",Vector3(9.54,0,-.08),-.42,.63)
	station(board,"monsoon_filter_shed",Vector3(6.09,0,2.69),-.82,.76)
	physician=MonsoonPhysician.new()
	physician.name="InfirmaryPhysician"
	add_child(physician)
	physician.install()
	attendant(board,"worker",on_veranda(1.17,0,.10),.34,HOUSE_ANGLE-.43)
	attendant(board,"porter",Vector3(shore-.08,-.04,upstream_z-.14),.35,-1.26)
	plant_banks(board)
	plant_foothills(board)
	build_triage(board)
	MonsoonBankRoots.build(board,self,[Vector3(-3.11,2.95,1.49),Vector3(-4.01,5.70,1.27),Vector3(-6.50,6.28,.97)])
	index_camera_clearance(board)
	survey_orbit(board)
	var ranges:=MeshInstance3D.new()
	ranges.name="ForestedWatershed"
	ranges.mesh=FieldAssets.mesh("monsoon_forest_ranges")
	ranges.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ranges.layers=REFLECTION_LAYER
	var forest:=ranges.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
	forest.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	ranges.material_override=forest
	add_child(ranges)
	var reflected_ground:=MeshInstance3D.new()
	reflected_ground.name="RiverbankReflection"
	reflected_ground.mesh=board.terrain.mesh
	reflected_ground.layers=4
	reflected_ground.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var bank_material:=board.terrain.mesh.surface_get_material(0).duplicate() as ShaderMaterial
	bank_material.set_shader_parameter("clip_submerged",true)
	reflected_ground.material_override=bank_material
	add_child(reflected_ground)
	board.camera.set_cull_mask_value(3,false)
	river=board.water_material
	var hull_center := on_skiff(Vector3.ZERO)
	var heading := (on_skiff(Vector3.BACK)-hull_center).normalized()
	river.set_shader_parameter("berth", Vector4(hull_center.x,hull_center.z,heading.x,heading.z))
	river.set_shader_parameter("skiff_scale", SKIFF_SCALE)
	var upstream_heading:=Vector3.BACK.rotated(Vector3.UP,upstream_yaw)
	river.set_shader_parameter("upstream_berth",Vector4(upstream_center.x,upstream_center.z,upstream_heading.x,upstream_heading.z))
	river.set_shader_parameter("upstream_scale",upstream_scale)
	mirror_view=SubViewport.new()
	mirror_view.world_3d=board.get_world_3d()
	mirror_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(mirror_view)
	mirror_camera=Camera3D.new()
	mirror_camera.cull_mask=REFLECTION_LAYER | 4
	mirror_view.add_child(mirror_camera)
	mirror_camera.current=true
	river.set_shader_parameter("mirror",mirror_view.get_texture())

func build_triage(board: TerrainBoard) -> void:
	# Clear only the occupied plot and the standing space at its canvas entrance.
	for species: String in ["monsoon_canopy","monsoon_giant_bamboo","monsoon_bank_shrub",
			"monsoon_fern","monsoon_taro","monsoon_bank_slab","monsoon_bank_boulder"]+BANK_CANES:
		var keep: Array=[]
		for pose: Transform3D in board.static_models.get(species,[]):
			var local: Vector3=(pose.origin-TRIAGE).rotated(Vector3.UP,-TRIAGE_BEARING)/TRIAGE_SCALE
			if local.x< -2.20 or local.x>1.95 or local.z< -1.63 or local.z>4.12:
				keep.append(pose)
		if keep.is_empty():board.static_models.erase(species)
		else:board.static_models[species]=keep
	at_level(board,"monsoon_triage_shelter",TRIAGE,TRIAGE_SCALE,TRIAGE_BEARING)
	at_level(board,"monsoon_triage_patients",TRIAGE,TRIAGE_SCALE,TRIAGE_BEARING)
	var porter:=at_triage(Vector3(2.12,0,-.48))
	porter.y=board.height_at(porter.x,porter.z)
	attendant(board,"porter",porter,.49,TRIAGE_BEARING+PI-.13)

static func attendant(board: TerrainBoard,model: String,at: Vector3,scale_value: float,yaw: float) -> void:
	at_level(board,model,at,scale_value,yaw)
	for side in [-1,1]:
		var hip:=at+Vector3(side*.097,.82,0).rotated(Vector3.UP,yaw)*scale_value
		at_level(board,"soldier_leg",hip,scale_value,yaw)

static func distance_to_roads(p: Vector2,segments: Array[PackedVector2Array]) -> float:
	var nearest:=INF
	for segment in segments:
		nearest=minf(nearest,p.distance_to(Geometry2D.get_closest_point_to_segment(p,segment[0],segment[1])))
	return nearest

func plant_foothills(board: TerrainBoard) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 449705
	# Small broadleaf trees occupy the shoulders between the playable bank and distant crests.
	for grove in 94:
		var azimuth := TAU*(grove+.45*rng.randf())/94.0
		var radius := rng.randf_range(19.0,45.0)
		var center := Vector2(sin(azimuth)*radius,3.0-cos(azimuth)*radius)
		for tree in rng.randi_range(4,10):
			var angle := rng.randf_range(0,TAU)
			var p := center+Vector2.from_angle(angle)*rng.randf_range(.1,3.65)
			var ground := board.height_at(p.x,p.y)
			if ground<.40 or absf(p.x-board.river_x(p.y))<ExpeditionLandscape.river_width("monsoon",p.y)*1.40:continue
			board.instance("monsoon_foothill_tree",Vector3(p.x,0,p.y),rng.randf_range(.68,1.44),angle,-.07)

func plant_bamboo(board: TerrainBoard, ground: TriangleMesh, at: Vector2, size: float, yaw: float) -> void:
	if at.distance_to(Vector2(VERANDA.x,VERANDA.z))>13.0:
		board.instance("monsoon_giant_bamboo",Vector3(at.x,0,at.y),size,yaw)
		return
	var rng:=RandomNumberGenerator.new()
	rng.seed=hash(Vector2i((at*100).round()))
	var stalks:=rng.randi_range(7,11)
	for i in stalks:
		var az:=yaw+i*2.39996+rng.randf_range(-.24,.24)
		var offset:=Vector2.from_angle(az)*sqrt((i+.35)/stalks)*rng.randf_range(.39,.66)*size
		var pos:=Vector3(at.x+offset.x,0,at.y+offset.y)
		var hit:=ground.intersect_segment(pos+Vector3.UP*12,pos+Vector3.DOWN*4)
		if hit.is_empty() or hit.position.y<WATERLINE+.035:continue
		pos.y=hit.position.y
		var heading:=lerp_angle(.16,-az,.55)+rng.randf_range(-.35,.35)
		var model:String=BANK_CANES[(i+rng.randi_range(0,1))%BANK_CANES.size()]
		at_level(board,model,pos,size*rng.randf_range(.77,1.15),heading)

func plant_banks(board: TerrainBoard) -> void:
	var ground:=board.terrain.mesh.generate_triangle_mesh()
	var roads: Array[PackedVector2Array]=[]
	for edge in board.definition["edges"]:
		var a:=board.node_position(edge[0])
		var b:=board.node_position(edge[1])
		roads.append(PackedVector2Array([Vector2(a.x,a.z),Vector2(b.x,b.z)]))
	var start:=board.node_position("start")
	roads.append(PackedVector2Array([Vector2(start.x-1.4,start.z+2),Vector2(start.x,start.z)]))
	var random:=RandomNumberGenerator.new()
	random.seed=70013
	# The close southeast reach stays open so the deck, water and opposite shore can be read together.
	for tree: Vector4 in [Vector4(-3.11,2.95,1.49,.36),Vector4(-4.01,5.70,1.27,2.51),
			Vector4(-6.50,6.28,.97,1.72),Vector4(-.91,8.85,.92,-1.72),Vector4(12.29,-2.36,.93,-1.6)]:
		var bamboo:=tree.z<.96
		if bamboo:plant_bamboo(board,ground,Vector2(tree.x,tree.y),tree.z,tree.w)
		else:board.instance("monsoon_canopy",Vector3(tree.x,0,tree.y),tree.z,tree.w)
	for n in range(224):
		var z:=random.randf_range(-34.0,26.0)
		var side:=1.0 if n%2==0 else -1.0
		var x:=board.river_x(z)+side*(ExpeditionLandscape.river_width("monsoon",z)*1.50+random.randf_range(.2,15.5))
		var p:=Vector2(x,z)
		if distance_to_roads(p,roads)<2.18:continue
		if p.distance_to(Vector2(VERANDA.x,VERANDA.z))<2.35 or p.distance_to(Vector2(EYE.x,EYE.z))<3.0:continue
		if p.x>-.7 and z>-.9 and z<16.0:continue
		if p.x>-.6 and p.x<13.5 and z> -17.0 and n%5!=0:continue
		if p.x<.5 and z>7.3 and z<14.0:continue
		var bamboo:=n%5==0
		var tree_size := random.randf_range(.65,1.13) if bamboo else random.randf_range(.86,1.68)
		var yaw := random.randf_range(0,TAU)
		var focus := Vector2(AIM.x,AIM.z)
		var orbit_radius := focus.distance_to(Vector2(EYE.x,EYE.z))
		# Leave the regular orbit a corridor through the western grove. Keep the
		# fixed specimen trees that frame the reference view by the infirmary.
		if x < -2 and absf(p.distance_to(focus)-orbit_radius) < 1.9*tree_size: continue
		if bamboo:plant_bamboo(board,ground,p,tree_size,yaw)
		else:board.instance("monsoon_canopy",Vector3(x,0,z),tree_size,yaw)
	# A worn approach branches from the bank road. Every slab rests in the local slope.
	for n in range(52):
		var z:=4.6+n*.17+random.randf_range(-.055,.055)
		var x:=board.river_x(z)-ExpeditionLandscape.river_width("monsoon",z)*1.22-.15+.13*sin(z*2.1)
		x+=random.randf_range(-.16,.14)
		if distance_to_roads(Vector2(x,z),roads)<.70:continue
		var at:=Vector3(x,board.height_at(x,z)-.047,z)
		var tangent:=Vector3(.09,board.height_at(x+.09,z)-at.y-.047,0).normalized()
		var along:=Vector3(0,board.height_at(x,z+.09)-at.y-.047,.09).normalized()
		var normal:=along.cross(tangent).normalized()
		along=tangent.cross(normal).normalized()
		var frame:=Basis(tangent,normal,along)*Basis(Vector3.UP,random.randf_range(-.8,.8))
		frame=frame*Basis.from_scale(Vector3(random.randf_range(.65,1.05),.41,random.randf_range(.55,.97)))
		board.static_models.get_or_add("monsoon_bank_slab",[]).append(Transform3D(frame,at))
	for n in range(560):
		var z:=random.randf_range(-19.0,20.0)
		var x:=board.river_x(z)+(1.0 if n%2==0 else -1.0)*ExpeditionLandscape.river_width("monsoon",z)*random.randf_range(1.18,2.6)
		var at:=Vector3(x,0,z)
		if distance_to_roads(Vector2(x,z),roads)<.89:continue
		if Vector2(x,z).distance_to(Vector2(VERANDA.x,VERANDA.z))<1.61:continue
		var species:="monsoon_fern" if n%3 else "monsoon_bank_shrub"
		board.instance(species,at,random.randf_range(.65,1.76),random.randf_range(0,TAU),-.028)
	for n in range(480):
		var z:=random.randf_range(-18.0,18.0)
		var side:=1.0 if n%2==0 else -1.0
		var x:=board.river_x(z)+side*(ExpeditionLandscape.river_width("monsoon",z)*random.randf_range(.88,1.63))
		var at:=Vector3(x,0,z)
		if distance_to_roads(Vector2(x,z),roads)<.75:continue
		var wet:=board.height_at(x,z)<-.20
		if wet or n%3==0:
			var stone:="monsoon_bank_slab" if n%2==0 else "monsoon_bank_boulder"
			var rock_scale:=random.randf_range(.26,1.09)
			var bearing := random.randf_range(0, TAU)
			# Isolated cobbles on the mud shelves. Bedrock emerges in aligned groups.
			if not wet and n % 7 < 3: continue
			var ledge := n % 9 < 3
			if ledge: bearing = .52 + .24 * sin(z * .63)
			var size_3d := Vector3(1.14 if ledge else .73, .82, .86) * rock_scale
			var slope_x := (board.height_at(x+.05,z)-board.height_at(x-.05,z))/.1
			var slope_z := (board.height_at(x,z+.05)-board.height_at(x,z-.05))/.1
			var normal := Vector3(-slope_x,1,-slope_z).normalized()
			var across := Vector3(1,slope_x,0).normalized()
			var frame := Basis(across, normal, across.cross(normal)) * Basis(Vector3.UP,bearing) * Basis.from_scale(size_3d)
			at.y = board.height_at(x,z) - .062 * rock_scale
			board.static_models.get_or_add(stone,[]).append(Transform3D(frame, at))
		else:
			board.instance("monsoon_taro",at,random.randf_range(.44,.97),random.randf_range(0,TAU))
	# Falling water leaves gravel in pockets of the western bank, with clear gaps between deposits.
	for pocket_z: float in [4.14,5.02,6.64,7.23,8.83,9.36,10.57,11.42]:
		var inside := board.river_x(pocket_z)
		var outside := inside-2.0*ExpeditionLandscape.river_width("monsoon",pocket_z)
		for refinement in 11:
			var midpoint := (inside+outside)*.5
			if board.height_at(midpoint,pocket_z)>WATERLINE: outside=midpoint
			else: inside=midpoint
		for pebble in 19:
			var x := inside+random.randf_range(-.19,.28)
			var z := pocket_z+random.randf_range(-.28,.28)
			if distance_to_roads(Vector2(x,z),roads)<.75:continue
			var y := board.height_at(x,z)
			if absf(y-WATERLINE)>.16:continue
			var r := random.randf_range(.061,.23)
			var pose := Basis(Vector3.UP,random.randf_range(0,TAU)) * Basis.from_scale(Vector3(r,r*.71,r*.82))
			board.static_models.get_or_add("monsoon_bank_boulder",[]).append(Transform3D(pose,Vector3(x,y-.008,z)))
	for at: Vector3 in [Vector3(-.26,1.03,10.26),Vector3(-.64,1.01,9.87),Vector3(-1.44,.85,8.80)]:
		plant_bamboo(board,ground,Vector2(at.x,at.z),at.y,at.z)

	MonsoonBankPath.build(board,ground)

# Sample nearby crowns and structures along the near part of the sightline. An orbit
# lifts over the bank without retreating into a hut or putting a leaf in the lens.
func index_camera_clearance(board: TerrainBoard) -> void:
	for model: String in ["monsoon_clinic_house","monsoon_triage_shelter","monsoon_filter_shed","monsoon_transit_store","monsoon_canopy","monsoon_giant_bamboo","monsoon_taro",
			"monsoon_fern","monsoon_bank_shrub","monsoon_bank_slab","monsoon_bank_boulder"]+BANK_CANES:
		var geometry:=FieldAssets.mesh(model).get_aabb()
		for pose: Transform3D in board.static_models.get(model,[]):
			var box:=pose*geometry
			if model in BANK_CANES or model in ["monsoon_canopy","monsoon_giant_bamboo"]:
				var scale_value:=pose.basis.x.length()
				var radius:=(.13 if model in BANK_CANES else (.27 if model=="monsoon_canopy" else .40))*scale_value
				index_lens_box(AABB(pose.origin-Vector3(radius,0,radius),Vector3(radius*2,2.2*scale_value,radius*2)))
				var top:=box.end
				box.position.y=pose.origin.y+(1.64 if model=="monsoon_canopy" else 1.32)*scale_value
				box.end=top
			index_lens_box(box)

func index_lens_box(box: AABB) -> void:
	var start:=Vector2i(floori((box.position.x-LENS_MARGIN)/3),floori((box.position.z-LENS_MARGIN)/3))
	var end:=Vector2i(floori((box.end.x+LENS_MARGIN)/3),floori((box.end.z+LENS_MARGIN)/3))
	for x in range(start.x,end.x+1):
		for z in range(start.y,end.y+1):
			lens_obstacles.get_or_add(Vector2i(x,z),[]).append(box)

# Survey one turn at the reference radius. Spread the height needed to clear an
# obstruction along the approach, so a slow drag climbs before reaching the tree.
func survey_orbit(board: TerrainBoard) -> void:
	var arm := EYE-AIM
	orbit_heights.resize(360)
	for i in 360:
		var eye := AIM+arm.rotated(Vector3.UP,deg_to_rad(i))
		eye.y = maxf(eye.y,board.height_at(eye.x,eye.z)+.30)
		orbit_heights[i] = clearance_height(board,eye,AIM)
	var grade := .115
	# Keep the designed entrance at its surveyed height even where the bamboo
	# beside it requires a steeper approach from the other bank.
	for i in range(1,360):
		grade=maxf(grade,(orbit_heights[i]-orbit_heights[0])/mini(i,360-i))
	for direction: int in [1,-1]:
		for k in 720:
			var i := posmod(k*direction,360)
			orbit_heights[i] = maxf(orbit_heights[i],orbit_heights[posmod(i-direction,360)]-grade)

func clear_camera(board: TerrainBoard,eye: Vector3,focus: Vector3) -> Vector3:
	var arm := eye-focus
	var ref := EYE-AIM
	var angle := fposmod(rad_to_deg(atan2(arm.x,arm.z)-atan2(ref.x,ref.z)),360.)
	var index := floori(angle)
	var surveyed := lerpf(orbit_heights[index],orbit_heights[(index+1)%360],angle-index)
	var delta_radius := absf(Vector2(arm.x,arm.z).length()-Vector2(ref.x,ref.z).length())
	var proximity := 1.-smoothstep(.05,2.,delta_radius+focus.distance_to(AIM))
	var lift := clearance_height(board,eye,focus)
	eye.y = lerpf(lift,maxf(lift,surveyed),proximity)
	return eye

func clearance_height(board: TerrainBoard,eye: Vector3,focus: Vector3) -> float:
	var lift:=eye.y
	for t: float in [0.0,.08,.16,.24,.32]:
		var probe:=eye.lerp(focus,t)
		var ground:=board.height_at(probe.x,probe.z)
		var clearance:=ground+lerpf(.64,.17,t/.32)
		var cell:=Vector2i(floori(probe.x/3),floori(probe.z/3))
		for box: AABB in lens_obstacles.get(cell,[]):
			var dx:=maxf(maxf(box.position.x-probe.x,probe.x-box.end.x),0)
			var dz:=maxf(maxf(box.position.z-probe.z,probe.z-box.end.z),0)
			var lateral := 1.0-smoothstep(.07,LENS_MARGIN,Vector2(dx,dz).length())
			var margin := lateral*smoothstep(-.24,.06,probe.y-box.position.y)
			clearance=maxf(clearance,lerpf(ground,box.end.y+.20,margin))
		lift=maxf(lift,(clearance-focus.y*t)/(1.0-t))
	return lift

func update_reflection(lens: Camera3D,enabled: bool) -> void:
	if not is_instance_valid(mirror_camera):return
	river.set_shader_parameter("reflect_bank",enabled)
	if not enabled:
		mirror_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
		return
	TidalReflection.render(mirror_view,mirror_camera,lens,WATERLINE)
