class_name SteppeWatchView
extends InvestigationWalk

const FIRE := Vector3(-1.717,0,.810)
const REGISTER := Vector3(.549,.785,2.210)
const CORD := Vector3(.078,.80,1.850)
const TRACK := Vector3(-.73,-.018,.53)
const TRACK_RUBBING := Vector3(-.40,.006,.61)
const TALLY_REST := Vector3(-.146,1.12,.237)
const TALLY_HELD := Vector3(-.155,1.61,.185)
const PORTRAIT_SHOT := [Vector3(1.70,1.29,.78),Vector3(2.18,1.06,.075)]
const TALLY_SHOT := [Vector3(1.51,1.22,1.04),Vector3(2.18,.921,.075)]
const SCOUT_STATION := 3
const SCOUT_PATH := [Vector3(-2.53,1.63,3.73), Vector3(-4.57,1.65,.94), Vector3(-4.84,1.68,-2.52)]
const TENT_ORIGIN := Vector3(.94290,0,.78920)
const TENT_WIDTH := Vector3(.93382,0,.35773)
const TENT_DEPTH := Vector3(.35773,0,-.93382)
const OUTDOOR_FOV := 48.98
const INTERIOR_FOV := 57.6
var scouts: Array[MeshInstance3D] = []
var flaps: Array[MeshInstance3D]=[]
var flame: ShaderMaterial
var standard: ShaderMaterial
var hearth: OmniLight3D
var gathered:=0.0
var mantle: MeshInstance3D
var showing_tally := false

