class_name MerchantGuildView
extends InvestigationWalk

const LEDGER := Vector3(-.1744,.809,2.539)
const WAYBILL := Vector3(.4316,.816,1.972)
const CONTRACT := Vector3(.1524,.806,2.194)
const WATER := -.70
# The cut stones and quay planks use this same basis in metres.
const QUAY_ORIGIN := Vector3(2.5884, 0, .22225)
const ALONG := Vector3(.76113, 0, .64860)
const SEAWARD := Vector3(.64860, 0, -.76113)
const HOIST_ANCHOR := Vector3(-1.12, 2.92, -6.538)
const LEFT_TALLY := Vector3(-.329, .8024, 2.263)
const RIGHT_TALLY := Vector3(-.105, .8016, 2.077)
var lifters: MeshInstance3D
var inspector: HeroPerformer
var hoist_load: MeshInstance3D
var hoist_rope: MeshInstance3D
var ships: Array[MeshInstance3D]=[]
var water: ShaderMaterial
var mirror_view: SubViewport
var mirror_lens: Camera3D
var reflection_clock:=0.0

func build_scene() -> void:
	model("guild_portico")
	model("guild_accounts")
	build_storehouse()
	witness=HeroPerformer.create("shahe")
	view_3d.add_child(witness)
	seat_merchant(witness)
	inspector = HeroPerformer.create("meng_quay")
	var armor := {"Robe":"cuirass","LeftArm":"left_arm","RightArm":"right_arm","StandingHem":"hem",
		"LeftLeg":"trousers","RightLeg":"trousers","LeftForearm":"forearm","RightForearm":"forearm"}
	for piece in armor:
		(inspector.joints[piece] as MeshInstance3D).mesh=FieldAssets.mesh("meng_guild_"+armor[piece])
	inspector.position = Vector3(.667, -.012, 1.51)
	inspector.rotation.y = -.87
	inspector.scale = Vector3.ONE * .947
	view_3d.add_child(inspector)
	lifters = model("guild_quay_lifters", Vector3(-2.58, 0, -.14), .08)
	model("guild_wharf_carrier", quay(-6.28, 0, 1.85), -.89, .99)
	model("guild_wharf_carrier", quay(-8.62, 0, .75), .68, .95)
	# Leave the plank walk and the open bays between columns clear of hulls and rigging.
	ships.append(model("harbor_sailing_junk", Vector3(5.85, WATER, -7.26), -.49, 1.31))
	ships.append(model("harbor_sailing_junk", Vector3(7.42, WATER, -3.90), -.59, 1.08))
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	var sky:=ProceduralSkyMaterial.new()
	sky.sky_horizon_color=Color("#e1dce0")
	sky.sky_top_color=Color("#8298ae")
	sky.ground_horizon_color=Color("#e1dce0")
	sky.ground_bottom_color=Color("#dfdce0")
	sky.sky_curve=.21
	env.sky.sky_material=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#d5d5d6")
	env.ambient_light_energy = .46
	env.ambient_light_sky_contribution=0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	var world:=WorldEnvironment.new()
	world.environment=env
	view_3d.add_child(world)
	var sun:=DirectionalLight3D.new()
	sun.light_color = Color("#ffe3bf")
	sun.light_energy = .56
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 27
	view_3d.add_child(sun)
	sun.look_at_from_position(Vector3(6.0, 7.15, -3.8), Vector3.ZERO)
	# Daylight spilling in from the aisle picks up the drape and the edges of the armor.
	daylight(Vector3(-1.94, 2.67, 3.89), Vector3(.07, 1.00, 1.83), Color("#ffecdd"), 1.82, 7.0, 42.0)
	daylight(Vector3(2.54, 2.42, .69), Vector3(.07, 1.20, 1.83), Color("#cbdaf0"), .63, 4.1, 48.0)
	daylight(quay(-4.60, 2.54, .37), lifters.position + Vector3.UP, Color("#eaded6"), .98, 6.5, 53.0)
	daylight(quay(-2.60, 2.91, -5.73), quay(-1.54, .68, -7.55), Color("#f3e4d3"), 1.64, 5.9, 48.)
	daylight(quay(.66, 3.09, -8.79), quay(-1.65, .83, -6.63), Color("#dfd8c8"), .94, 5.5, 49.)
	for part in view_3d.find_children("*","GeometryInstance3D",true,false):part.layers=3
	var surface:=MeshInstance3D.new()
	var plane:=PlaneMesh.new()
	plane.size=Vector2(220,220)
	surface.mesh=plane
	surface.position.y=WATER
	surface.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	water=ShaderMaterial.new()
	water.shader=preload("res://shaders/guild_quay_water.gdshader")
	surface.material_override=water
	view_3d.add_child(surface)
	mirror_view=SubViewport.new()
	mirror_view.world_3d=view_3d.find_world_3d()
	mirror_view.render_target_update_mode=SubViewport.UPDATE_DISABLED
	view_3d.add_child(mirror_view)
	mirror_lens=Camera3D.new()
	mirror_lens.cull_mask=2
	mirror_view.add_child(mirror_lens)
	mirror_lens.current=true
	water.set_shader_parameter("reflected",mirror_view.get_texture())
	stations=[
		{"label":"返回称量案", "eye":Vector3(0,1.54,4.45), "focus":Vector3(0,.73,1.04),
		 "via":[quay(-1.42,1.54,-.8),quay(.82,1.54,-1.37),quay(1.36,1.54,-3.62)]},
		{"label":"去仓门核账", "eye":quay(-3.86,1.51,-5.23), "focus":quay(-1.73,1.47,-7.62),
		 "via":[quay(-.92,1.54,-5.54),quay(-2.64,1.52,-5.46)]},
		{"label":"穿廊到码头", "eye":quay(-1.43,1.54,1.70), "focus":Vector3(-.57,1.13,1.93),
		 "via":[quay(-3.33,1.53,-4.02),quay(-3.36,1.53,-2.13),quay(-1.48,1.54,-1.17)]}
	]
	proof_views={
		"ledger":[LEDGER+Vector3(-.13,.43,.28),LEDGER,39],
		"ports":[WAYBILL+Vector3(.15,.30,.22),WAYBILL,38],
		"terms":[CONTRACT+Vector3(.09,.40,.18),CONTRACT,40]
	}
	actor_shots={"merchant":[Vector3(.14,1.40,3.10),Vector3(-.505,1.215,1.84)],"meng":[Vector3(-.59,1.55,2.85),Vector3(.65,1.36,1.54)]}
	start_camera(50.23)
	pose_witness(false)

