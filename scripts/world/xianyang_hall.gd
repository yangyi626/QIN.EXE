class_name XianyangHall
extends Node3D
## The walkable court and the seated imperial audience share this building and its fittings.

const PILLAR_X := 5.75
const PILLAR_Z := [-13.6, -7.1, -0.6, 5.9, 12.4]
const HEARTH := Vector3(-6.08, 0, -4.77)
const RELAY := Vector3(6.08, 0, -4.77)
const ROUTE_HEARTH:=Vector3(-5.87,0,4.28)
const ROUTE_LANTERN:=Vector3(5.90,0,4.28)
const AUDIENCE_ORIGIN := Vector3(0, 0.238, -12.00)
const WRITING_SURFACE := 0.973

var world_environment: WorldEnvironment
var flame_material: ShaderMaterial
var fire_light: OmniLight3D
var plume: ShaderMaterial
var rain: ShaderMaterial
var sand: ShaderMaterial
var polished_stone: ShaderMaterial
var mirror_view: SubViewport
var mirror_camera: Camera3D
var previous_lens := Transform3D.IDENTITY
var previous_fov := -1.0
var previous_time := -1.0

func furnish(resting_seal: bool, shadows: bool) -> void:
	var building := (preload("res://assets/models/xianyang_hall.glb") as PackedScene).instantiate()
	add_child(building)
	var fire := place_prop("watch_hearth_flame", HEARTH + Vector3.UP * 1.79)
	fire.scale = Vector3(1.21, .54, 1.21)
	flame_material = ShaderMaterial.new()
	flame_material.shader = preload("res://shaders/watch_fire.gdshader")
	flame_material.set_shader_parameter("turbulence", preload("res://assets/models/environment/watch_turbulence.png"))
	fire.material_override = flame_material
	fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for planting: Vector3 in [Vector3(-3.9,0,50.6), Vector3(4.15,0,49.4), Vector3(-3.20,0,59.6), Vector3(3.65,0,56.9)]:
		var cypress := place_prop("europe_cypress", planting)
		cypress.scale = Vector3(1.8,1.46,1.7)
		cypress.rotation.y = planting.z
	var relay_mesh := building.find_child("Clepsydra", true, false) as MeshInstance3D
	sand = ShaderMaterial.new()
	sand.shader = preload("res://shaders/xianyang_sand.gdshader")
	for surface in relay_mesh.mesh.get_surface_count():
		if relay_mesh.mesh.surface_get_material(surface).resource_name == "Celadon light":
			relay_mesh.set_surface_override_material(surface, sand)
	var front_fire:=place_prop("watch_hearth_flame",ROUTE_HEARTH+Vector3.UP*1.81)
	front_fire.scale=Vector3(1.69,.79,1.69)
	front_fire.material_override=flame_material
	front_fire.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var lantern:=building.find_child("RouteLantern",true,false) as MeshInstance3D
	var glass:=ShaderMaterial.new()
	glass.shader=preload("res://shaders/xianyang_signal_glass.gdshader")
	glass.set_shader_parameter("plate",load("res://assets/models/environment/xianyang_lantern_panel.jpg"))
	for i in lantern.mesh.get_surface_count():
		if lantern.mesh.surface_get_material(i).resource_name=="Signal glass":lantern.set_surface_override_material(i,glass)
	var inlay:=ShaderMaterial.new()
	inlay.shader=preload("res://shaders/xianyang_relief_inlay.gdshader")
	inlay.set_shader_parameter("terrain",preload("res://assets/models/environment/xianyang_relief_map.png"))
	inlay.set_shader_parameter("inlay",load("res://assets/models/environment/xianyang_route_inlay.png"))
	var route_map:=building.find_child("SurveyMap",true,false) as MeshInstance3D
	for i in route_map.mesh.get_surface_count():
		if route_map.mesh.surface_get_material(i).resource_name=="Map relief":route_map.set_surface_override_material(i,inlay)
	lamp_haze(ROUTE_HEARTH+Vector3.UP*2.20,Vector3(1.,.29,.069),Vector2(5.50,5.46),.47)
	lamp_haze(ROUTE_LANTERN+Vector3.UP*1.81,Vector3(.09,.65,.70),Vector2(3.83,3.64),.23)
	plume = drifting_particles(true)
	rain = drifting_particles(false)
	if resting_seal:
		var seal := place_prop("hand_seal", Vector3(0.78, WRITING_SURFACE, -11.64))
		# The model origin is at the stamp grip. Its impression face rests on the mat.
		seal.position.y -= seal.get_aabb().position.y
	if shadows:
		prepare_floor(building)
	illuminate(shadows)
	animate(0)

func lamp_haze(at: Vector3,tint: Vector3,diameter: Vector2,strength: float) -> void:
	var quad:=QuadMesh.new()
	quad.size=diameter
	var mat:=ShaderMaterial.new()
	mat.shader=preload("res://shaders/xianyang_lamp_haze.gdshader")
	mat.set_shader_parameter("tint",tint)
	mat.set_shader_parameter("strength",strength)
	quad.material=mat
	var light_scatter:=MeshInstance3D.new()
	light_scatter.mesh=quad
	light_scatter.position=at
	light_scatter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(light_scatter)

