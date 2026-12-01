class_name PenglaiHarbor
extends InterludeField

const EYES:=[Vector3(-4.1,2.72,14.2),Vector3(-7.41,3.04,-9.74),Vector3(-1.85,2.76,-4.95),Vector3(-2.40,2.54,-.52)]
const TARGETS:=[Vector3(-3.12,3.05,-13.3),Vector3(-.78,1.90,-.63),Vector3(-2.81,2.31,-6.50),Vector3(-5.16,.70,-3.05)]
const FOV:=[42.,59.,38.,52.]
const LABELS:=["从宝匣望金殿","从殿前回看泊位","近看汤和与星图","查看返程水船"]
const BERTH:=Vector3(-5.58,0,-2.85)
const TABLE:=Vector3(-2.68,1.93,-6.10)
var shore:=Node3D.new()
var mirror_view:=SubViewport.new()
var mirror_camera:=Camera3D.new()
var chests: MeshInstance3D
var chart: MeshInstance3D
var signed_chart: MeshInstance3D
var boat: Node3D
var admiral: Node3D
var head: MeshInstance3D
# Joint positions on the leaned, metre-scale character. The wrist is solved against the sheet.
const SHOULDER := Vector3(-.182,1.435,.110)
const ELBOW := Vector3(-.289,1.120,.001)
const WRIST := Vector3(-.337,.915,.004)
var shoulder:=Node3D.new()
var elbow:=Node3D.new()
var palm: MeshInstance3D
var mooring_material:=ShaderMaterial.new()
var sea:=ShaderMaterial.new()
var mist:=ShaderMaterial.new()
var flame:=ShaderMaterial.new()
var elapsed:=0.
var movement:=1.
var target:=Vector3.ZERO
var from_eye:=Vector3.ZERO
var from_target:=Vector3.ZERO
var from_fov:=42.

func piece(id: String,where: Vector3,parent: Node3D=null) -> MeshInstance3D:
	var node:=MeshInstance3D.new()
	node.mesh=FieldAssets.mesh(id)
	node.layers=3
	node.position=where
	if parent:parent.add_child(node)
	else:view_3d.add_child(node)
	return node

func lamp(where: Vector3,color: Color,power: float,radius: float) -> void:
	var light:=OmniLight3D.new()
	light.position=where
	light.light_color=color
	light.light_energy=power
	light.omni_range=radius
	view_3d.add_child(light)

