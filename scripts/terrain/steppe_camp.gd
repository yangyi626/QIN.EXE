class_name SteppeCamp
extends Node3D

const EYE := Vector3(-2.1,2.65,19.8)
const AIM := Vector3(-2.1,1.075,1.8)
const FOV := 40.0
# Wagons form up on the open ground west of the departure marker.
const STAGING_OFFSET := Vector3(-4.6, 0, -.44)
var night := true
var sky_material: ShaderMaterial
var fire_material := ShaderMaterial.new()
var hearths: Array[OmniLight3D] = []

static func tundra_sky(darkness: float = 0.0) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = preload("res://shaders/steppe_sky.gdshader")
	material.set_shader_parameter("panorama", preload("res://assets/models/environment/watch_winter_sky.jpg"))
	material.set_shader_parameter("night", darkness)
	return material

static func dress_divide(watershed: MeshInstance3D) -> void:
	# The distant ranges extend beyond the camp's cascaded shadow map.
	var rock := ShaderMaterial.new()
	rock.shader = preload("res://shaders/steppe_divide.gdshader")
	rock.set_shader_parameter("surveyed_face", preload("res://assets/models/environment/steppe_winter_divide.jpg"))
	watershed.material_override = rock
	watershed.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func build(board: TerrainBoard) -> void:
	var ranges:=MeshInstance3D.new()
	ranges.name="GlacialRanges"
	ranges.mesh=FieldAssets.mesh("steppe_ranges")
	for i in range(ranges.mesh.get_surface_count()):
		var authored:=ranges.mesh.surface_get_material(i) as StandardMaterial3D
		if authored != null and authored.resource_name == "Exposed schist":
			var cut := ShaderMaterial.new()
			cut.shader = preload("res://shaders/steppe_schist.gdshader")
			cut.set_shader_parameter("beds", preload("res://assets/models/environment/steppe_bedrock.jpg"))
			cut.set_shader_parameter("chips", preload("res://assets/models/environment/watch_schist.jpg"))
			cut.set_shader_parameter("crust", preload("res://assets/models/environment/watch_windpack.jpg"))
			ranges.set_surface_override_material(i, cut)
			continue
		if authored==null or authored.resource_name not in ["steppe_schist","steppe_nearstone","steppe_foothills","steppe_summits"]:continue
		var rock:=ShaderMaterial.new()
		rock.shader=preload("res://shaders/steppe_rock.gdshader")
		rock.set_shader_parameter("face",authored.albedo_texture)
		rock.set_shader_parameter("distant",authored.resource_name in ["steppe_summits","steppe_foothills"])
		rock.set_shader_parameter("bedrock",preload("res://assets/models/environment/steppe_bedrock.jpg"))
		ranges.set_surface_override_material(i,rock)
	add_child(ranges)
	var watershed := MeshInstance3D.new()
	watershed.mesh = FieldAssets.mesh("steppe_winter_divide")
	dress_divide(watershed)
	add_child(watershed)
	board.camera_obstacles.append(ranges.mesh.generate_triangle_mesh())
	for camp: Vector4 in [Vector4(5.35,3.25,1.05,-.42),Vector4(1.78,-1.25,.72,-.35),
			Vector4(.20,-.90,.72,-.12),Vector4(3.15,-3.94,.65,-.2),Vector4(-8.9,.65,.64,.64)]:
		board.instance("felt_roundhouse",Vector3(camp.x,0,camp.y),camp.z,camp.w)
	for flag_site: Vector3 in [Vector3(7.5,0,3.0),Vector3(5.6,0,.05),Vector3(-.15,0,-2.8)]:
		board.instance("steppe_standard",flag_site,.91,-.23)
	fire_material.shader = preload("res://shaders/watch_fire.gdshader")
	fire_material.set_shader_parameter("turbulence", preload("res://assets/models/environment/watch_turbulence.png"))
	for site: Vector2 in [Vector2(2.4,3.0),Vector2(-8.1,.55)]:
		var ground:=Vector3(site.x,board.height_at(site.x,site.y),site.y)
		board.instance("herders_hearth",ground,.86)
		var fire:=OmniLight3D.new()
		fire.light_color=Color("#ffae63")
		fire.position=ground+Vector3.UP*.40
		fire.omni_range=4.5
		hearths.append(fire)
		add_child(fire)
		var flame:=MeshInstance3D.new()
		flame.mesh = FieldAssets.mesh("watch_hearth_flame")
		flame.material_override = fire_material
		flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		flame.position = ground
		flame.scale = Vector3.ONE * 0.74
		add_child(flame)
	var smoke:=MeshInstance3D.new()
	var quad:=QuadMesh.new()
	quad.size=Vector2(2.1,2.8)
	smoke.mesh=quad
	smoke.position=Vector3(3.17,board.height_at(2.4,3.0)+1.66,3.0)
	board.smoke_material=ShaderMaterial.new()
	board.smoke_material.shader=preload("res://shaders/yumen_beacon_smoke.gdshader")
	smoke.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	smoke.material_override=board.smoke_material
	add_child(smoke)
	board.instance("horse_rail",Vector3(6.86,0,3.81),1.0,-.3)
	for horse: Vector3 in [Vector3(6.18,0,3.96),Vector3(7.1,0,4.02),Vector3(2.95,0,2.90),
			Vector3(-6.5,0,-11.9),Vector3(-7.2,0,-12.3),Vector3(-8.1,0,-11.9),Vector3(-8.7,0,-12.0)]:
		var yaw:=1.24+.32*sin(horse.x*7)
		var size:=.40 if horse.z>0 else .32
		var mount := (preload("res://assets/models/cavalry_mount.glb") as PackedScene).instantiate() as Node3D
		mount.position = Vector3(horse.x, board.height_at(horse.x, horse.z), horse.z)
		mount.rotation.y = yaw
		mount.scale = Vector3.ONE * size
		add_child(mount)
	var rng:=RandomNumberGenerator.new()
	rng.seed=91278
	scatter_shingle(board)
	for i in range(700):
		var p:=Vector3(rng.randf_range(-15,15),0,rng.randf_range(-13,17.2))
		if board.height_at(p.x,p.z)<-.12 or near_lane(board,p):continue
		var grass:=rng.randf_range(.12,.40)
		board.instance("yumen_bunchgrass" if i%7==0 else "pass_reeds",p,grass,rng.randf()*TAU)
	for p: Vector3 in [Vector3(-4.12,0,14.62),Vector3(-4.28,0,14.77),Vector3(-4.52,0,14.29),Vector3(-4.08,0,14.79)]:
		board.instance("yumen_bunchgrass",p,1.24+rng.randf_range(-.21,.21),rng.randf()*TAU)
	var env:=get_world_3d().environment
	sky_material = env.sky.sky_material as ShaderMaterial
	set_night(board,true)

