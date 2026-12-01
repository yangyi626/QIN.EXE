class_name HarborCoast
extends Node3D
## The outer port receives the convoy. The lee-side wharf holds the landfall records.
const EYE := Vector3(16.48,1.11,1.18)
const AIM := EYE + Vector3(-8,-.232,0)
const FOV := 48.0
const SEA := -.15
const OUTER := Vector3(7.82,0,4.57)
const OUTER_ANGLE := PI*.44
const INNER := Vector3(14.78,.34,9.50)
const LANDING_EYE := Vector3(1.80,1.66,2.96)
const LANDING_AIM := Vector3(.29,.97,-2.08)
const TABLE := Vector3(-.65,0,.24)
const TABLE_ANGLE := .33
const NAMES := ["海岬全景","渔栈泊位","登陆验船"]
const REEF_EYE := Vector3(11.8,.48,.65)
const REEF_AIM := Vector3(7.82,.54,4.45)
const SWELL_A := Vector4(.86,1.22,1.31,.024)
const SWELL_B := Vector4(1.64,-.52,.94,.014)
const DOCK_CLEATS := [Vector3(2.27,.051,-.885),Vector3(.74,.042,-.875)]
const HULL_CLEATS := [Vector3(-.315,.59,.96),Vector3(-.34,.57,-.91)]
var view_index:=0
var at_reef:=false
var tide_clock:=0.0
var slate:=ShaderMaterial.new()
var pilings:=ShaderMaterial.new()
var reflection: SubViewport
var reflected_lens: Camera3D
var water_surface: ShaderMaterial
var reflection_lens: Camera3D
var next_reflection:=0.0
var cargo_brow: MeshInstance3D
var channel_marks: Dictionary={}
var navigator: HarborNavigator
var wharf: Node3D
var moored: Array[MeshInstance3D]=[]
var mooring_lines: Array[MeshInstance3D]=[]

static func datum(t: float) -> float:
	return SEA+.036*sin(.27*t)

static func surface_y(p: Vector3,t: float) -> float:
	return datum(t)+SWELL_A.w*sin(p.x*SWELL_A.x+p.z*SWELL_A.y-t*SWELL_A.z)+SWELL_B.w*sin(p.x*SWELL_B.x+p.z*SWELL_B.y-t*SWELL_B.z)

static func pier_point(local_point: Vector3) -> Vector3:
	return OUTER+local_point.rotated(Vector3.UP,OUTER_ANGLE)

static func wharf_point(local_point: Vector3) -> Vector3:
	return INNER+local_point.rotated(Vector3.UP,-PI*.5)

func model(id: String,where: Vector3,angle: float=0.0,scale_value: float=1.0,parent: Node3D=null) -> MeshInstance3D:
	var item:=MeshInstance3D.new()
	item.name=id
	item.mesh=FieldAssets.mesh(id)
	item.layers=3
	item.position=where
	item.rotation.y=angle
	item.scale=Vector3.ONE*scale_value
	var owner_node:=parent if parent!=null else self
	owner_node.add_child(item)
	return item

func build(board: TerrainBoard) -> void:
	name="OceanHarbor"
	var inlet:=model("harbor_inlet_cape",Vector3.ZERO)
	var inlet_slopes:=inlet.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
	inlet_slopes.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	inlet.set_surface_override_material(0,inlet_slopes)
	inlet.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var hills:=model("harbor_headlands",Vector3.ZERO)
	hills.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var forest:=hills.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
	forest.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	hills.set_surface_override_material(0,forest)
	var reef:=model("harbor_tide_reef",Vector3.ZERO)
	slate.shader=preload("res://shaders/harbor_reef.gdshader")
	slate.set_shader_parameter("survey",preload("res://assets/models/environment/harbor_reef_faces.jpg"))
	slate.set_shader_parameter("basalt",preload("res://assets/models/environment/harbor_basalt.jpg"))
	slate.set_shader_parameter("basalt_normal",preload("res://assets/models/environment/harbor_basalt_n.jpg"))
	reef.set_surface_override_material(0,slate)
	model("harbor_tide_palms",Vector3.ZERO)
	var pier:=model("harbor_fishing_pier",OUTER,OUTER_ANGLE)
	model("harbor_pile_growth",OUTER,OUTER_ANGLE)
	pilings.shader=preload("res://shaders/harbor_piles.gdshader")
	pilings.set_shader_parameter("wood",preload("res://assets/models/environment/yumen_trestle_elm.jpg"))
	pilings.set_shader_parameter("patina",preload("res://assets/models/environment/riverbank.jpg"))
	age_timber(pier)
	# The deck turns seaward towards the berth, leaving the incoming flank clear.
	for worker: Vector3 in [Vector3(.99,.742,.016),Vector3(-1.55,.742,-.23),Vector3(-2.32,.742,-.25)]:
		var at:=pier_point(worker)
		model("harbor_net_fisher" if worker.x<0 else "harbor_quay_hand",at,-.72 if worker.x<0 else 1.39,.43)
	for cargo: Vector3 in [Vector3(-26,SEA,-25.85),Vector3(-58,SEA,-33.15)]:
		model("harbor_sailing_junk",cargo,.13 if cargo.x< -35 else -.46,.98 if cargo.x< -35 else 2.13)
	cargo_brow=model("harbor_cargo_brow",OUTER)
	cargo_brow.visible=false
	for id: String in board.visible_preparations:
		if board.visible_preparations[id]:mark_channel(id,board.node_position(id))
	build_landing()
	populate_shores(board)
	build_lee_settlement(board)
	water_surface=board.water_material
	for mat:ShaderMaterial in [water_surface,slate,pilings]:
		mat.set_shader_parameter("swell_a",SWELL_A)
		mat.set_shader_parameter("swell_b",SWELL_B)
	step_tide(board.time)
	reflection=SubViewport.new()
	reflection.world_3d=board.get_world_3d()
	reflection.render_target_update_mode=SubViewport.UPDATE_DISABLED
	add_child(reflection)
	reflected_lens=Camera3D.new()
	reflected_lens.cull_mask=2
	reflection.add_child(reflected_lens)
	reflected_lens.current=true
	water_surface.set_shader_parameter("mirror",reflection.get_texture())