func build_storehouse() -> void:
	var timber_basis := Basis(ALONG, Vector3.UP, -SEAWARD).orthonormalized()
	var warehouse := model("guild_warehouse")
	warehouse.name = "GrainStore"
	warehouse.transform = Transform3D(timber_basis, QUAY_ORIGIN)
	hoist_load = model("guild_hoist_load")
	hoist_load.name = "SuspendedGrain"
	hoist_load.basis = timber_basis

	var line := CylinderMesh.new()
	line.height = 1.0
	line.top_radius = .0108
	line.bottom_radius = .0108
	line.radial_segments = 10
	line.rings = 0
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color("#6f5a41")
	hemp.albedo_texture = preload("res://assets/models/environment/grain_burlap.jpg")
	hemp.roughness = .97
	line.material = hemp
	hoist_rope = MeshInstance3D.new()
	hoist_rope.name = "TensionedHoistRope"
	hoist_rope.mesh = line
	view_3d.add_child(hoist_rope)

func pose_hoist() -> void:
	var hook_height := 1.70 + .37 * (.5 - .5 * cos(elapsed * .56))
	var upper := quay(HOIST_ANCHOR.x, HOIST_ANCHOR.y, HOIST_ANCHOR.z)
	var hook := quay(HOIST_ANCHOR.x, hook_height, HOIST_ANCHOR.z)
	hoist_load.position = hook
	hoist_rope.position = upper.lerp(hook, .5)
	hoist_rope.scale.y = upper.y - hook.y

static func seat_merchant(actor: HeroPerformer) -> void:
	var sleeves:=MeshInstance3D.new()
	sleeves.name="SeatedSleeves"
	sleeves.mesh=FieldAssets.mesh("shahe_seated_sleeves")
	(actor.joints["Robe"] as MeshInstance3D).mesh=FieldAssets.mesh("shahe_seated_robe")
	(actor.joints["SittingHem"] as MeshInstance3D).mesh=null
	for side in ["Left","Right"]:
		for suffix in ["Arm","Forearm","Leg"]:
			(actor.joints[side+suffix] as MeshInstance3D).mesh=null
	actor.add_child(sleeves)
	actor.joints["SeatedSleeves"]=sleeves
	actor.position = Vector3(-.535, -.295, 1.825)
	actor.rotation.y = .91
	actor.sit()
	rest_hands(actor, 0.0)

