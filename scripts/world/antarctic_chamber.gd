class_name AntarcticChamber
extends InterludeField
## The archive and its inlaid date are the same objects in all four camera positions.
const ARCHIVE:=Vector3(.40,.837,-.63)
const TRANSFER:=Vector3(-.89,.437,1.18)
const WINDOW_MARK:=Vector3(-.637,0,.48)
const HATCH_MARK:=Vector3(.065,0,1.62)
const WINDOW_HEADING:=2.71
const HATCH_HEADING:=-.72
const EYES:=[Vector3(.054,2.109,1.364),Vector3(.65,1.58,.38),Vector3(.375,.61,.48),Vector3(1.22,1.66,-.84)]
const TARGETS:=[Vector3(-.085,.353,-.636),Vector3(.38,.82,-.55),Vector3(.145,.018,.04),Vector3(-.43,1.02,1.21)]
const FOV:=[64.5,48.,36.,64.]
const LABELS:=["回到圆窗","近看归档匣","核对舱底时标","回望冰舱入口"]
var lid: MeshInstance3D
var original: MeshInstance3D
var envoy: MeshInstance3D
var neck:=Node3D.new()
var from_envoy:=WINDOW_MARK
var from_heading:=WINDOW_HEADING
var from_glance:=0.
var lamp: OmniLight3D
var flame:=ShaderMaterial.new()
var elapsed:=0.
var movement:=1.
var from_station:=0
var from_eye: Vector3
var from_target: Vector3
var from_fov:=55.
var target: Vector3=TARGETS[0]
var decision_age:=1.

func part(id: String,where:=Vector3.ZERO) -> MeshInstance3D:
	var item:=MeshInstance3D.new()
	item.mesh=FieldAssets.mesh(id)
	item.position=where
	view_3d.add_child(item)
	return item

func build_scene() -> void:
	var hull:=part("antarctic_hull")
	var glacier:=part("antarctic_glacier")
	var ice:=ShaderMaterial.new()
	ice.shader=preload("res://shaders/antarctic_glacier.gdshader")
	ice.set_shader_parameter("ice_albedo",preload("res://assets/models/environment/antarctic_ice.jpg"))
	ice.set_shader_parameter("deep_ice",preload("res://assets/models/environment/antarctic_cleavage.jpg"))
	var snow:=ice.duplicate() as ShaderMaterial
	snow.set_shader_parameter("ice_albedo",preload("res://assets/models/environment/antarctic_rime.jpg"))
	snow.set_shader_parameter("snow_cap",1.)
	var rim:=snow.duplicate() as ShaderMaterial
	rim.set_shader_parameter("snow_cap",.18)
	for i in hull.mesh.get_surface_count():
		if hull.mesh.surface_get_material(i).resource_name=="Accreted rime":
			hull.set_surface_override_material(i,rim)
	for i in glacier.mesh.get_surface_count():
		var cap:=glacier.mesh.surface_get_material(i).resource_name=="Accreted rime"
		glacier.set_surface_override_material(i,snow if cap else ice)
	var traces:=part("antarctic_conduits")
	var enamel:=StandardMaterial3D.new()
	enamel.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	enamel.albedo_color=Color("#80b8a1")
	traces.material_override=enamel
	lid=part("antarctic_chest_lid",Vector3(.40,.927,-.63)+Vector3(0,0,-.318).rotated(Vector3.UP,-.20))
	lid.rotation.y=-.20
	lid.scale.x=1.40
	original=part("core_original",ARCHIVE)
	envoy=part("antarctic_courier",WINDOW_MARK)
	envoy.rotation.y=WINDOW_HEADING
	envoy.scale=Vector3.ONE*.99
	var head:=MeshInstance3D.new()
	head.mesh=FieldAssets.mesh("antarctic_courier_head")
	neck.position=Vector3(0,1.535,-.008)
	envoy.add_child(neck)
	head.position=-neck.position
	neck.add_child(head)
	var wick:=part("council_oil_flames",Vector3(-.507,.076,.001))
	wick.scale=Vector3(.34,.36,.34)
	flame.shader=preload("res://shaders/court_oil_fire.gdshader")
	wick.material_override=flame
	wick.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("#aec7d7")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#c4d6df")
	env.ambient_light_energy=.33
	env.ambient_light_sky_contribution=0.
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	view_3d.add_child(world)
	light_at(Vector3(-1.09,1.55,-.06),Color("#d3e6f6"),1.18,4.6,true)
	light_at(Vector3(-.53,2.28,2.36),Color("#c8d8e4"),.38,3.80)
	lamp=light_at(Vector3(-.507,.235,.001),Color("#ffad58"),.78,1.76)
	camera=Camera3D.new()
	camera.near=.035
	camera.far=40.
	view_3d.add_child(camera)
	camera.current=true
	finish_movement()
	pose_case()