func reflect_from(lens: Camera3D,enabled: bool) -> void:
	reflection_lens=lens if enabled else null
	water_surface.set_shader_parameter("reflect_shore",enabled)
	if enabled:
		TidalReflection.render(reflection,reflected_lens,lens,datum(tide_clock))
	else:
		reflection.render_target_update_mode=SubViewport.UPDATE_DISABLED

func mark_channel(id: String,site: Vector3) -> void:
	if channel_marks.has(id):return
	var lateral:=Vector3(.32,0,-.91)
	var mark:=model("harbor_marker_buoy",Vector3(site.x,SEA,site.z)+lateral,0,.68)
	channel_marks[id]=mark

func berth_convoy(fleet: LogisticsActors) -> void:
	# Lower the loading brow only when the flagship has settled at the outer pier.
	var alongside: bool=fleet.state.get("node","")=="goal" and fleet.travel>=1
	cargo_brow.visible=alongside
	if not alongside:return
	var ship:=fleet.point_behind(0)
	var head:=pier_point(Vector3(2.91,.753,.17))
	var side:=signf((ship.affine_inverse()*head).x)
	var toe:=ship*Vector3(side*.42,.59,.0)
	var along:=toe-head
	var crosswise:=Vector3.UP.cross(along).normalized()
	var up:=along.normalized().cross(crosswise)
	cargo_brow.transform=Transform3D(Basis(crosswise,up,along),head)

func build_landing() -> void:
	wharf=Node3D.new()
	wharf.name="LandfallWharf"
	wharf.position=INNER
	wharf.rotation.y=-PI*.5
	add_child(wharf)
	age_timber(model("harbor_inner_landing",Vector3.ZERO,0,1,wharf))
	age_timber(model("harbor_chart_table",TABLE,TABLE_ANGLE,1,wharf))
	navigator=HarborNavigator.new()
	navigator.position=HarborNavigator.STATION
	navigator.rotation.y=.33
	wharf.add_child(navigator)
	for berth: Vector4 in [Vector4(2.00,-2.22,.64,.99),Vector4(1.43,-6.70,-.61,.99),Vector4(-.30,-9.26,-.92,1.06)]:
		var hull:=model("harbor_moored_junk",Vector3(berth.x,SEA-INNER.y,berth.y),berth.z,berth.w,wharf)
		moored.append(hull)
	for i in DOCK_CLEATS.size():
		model("harbor_mooring_cleat",DOCK_CLEATS[i],.36,1.0,wharf)
		model("harbor_mooring_cleat",HULL_CLEATS[i],-.19,.78,moored[0])
		mooring_lines.append(model("harbor_mooring_line",Vector3.ZERO,0,1,wharf))

func age_timber(timber: MeshInstance3D) -> void:
	for surface in timber.mesh.get_surface_count():
		if timber.mesh.surface_get_material(surface).resource_name in ["Wet pilings","Pier timber","Salted boards","Hardened planking"]:
			timber.set_surface_override_material(surface,pilings)

func build_lee_settlement(board: TerrainBoard) -> void:
	var settlement:=Node3D.new()
	settlement.name="LeeShoreSettlement"
	add_child(settlement)
	for placement: Array in [["harbor_lee_hut",Vector4(17.83,5.79,.76,-.29)],
			["harbor_lee_workshop",Vector4(20.22,5.56,.86,-.45)],
			["harbor_lee_hut",Vector4(22.99,5.42,.85,-.26)],["harbor_lee_hut",Vector4(25.57,5.09,.76,-.18)]]:
		var shelter: Vector4=placement[1]
		var base:=Vector3(shelter.x,board.height_at(shelter.x,shelter.y),shelter.y)
		model(placement[0],base,shelter.w,shelter.z,settlement)
	for point: Vector4 in [Vector4(17.86,4.81,1.1,.36),Vector4(19.34,4.49,.88,-.78),
			Vector4(20.69,4.19,1.18,1.17),Vector4(22.35,4.58,.94,.85),
			Vector4(23.96,4.56,1.15,2.09),Vector4(25.24,4.28,.88,-1.75),Vector4(26.56,4.04,1.09,.34)]:
		var base:=Vector3(point.x,board.height_at(point.x,point.y),point.y)
		model("harbor_coconut" if point.z>.95 else "monsoon_canopy",base,point.w,point.z,settlement)
	var random:=RandomNumberGenerator.new()
	random.seed=28671
	for i in 12:
		var x:=17.75+.712*i
		var z:=ExpeditionLandscape.lee_waterline(x)+random.randf_range(-.34,.48)
		model("harbor_lee_rocks",Vector3(x,board.height_at(x,z)-.016,z),random.randf()*TAU,
			random.randf_range(.57,1.16),settlement)
	var canoe:=Vector3(21.32,0,6.49)
	canoe.y=board.height_at(canoe.x,canoe.z)-.014
	model("harbor_lee_canoe",canoe,1.76,1.02,settlement)

