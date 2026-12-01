class_name HeroEncounter
extends TextureRect

var role: String
var view_3d: SubViewport
var set_root: Node3D
var actor: HeroPerformer
var camera: Camera3D
var mount: Node3D
var legs: Array[Node3D] = []
var reins: ImmediateMesh
var leather: StandardMaterial3D
var time := 0.0
var reading_sleeve: MeshInstance3D
var sealing_sleeve: MeshInstance3D
var seal: MeshInstance3D
var hall: XianyangHall
var court_view := XianyangHall.View.ADDRESS
var courtiers: Dictionary[String, HeroPerformer] = {}
var dispatches: Dictionary[String, MeshInstance3D] = {}

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view_3d = SubViewport.new()
	view_3d.own_world_3d = true
	view_3d.msaa_3d = Viewport.MSAA_2X
	view_3d.size = Vector2i(size)
	view_3d.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(view_3d)
	texture = view_3d.get_texture()
	set_root = Node3D.new()
	view_3d.add_child(set_root)
	actor = HeroPerformer.create(role)
	set_root.add_child(actor)
	camera = Camera3D.new()
	camera.near = .035
	camera.far = 210
	set_root.add_child(camera)
	camera.current = true
	if role == "emperor":
		build_court()
	else:
		build_camp_lighting()
		build_camp()
	pose(time)

func prop(id: String, parent: Node3D, where: Vector3, yaw: float = 0, factor: float = 1) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	item.mesh = FieldAssets.mesh(id)
	item.name = id
	item.position = where
	item.rotation.y = yaw
	item.scale = Vector3.ONE * factor
	parent.add_child(item)
	return item

func build_camp_lighting() -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#dfebf7")
	env.ambient_light_sky_contribution = 0
	env.ambient_light_energy = .67
	env.sky = Sky.new()
	env.sky.sky_material = SteppeCamp.tundra_sky()
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.fog_enabled = true
	env.fog_density = .004
	env.fog_light_color = Color("#ced9e3")
	world.environment = env
	set_root.add_child(world)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-32, 131, 0)
	key.light_color = Color("#ffead5")
	key.light_energy = .72
	key.shadow_enabled = true
	key.shadow_opacity = .82
	key.directional_shadow_max_distance = 13.0
	set_root.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-26, -24, 0)
	rim.light_color = Color("#bcd4f0")
	rim.light_energy = .50
	set_root.add_child(rim)

func build_court() -> void:
	hall = XianyangHall.new()
	hall.position = -XianyangHall.AUDIENCE_ORIGIN
	set_root.add_child(hall)
	hall.furnish(false, true)
	for id in ["zhao", "meng"]:
		var official := HeroPerformer.create("zhao" if id == "zhao" else "meng_quay")
		hall.add_child(official)
		official.position = Vector3(-4, 0, 0) if id == "zhao" else Vector3(4, 0, -1)
		official.rotation.y = 2.56 if id == "zhao" else -2.72
		courtiers[id] = official
		dispatches[id] = prop("yumen_dispatch", official, Vector3.ZERO)
	actor.position.y = -.32
	actor.sit()
	(actor.joints["Robe"] as MeshInstance3D).mesh=null
	var coat:=prop("xianyang_audience_coat",actor,Vector3.ZERO)
	var lean:=Basis(Vector3.RIGHT,.34)
	var hip:=Vector3(0,.99,0)
	coat.transform=Transform3D(lean,hip-lean*hip)
	for key in ["Head","LeftArm","RightArm"]:
		var joint:=actor.joints[key]
		joint.position=hip+lean*(joint.position-hip)
	for side in ["Left","Right"]:
		for segment in ["Arm","Forearm"]:(actor.joints[side+segment] as MeshInstance3D).mesh=null
	(actor.grip("Left") as MeshInstance3D).mesh=FieldAssets.mesh("xianyang_reading_hand")
	(actor.grip("Right") as MeshInstance3D).mesh=FieldAssets.mesh("xianyang_sealing_hand")
	reading_sleeve=prop("xianyang_reading_sleeve",actor,Vector3.ZERO)
	sealing_sleeve=prop("xianyang_sealing_sleeve",actor,Vector3.ZERO)
	seal = prop("hand_seal", actor.grip("Right"), Vector3(-.012, -.111, .009))
	# The dais reverse is the seated emperor's own eyeline; his body still casts into the room.
	for part: MeshInstance3D in actor.find_children("*", "MeshInstance3D", true, false):
		part.layers = 2
	var window := SpotLight3D.new()
	window.position = Vector3(.96, 2.13, 1.26)
	window.light_color = Color("#d8e4eb")
	window.light_energy = .84
	window.light_specular = .18
	window.spot_range = 6.0
	window.spot_angle = 38
	window.shadow_enabled = true
	set_root.add_child(window)
	window.look_at(Vector3(.07, 1.26, .21))
	var fill:=OmniLight3D.new()
	fill.position=Vector3(-1.12,1.84,.57)
	fill.light_color=Color("#b0c9df")
	fill.light_energy=.31
	fill.light_cull_mask=2
	fill.omni_range=3.
	set_root.add_child(fill)