func scatter_shingle(board: TerrainBoard) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 8174
	for bar in range(84):
		var z := rng.randf_range(-11.5, 16.5)
		var side := -1.0 if bar % 2 else 1.0
		var width := ExpeditionLandscape.river_width("steppe", z)
		var x := board.river_x(z) + side * width * rng.randf_range(.72, 1.68)
		var size := rng.randf_range(.22, .56)
		for stone in range(rng.randi_range(3, 10)):
			var p := Vector3(x + rng.randfn(0, .28), 0, z + rng.randfn(0, .57))
			var scale_value := size if stone == 0 else size * rng.randf_range(.16, .67)
			if absf(p.z - 1.4) < .85 or near_lane(board, p):continue
			var near_ice := absf(p.x - board.river_x(p.z)) < width * 1.11
			var id := "steppe_stream_pebble" if near_ice else "steppe_split_stone"
			board.instance(id, p, scale_value, rng.randf_range(-.56, .49), -.035 * scale_value)

func near_lane(board: TerrainBoard,p: Vector3) -> bool:
	for edge in board.definition["edges"]:
		var a: Vector2=ExpeditionLandscape.SITES["steppe"][edge[0]]
		var b: Vector2=ExpeditionLandscape.SITES["steppe"][edge[1]]
		if Geometry2D.get_closest_point_to_segment(Vector2(p.x,p.z),a,b).distance_to(Vector2(p.x,p.z))<.64:return true
	return false

func set_night(board: TerrainBoard,enabled: bool) -> void:
	night=enabled
	var env:=get_world_3d().environment
	env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	env.ambient_light_color=Color("#9caaca") if night else Color("#e0ddd9")
	env.ambient_light_energy=.40 if night else .72
	env.fog_light_color=Color("#404e68") if night else Color("#9ba3b3")
	env.fog_density=.004 if night else .0016
	board.sunlight.light_color=Color("#a8bded") if night else Color("#fff2da")
	board.sunlight.light_energy=.18 if night else .52
	board.sunlight.rotation_degrees=Vector3(-31,-35,0)
	sky_material.set_shader_parameter("night",1.0 if night else 0.0)
	for light in hearths:light.light_energy=2.4 if night else .7