func place_prop(id: String, where: Vector3) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.name = id
	item.mesh = FieldAssets.mesh(id)
	item.position = where
	add_child(item, true)
	return item

func drifting_particles(embers: bool) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/xianyang_motes.gdshader")
	material.set_shader_parameter("rising", embers)
	var drop := QuadMesh.new()
	drop.size = Vector2(.019,.038) if embers else Vector2(.016,.22)
	drop.material = material
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.use_custom_data = true
	batch.mesh = drop
	batch.instance_count = 31 if embers else 410
	var rng := RandomNumberGenerator.new()
	rng.seed = 2076 if embers else 221
	for i in batch.instance_count:
		var at := HEARTH + Vector3(rng.randf_range(-.40,.40), 2.13 + rng.randf()*.30, rng.randf_range(-.32,.32)) if embers else Vector3(rng.randf_range(-5,5), 0, rng.randf_range(17,40))
		batch.set_instance_transform(i, Transform3D(Basis.IDENTITY, at))
		batch.set_instance_custom_data(i, Color(rng.randf(),rng.randf(),rng.randf(),1))
	var particles := MultiMeshInstance3D.new()
	particles.multimesh = batch
	particles.custom_aabb = AABB(HEARTH-Vector3(1,0,1),Vector3(2,5,2)) if embers else AABB(Vector3(-6,0,16),Vector3(12,6,25))
	particles.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(particles)
	return material

func prepare_floor(building: Node) -> void:
	var paving := building.find_child("Floor", true, false) as MeshInstance3D
	if not paving:
		return
	paving.layers = 4
	mirror_view = SubViewport.new()
	mirror_view.world_3d = get_world_3d()
	mirror_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(mirror_view)
	mirror_camera = Camera3D.new()
	mirror_camera.cull_mask = 3
	mirror_view.add_child(mirror_camera)
	mirror_camera.current = true
	polished_stone = ShaderMaterial.new()
	polished_stone.shader = preload("res://shaders/xianyang_paving.gdshader")
	polished_stone.set_shader_parameter("stone", preload("res://assets/models/environment/xianyang_slate.jpg"))
	polished_stone.set_shader_parameter("grain_normal",preload("res://assets/models/environment/xianyang_slate_n.png"))
	polished_stone.set_shader_parameter("visibility",preload("res://assets/models/environment/xianyang_floor_ao.png"))
	polished_stone.set_shader_parameter("reflected",mirror_view.get_texture())
	for i in paving.mesh.get_surface_count():
		if paving.mesh.surface_get_material(i).resource_name == "Aisle flagstones":
			paving.set_surface_override_material(i, polished_stone)

func reflect(lens: Camera3D, clock: float) -> void:
	if not mirror_view:
		return
	if lens.global_transform.is_equal_approx(previous_lens) and is_equal_approx(previous_fov, lens.fov) and absf(clock - previous_time) < .18:
		return
	TidalReflection.render(mirror_view, mirror_camera, lens, global_position.y, .34, 512)
	polished_stone.set_shader_parameter("mirror_ready", true)
	previous_lens = lens.global_transform
	previous_fov = lens.fov
	previous_time = clock

func _exit_tree() -> void:
	if polished_stone:
		polished_stone.set_shader_parameter("reflected", null)

func pool(where: Vector3, color: Color, energy: float, reach: float) -> OmniLight3D:
	var light := OmniLight3D.new()
	light.position = where
	light.light_color = color
	light.light_energy = energy
	light.light_specular = 0.21
	light.omni_range = reach
	light.omni_attenuation = 0.76
	add_child(light)
	return light