func build_camp() -> void:
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(86, 96)
	plane.subdivide_width = 88
	plane.subdivide_depth = 104
	var snow := ShaderMaterial.new()
	snow.shader = preload("res://shaders/camp_lane.gdshader")
	snow.set_shader_parameter("earth", preload("res://assets/models/environment/frost_soil.jpg"))
	snow.set_shader_parameter("meadow", preload("res://assets/models/environment/turf.jpg"))
	snow.set_shader_parameter("relief", preload("res://assets/models/environment/turf_n.jpg"))
	plane.material = snow
	ground.mesh = plane
	ground.position.z = -16
	set_root.add_child(ground)
	prop("steppe_ranges", set_root, Vector3(0, -5, -24))
	prop("felt_roundhouse", set_root, Vector3(-4.1, 0, -4.2), -.54, 1.45)
	prop("steppe_lodge", set_root, Vector3(4.33, 0, -6.2), .31, 1.34)
	prop("horse_rail", set_root, Vector3(-2.9, 0, -1.4), -.29)
	prop("steppe_standard", set_root, Vector3(2.91, 0, -3.74), .37, .88)
	var rng := RandomNumberGenerator.new()
	rng.seed = 2076
	for id in ["yumen_bunchgrass", "pass_reeds", "frost_shingle"]:
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = FieldAssets.mesh(id)
		batch.instance_count = 75
		for i in batch.instance_count:
			var x := rng.randf_range(1.21, 8.5) * (-1 if i % 2 == 0 else 1)
			var z := rng.randf_range(-7.2, 2.2)
			var scale_value := rng.randf_range(.16, .61) if id != "frost_shingle" else rng.randf_range(.18, .49)
			var basis := Basis(Vector3.UP, rng.randf_range(-PI, PI)).scaled(Vector3.ONE * scale_value)
			batch.set_instance_transform(i, Transform3D(basis, Vector3(x, -.012, z)))
		var scatter := MultiMeshInstance3D.new()
		scatter.multimesh = batch
		set_root.add_child(scatter)
	mount = (preload("res://assets/models/cavalry_mount.glb") as PackedScene).instantiate()
	set_root.add_child(mount)
	mount.rotation.y = PI - .12
	for joint_name in ["ForeLeft", "ForeRight", "HindLeft", "HindRight"]:
		legs.append(mount.find_child(joint_name, true, false))
	reins = ImmediateMesh.new()
	leather = StandardMaterial3D.new()
	leather.albedo_color = Color("#47372d")
	leather.cull_mode = BaseMaterial3D.CULL_DISABLED
	leather.roughness = .82
	var strap := MeshInstance3D.new()
	strap.mesh = reins
	set_root.add_child(strap)

func update_reins() -> void:
	reins.clear_surfaces()
	reins.surface_begin(Mesh.PRIMITIVE_TRIANGLES, leather)
	var grip := set_root.to_local(actor.grip("Left").to_global(Vector3(.012, -.075, .009)))
	for side in [-1, 1]:
		var bit := set_root.to_local(mount.to_global(Vector3(side * .07325, 1.39482, -.86428)))
		var curve := Curve3D.new()
		curve.add_point(bit, Vector3.ZERO, Vector3(0, -.15, .041))
		curve.add_point(grip, Vector3(side * .048, -.12, -.015))
		curve.add_point(grip + Vector3(-.052, -.13, .018), Vector3(-.005, -.052, 0))
		var points := curve.tessellate_even_length(4, .042)
		for i in range(points.size() - 1):
			var a := points[i]
			var b := points[i + 1]
			var normal := (b - a).cross(Vector3.FORWARD).normalized() * .0033
			for vertex in [a - normal, a + normal, b + normal, a - normal, b + normal, b - normal]:
				reins.surface_set_normal(Vector3.BACK)
				reins.surface_add_vertex(vertex)
	reins.surface_end()