func build_scene() -> void:
	var temple:=piece("penglai_temple",Vector3.ZERO)
	for i in temple.mesh.get_surface_count():
		if temple.mesh.surface_get_material(i).resource_name=="Lattice glow":
			var paper:=StandardMaterial3D.new()
			paper.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
			paper.albedo_color=Color("#db9f4e")
			temple.set_surface_override_material(i,paper)
	piece("penglai_islands",Vector3.ZERO)
	var landing:=piece("penglai_landing",Vector3.ZERO)
	var flagstone:=ShaderMaterial.new()
	flagstone.shader=preload("res://shaders/penglai_quay.gdshader")
	flagstone.set_shader_parameter("basalt",preload("res://assets/models/environment/penglai_basalt.jpg"))
	flagstone.set_shader_parameter("relief",preload("res://assets/models/environment/xianyang_slate_n.png"))
	for floor_mesh in [landing,temple]:
		for surface in floor_mesh.mesh.get_surface_count():
			if floor_mesh.mesh.surface_get_material(surface).resource_name=="Wet flagstone":
				floor_mesh.set_surface_override_material(surface,flagstone)
	view_3d.add_child(shore)
	shore.rotation.y=-.07
	var pivot:=Vector3(0,0,-13.3)
	shore.position=pivot-shore.basis*pivot
	piece("penglai_foreland",Vector3.ZERO,shore)
	chests=piece("penglai_chests",Vector3(-2.30,1.03,9.34),shore)
	chests.scale=Vector3.ONE*.84
	for i in chests.mesh.get_surface_count():
		var old_material:=chests.mesh.surface_get_material(i) as StandardMaterial3D
		if old_material.resource_name=="Coin faces":
			var bright:=old_material.duplicate() as StandardMaterial3D
			bright.emission_enabled=true
			bright.emission=Color("#b78943")
			bright.emission_texture=bright.albedo_texture
			bright.emission_energy_multiplier=.48
			chests.set_surface_override_material(i,bright)
	var bank_tree:=piece("penglai_pine",Vector3(1.90,2.43,10.3),shore)
	bank_tree.rotation.y=-.57
	bank_tree.scale=Vector3(1.71,1.26,1.48)
	bank_tree.rotation.z=-.24
	var rng:=RandomNumberGenerator.new()
	rng.seed=418
	for i in 39:
		var x:=rng.randf_range(-4.60,.50)
		var z:=rng.randf_range(8.19,11.68)
		if absf(x+2.3)<1.39 and absf(z-9.34)<.73:continue
		var plant:=piece("penglai_fern",Vector3(x,.96,z),shore)
		plant.rotation.y=rng.randf_range(-PI,PI)
		plant.scale=Vector3.ONE*rng.randf_range(.40,1.04)
	for placement in [[Vector3(-9.23,5.48,-13.70),1.24,.43],[Vector3(-7.32,3.70,-11.40),.76,-1.2],[Vector3(6.5,3.09,-12.41),.91,1.42]]:
		var pine:=piece("penglai_pine",placement[0])
		pine.scale=Vector3.ONE*float(placement[1])
		pine.rotation.y=placement[2]
	boat=piece("penglai_boat",BERTH)
	boat.rotation.y=-PI*.5
	var lines:=piece("penglai_moorings",BERTH)
	mooring_material.shader=preload("res://shaders/penglai_rope.gdshader")
	lines.material_override=mooring_material
	chart=piece("penglai_chart",TABLE)
	signed_chart=piece("penglai_signed",Vector3(0,.790,-1.64),boat)
	signed_chart.hide()
	admiral=piece("penglai_tanghe",Vector3(-2.75,.95,-6.80))
	admiral.rotation.y=.26
	head=piece("penglai_tanghe_head",Vector3(0,(994.-191.)*.00183,.102),admiral)
	shoulder.position=SHOULDER
	admiral.add_child(shoulder)
	piece("penglai_tanghe_arm",-SHOULDER,shoulder)
	elbow.position=ELBOW-SHOULDER
	shoulder.add_child(elbow)
	piece("penglai_tanghe_forearm",-ELBOW,elbow)
	palm=piece("penglai_tanghe_hand",WRIST-ELBOW,elbow)
	pose_at_table()
	build_weather()
	build_light()
	camera=Camera3D.new()
	camera.near=.045
	camera.far=245.
	view_3d.add_child(camera)
	camera.current=true
	mirror_view.world_3d=view_3d.find_world_3d()
	mirror_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	view_3d.add_child(mirror_view)
	mirror_camera.cull_mask=2
	mirror_view.add_child(mirror_camera)
	mirror_camera.current=true
	sea.set_shader_parameter("mirror",mirror_view.get_texture())
	settle()

func build_light() -> void:
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	var sky_mat:=ShaderMaterial.new()
	sky_mat.shader=preload("res://shaders/penglai_sky.gdshader")
	sky_mat.set_shader_parameter("storm",preload("res://assets/models/environment/xianyang_rain_horizon.jpg"))
	env.sky=Sky.new()
	env.sky.sky_material=sky_mat
	env.background_mode=Environment.BG_SKY
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#afbfca")
	env.ambient_light_energy=.30
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.ambient_light_sky_contribution=0.
	env.fog_enabled=true
	env.fog_density=.0082
	env.fog_light_color=Color("#485b63")
	env.fog_sky_affect=.16
	world.environment=env
	view_3d.add_child(world)
	var moon:=DirectionalLight3D.new()
	moon.rotation_degrees=Vector3(-45,-27,0)
	moon.light_color=Color("#b6c9d1")
	moon.light_energy=.46
	moon.shadow_enabled=true
	moon.directional_shadow_max_distance=52.
	view_3d.add_child(moon)
	flame.shader=preload("res://shaders/penglai_brazier.gdshader")
	flame.set_shader_parameter("turbulence",preload("res://assets/models/environment/penglai_fog.jpg"))
	for x in [-2.53,2.53]:
		var top:=Vector3(x,4.01,-9.32)
		light_bowl(top,.71,.69)
		lamp(top+Vector3.UP*.30,Color("#ffba60"),3.3,7.2)
	var basin:=Vector3(-2.03,1.68,-7.71)
	light_bowl(basin,.53,.46)
	lamp(basin+Vector3.UP*.24,Color("#ffb353"),1.37,4.65)
	lamp(Vector3(0,6.12,-10.9),Color("#ffc66c"),2.40,9.5)
	lamp(Vector3(.1,8.82,-12.0),Color("#ffd580"),1.90,8.0)
	lamp(Vector3(-1.84,2.74,-5.83),Color("#fbd096"),.29,3.8)
	var gleam:=shore.to_global(Vector3(-2.26,1.94,9.51))
	lamp(gleam,Color("#ffd186"),1.6,2.65)
	lamp(shore.to_global(Vector3(-2.67,1.66,8.90)),Color("#ffc669"),1.48,1.51)
	lamp(shore.to_global(Vector3(-1.75,1.44,9.98)),Color("#e9b35d"),.60,1.70)