func build_scene() -> void:
	model("steppe_hoof_field")
	model("steppe_track_rubbing",TRACK_RUBBING,.27)
	var watershed := model("steppe_winter_divide")
	watershed.scale = Vector3(.80, .14, .80)
	SteppeCamp.dress_divide(watershed)
	var camp_structure := model("steppe_watch_post")
	var flag := model("watch_wind_standard")
	standard = ShaderMaterial.new()
	standard.shader = preload("res://shaders/watch_standard.gdshader")
	flag.material_override = standard
	for id in ["watch_flap_left","watch_flap_right"]:flaps.append(model(id))
	var fabric := StandardMaterial3D.new()
	fabric.albedo_texture = preload("res://assets/models/environment/watch_roll_wool.jpg")
	fabric.albedo_color = Color("#bba18f")
	fabric.roughness = .97
	fabric.cull_mode = BaseMaterial3D.CULL_DISABLED
	var canopy := fabric.duplicate() as StandardMaterial3D
	canopy.albedo_color = Color("#ae9584")
	for i in camp_structure.mesh.get_surface_count():
		if camp_structure.mesh.surface_get_material(i).resource_name in ["Inner tent","Tawny felt"]:
			camp_structure.set_surface_override_material(i,canopy)
	for flap in flaps:
		for i in flap.mesh.get_surface_count():
			if flap.mesh.surface_get_material(i).resource_name == "Inner tent":
				flap.set_surface_override_material(i,fabric)
	var tent_frame := Transform3D(Basis(TENT_WIDTH,Vector3.UP,-TENT_DEPTH).orthonormalized(),TENT_ORIGIN)
	var side := model("watch_side_flap")
	side.transform = tent_frame
	flaps.append(side)
	var furnishings := model("watch_tent_interior")
	furnishings.name = "TentWritingKit"
	furnishings.transform = tent_frame
	var fire:=model("watch_hearth_flame",FIRE)
	flame=ShaderMaterial.new()
	flame.shader=preload("res://shaders/watch_fire.gdshader")
	flame.set_shader_parameter("turbulence",preload("res://assets/models/environment/watch_turbulence.png"))
	fire.material_override=flame
	fire.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var sentries := [
		Vector4(-5.13,0,-4.63,-1.43), Vector4(-2.62,0,-7.57,PI-.13), Vector4(.09,0,-6.82,2.81),
		Vector4(-10.6,0,8.4,.61), Vector4(-13.1,0,9.7,1.34),
		Vector4(-27.8,0,-4.5,-.88), Vector4(-34.6,0,7.25,1.66), Vector4(-34.0,0,19.73,.17)]
	for station: Vector4 in sentries:
		var horse: Node3D=(preload("res://assets/models/cavalry_mount.glb") as PackedScene).instantiate()
		horse.position=Vector3(station.x,station.y,station.z)
		horse.rotation.y=station.w
		horse.scale=Vector3.ONE*.96
		view_3d.add_child(horse)
		var rider:=MeshInstance3D.new()
		rider.mesh=FieldAssets.mesh("watch_mounted_scout")
		horse.add_child(rider)
		scouts.append(rider)
		for part: GeometryInstance3D in horse.find_children("*", "GeometryInstance3D", true, false):
			part.layers = 2
	witness=HeroPerformer.create("ule")
	witness.position=Vector3(2.224,-.45,.021)
	witness.rotation.y=-.66
	view_3d.add_child(witness)
	witness.sit()
	mantle = witness.joints["Mantle"] as MeshInstance3D
	var family_tag := MeshInstance3D.new()
	family_tag.name = "FamilyTally"
	family_tag.mesh = FieldAssets.mesh("watch_family_tally")
	witness.grip("Left").add_child(family_tag)
	family_tag.position = Vector3(.019, -.103, .027)
	family_tag.rotation = Vector3(-.18, .26, -.20)
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	env.sky.sky_material = SteppeCamp.tundra_sky(0.87)
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#9fbfea")
	env.ambient_light_energy=.54
	env.ambient_light_sky_contribution=0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled=true
	env.fog_density=.011
	env.fog_light_color=Color("#526b87")
	env.fog_sky_affect=0
	var world:=WorldEnvironment.new()
	world.environment=env
	view_3d.add_child(world)
	var moon:=DirectionalLight3D.new()
	moon.rotation_degrees=Vector3(-29,28,0)
	moon.light_energy=.39
	moon.light_color=Color("#b5cce7")
	moon.light_cull_mask = 1
	moon.shadow_enabled=true
	moon.shadow_opacity=.38
	moon.directional_shadow_max_distance=28
	view_3d.add_child(moon)
	var snow_light := DirectionalLight3D.new()
	snow_light.rotation_degrees = Vector3(-24, -42, 0)
	snow_light.light_color = Color("#b5cce7")
	snow_light.light_energy = .25
	snow_light.light_cull_mask = 2
	view_3d.add_child(snow_light)
	hearth=OmniLight3D.new()
	hearth.position=FIRE+Vector3.UP*.53
	hearth.light_color=Color("#ff9d4b")
	hearth.light_energy=1.16
	hearth.omni_range=2.55
	hearth.omni_attenuation=1.08
	hearth.shadow_enabled=true
	view_3d.add_child(hearth)
	var interior:=OmniLight3D.new()
	interior.position=Vector3(1.50,1.46,.80)
	interior.light_color=Color("#ffc590")
	interior.light_energy=.70
	interior.omni_range=2.25
	view_3d.add_child(interior)
	stations=[
		{"label":"回营门全景","eye":Vector3(0,1.48,4.5),"focus":Vector3(0,.70,1.09),"via":[Vector3(1.72,1.50,1.16),Vector3(1.69,1.47,3.10)]},
		{"label":"走近雪地蹄印","eye":Vector3(-.08,.72,1.37),"focus":TRACK,"via":[Vector3(-.75,1.36,3.14)]},
		{"label":"进帐回望营门","eye":tent_point(.56,1.14,1.22),"focus":Vector3(-1.51,.57,.83),"via":[Vector3(-.71,1.35,3.10),Vector3(1.63,1.45,3.24),Vector3(1.71,1.52,1.28),Vector3(1.86,1.50,.52),Vector3(1.77,1.20,.49)]}
	]
	var nearest := scouts[0].get_parent() as Node3D
	stations.append({"label":"走近营外守骑", "eye":nearest.to_global(Vector3(.89,1.70,-.59)),
		"focus":nearest.to_global(Vector3(.08,1.647,-.028))})
	proof_views={
		"tracks":[Vector3(-.41,.58,1.02),TRACK_RUBBING+Vector3(-.035,0,0),47],
		"hostages":[REGISTER+Vector3(.13,.47,.29),REGISTER,42],
		"signal":[CORD+Vector3(-.21,.41,.39),CORD,43]
	}
	actor_shots={"steppe":PORTRAIT_SHOT}
	start_camera(OUTDOOR_FOV)
	pose_witness(false)