func illuminate(shadows: bool) -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = Sky.new()
	var clouds := PanoramaSkyMaterial.new()
	clouds.panorama = preload("res://assets/models/environment/xianyang_rain_horizon.jpg")
	env.sky.sky_material = clouds
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#c7bcc0")
	env.ambient_light_energy = 0.245
	env.ambient_light_sky_contribution = 0.0
	env.fog_enabled=true
	env.fog_density=.0085
	env.fog_light_color=Color("#41464b")
	env.fog_sky_affect=.08
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world_environment = WorldEnvironment.new()
	world_environment.environment = env
	add_child(world_environment)
	var daylight := DirectionalLight3D.new()
	daylight.rotation_degrees = Vector3(-47, -24, 0)
	daylight.light_color = Color("#d2e1e9")
	daylight.light_energy = 0.48
	daylight.light_specular = 0.32
	daylight.shadow_enabled = shadows
	daylight.directional_shadow_max_distance = 52
	add_child(daylight)
	var bounce := DirectionalLight3D.new()
	bounce.rotation_degrees = Vector3(-24, 146, 0)
	bounce.light_color = Color("#f3dac4")
	bounce.light_energy = 0.13
	bounce.light_specular = 0.13
	bounce.light_cull_mask=1
	add_child(bounce)
	var opening := SpotLight3D.new()
	opening.position = Vector3(0, 3.85, 15.21)
	opening.spot_range = 30
	opening.spot_angle = 64
	opening.spot_attenuation = 0.45
	opening.light_color = Color("#c6e1f2")
	opening.light_energy = 2.8
	opening.light_specular = 0.16
	add_child(opening)
	opening.look_at(to_global(Vector3(0, 0.65, 0.55)))
	pool(ROUTE_HEARTH + Vector3.UP*2.28,Color("#ffb47b"),2.78,8.6).light_cull_mask=1
	pool(ROUTE_LANTERN+Vector3.UP*1.87,Color("#68ecef"),3.30,8.6)
	fire_light = pool(HEARTH + Vector3.UP * 2.51, Color("#ffa25b"), 3.25, 11.6)
	fire_light.shadow_enabled = shadows
	fire_light.light_cull_mask=1
	pool(RELAY + Vector3.UP * 1.71, Color("#62ced4"), 2.9, 7.7)
	# Light enters through the roof over the dais and spills onto the central flags.
	for location:Vector3 in [Vector3(0,8.66,-10.48),Vector3(0,8.66,-3.98)]:
		var shaft:=SpotLight3D.new()
		shaft.position=location
		shaft.spot_range=15.
		shaft.spot_angle=26. if location.z < -9. else 33.
		shaft.spot_angle_attenuation=.82
		shaft.light_color=Color("#ffdda9") if location.z < -9. else Color("#e2e1ce")
		shaft.light_energy=11. if location.z < -9. else 5.6
		shaft.light_specular=.23
		# The gold screen and firelit stone have their own exposure. The
		# seated performer on layer two receives the window and door bounce.
		if location.z < -9.:shaft.light_cull_mask=1
		add_child(shaft)
		var landing:=Vector3(0,1.98,-14.78) if location.z < -9. else Vector3(0,0,-2.10)
		shaft.look_at(to_global(landing))
	pool(Vector3(0,2.86,-13.70),Color("#e4c899"),2.50,5.7).light_cull_mask=1
	pool(Vector3(-3.81, 3.05, -13.02), Color("#e6b37b"), 1.46, 8.1)
	pool(Vector3(3.1, 2.74, -12.5), Color("#b9d3e1"), 1.2, 7.2)

func animate(clock: float) -> void:
	flame_material.set_shader_parameter("fire_time", clock)
	plume.set_shader_parameter("clock", clock)
	rain.set_shader_parameter("clock", clock)
	sand.set_shader_parameter("clock", clock)
	fire_light.light_energy = 3.25 + 0.14 * sin(clock * 4.6) + 0.083 * sin(clock * 8.7)

static func hold_dispatch(person: HeroPerformer, page: MeshInstance3D, id: String, time: float, speaking: bool) -> void:
	var movement := sin(time * 1.90) * .008
	page.position = Vector3(0, 1.16 + movement + (.06 if speaking else 0.0), .31)
	page.rotation = Vector3(-.63 + movement, .03, -.032 if id == "meng" else .023)
	for side in ["Left", "Right"]:
		var sign_x := -1.0 if side == "Left" else 1.0
		var edge := page.transform * Vector3(sign_x * .147, .006, .004)
		var fingertips := Vector3(sign_x * .011, -.034, .142) if id == "meng" else Vector3(-sign_x * .012, -.073, .009)
		person.reach(side, edge - fingertips, Vector3(sign_x * .47, .94, .046))
	var blink := maxf(0, 1.0 - absf(fmod(time + (1.72 if id == "meng" else .61), 4.31) - .125) / .112)
	for lid in ["LeftLid", "RightLid"]:
		(person.joints[lid] as MeshInstance3D).set_blend_shape_value(0, blink)
	(person.joints["Mouth"] as MeshInstance3D).set_blend_shape_value(0, .36 + .27 * sin(time*12.0) if speaking else 0.0)
	person.look_toward(.025 * sin(time), .095 if speaking else .17, 0)


enum View { ADDRESS, SURVEY, ENTRANCE, PETITION, DAIS }

func frame(camera: Camera3D, view: View) -> void:
	var eye: Vector3
	var focus: Vector3
	match view:
		View.SURVEY:
			eye = Vector3(0,1.302,11.10)
			focus = Vector3(0,1.37,-13.80)
			camera.fov = 58
		View.ENTRANCE:
			eye = Vector3(0, 1.78, 14.55)
			focus = Vector3(0, 2.32, -13.8)
			camera.fov = 55
		View.PETITION:
			eye = Vector3(-2.25, 1.62, -1.04)
			focus = Vector3(-3.83, 1.47, .03)
			camera.fov = 46
		View.DAIS:
			eye = Vector3(0, 1.49, -11.92)
			focus = Vector3(0, 4.40, 15.6)
			camera.fov = 58
		_:
			return
	camera.global_position = to_global(eye)
	camera.look_at(to_global(focus))