func pose_sleeve(sleeve: MeshInstance3D, progress: float) -> void:
	# The middle fit follows the curved elbow path as the hand reaches the desk.
	sleeve.set_blend_shape_value(0, maxf(0.0, 2.0 * progress - 1.0))
	sleeve.set_blend_shape_value(1, 1.0 - absf(2.0 * progress - 1.0))

func pose(clock: float) -> void:
	if role == "emperor":
		hall.animate(clock)
		for id in courtiers:
			XianyangHall.hold_dispatch(courtiers[id], dispatches[id], id, clock, false)
		var cycle := fposmod(clock, 8.5)
		var steady:=smoothstep(1.85,3.72,cycle)*(1.-smoothstep(5.08,7.14,cycle))
		var press := smoothstep(3.0, 4.34, cycle) * (1.0 - smoothstep(4.80, 6.25, cycle))
		actor.reach("Left", Vector3(-.174,1.412,.464).lerp(Vector3(.015,1.077,.301),steady), Vector3(-.54,1.19,.194).lerp(Vector3(-.44,1.01,.238),steady))
		actor.reach("Right", Vector3(.172-.013*press,1.229-.058*press,.299+.047*press), Vector3(.44, 1.13, .04))
		pose_sleeve(reading_sleeve,steady)
		(actor.grip("Left") as MeshInstance3D).set_blend_shape_value(0,steady)
		pose_sleeve(sealing_sleeve,press)
		actor.sovereign_blink(clock)
		actor.look_toward(-.02 + .12 * press, .20 + .16 * steady + .10 * press, .024 * sin(clock * 2.1))
		# Both eyes acquire the bamboo slips ahead of the head and the hand.
		var glance:=smoothstep(1.45,2.5,cycle)*(1.-smoothstep(5.34,6.55,cycle))
		actor.look_at_memorial(actor.to_global(Vector3(.40,1.39,1.75).lerp(Vector3(.14,1.06,.35),glance)))
		var focus := Vector3(.041, 1.138, .221)
		camera.fov = 28.8
		camera.position = focus + Vector3(-1.38 + .020 * sin(clock * .41), .144, 1.43)
		camera.look_at(focus)
		if court_view != XianyangHall.View.ADDRESS:
			hall.frame(camera, court_view)
		camera.set_cull_mask_value(2, court_view != XianyangHall.View.DAIS)
		hall.reflect(camera, clock)
	else:
		# Take three short steps along the rail, then hold the horse for the interview.
		var progress := smoothstep(.65, 5.35, clock)
		var stride := sin(PI * progress)
		var step := progress * TAU * 2.5
		mount.position = Vector3(-.62, .012 + absf(sin(step)) * .018 * stride, -.84 + progress * .91)
		for j in legs.size():
			legs[j].rotation.x = sin(step + (PI if j in [0, 3] else 0.0)) * .35 * stride
		actor.position = Vector3(.095, .012 * absf(sin(step)) * stride, -.38 + .91 * progress)
		actor.rotation.y = -.28
		actor.walk(step, stride)
		actor.reach("Left", Vector3(-.267, 1.17 + .026 * sin(step) * stride, .213), Vector3(-.40, 1.16, .05))
		actor.look_toward(-.37 + .34 * progress, .027 + .04 * sin(step) * stride, .035 * stride)
		update_reins()
		var focus := actor.position + Vector3(-.12, 1.43, .05)
		camera.fov = 32
		camera.position = focus + Vector3(.50, .11, 2.08 + .33 * (1.0 - progress))
		camera.look_at(focus)

func advance(delta: float, active: bool, reduced_motion: bool) -> void:
	if not active or reduced_motion or (role == "huoqubing" and time >= 5.36):
		if view_3d.render_target_update_mode == SubViewport.UPDATE_WHEN_VISIBLE:
			view_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
		return
	view_3d.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	time += delta
	pose(time)

func next_court_view() -> void:
	if role != "emperor":
		return
	court_view = ((int(court_view) + 1) % XianyangHall.View.size()) as XianyangHall.View
	pose(time)
	if view_3d.render_target_update_mode != SubViewport.UPDATE_WHEN_VISIBLE:
		view_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