func light_bowl(rim: Vector3,width: float,height: float) -> void:
	var face:=QuadMesh.new()
	face.size=Vector2(width,height)
	var fire:=MeshInstance3D.new()
	fire.mesh=face
	fire.material_override=flame
	fire.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fire.layers=3
	fire.position=rim+Vector3.UP*(height*.5-.05)
	view_3d.add_child(fire)

func build_weather() -> void:
	var water:=MeshInstance3D.new()
	var surface:=PlaneMesh.new()
	surface.size=Vector2(195,195)
	surface.subdivide_width=154
	surface.subdivide_depth=154
	water.mesh=surface
	sea.shader=preload("res://shaders/penglai_sea.gdshader")
	sea.set_shader_parameter("wind",preload("res://assets/models/environment/harbor_wind_waves.png"))
	sea.set_shader_parameter("swells",preload("res://assets/models/environment/penglai_swell.jpg"))
	water.material_override=sea
	water.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view_3d.add_child(water)
	var puff:=QuadMesh.new()
	puff.size=Vector2.ONE
	mist.shader=preload("res://shaders/penglai_mist.gdshader")
	mist.set_shader_parameter("cloud",preload("res://assets/models/environment/penglai_fog.jpg"))
	for i in 37:
		var a:=i*2.39996
		var bank:=MeshInstance3D.new()
		bank.mesh=puff
		bank.material_override=mist
		bank.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		bank.position=Vector3(10.4*cos(a),1.32+.84*sin(i*1.31),-12.5+6.95*sin(a))
		bank.scale=Vector3(8.8+2.4*sin(i*.43),3.08+.95*cos(i*.71),1)
		if i<25:
			view_3d.add_child(bank)
		else:
			bank.position=Vector3(-2.7+4.9*cos(a),.62+.49*sin(i*.91),10.+3.25*sin(a))
			bank.scale=Vector3(4.7+1.1*cos(a),1.51+.59*sin(i*.71),1.)
			shore.add_child(bank)
	build_traces()

func build_traces() -> void:
	var mesh:=ImmediateMesh.new()
	var jade:=ShaderMaterial.new()
	jade.shader=preload("res://shaders/penglai_traces.gdshader")
	var glow:=MeshInstance3D.new()
	glow.mesh=mesh
	var rng:=RandomNumberGenerator.new()
	rng.seed=76231
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES,jade)
	for i in 40:
		var side:float=-1. if i%2 else 1.
		var start:=Vector3(side*rng.randf_range(3.7,7.6),rng.randf_range(.64,6.94),rng.randf_range(-14.8,-7.91))
		var corner:=start+Vector3(side*rng.randf_range(.25,.89),0,0)
		var up:=corner+Vector3(side*.13,.21,0)
		var points:=[start,corner,up,up+Vector3(side*rng.randf_range(.35,1.43),0,0)]
		for j in 3:
			var a:Vector3=points[j]
			var b:Vector3=points[j+1]
			var axis:=(b-a).normalized()
			var width:=Vector3(-axis.y,axis.x,0.)*.032
			for corner_index in [0,1,2,2,1,3]:
				var on_end:bool=corner_index>=2
				var along:=1. if on_end else 0.
				var across:=float(corner_index%2)
				mesh.surface_set_uv(Vector2(along,across))
				mesh.surface_add_vertex((b if on_end else a)+width*(2.*across-1.))
	mesh.surface_end()
	glow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view_3d.add_child(glow)