func tent_point(across: float,height: float,depth: float) -> Vector3:
	return TENT_ORIGIN+TENT_WIDTH*across+Vector3.UP*height+TENT_DEPTH*depth

func aim() -> void:
	var offset := eye-TENT_ORIGIN
	var width := offset.dot(TENT_WIDTH)
	var inside := smoothstep(.11,1.22,offset.dot(TENT_DEPTH)) if width>.08 and width<1.65 else 0.
	camera.fov = OUTDOOR_FOV if speaking_camera else lerpf(OUTDOOR_FOV,INTERIOR_FOV,inside)
	super.aim()

func next_station() -> int:
	return 0 if station >= 2 else station + 1

func walk_next(reduce_motion: bool) -> void:
	if station == SCOUT_STATION:
		var via := SCOUT_PATH.duplicate()
		via.reverse()
		walk_to(0, via, reduce_motion)
	else:
		super.walk_next(reduce_motion)

func approach_scout(reduce_motion: bool) -> void:
	if station == 0:
		walk_to(SCOUT_STATION, SCOUT_PATH, reduce_motion)

func finish_walk() -> void:
	super.finish_walk()
	# A stationary camera can enter from a save or from the reduced-motion shortcut.
	gathered = 1.0 if station == 2 else 0.0
	for flap in flaps:
		flap.set_blend_shape_value(0, gathered)

func point_at(id: String) -> Vector3:
	if id=="tracks":return TRACK
	return REGISTER if id=="families" else CORD

func respond(cue: Dictionary) -> void:
	showing_tally = cue.get("actor","")=="steppe" and cue.get("question_id","")=="families"
	actor_shots["steppe"] = TALLY_SHOT if showing_tally else PORTRAIT_SHOT
	super.respond(cue)

func pose_witness(speaking: bool) -> void:
	var talking:=speaking and speaker=="steppe"
	face_pose(talking,-.15+.045*sin(elapsed*.7),.055+.043*sin(elapsed*1.04))
	var lift := 0.0
	if talking and showing_tally:
		var phrase := clampf(voice_age / voice_duration, 0.0, 1.0)
		lift = smoothstep(.03, .30, phrase) * (1.0 - smoothstep(.72, .98, phrase))
	witness.reach("Left", TALLY_REST.lerp(TALLY_HELD,lift),
		Vector3(-.43,1.10,.03).lerp(Vector3(-.50,1.36,.08),lift))
	var hand := witness.grip("Left")
	hand.rotate_object_local(Vector3.UP, -.36 * lift)
	hand.rotate_object_local(Vector3.RIGHT, -.12 * lift)
	var wrist_height := witness.to_local(hand.global_position).y
	mantle.set_blend_shape_value(0,clampf(inverse_lerp(TALLY_REST.y,TALLY_HELD.y,wrist_height),0.0,1.0))
	witness.reach("Right",Vector3(.098,1.13+.041*(sin(elapsed*2.6) if talking else 0.0),.239),Vector3(.42,.98,.03))
	var pass_door:=camera.position.distance_to(Vector3(1.74,1.43,.99))<1.73 or speaking and speaker=="steppe"
	var target:=1.0 if pass_door or station==2 else 0.0
	gathered=target if elapsed==0 else lerpf(gathered,target,.16)
	for flap in flaps:flap.set_blend_shape_value(0,gathered)
	for i in scouts.size():
		var phase := float(i) * 1.73
		scouts[i].set_blend_shape_value(0, smoothstep(-.45, .76, sin(elapsed * .44 + phase)))
		scouts[i].set_blend_shape_value(1, smoothstep(-.6, .9, sin(elapsed * .73 + phase)))
	standard.set_shader_parameter("wind_time",elapsed)
	flame.set_shader_parameter("fire_time",elapsed)
	hearth.light_energy=1.16+.11*sin(elapsed*6.8)+.05*sin(elapsed*11.4)