func light_at(where: Vector3,color: Color,power: float,radius: float,shadows:=false) -> OmniLight3D:
	var light:=OmniLight3D.new()
	light.position=where
	light.light_color=color
	light.light_energy=power
	light.omni_range=radius
	light.shadow_enabled=shadows
	light.shadow_bias=.023
	view_3d.add_child(light)
	return light

func station_count() -> int:
	return EYES.size()

func next_label() -> String:
	return LABELS[(station+1)%LABELS.size()]

func move_to(index: int,snap: bool) -> void:
	from_station=station
	from_envoy=envoy.position
	from_heading=envoy.rotation.y
	from_glance=neck.rotation.y
	from_eye=camera.position
	from_target=target
	from_fov=camera.fov
	station=clampi(index,0,EYES.size()-1)
	yaw=0.
	movement=0.
	if snap:finish_movement()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func destination_eye() -> Vector3:
	return Vector3(.13,1.31,.63) if station==1 and outcome=="truth" else EYES[station]

func destination_target() -> Vector3:
	return TRANSFER+Vector3.UP*.025 if station==1 and outcome=="truth" else TARGETS[station]

func pose_envoy(progress: float) -> void:
	var at_hatch:=station==3
	var mark:=HATCH_MARK if at_hatch else WINDOW_MARK
	var heading:=HATCH_HEADING if at_hatch else WINDOW_HEADING
	var travel:=Vector2(mark.x-from_envoy.x,mark.z-from_envoy.z)
	var stride:=0.
	envoy.position=mark if progress>=1. else from_envoy.lerp(mark,progress)
	if travel.length()>.015 and progress<1.:
		var walking:=atan2(travel.x,travel.y)
		var steps:=travel.length()/.51
		stride=sin(progress*steps*PI)*smoothstep(0.,.15,progress)*(1.-smoothstep(.83,1.,progress))
		envoy.rotation.y=lerp_angle(from_heading,walking,smoothstep(0.,.20,progress))
		envoy.rotation.y=lerp_angle(envoy.rotation.y,heading,smoothstep(.68,1.,progress))
		envoy.position.y+=.010*stride*stride
	else:
		envoy.rotation.y=heading
	envoy.set_blend_shape_value(0,maxf(0.,-stride))
	envoy.set_blend_shape_value(1,maxf(0.,stride))
	neck.rotation.y=lerpf(from_glance,-1.03 if at_hatch else 0.,smoothstep(.38,1.,progress))

func finish_movement() -> void:
	movement=1.
	pose_envoy(1.)
	camera.position=destination_eye()
	camera.fov=FOV[station]
	target=destination_target()
	aim()

func aim() -> void:
	camera.look_at(camera.position+(target-camera.position).rotated(Vector3.UP,yaw*.66))

func set_outcome(id: String,snap: bool) -> void:
	if outcome==id:return
	outcome=id
	decision_age=1. if snap else 0.
	pose_case()
	if snap:finish_movement()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func pose_case() -> void:
	var t:=smoothstep(0,1,decision_age)
	lid.rotation.x=lerpf(-1.94,0.,t) if outcome=="seal" else -1.94
	original.position=TRANSFER if outcome=="truth" else ARCHIVE
	original.rotation.y=0. if outcome=="truth" else -.20

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if active and not motion:
		if movement<1.:finish_movement()
		if decision_age<1.:
			decision_age=1.
			pose_case()
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,_speaking: bool) -> void:
	elapsed+=delta
	flame.set_shader_parameter("fire_time",elapsed)
	lamp.light_energy=.76+.055*sin(elapsed*5.1)
	if decision_age<1.:
		decision_age=minf(1.,decision_age+delta*.85)
		pose_case()
	if movement<1.:
		movement=minf(1.,movement+delta*.96)
		var t:=smoothstep(0,1,movement)
		pose_envoy(t)
		camera.position=from_eye.lerp(destination_eye(),t)+Vector3.UP*(.095*sin(t*PI))
		if station==3 or from_station==3:
			# Swing through the clear aisle beside the raised chest and its open lid.
			camera.position+=Vector3(.55,.28,0)*sin(t*PI)
		camera.fov=lerpf(from_fov,FOV[station],t)
		target=from_target.lerp(destination_target(),t)
		aim()