func station_count() -> int:
	return EYES.size()

func result_station(choice: String) -> int:
	return 3 if choice=="chart" else 2

func next_label() -> String:
	return LABELS[(station+1)%EYES.size()]

func move_to(index: int,snap: bool) -> void:
	var destination:=clampi(index,0,EYES.size()-1)
	var crosses_water:=station==0 or destination==0
	from_eye=camera.position
	from_target=target
	from_fov=camera.fov
	station=destination
	yaw=0.
	movement=0.
	if snap or crosses_water:settle()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func settle() -> void:
	movement=1.
	camera.position=shore.to_global(EYES[0]) if station==0 else EYES[station]
	camera.fov=FOV[station]
	target=shore.to_global(TARGETS[0]) if station==0 else TARGETS[station]
	aim()

func aim() -> void:
	camera.look_at(camera.position+(target-camera.position).rotated(Vector3.UP,yaw*.72))
	TidalReflection.render(mirror_view,mirror_camera,camera,0.,.34,480)

func set_outcome(choice: String,_snap: bool) -> void:
	outcome=choice
	chart.visible=choice!="chart"
	signed_chart.visible=choice=="chart"
	pose_at_table()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if active and not motion and movement<1.:settle()
	super.update_room(delta,active,motion,speaking)

func pose_at_table() -> void:
	# Rotate both arm links in their shared plane. The pads follow the raised paper
	# surface as he reads along the course, then settle on bare timber after it leaves.
	var reach_z:=.375+.024*sin(elapsed*.76)
	var tip:=admiral.to_global(Vector3(WRIST.x+.032,0,reach_z+.171))-TABLE
	var surface_y:=1.9275
	if chart.visible:
		surface_y=TABLE.y+.013+.034*pow(absf(tip.x)/.54,9.)+.004*cos(4.*tip.z+5.*tip.x)+.002*sin(13.*tip.z-3.*tip.x)
	var wrist_height:=surface_y-admiral.position.y+.04858
	var goal:=Vector2(wrist_height-SHOULDER.y,reach_z-SHOULDER.z)
	var upper:=Vector2(ELBOW.y-SHOULDER.y,ELBOW.z-SHOULDER.z)
	var lower:=Vector2(WRIST.y-ELBOW.y,WRIST.z-ELBOW.z)
	var length:=clampf(goal.length(),absf(upper.length()-lower.length())+.0001,upper.length()+lower.length()-.0001)
	var bend:=acos(clampf((upper.length_squared()+length*length-lower.length_squared())/(2.*upper.length()*length),-1.,1.))
	var upper_angle:=goal.angle()+bend
	shoulder.rotation.x=wrapf(upper_angle-upper.angle(),-PI,PI)
	var remaining:=goal-upper.rotated(shoulder.rotation.x)
	elbow.rotation.x=wrapf(remaining.angle()-lower.angle()-shoulder.rotation.x,-PI,PI)
	palm.rotation.x=-(shoulder.rotation.x+elbow.rotation.x)
	head.rotation.x=.27+.018*sin(elapsed*.76)
	head.rotation.y=-.24+.024*cos(elapsed*.76)

func animate_scene(delta: float,_speaking: bool) -> void:
	elapsed+=delta
	sea.set_shader_parameter("sea_time",elapsed)
	mist.set_shader_parameter("mist_time",elapsed)
	flame.set_shader_parameter("fire_time",elapsed)
	boat.position.y=.044*sin(elapsed*.88)+.018*sin(elapsed*1.48)
	boat.rotation.z=.018*cos(elapsed*.88)
	var fastening:=Vector3(-.33,.73,0.)
	var displacement:=boat.position-BERTH+boat.basis*fastening-Vector3(0,.73,-.33)
	mooring_material.set_shader_parameter("socket_offset",displacement)
	pose_at_table()
	if movement<1.:
		movement=minf(1.,movement+delta*.88)
		var t:=smoothstep(0,1,movement)
		camera.position=from_eye.lerp(EYES[station],t)+Vector3.UP*.24*sin(t*PI)
		camera.fov=lerpf(from_fov,FOV[station],t)
		target=from_target.lerp(TARGETS[station],t)
		aim()
