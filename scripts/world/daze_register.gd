class_name DazeRegister
extends InterludeField
## The torchlit village, survey desk and public bench occupy the same rainy lane.
const EYES := [Vector3(-2.20,1.31,9.50),Vector3(-4.37,1.79,1.50),Vector3(.58,1.62,1.46),Vector3(-2.53,1.24,-2.00),Vector3(1.34,1.70,.74)]
const FOCUS := [Vector3(-2.20,1.22,3.0),Vector3(-1.12,.78,.50),Vector3(1.16,1.23,-.22),Vector3(-1.36,.73,.19),Vector3(1.21,.892,-.048)]
const FOV := [42.,49.,46.,48.,42.]
const LABELS := ["回雨巷看举火村民","到檐下看运粮车","到案前看乡民核册","绕到车后看种粮","俯看户册原件"]
const COACH := Vector3(-1.42,0.,-.05)
const PUBLIC_COPY := Vector3(2.05,.485,1.06)
const HOUSEHOLDS := Vector3(1.49,.921,-.026)
const PUBLIC_SACK := Vector3(1.65,-.008,1.60)
var assembly:=DazeAssembly.new()
var wick_positions:=PackedVector3Array()
var cart:=Node3D.new()
var petitioner_head: MeshInstance3D
var clerk_head: MeshInstance3D
var grain: MeshInstance3D
var register: MeshInstance3D
var sealed_register: MeshInstance3D
var target:=Vector3.ZERO
var camera_start:=Vector3.ZERO
var focus_start:=Vector3.ZERO
var start_fov:=45.
var travel:=1.
var elapsed:=0.
var mirror_view:=SubViewport.new()
var mirror_camera:=Camera3D.new()
var reflection_age:=0.
var rain:=ShaderMaterial.new()
var mud:=ShaderMaterial.new()

func part(id: String,at: Vector3,parent: Node3D=null) -> MeshInstance3D:
	var node:=MeshInstance3D.new()
	node.mesh=FieldAssets.mesh(id)
	node.position=at
	if parent:parent.add_child(node)
	else:view_3d.add_child(node)
	return node

func lantern(at: Vector3,power: float,radius: float) -> void:
	var light:=OmniLight3D.new()
	light.position=at
	light.light_color=Color("#ffbc78")
	light.light_energy=power
	light.light_specular=.25
	light.omni_range=radius
	view_3d.add_child(light)