func populate_shores(board: TerrainBoard) -> void:
	var random:=RandomNumberGenerator.new()
	random.seed=55180
	for island: Vector4 in ExpeditionLandscape.COAST:
		for i in 13:
			var a:=random.randf()*TAU
			var radius:=sqrt(random.randf())*.76
			var x:=island.x+cos(a)*radius*island.z
			var z:=island.y+sin(a)*radius*island.w
			var h:=board.height_at(x,z)
			if h<.24 or Vector2(x,z).distance_to(Vector2(OUTER.x,OUTER.z))<3.25:continue
			if x>12.3 and z>6.75 and z<12.3:continue
			if i%3==0:
				var size:=random.randf_range(.41,.77)
				# The fishers keep a clearing on the near slope; leave low scrub around its edge.
				var clearing:=smoothstep(1.2,4.75,Vector2(x,z).distance_to(Vector2(5.1,8.1)))
				board.instance("monsoon_canopy",Vector3(x,0,z),size*lerpf(.21,1.,clearing),a)
			else:
				board.instance("harbor_coconut",Vector3(x,0,z),random.randf_range(.48,.98),a)
	# Cargo stations are set inland from each berth. The landing to starboard stays clear for the pilot.
	for p:Vector4 in [Vector4(9.3,6.85,.42,1.48),Vector4(-9.5,5.12,.65,.7),Vector4(-10.49,5.37,.62,.63),Vector4(.62,-6.39,.53,-2.91),
			Vector4(4.13,7.38,.60,.23),Vector4(11.32,8.55,.62,.21),Vector4(12.61,7.20,.60,.44),
			Vector4(13.56,7.78,.53,.25)]:
		var h:=board.height_at(p.x,p.y)
		if h<-.03:continue
		board.instance("harbor_shore_house",Vector3(p.x,0,p.y),p.z,p.w)
	# The inshore ends climb onto the beaches. The market ship trades in open water.
	for landing: Vector3 in [Vector3(-8.42,.28,5.85),Vector3(4.75,.31,6.12)]:
		var pier:=model("harbor_inner_landing",landing)
		pier.scale=Vector3(.46,.79,.96)
	model("harbor_moored_junk",Vector3(-.55,SEA,-6.35),-.79,.64)

func step_tide(t: float) -> void:
	tide_clock=t
	for mat:ShaderMaterial in [water_surface,slate,pilings]:
		mat.set_shader_parameter("water_datum",datum(t))
		mat.set_shader_parameter("field_time",t)
	for mark:MeshInstance3D in channel_marks.values():
		mark.position.y=surface_y(mark.position,t)
	if is_instance_valid(reflection_lens) and t>=next_reflection:
		TidalReflection.render(reflection,reflected_lens,reflection_lens,datum(t))
		next_reflection=t+.12
	for i in moored.size():
		var hull:=moored[i]
		hull.position.y=surface_y(wharf_point(hull.position),t)-INNER.y
		hull.rotation.z=.009*sin(t*.89+i*.65)
	for i in mooring_lines.size():
		var start: Vector3=DOCK_CLEATS[i]+Vector3.UP*.117
		var finish: Vector3=moored[0].transform*(HULL_CLEATS[i]+Vector3.UP*.091)
		var span:=finish-start
		var right:=Vector3.UP.cross(span).normalized()
		var upright:=span.normalized().cross(right)
		mooring_lines[i].transform=Transform3D(Basis(right,upright,span),start)

func next_view(board: TerrainBoard) -> void:
	at_reef=false
	view_index=(view_index+1)%NAMES.size()
	frame_view(board)

func toggle_reef(board: TerrainBoard) -> void:
	if view_index!=1:return
	at_reef=not at_reef
	frame_view(board)

func frame_view(board: TerrainBoard) -> void:
	if at_reef:
		board.set_scenic_camera(REEF_EYE,REEF_AIM)
		return
	match view_index:
		0:board.set_scenic_camera(EYE,AIM)
		1:board.set_scenic_camera(pier_point(Vector3(6.80,2.12,.92)),pier_point(Vector3(2.11,.68,.11)))
		2:board.set_scenic_camera(wharf_point(LANDING_EYE),wharf_point(LANDING_AIM))