static func rest_hands(actor: HeroPerformer, reading: float) -> void:
	var to_actor := actor.transform.affine_inverse()
	var right_target := RIGHT_TALLY + Vector3(reading, 0, -reading)
	var sleeves := actor.joints.get("SeatedSleeves") as MeshInstance3D
	if is_instance_valid(sleeves) and sleeves.get_blend_shape_count()==2:
		sleeves.set_blend_shape_value(0,clampf(reading/.024,0,1))
		sleeves.set_blend_shape_value(1,clampf(-reading/.024,0,1))
	actor.reach("Right", to_actor * right_target - Vector3(.011, -.034, .142), Vector3(.43, 1.08, .04))
	actor.reach("Left", to_actor * LEFT_TALLY - Vector3(-.011, -.034, .142), Vector3(-.45, 1.06, .10))

func quay(along: float, height: float, seaward: float) -> Vector3:
	return QUAY_ORIGIN + ALONG * along + SEAWARD * seaward + Vector3.UP * height

func daylight(origin: Vector3, subject: Vector3, tint: Color, energy: float, distance: float, angle: float) -> void:
	var light := SpotLight3D.new()
	light.light_color = tint
	light.light_energy = energy
	light.spot_range = distance
	light.spot_angle = angle
	light.spot_attenuation = .63
	light.shadow_enabled = false
	view_3d.add_child(light)
	light.look_at_from_position(origin, subject)

func point_at(id: String) -> Vector3:
	if id=="ledger":return LEDGER
	return WAYBILL if id=="ports" else CONTRACT

func aim() -> void:
	super.aim()
	TidalReflection.render(mirror_view,mirror_lens,camera,WATER)

func pose_witness(speaking: bool) -> void:
	var talking:=speaking and speaker=="merchant"
	# He looks toward the questioner before returning his eyes to the tally.
	var gaze := -.32 if talking else -.14
	face_pose(talking, gaze + .047 * sin(elapsed * .7), .062 + .034 * cos(elapsed))
	witness.aim_witness_eyes(camera.position if talking else RIGHT_TALLY)
	# Both hands lie palm-down. While speaking, his right fingers slide along the ruled entries.
	var reading := .024 * sin(voice_age * 2.2) if talking else 0.0
	rest_hands(witness, reading)
	var lift := smoothstep(-.73, .74, sin(elapsed * .80 - 1.1))
	lifters.set_blend_shape_value(0, lift)
	pose_hoist()
	var reporting := speaking and speaker == "meng"
	var waybill_gaze := .08 * sin(voice_age * 2.1) if reporting else .0
	inspector.look_toward(-.12 + .055 * sin(elapsed * .73), .025 + waybill_gaze, 0)
	inspector.aim_witness_eyes(camera.position if reporting else witness.joints.Head.global_position)
	var blink := maxf(0, 1.0 - absf(fmod(elapsed + 1.72, 5.37) - .11) / .10)
	inspector.blink_witness(blink)
	var mouth := .44 + .31 * sin(voice_age * 15.2) if reporting and voice_age < voice_duration else 0.0
	(inspector.joints["Mouth"] as MeshInstance3D).set_blend_shape_value(0, mouth)
	# One hand hangs alongside his coat, the other follows his spoken account toward the waybill.
	inspector.reach("Left", Vector3(-.214, .958, .095), Vector3(-.47,1.15,-.12))
	inspector.grip("Left").rotate_object_local(Vector3.RIGHT, 1.31)
	var gesture := smoothstep(-.55,.8,sin(voice_age*1.8)) if reporting else 0.0
	inspector.reach("Right", Vector3(.203, .993 + .076*gesture, .182+.080*gesture), Vector3(.40,1.14,.055))
	inspector.grip("Right").rotate_object_local(Vector3.RIGHT, .83 - gesture * .21)
	for i in ships.size():
		ships[i].position.y=WATER+.016*sin(elapsed*.97+i*2.1)
		ships[i].rotation.z=.014*sin(elapsed*.76+i*1.61)
	water.set_shader_parameter("water_time",elapsed)

func animate_scene(delta: float,speaking: bool) -> void:
	super.animate_scene(delta,speaking)
	reflection_clock+=delta
	if reflection_clock>=.18 and not travelling:
		reflection_clock=0
		TidalReflection.render(mirror_view,mirror_lens,camera,WATER)