func build_scene() -> void:
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	var sky_mat:=ShaderMaterial.new()
	sky_mat.shader=preload("res://shaders/penglai_sky.gdshader")
	sky_mat.set_shader_parameter("storm",preload("res://assets/models/environment/xianyang_rain_horizon.jpg"))
	sky_mat.set_shader_parameter("brightness",.23)
	env.sky=Sky.new()
	env.sky.sky_material=sky_mat
	env.background_mode=Environment.BG_SKY
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#97a7ba")
	env.ambient_light_energy=.21
	env.ambient_light_sky_contribution=0.
	env.fog_enabled=true
	env.fog_density=.021
	env.fog_light_color=Color("#263039")
	env.fog_sky_affect=.14
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	view_3d.add_child(world)
	var moon:=DirectionalLight3D.new()
	moon.rotation_degrees=Vector3(-38,-29,-8)
	moon.light_color=Color("#bed0e7")
	moon.light_energy=.25
	moon.light_cull_mask=1
	moon.shadow_opacity=.56
	moon.shadow_enabled=true
	view_3d.add_child(moon)
	var ground:=part("daze_yard",Vector3.ZERO)
	mud.shader=preload("res://shaders/daze_mud.gdshader")
	mud.set_shader_parameter("clay",preload("res://assets/models/environment/daze_mud.jpg"))
	mud.set_shader_parameter("relief",preload("res://assets/models/environment/daze_mud_n.png"))
	var stall:=part("daze_stall",Vector3.ZERO)
	for i in ground.mesh.get_surface_count():
		if ground.mesh.surface_get_material(i).resource_name=="Rain-soaked earth":ground.set_surface_override_material(i,mud)
	for i in stall.mesh.get_surface_count():
		if stall.mesh.surface_get_material(i).resource_name=="Oiled lantern":
			var oil:=StandardMaterial3D.new()
			oil.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
			oil.albedo_color=Color("#ffd684")
			stall.set_surface_override_material(i,oil)
	lantern(Vector3(2.15,2.29,.62),2.00,6.0)
	lantern(Vector3(-3.1,1.68,.98),.79,4.8)
	for i in 11:
		var side:=1. if i%2 else -1.
		var z:float=-4.71-4.64*floor(i*.5)+.77*sin(1.21*i)
		var house:=part("daze_cottage",Vector3(side*(5.18+1.13*cos(i)),0,z))
		house.rotation.y=-side*(1.21+.37*sin(i*1.72))
		house.scale=Vector3(1.+.18*sin(i*1.3),1.+.19*cos(i*1.6),1.)
	for tree_at in [Vector3(-5.80,0,-4.4),Vector3(5.9,0,-10.80),Vector3(3.2,0,-17.0),Vector3(8.2,.12,4.8),Vector3(7.2,.14,8.9),Vector3(-6.6,.10,6.0),Vector3(-9.3,0,-11.4),Vector3(8.3,0,-11.4)]:
		var tree:=part("europe_pasture_oak",tree_at)
		tree.scale=Vector3.ONE*(.73+.17*cos(tree_at.z*3.))
		tree.rotation.y=tree_at.z*.77
	for placement in [[Vector3(7.95,0,2.36),-1.11,.89],[Vector3(9.05,0,6.12),-1.83,1.18],[Vector3(-6.9,0,4.2),1.69,.87]]:
		var home:=part("daze_cottage",placement[0])
		home.rotation.y=placement[1]
		home.scale=Vector3.ONE*float(placement[2])
	for i in 19:
		var a:=TAU*i/19.+.031*sin(3.*i)
		var at:=Vector3((16.+3.*cos(i))*cos(a),.07,(14.+4.*sin(i*1.71))*sin(a))
		var oak:=part("europe_pasture_oak",at)
		oak.scale=Vector3.ONE*(.85+.55*absf(sin(i*3.78)))
		oak.rotation.y=a*3.
	var petitioner:=part("daze_petitioner",Vector3(.47,.004,-.58))
	petitioner.rotation.y=.53
	petitioner_head=part("daze_petitioner_head",Vector3(0,1.35379,.1921644),petitioner)
	var clerk:=part("daze_clerk",Vector3(1.79,.002,-.76))
	clerk.rotation.y=-.43
	clerk_head=part("daze_clerk_head",Vector3(0,1.3906,.17118),clerk)
	for witness in [petitioner,petitioner_head,clerk,clerk_head]:witness.layers=2
	var fill:=OmniLight3D.new()
	fill.position=Vector3(.88,1.96,1.42)
	fill.light_cull_mask=2
	fill.light_color=Color("#d4d8d6")
	fill.omni_range=3.20
	fill.light_energy=1.04
	fill.light_specular=.12
	view_3d.add_child(fill)
	pose_witnesses()
	view_3d.add_child(cart)
	cart.position=COACH
	cart.rotation.y=-.33
	part("daze_seed_cart",Vector3.ZERO,cart)
	for x in [-.58,.58]:part("daze_cart_wheel",Vector3(x,.466,-.10),cart)
	var tied:=part("daze_seed_sack",Vector3(-.176,.731,-.35),cart)
	tied.rotation.y=.59
	var high:=part("daze_seed_sack",Vector3(.18,.731,-.29),cart)
	high.scale=Vector3(.96,1.17,1.)
	high.rotation.y=-.77
	grain=part("daze_open_millet",Vector3.ZERO)
	register=part("daze_household_slips",HOUSEHOLDS)
	var report:=part("daze_bound_report",Vector3(.955,.920,-.13))
	report.rotation.y=-.14
	sealed_register=part("daze_sealed_roll",Vector3(1.50,.94,-.02))
	sealed_register.rotation.y=PI*.51
	view_3d.add_child(assembly)
	mud.set_shader_parameter("envoy",DazeAssembly.ENVOY)
	update_wicks()
	build_rain()
	camera=Camera3D.new()
	camera.near=.035
	camera.far=110.
	view_3d.add_child(camera)
	camera.current=true
	mirror_view.world_3d=view_3d.find_world_3d()
	mirror_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	view_3d.add_child(mirror_view)
	mirror_camera.cull_mask=4
	mirror_view.add_child(mirror_camera)
	mirror_camera.current=true
	for node in view_3d.find_children("*","MeshInstance3D",true,false):
		if node!=ground:node.layers|=4
	mud.set_shader_parameter("reflected",mirror_view.get_texture())
	move_to(0,true)
	set_outcome("",true)

func update_wicks() -> void:
	wick_positions.resize(assembly.fires.size())
	for i in assembly.fires.size():wick_positions[i]=assembly.fires[i].global_position
	mud.set_shader_parameter("wicks",wick_positions)

func build_rain() -> void:
	var drop:=QuadMesh.new()
	drop.size=Vector2(.009,.18)
	rain.shader=preload("res://shaders/daze_rain.gdshader")
	drop.material=rain
	var rng:=RandomNumberGenerator.new()
	rng.seed=97012
	var instances:=MultiMesh.new()
	instances.transform_format=MultiMesh.TRANSFORM_3D
	instances.mesh=drop
	instances.instance_count=1200
	for i in instances.instance_count:
		var x:=rng.randf_range(-8.,6.)
		var z:=rng.randf_range(-10.,10.)
		if x>-.50 and x<3.2 and z> -1.70 and z<1.32:z-=4.
		instances.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(x,rng.randf_range(0.,5.6),z)))
	var shower:=MultiMeshInstance3D.new()
	shower.multimesh=instances
	shower.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view_3d.add_child(shower)

func station_count() -> int:
	return EYES.size()

func next_label() -> String:
	var next:=(station+1)%EYES.size()
	if next==1 and outcome=="redress":return "看村口公示与归粮"
	if next==4 and outcome=="terminal":return "近看封存的乡籍"
	return LABELS[next]

func result_station(choice: String) -> int:
	return 1 if choice=="redress" else 4

func move_to(index: int,snap: bool) -> void:
	station=clampi(index,0,EYES.size()-1)
	yaw=0.
	camera_start=camera.position
	focus_start=camera.position-camera.basis.z*camera.position.distance_to(target)
	start_fov=camera.fov
	travel=0.
	if snap:settle()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func destination_eye() -> Vector3:
	if station==1 and outcome=="redress":return Vector3(3.00,1.50,2.88)
	return EYES[station]

func destination_target() -> Vector3:
	if station==1 and outcome=="redress":return PUBLIC_COPY.lerp(PUBLIC_SACK,.42)
	return FOCUS[station]

func settle() -> void:
	travel=1.
	camera.position=destination_eye()
	camera.fov=FOV[station]
	target=destination_target()
	aim()

func aim() -> void:
	var pan:=yaw*.72
	if station==0 and travel>=1.:
		var reach:Vector3=EYES[0]-FOCUS[0]
		camera.position=target+reach.rotated(Vector3.UP,yaw*.49)
		pan=yaw*.30
	camera.look_at(camera.position+(target-camera.position).rotated(Vector3.UP,pan))
	refresh_reflection()

func refresh_reflection() -> void:
	reflection_age=0.
	TidalReflection.render(mirror_view,mirror_camera,camera,-.017,.34,480)

func set_outcome(choice: String,snap: bool) -> void:
	var changed:=outcome!=choice
	outcome=choice
	assembly.resolved=choice=="redress"
	var returned:=choice=="redress"
	grain.position=PUBLIC_SACK if returned else cart.to_global(Vector3(.0,.737,.35))
	register.position=PUBLIC_COPY if returned else HOUSEHOLDS
	register.visible=choice!="terminal"
	sealed_register.visible=choice=="terminal"
	if visible and changed and (snap or travel>=1.):settle()
	if visible:
		refresh_reflection()
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func pose_witnesses() -> void:
	petitioner_head.rotation=Vector3(.11+.016*sin(elapsed*.88),.28+.055*sin(elapsed*.64),-.06)
	clerk_head.rotation=Vector3(.22+.019*sin(elapsed*.93),-.17+.053*sin(elapsed*.72),.045)

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if not motion and travel<1.:settle()
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,_speaking: bool) -> void:
	elapsed+=delta
	reflection_age+=delta
	if reflection_age>=.12 and travel>=1.:refresh_reflection()
	assembly.animate(elapsed,delta)
	update_wicks()
	pose_witnesses()
	rain.set_shader_parameter("rain_time",elapsed)
	mud.set_shader_parameter("rain_time",elapsed)
	if travel<1.:
		travel=minf(1.,travel+delta)
		var t:=smoothstep(0.,1.,travel)
		camera.position=camera_start.lerp(destination_eye(),t)+Vector3.UP*.18*sin(PI*t)
		target=focus_start.lerp(destination_target(),t)
		camera.fov=lerpf(start_fov,FOV[station],t)
		aim()
