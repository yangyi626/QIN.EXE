class_name TerrainBoard
extends Node3D
## The landscape continues beyond the playable routes. All commands still go to ExpeditionMission.
var definition: Dictionary={}
var state: Dictionary={}
var camera: Camera3D
var actors: LogisticsActors
var terrain: MeshInstance3D
var water: MeshInstance3D
var water_material: ShaderMaterial
var stream_mirror: SubViewport
var stream_mirror_camera: Camera3D
var stream_capture_time:=-1.0
var bridge_planks: MultiMeshInstance3D
var bridge_splice: MeshInstance3D
var broken_rails: MeshInstance3D
var upper_crossing: UpperCrossing
var markers: Dictionary={}
var time:=0.0
var paused:=false
var orbit_angle:=-0.24
var pitch_adjustment := 0.0
const OVERVIEW_SIZE := 17.5
const CONVOY_SIZE := 6.8
var zoom:=OVERVIEW_SIZE
var camera_target:=Vector3.ZERO
var follow_convoy:=false
var scenic_view := false
var camera_obstacles: Array[TriangleMesh] = []
var smoke_material: ShaderMaterial
var gate_standard: ShaderMaterial
var monsoon_valley: MonsoonValley
var europe_valley: EuropeValley
var harbor: HarborCoast
var steppe_camp: SteppeCamp
var market: Caravanserai
var guild_lifters: MeshInstance3D
var at_guild_quay := false
var western_pass := false
var arid := false
var reduced_motion:=false
var sunlight: DirectionalLight3D
var sea_lanes: MeshInstance3D
var route_overlay: MeshInstance3D
var visible_preparations: Dictionary={}
var selected_node:="fork"
var world_seed:=731
var terrain_draws:=0
var static_models: Dictionary={}
var static_blocks: Array=[]
var static_ready:=false
const WIDTH:=24.0
const DEPTH:=15.0
var relief_noise := FastNoiseLite.new()
var sand:=Color("#c7a77b")
var rock:=Color("#ad825d")
var green:=Color("#7d8e5e")

func build(config: Dictionary,value: Dictionary,deploy_column: bool=true,overlook_light: bool=false) -> void:
	definition=config.duplicate(true);state=value.duplicate(true);world_seed=str(config["id"]).hash()
	western_pass = definition["id"] == "west"
	arid = definition["id"] in ["west","markets"]
	visible_preparations=value.get("prepared",{}).duplicate(true)
	relief_noise.seed = world_seed
	relief_noise.frequency = 0.42
	relief_noise.fractal_octaves = 3
	match config["id"]:
		"markets":sand=Color("#dbc195");green=Color("#929962");rock=Color("#b07854")
		"steppe":sand=Color("#b0ab86");green=Color("#829b7c");rock=Color("#a0a899")
		"monsoon":sand=Color("#64775f");green=Color("#4c7554");rock=Color("#6f7d6c")
		"europe":sand=Color("#979f77");green=Color("#789268");rock=Color("#a0a58e")
		"americas":sand=Color("#baac83");green=Color("#71865b");rock=Color("#968f76")
	build_lighting(overlook_light)
	camera=Camera3D.new()
	camera.fov=43.0
	camera.far=450.0 if config["id"]=="americas" else 155.0
	camera.near=0.09
	add_child(camera)
	camera.current=true
	update_camera()
	create_ground()
	create_water()
	if definition["id"] in ["monsoon","europe"]:
		upper_crossing=UpperCrossing.new()
		upper_crossing.name="UpperRoadCrossing"
		add_child(upper_crossing)
		upper_crossing.build(self)
		if definition["id"]=="monsoon":upper_crossing.layers=MonsoonValley.REFLECTION_LAYER
	create_sites()
	create_paths()
	if western_pass:
		YumenPass.add_landscape(self)
	elif definition["id"]=="steppe":
		steppe_camp=SteppeCamp.new()
		add_child(steppe_camp)
		steppe_camp.build(self)
	elif definition["id"]=="markets":
		Caravanserai.build(self)
	elif definition["id"]=="monsoon":
		monsoon_valley=MonsoonValley.new()
		add_child(monsoon_valley)
		monsoon_valley.build(self)
	elif definition["id"]=="europe":
		europe_valley=EuropeValley.new()
		add_child(europe_valley)
		europe_valley.build(self)
	elif definition["id"]=="americas":
		harbor=HarborCoast.new()
		add_child(harbor)
		harbor.build(self)
	flush_static()
	if not deploy_column:return
	actors=LogisticsActors.new();actors.name="SuppliesAndArmy";add_child(actors);actors.build(self,definition,state)
	if is_instance_valid(harbor):
		for vessel: GeometryInstance3D in actors.find_children("*","GeometryInstance3D",true,false):vessel.layers=3
	update_routes()

func build_lighting(overlook_light: bool) -> void:
	var env := Environment.new()
	env.background_mode=Environment.BG_SKY
	env.sky=Sky.new()
	env.sky.radiance_size=Sky.RADIANCE_SIZE_512
	env.sky_rotation.y=1.0 if arid else -0.46
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#d0cad0") if arid else Color("#ced8d9")
	env.ambient_light_energy=0.38
	env.ambient_light_sky_contribution=0.15
	env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	env.fog_enabled=true
	env.fog_light_color=Color("#afa6b0") if arid else Color("#9faeb7")
	env.fog_sky_affect=0.0
	env.fog_light_energy=0.57
	env.fog_sun_scatter=0.0
	env.fog_density=0.005 if arid else 0.007
	if overlook_light:
		var sky:=ProceduralSkyMaterial.new()
		sky.sky_top_color=Color("#8295ac")
		sky.sky_horizon_color=Color("#e6e0d6")
		sky.sky_curve=.22
		sky.ground_horizon_color=Color("#d4ccc2")
		sky.ground_bottom_color=Color("#a29c94")
		env.sky.sky_material=sky
		env.ambient_light_color=Color("#dedbd1")
		env.ambient_light_energy=.73
		env.sky_rotation=Vector3.ZERO
		env.fog_density=.0013
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	if western_pass:
		var clouds := ShaderMaterial.new()
		clouds.shader=preload("res://shaders/yumen_sky.gdshader")
		clouds.set_shader_parameter("sky_360",preload("res://assets/models/environment/western_sky.jpg"))
		clouds.set_shader_parameter("canyon_day",overlook_light)
		clouds.set_shader_parameter("western_clouds",preload("res://assets/models/environment/yumen_clouds.jpg"))
		env.sky.sky_material=clouds
		env.sky_rotation=Vector3.ZERO
		env.fog_density=0.0013
		env.ambient_light_energy=0.47 if overlook_light else 0.56
		env.ambient_light_color=Color("#c9ccd2") if overlook_light else Color("#d3c8bb")
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
	if definition["id"]=="markets":
		var sky:=ProceduralSkyMaterial.new()
		sky.sky_top_color=Color("#6498c9")
		sky.sky_horizon_color=Color("#c6d4df")
		sky.sky_curve=.27
		sky.ground_horizon_color=sky.sky_horizon_color
		sky.sun_angle_max=.5
		env.sky.sky_material=sky
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.ambient_light_color=Color("#c9cdd4")
		env.ambient_light_energy=.468
		env.fog_density=.0034
		env.fog_light_color=Color("#c6bfb7")
	if definition["id"]=="monsoon":
		var clouds:=ShaderMaterial.new()
		clouds.shader=preload("res://shaders/monsoon_sky.gdshader")
		clouds.set_shader_parameter("clouds",preload("res://assets/models/environment/monsoon_clouds.jpg"))
		env.sky.sky_material=clouds
		env.sky_rotation=Vector3.ZERO
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.ambient_light_color=Color("#dae0e1")
		env.ambient_light_energy=.54
		env.fog_density=.0065
		env.fog_light_color=Color("#b0c3c9")
	if definition["id"]=="europe":
		var clouds:=ShaderMaterial.new()
		clouds.shader=preload("res://shaders/europe_valley_sky.gdshader")
		clouds.set_shader_parameter("sky_360",preload("res://assets/models/environment/europe_sky.jpg"))
		clouds.set_shader_parameter("clouds",preload("res://assets/models/environment/europe_valley_clouds.jpg"))
		env.sky.sky_material=clouds
		env.sky_rotation=Vector3.ZERO
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.ambient_light_color=Color("#d9d9df")
		env.ambient_light_energy=.59
		env.fog_density=.0018
		env.fog_light_color=Color("#c2cbd2")
	if definition["id"]=="americas":
		var clouds:=ShaderMaterial.new()
		clouds.shader=preload("res://shaders/harbor_sky.gdshader")
		clouds.set_shader_parameter("clouds",preload("res://assets/models/environment/harbor_clouds.jpg"))
		clouds.set_shader_parameter("sky_360",preload("res://assets/models/environment/harbor_horizon.jpg"))
		env.sky.sky_material=clouds
		env.sky_rotation=Vector3.ZERO
		env.tonemap_mode=Environment.TONE_MAPPER_LINEAR
		env.ambient_light_color=Color("#cad9df")
		env.ambient_light_energy=.61
		env.fog_light_color=Color("#becfdf")
		env.fog_density=.0013
	if definition["id"] == "steppe":
		env.sky.sky_material = SteppeCamp.tundra_sky(1.0)
		env.sky_rotation = Vector3.ZERO
	elif env.sky.sky_material == null:
		var sky_name: String = "western" if arid else str(definition["id"])
		var panorama := PanoramaSkyMaterial.new()
		panorama.panorama = load("res://assets/models/environment/" + sky_name + "_sky.jpg")
		env.sky.sky_material = panorama
	var world := WorldEnvironment.new()
	world.environment=env
	add_child(world)
	sunlight=DirectionalLight3D.new()
	sunlight.rotation_degrees=Vector3(-32,-115,0)
	sunlight.light_color=Color("#ffead4") if arid else Color("#f7f3e9")
	sunlight.light_energy=0.75 if arid else 0.87
	if western_pass:
		sunlight.light_energy=0.51
		sunlight.rotation_degrees=Vector3(-34,-34,0)
	if overlook_light:
		sunlight.rotation_degrees=Vector3(-31,-62,0)
		sunlight.light_color=Color("#ffe6cf")
		sunlight.light_energy=.64
	if definition["id"]=="markets":
		sunlight.light_color=Color("#fff0d7")
		sunlight.light_energy=.79
		sunlight.rotation_degrees=Vector3(-35,60,0)
	if definition["id"]=="monsoon":
		sunlight.rotation_degrees=Vector3(-43,123,0)
		sunlight.light_color=Color("#fff3e3")
		sunlight.light_energy=.66
	if definition["id"]=="europe":
		sunlight.rotation_degrees=Vector3(-38,-48,0)
		sunlight.light_color=Color("#fff0d4")
		sunlight.light_energy=.77
	if definition["id"]=="americas":
		sunlight.rotation_degrees=Vector3(-46,72,0)
		sunlight.light_color=Color("#fff1cd")
		sunlight.light_energy=.74
	sunlight.shadow_enabled=true
	sunlight.shadow_opacity=.86
	sunlight.directional_shadow_max_distance=70
	sunlight.shadow_bias=.04
	sunlight.shadow_normal_bias=.72
	if definition["id"]=="markets":
		sunlight.directional_shadow_max_distance=32
		sunlight.shadow_bias=.025
		sunlight.shadow_normal_bias=.42
	add_child(sunlight)

func height_at(x: float,z: float) -> float:
	if western_pass:return YumenPass.height(x,z)
	return ExpeditionLandscape.height(definition["id"],x,z,relief_noise.get_noise_2d(x,z))

func river_x(z: float) -> float:
	if western_pass:return YumenPass.river(z)
	return ExpeditionLandscape.river(definition["id"],z)

func surface_height(x: float,z: float) -> float:
	var point:=Vector3(x,0,z)
	if definition.get("id","")=="americas":return -.2
	if western_pass:
		if over_bridge(point):return YumenPass.deck_height(point,node_position("bridge"))+.035
		return height_at(x,z)+.035
	if over_bridge(point):return .415
	if is_instance_valid(upper_crossing) and upper_crossing.contains(point):return upper_crossing.deck_height(x)+.035
	if definition["id"]=="steppe":return maxf(height_at(x,z)+.035,-.275)
	return height_at(x,z)+.035

func node_position(id: String) -> Vector3:
	for site in definition.get("nodes",[]):
		if site["id"]!=id:continue
		var positions: Dictionary = YumenPass.SITES if western_pass else ExpeditionLandscape.SITES[definition["id"]]
		var p: Vector2=positions[id]
		var x:=p.x
		var z:=p.y
		if definition["id"]=="americas":return Vector3(x,-.2,z)
		var y:=height_at(x,z)
		if site["terrain"]=="bridge" or (definition["id"]=="steppe" and id=="bridge"):y=.38
		return Vector3(x,y+.02,z)
	return Vector3.ZERO

func over_bridge(point: Vector3) -> bool:
	if not is_instance_valid(bridge_planks):return false
	var center:=node_position("bridge")
	if western_pass:
		var relative := (point-center).rotated(Vector3.UP,-YumenPass.BRIDGE_ANGLE)
		return absf(relative.x)<YumenPass.BRIDGE_HALF_LENGTH and absf(relative.z)<YumenPass.BRIDGE_HALF_WIDTH
	return absf(point.x-center.x)<ExpeditionLandscape.bridge_half_span(definition["id"]) and absf(point.z-center.z)<.55

# Closely spaced vertices follow the playable ground. Beyond the routes, growing
# intervals carry the same surface out to the atmospheric horizon.
func axis_positions(half_extent: float, divisions: int) -> PackedFloat32Array:
	var values := PackedFloat32Array()
	if definition["id"] == "monsoon":
		var extra := PackedFloat32Array()
		var outer := half_extent
		while outer < 80:
			if divisions==108 and outer<13.45:
				outer+=.15
			else:
				outer += .82 if outer<32 else (1.8 if outer<49 else 3.8)
			extra.append(outer)
		for i in range(extra.size()-1,-1,-1):values.append(-extra[i])
		for i in range(divisions+1):values.append(lerpf(-half_extent,half_extent,float(i)/divisions))
		values.append_array(extra)
		return values
	if definition["id"] in ["europe", "steppe", "americas"]:
		var outside:=PackedFloat32Array()
		var end:=half_extent
		var steppe: bool = definition["id"] == "steppe"
		var harbor_region: bool = definition["id"] == "americas"
		var surveyed_limit:=30.0 if half_extent >= 12.0 else 13.8
		while end < (82.0 if steppe else 120.0):
			if steppe:
				end += .25 if end < 23.0 else (1.6 if end < 42.0 else 3.5)
			elif harbor_region:
				end += .26 if end < surveyed_limit else (1.08 if end < 49.0 else 3.5)
			else:
				end += .54 if end < 32.0 else (1.24 if end < 77.0 else 3.5)
			outside.append(end)
		for i in range(outside.size()-1,-1,-1):values.append(-outside[i])
		for i in range(divisions+1):values.append(lerpf(-half_extent,half_extent,float(i)/divisions))
		values.append_array(outside)
		return values
	for i in range(25,0,-1): values.append(-half_extent-0.36*i-0.094*i*i)
	for i in range(divisions+1): values.append(lerpf(-half_extent,half_extent,float(i)/divisions))
	for i in range(1,26): values.append(half_extent+0.36*i+0.094*i*i)
	return values

func create_ground() -> void:
	var monsoon: bool = definition["id"] == "monsoon"
	var xs:=axis_positions(WIDTH*0.5,132 if monsoon else 84)
	var zs:=axis_positions(DEPTH*0.5,108 if monsoon else 54)
	var verts:=PackedVector3Array()
	var colors:=PackedColorArray()
	var normals:=PackedVector3Array()
	var indices:=PackedInt32Array()
	for row in range(zs.size()):
		for col in range(xs.size()):
			var x:=xs[col]
			var z:=zs[row]
			var y:=height_at(x,z)
			var patch:=relief_noise.get_noise_2d(x*1.7,z*1.7)
			var bank:=absf(x-river_x(z))
			var color:=sand.lerp(green,smoothstep(-0.35,0.75,patch)*(0.14 if arid else 0.55))
			color=color.lerp(green,(1.0-smoothstep(0.45,1.6,bank))*(0.18 if arid else 0.5))
			if definition["id"]=="americas":color=Color("#d2bc94").lerp(green,smoothstep(-0.1,0.40,y))
			if definition["id"]=="steppe":color=color.lerp(Color("#cdd1c9"),smoothstep(1.4,2.9,y)*0.85)
			verts.append(Vector3(x,y,z))
			if monsoon:color.a=MonsoonBankPath.wear(x,z)
			colors.append(color.srgb_to_linear())
			if row<zs.size()-1 and col<xs.size()-1:
				var k:=row*xs.size()+col
				indices.append_array(PackedInt32Array([k,k+1,k+xs.size(),k+1,k+xs.size()+1,k+xs.size()]))
	# Central differences retain a continuous normal across the fine and outer grids.
	for row in range(zs.size()):
		for col in range(xs.size()):
			var k:=row*xs.size()+col
			var across:=verts[k+int(col<xs.size()-1)]-verts[k-int(col>0)]
			var along:=verts[k+xs.size()*int(row<zs.size()-1)]-verts[k-xs.size()*int(row>0)]
			normals.append(along.cross(across).normalized())
	var arrays: Array=[]
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX]=verts
	arrays[Mesh.ARRAY_NORMAL]=normals
	arrays[Mesh.ARRAY_COLOR]=colors
	arrays[Mesh.ARRAY_INDEX]=indices
	var mesh:=ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
	var detail:=ShaderMaterial.new()
	detail.shader=preload("res://shaders/terrain_detail.gdshader")
	var soil: String={"steppe":"turf","monsoon":"riverbank","europe":"meadow","americas":"shore"}.get(definition["id"],"gravel")
	var soil_path := "res://assets/models/environment/"+soil
	var cliff_path := "res://assets/models/environment/strata" if arid else "res://assets/models/surfaces/cliff"
	detail.set_shader_parameter("earth_color",load(soil_path+".jpg"))
	detail.set_shader_parameter("earth_normal",load(soil_path+"_n.jpg"))
	detail.set_shader_parameter("cliff_color",load(cliff_path+".jpg"))
	detail.set_shader_parameter("cliff_normal",load(cliff_path+"_n.jpg"))
	detail.set_shader_parameter("soil_tint",sand)
	detail.set_shader_parameter("tint_strength",0.30 if arid else 0.10)
	if western_pass:
		detail = ShaderMaterial.new()
		detail.shader=preload("res://shaders/yumen_ground.gdshader")
		detail.set_shader_parameter("bedrock",preload("res://assets/models/environment/yumen_sandstone.jpg"))
		detail.set_shader_parameter("ground_survey",preload("res://assets/models/environment/yumen_road_and_banks.jpg"))
		detail.set_shader_parameter("gravel",preload("res://assets/models/environment/gravel.jpg"))
		detail.set_shader_parameter("gravel_normal",preload("res://assets/models/environment/gravel_n.jpg"))
	if definition["id"]=="steppe":
		detail.shader=preload("res://shaders/steppe_ground.gdshader")
		detail.set_shader_parameter("soil",preload("res://assets/models/environment/frost_soil.jpg"))
		detail.set_shader_parameter("stone",preload("res://assets/models/environment/steppe_bedrock.jpg"))
	if definition["id"]=="markets":
		detail.shader=preload("res://shaders/caravanserai_ground.gdshader")
		detail.set_shader_parameter("paving",preload("res://assets/models/environment/souk_setts.jpg"))
		detail.set_shader_parameter("paving_normal",preload("res://assets/models/environment/souk_setts_n.jpg"))
		detail.set_shader_parameter("sand",preload("res://assets/models/environment/gravel.jpg"))
	if definition["id"]=="monsoon":
		detail.shader=preload("res://shaders/monsoon_ground.gdshader")
		detail.set_shader_parameter("moss",preload("res://assets/models/environment/riverbank.jpg"))
		detail.set_shader_parameter("forest_floor",preload("res://assets/models/environment/monsoon_forest_floor.jpg"))
		detail.set_shader_parameter("humus",preload("res://assets/models/environment/monsoon_bank.jpg"))
		detail.set_shader_parameter("stones",preload("res://assets/models/environment/monsoon_basalt.jpg"))
		detail.set_shader_parameter("loam_normal",preload("res://assets/models/environment/monsoon_bank_n.jpg"))
		detail.set_shader_parameter("triage_plot",Vector4(MonsoonValley.TRIAGE.x,MonsoonValley.TRIAGE.z,
			MonsoonValley.TRIAGE_BEARING,MonsoonValley.TRIAGE_SCALE))
	if definition["id"]=="europe":
		detail.shader=preload("res://shaders/europe_valley_ground.gdshader")
		detail.set_shader_parameter("bank_survey",preload("res://assets/models/environment/europe_bank_survey.png"))
		detail.set_shader_parameter("hay",preload("res://assets/models/environment/europe_haymeadow.jpg"))
		detail.set_shader_parameter("pasture",preload("res://assets/models/environment/meadow.jpg"))
		detail.set_shader_parameter("rock",preload("res://assets/models/environment/monsoon_bank.jpg"))
		detail.set_shader_parameter("soil_normal",preload("res://assets/models/environment/meadow_n.jpg"))
	if definition["id"]=="americas":
		detail.shader=preload("res://shaders/harbor_ground.gdshader")
		detail.set_shader_parameter("sand",preload("res://assets/models/environment/shore.jpg"))
		detail.set_shader_parameter("basalt",preload("res://assets/models/environment/harbor_basalt.jpg"))
		detail.set_shader_parameter("forest",preload("res://assets/models/environment/monsoon_forest_floor.jpg"))
		detail.set_shader_parameter("sand_normal",preload("res://assets/models/environment/shore_n.jpg"))
	mesh.surface_set_material(0,detail)
	terrain=MeshInstance3D.new()
	terrain.mesh=mesh
	terrain.name="SculptedTerrain"
	add_child(terrain)
	terrain_draws+=1

func plain_material(color: Color,roughness: float=.75,metallic: float=0) -> StandardMaterial3D:
	var mat:=StandardMaterial3D.new();mat.albedo_color=color;mat.roughness=roughness;mat.metallic=metallic;return mat
func block(at: Vector3,size: Vector3,color: Color) -> void:
	static_blocks.append([Transform3D(Basis().scaled(size),at),color.srgb_to_linear()])
func instance(id: String,at: Vector3,scale_value: float=1,rotation_y: float=0, lift: float=0) -> void:
	at.y = height_at(at.x,at.z) + lift
	var transform:=Transform3D(Basis(Vector3.UP,rotation_y).scaled(Vector3.ONE*scale_value),at)
	if static_ready:batch(id,[transform]);return
	static_models.get_or_add(id,[]).append(transform)
func flush_static() -> void:
	for id in static_models:batch(id,static_models[id])
	static_models.clear()
	static_ready=true
	if static_blocks.is_empty():return
	var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.use_colors=true
	var cube:=BoxMesh.new();cube.size=Vector3.ONE;mm.mesh=cube;mm.instance_count=static_blocks.size()
	for i in range(static_blocks.size()):mm.set_instance_transform(i,static_blocks[i][0]);mm.set_instance_color(i,static_blocks[i][1])
	var node:=MultiMeshInstance3D.new();node.name="BatchedTimberAndStone";node.multimesh=mm;node.material_override=FieldAssets.material();add_child(node)
	static_blocks.clear()
func batch(id: String,transforms: Array) -> MultiMeshInstance3D:
	var item:=MultiMeshInstance3D.new();var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=FieldAssets.mesh(id)
	if is_instance_valid(europe_valley) and id in ["europe_aqueduct_foot","europe_aqueduct_pier"]:
		europe_valley.weather_piers(self,mm,transforms)
	else:
		mm.instance_count=transforms.size()
	for i in range(transforms.size()):mm.set_instance_transform(i,transforms[i])
	item.multimesh=mm
	if is_instance_valid(monsoon_valley) and id in ["monsoon_bank_slab","monsoon_bank_boulder"]:
		item.material_override = monsoon_valley.bank_stone
	if is_instance_valid(europe_valley) and id in ["europe_stream_boulder","europe_stream_slab"]:
		item.material_override = europe_valley.creek_stone
	if western_pass and id in ["yumen_bridge_abutments","yumen_survey_cart","yumen_gallery_watch"]:item.layers=3
	if western_pass and id in ["yumen_gorge","yumen_upstream_ranges"]:
		var dressed:=mm.mesh.duplicate() as ArrayMesh
		for surface in dressed.get_surface_count():
			var stone:=dressed.surface_get_material(surface).duplicate() as StandardMaterial3D
			stone.uv1_triplanar=true
			stone.uv1_triplanar_sharpness=5.0
			stone.uv1_scale=Vector3.ONE*(.39 if id=="yumen_gorge" else .13)
			dressed.surface_set_material(surface,stone)
		mm.mesh=dressed
		if id=="yumen_upstream_ranges":
			item.layers=3
			item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if definition["id"] in ["monsoon","americas"]:item.layers=MonsoonValley.REFLECTION_LAYER
	add_child(item)
	return item

func create_water() -> void:
	var sea: bool = definition["id"] in ["americas","markets"]
	var waterline := -0.15 if sea else (-0.57 if western_pass else -0.30)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cols := 64 if sea else (18 if western_pass or definition["id"] == "monsoon" else 5)
	var zs := axis_positions(DEPTH*0.5,96 if western_pass else 48)
	var xs := axis_positions(WIDTH*0.5,64) if sea else PackedFloat32Array()
	if sea:
		var horizon:=460.0 if definition["id"]=="americas" else 200.0
		xs.insert(0,-horizon)
		xs.append(horizon)
		zs.insert(0,-horizon)
		zs.append(horizon)
		cols=xs.size()-1
	var rows := zs.size()-1
	for row in range(rows):
		for col in range(cols):
			for corner in [Vector2i(0,0),Vector2i(1,0),Vector2i(0,1),Vector2i(1,0),Vector2i(1,1),Vector2i(0,1)]:
				var z := zs[row+corner.y]
				var u := float(col+corner.x)/cols-0.5
				var x := xs[col+corner.x] if sea else river_x(z)+u*(YumenPass.wet_width(z)*2.8 if western_pass else ExpeditionLandscape.river_width(definition["id"],z)*3.3)
				var level := YumenPass.water_level(z) if western_pass else waterline
				var depth := clampf((level-height_at(x,z))/0.52,0.0,1.0)
				var fall:float=(YumenPass.water_level(z+.025)-YumenPass.water_level(z-.025))/.05 if western_pass else 0.
				st.set_normal(Vector3(0,1,-fall).normalized())
				st.set_color(Color(depth,0,0))
				st.add_vertex(Vector3(x,level,z))
	st.index()
	water_material=ShaderMaterial.new()
	water_material.shader=load("res://shaders/terrain_water.gdshader")
	water_material.set_shader_parameter("stream_bed",preload("res://assets/models/environment/gravel.jpg"))
	water_material.set_shader_parameter("western_stream",western_pass)
	if western_pass:
		water_material.set_shader_parameter("shoal",preload("res://assets/models/environment/yumen_shoal.png"))
		water_material.set_shader_parameter("ripple_texture",preload("res://assets/models/environment/yumen_current.jpg"))
	water_material.set_shader_parameter("sea_mix",1.0 if sea else 0.0)
	water=MeshInstance3D.new();water.name="MovingWater";water.mesh=st.commit()
	if definition["id"]=="steppe":
		water_material.shader=preload("res://shaders/steppe_ice.gdshader")
		water_material.set_shader_parameter("ice",preload("res://assets/models/environment/steppe_frozen_water.jpg"))
	if definition["id"]=="monsoon":
		water_material.shader=preload("res://shaders/monsoon_water.gdshader")
		water_material.set_shader_parameter("bed",preload("res://assets/models/environment/monsoon_bank.jpg"))
	if definition["id"]=="europe":
		water_material.shader=preload("res://shaders/europe_creek.gdshader")
		water_material.set_shader_parameter("water_survey",preload("res://assets/models/environment/europe_stream_survey.png"))
		water_material.set_shader_parameter("bed",preload("res://assets/models/environment/monsoon_bank.jpg"))
		water_material.set_shader_parameter("current",preload("res://assets/models/environment/europe_current.jpg"))
	if definition["id"]=="americas":
		water_material.shader=preload("res://shaders/harbor_water.gdshader")
		water_material.set_shader_parameter("wind_waves",preload("res://assets/models/environment/harbor_wind_waves.png"))
		water_material.set_shader_parameter("seabed",preload("res://assets/models/environment/harbor_seabed.png"))
		water_material.set_shader_parameter("shore_distance",preload("res://assets/models/environment/harbor_shore_distance.png"))
		water_material.set_shader_parameter("foam_cells",preload("res://assets/models/environment/harbor_foam_cells.png"))
		water_material.set_shader_parameter("sea_study",preload("res://assets/models/environment/harbor_ocean_study.jpg"))
	water.material_override=water_material;add_child(water)

func create_paths() -> void:
	var roads := SurfaceTool.new()
	roads.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sea: bool = definition["id"]=="americas"
	var earth := sand.lerp(Color("#bd9d79"),0.60)
	var tones := [earth.darkened(0.13),earth,earth.lightened(0.09),earth,earth.darkened(0.13)]
	for edge in definition["edges"]:
		if western_pass and edge in [["start","fork"],["fork","bridge"],["bridge","goal"]]:continue
		var a := node_position(edge[0]); var b := node_position(edge[1])
		var right := Vector3(b.z-a.z,0,a.x-b.x).normalized()
		var steps := maxi(12,ceili(a.distance_to(b)*4))
		for step in range(steps):
			var center := a.lerp(b,(step+0.5)/steps)
			if sea and step%3==0:continue
			if not sea and (over_bridge(center) or height_at(center.x,center.z)<-0.24):continue
			if is_instance_valid(upper_crossing) and upper_crossing.contains(center):continue
			for strip in range(1 if sea else 4):
				for corner in [Vector2i(0,0),Vector2i(1,0),Vector2i(0,1),Vector2i(1,0),Vector2i(1,1),Vector2i(0,1)]:
					var track: int = strip+corner.x
					var p := a.lerp(b,float(step+corner.y)/steps)
					var width := 0.72 + 0.12*relief_noise.get_noise_2d(p.x*2,p.z*2)
					p += right*((track-0.5)*0.065 if sea else (track-2)*0.5*width)
					p.y = -0.11 if sea else height_at(p.x,p.z)+0.035
					var tone: Color = Color("#83aba4") if sea else tones[track]
					roads.set_uv(Vector2(float(track)*.5-1.0,float(step+corner.y)/steps))
					roads.set_color(tone.lightened(0.22))
					roads.add_vertex(p)
	roads.generate_normals();roads.index()
	var item:=MeshInstance3D.new();item.mesh=roads.commit()
	var road_mat := FieldAssets.material().duplicate() as StandardMaterial3D
	if sea:
		sea_lanes=item
		item.material_override=road_mat
	else:
		var dust:=ShaderMaterial.new()
		dust.shader=preload("res://shaders/caravan_road.gdshader")
		dust.set_shader_parameter("trail_opacity",.26 if western_pass else .34)
		dust.set_shader_parameter("gravel",preload("res://assets/models/environment/gravel.jpg"))
		item.material_override=dust
	item.name="GroundedRoutes"
	item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(item)

func create_sites() -> void:
	for site in definition["nodes"]:
		var id: String=site["id"];var p:=node_position(id)
		if definition["id"] in ["markets","americas"]:
			create_marker(id,p)
			continue
		if definition["id"] in ["steppe","monsoon","europe"]:
			if id=="bridge":create_bridge(p)
			create_marker(id,p)
			continue
		match site["terrain"]:
			"bridge":create_bridge(p)
			"market":
				instance("oasis_stall" if arid else "tent",p+Vector3(1.1,0,-.8),.65,-.3)
				for i in range(8):instance("crate",p+Vector3(-.9+(i%2)*.45,0,-1.2+int(i/2)*.4),.65)
			"water":instance("frontier_well",p+(Vector3(4.8,0,2.7) if western_pass else Vector3(.9,0,.62)),.56 if western_pass else .96)
			"watch":
				var offset := Vector3(1.55,0,-2.0) if arid else Vector3(.5,0,-.6)
				var watch_model := "frontier_beacon"
				if not western_pass and definition["id"]!="steppe":instance(watch_model,p+offset,.66)
			"sick":
				instance("tent",p+Vector3(.8,0,-.6),.55)
				instance("frontier_well",p+Vector3(-.7,0,.2),.65)
			"device":
				var shelter := "oasis_stall" if arid else "frontier_beacon"
				instance(shelter,p+Vector3(1.1,0,-1.15),.67)
		if id=="start":
			if western_pass:p += Vector3(-3.7,0,4.3)
			instance("tent",p+Vector3(-1.4,0,-.7),.65)
			instance("banner",p+(Vector3(-3.0,0,1.6) if western_pass else Vector3(.6,0,-1)),.58 if western_pass else .85)
			for i in range(9):
				var stack := p+Vector3(-2.0+(i%3)*.34,0,0.62)
				instance("sack",stack,.8,0.0,int(i/3)*.18)
		elif id=="goal" and not western_pass:
			instance("river_lodge",p+Vector3(.90,0,-.9),.80,-.42)
			instance("banner",p+Vector3(-.95,0,-.25),.85)
		create_marker(id,p)

func create_marker(id: String,p: Vector3) -> void:
	var marker:=MeshInstance3D.new();var torus:=TorusMesh.new();torus.inner_radius=.29;torus.outer_radius=.33;torus.rings=20;torus.ring_segments=6;marker.mesh=torus;marker.position=p+Vector3(0,.08,0)
	marker.material_override=plain_material(Color("#d5bf7c"),.4,.35);add_child(marker);markers[id]=marker

func create_bridge(p: Vector3) -> void:
	var bearing := Basis(Vector3.UP,YumenPass.BRIDGE_ANGLE) if western_pass else Basis()
	var half_span:=YumenPass.BRIDGE_HALF_LENGTH if western_pass else ExpeditionLandscape.bridge_half_span(definition["id"])
	var frame:=bearing if western_pass else bearing*Basis.from_scale(Vector3(half_span/1.45,1,1))
	var trestle := Transform3D(frame,Vector3(p.x,0,p.z))
	var trestle_id:="yumen_bridge_abutments" if western_pass else "pass_trestle"
	if definition["id"]=="monsoon":trestle_id="monsoon_crossing_trestle"
	if definition["id"]=="europe":trestle_id="europe_city_trestle"
	static_models.get_or_add(trestle_id,[]).append(trestle)
	if western_pass:
		bridge_splice=MeshInstance3D.new()
		bridge_splice.mesh=FieldAssets.mesh("yumen_bridge_splice")
		bridge_splice.layers=3
		bridge_splice.transform=trestle
		add_child(bridge_splice)
		broken_rails=MeshInstance3D.new()
		broken_rails.mesh=FieldAssets.mesh("yumen_bridge_break")
		broken_rails.layers=3
		broken_rails.transform=trestle
		add_child(broken_rails)
	var mm:=MultiMesh.new()
	mm.transform_format=MultiMesh.TRANSFORM_3D
	if western_pass:
		mm.mesh=FieldAssets.mesh("yumen_deck_board")
		mm.use_colors=true
	else:
		var plank:=BoxMesh.new()
		plank.size=Vector3(.165,.065,.98)
		mm.mesh=plank
	mm.instance_count=36 if western_pass else roundi(half_span*2/.176)
	bridge_planks=MultiMeshInstance3D.new()
	bridge_planks.name="RepairableBridgeDeck"
	bridge_planks.multimesh=mm
	if western_pass:bridge_planks.layers=3
	if not western_pass:
		bridge_planks.material_override=plain_material(Color("#8c7b69"))
		bridge_planks.material_override.albedo_texture=preload("res://assets/models/surfaces/timber.jpg")
	add_child(bridge_planks)
	if definition["id"]=="monsoon":bridge_planks.layers=MonsoonValley.REFLECTION_LAYER
	refresh_bridge()

func refresh_bridge() -> void:
	if not is_instance_valid(bridge_planks):return
	var p:=node_position("bridge")
	if is_instance_valid(bridge_splice):
		bridge_splice.visible=visible_preparations.has("bridge")
		broken_rails.visible=not bridge_splice.visible
	var count:=bridge_planks.multimesh.instance_count
	var bearing:=Basis(Vector3.UP,YumenPass.BRIDGE_ANGLE) if western_pass else Basis()
	for i in range(count):
		var damaged_span:=i>=12 and i<=15 if western_pass else i>=int(count*.32) and i<=int(count*.67)
		var missing: bool=definition["id"]!="steppe" and not visible_preparations.has("bridge") and damaged_span
		var basis:=bearing.scaled(Vector3.ONE*.01) if missing else bearing
		var offset:=bearing*Vector3((i-(count-1)*.5)*.176,0,0)
		var at:=Vector3(p.x,.38,p.z)+offset
		if western_pass:
			at.y=YumenPass.deck_height(at,p)
			basis=basis*Basis(Vector3.BACK,atan(.042))
			var grain:=.91+.075*sin(i*19.1)
			bridge_planks.multimesh.set_instance_color(i,Color(.99,.87,.68) if damaged_span else Color(grain,grain,grain))
		bridge_planks.multimesh.set_instance_transform(i,Transform3D(basis,at))

func preparation_finished(id: String) -> void:
	visible_preparations[id]=true;refresh_bridge()
	if is_instance_valid(harbor):
		harbor.mark_channel(id,node_position(id))
		return
	if id!="bridge":
		instance("banner",node_position(id)+Vector3(-.7,0,.25),.65)

func set_scenic_view(enabled: bool) -> void:
	scenic_view=enabled
	follow_convoy=false
	for marker: MeshInstance3D in markers.values():marker.visible=not enabled
	if is_instance_valid(actors):actors.selection_ring.visible=not enabled
	if is_instance_valid(route_overlay):route_overlay.visible=not enabled
	if is_instance_valid(sea_lanes):sea_lanes.visible=not enabled
	pitch_adjustment=0.0
	if not enabled:
		camera_target=Vector3.ZERO
		zoom=OVERVIEW_SIZE
		orbit_angle=-0.24
	else:
		var eye:=Vector3(-1.8,1.45,9.1)
		var aim:=Vector3(1.4,2.0,-2.5)
		match definition["id"]:
			"west":eye=YumenPass.EYE;aim=YumenPass.AIM
			"steppe":eye=SteppeCamp.EYE;aim=SteppeCamp.AIM
			"markets":
				eye=Caravanserai.EYE
				aim=Caravanserai.AIM
				at_guild_quay=false
				market.begin_visit(time)
			"monsoon":eye=MonsoonValley.EYE;aim=MonsoonValley.AIM
			"europe":
				eye=EuropeValley.EYE
				aim=EuropeValley.AIM
				europe_valley.view_index=0
				europe_valley.at_footing=false
			"americas":
				eye=HarborCoast.EYE
				aim=HarborCoast.AIM
				harbor.view_index=0
				harbor.at_reef=false
		set_scenic_camera(eye,aim)
		return
	update_camera()

func set_scenic_camera(eye: Vector3,aim: Vector3) -> void:
	camera_target=aim
	var offset:=eye-aim
	orbit_angle=atan2(offset.x,offset.z)
	pitch_adjustment=asin(offset.y/offset.length())
	zoom=offset.length()*2.0*tan(deg_to_rad(scenic_fov()*0.5))
	update_camera()

func scenic_fov() -> float:
	if definition["id"]=="americas":return HarborCoast.FOV
	if definition["id"]=="europe":return EuropeValley.FOV
	if definition["id"]=="monsoon":return MonsoonValley.FOV
	if western_pass:return YumenPass.FOV
	if definition["id"]=="steppe":return SteppeCamp.FOV
	if definition["id"]=="markets":return Caravanserai.FOV
	return 46.0

func update_camera() -> void:
	if not is_instance_valid(camera):return
	camera.size=zoom
	camera.fov=scenic_fov() if scenic_view else 43.0
	var pitch:=lerpf(0.10,0.32,smoothstep(1.35,CONVOY_SIZE,zoom)) if follow_convoy else 0.54
	pitch=clampf(pitch+pitch_adjustment,0.08,1.04)
	if scenic_view:pitch=clampf(pitch_adjustment,-.85 if is_instance_valid(europe_valley) else -.10,.85)
	var center:=camera_target if scenic_view else camera_target+Vector3.UP*(0.30 if follow_convoy else 0.95)
	var distance:=zoom*0.5/tan(deg_to_rad(camera.fov*0.5))
	var direction:=Vector3(sin(orbit_angle)*cos(pitch),sin(pitch),cos(orbit_angle)*cos(pitch))
	camera.position=center+direction*distance
	camera.position.y=maxf(camera.position.y,height_at(camera.position.x,camera.position.z)+0.30)
	if scenic_view:
		for obstacle in camera_obstacles:
			var obstruction := obstacle.intersect_segment(center,camera.position)
			if not obstruction.is_empty():
				camera.position=obstruction["position"]-direction*0.25
	if scenic_view and is_instance_valid(europe_valley):camera.position=europe_valley.clear_camera(camera.position,center)
	if scenic_view and is_instance_valid(monsoon_valley):camera.position=monsoon_valley.clear_camera(self,camera.position,center)
	camera.look_at(center,Vector3.UP)
	if is_instance_valid(monsoon_valley):monsoon_valley.update_reflection(camera,scenic_view)
	if is_instance_valid(harbor):harbor.reflect_from(camera,scenic_view)
	if western_pass and is_instance_valid(water_material):
		if scenic_view:reflect_stream(camera,YumenPass.water_level(YumenPass.CHUTE_HEAD))
		else:water_material.set_shader_parameter("reflect_bridge",false)

func reflect_stream(lens:Camera3D,level:float) -> void:
	if not is_instance_valid(stream_mirror):
		stream_mirror=SubViewport.new()
		stream_mirror.world_3d=get_world_3d()
		add_child(stream_mirror)
		stream_mirror_camera=Camera3D.new()
		stream_mirror_camera.cull_mask=2
		stream_mirror.add_child(stream_mirror_camera)
		stream_mirror_camera.current=true
		water_material.set_shader_parameter("bridge_mirror",stream_mirror.get_texture())
	water_material.set_shader_parameter("reflect_bridge",true)
	water_material.set_shader_parameter("mirror_eye",lens.global_position)
	water_material.set_shader_parameter("reflection_level",level)
	TidalReflection.render(stream_mirror,stream_mirror_camera,lens,level,.38,512)
	stream_capture_time=time

func _exit_tree() -> void:
	if is_instance_valid(stream_mirror):
		water_material.set_shader_parameter("bridge_mirror",null)

func pick_unit(point: Vector2) -> String:
	# Select the model the player can see, including every wagon in the column.
	var nearest:="";var distance:=clampf(get_viewport().size.y/camera.size*.7,16,34)
	for i in range(actors.wagon_bodies.multimesh.visible_instance_count):
		var model: Transform3D=actors.wagon_bodies.multimesh.get_instance_transform(i)
		var screen:=camera.unproject_position(model*Vector3(0,.7,0))
		var value:=screen.distance_to(point)
		if value<distance:nearest="convoy";distance=value
	for id in actors.crews:
		var root_node: Node3D=actors.crews[id]["root"]
		for i in range(3):
			var screen:=camera.unproject_position(root_node.to_global(Vector3((i%3-1)*.58,.8,0)))
			var value:=screen.distance_to(point)
			if value<distance:nearest=id;distance=value
	if not nearest.is_empty():return nearest
	var from:=camera.project_ray_origin(point);var to:=from+camera.project_ray_normal(point)*80
	var query:=PhysicsRayQueryParameters3D.create(from,to,4);query.collide_with_areas=true;query.collide_with_bodies=false
	var hit:=get_world_3d().direct_space_state.intersect_ray(query)
	return str(hit["collider"].get_meta("unit","")) if not hit.is_empty() else ""

func pick_node(point: Vector2) -> String:
	var closest:="";var distance:=80.0
	for id in markers:
		var screen:=camera.unproject_position(node_position(id)+Vector3(0,.18,0))
		var value: float=screen.distance_to(point)
		if value<distance:closest=id;distance=value
	return closest

func apply(value: Dictionary,kind: String,target: String,unit: String) -> void:
	state=value.duplicate(true);actors.apply(value,kind,target,unit)
	if kind!="prepare":
		visible_preparations=value.get("prepared",{}).duplicate(true);refresh_bridge()
	update_routes()

func set_selected(unit: String,node_id: String) -> void:
	actors.selected=unit;selected_node=node_id
	for id in markers:markers[id].scale=Vector3.ONE*(1.35 if id==node_id else 1)
	update_routes()

func update_routes() -> void:
	if not is_instance_valid(actors):return
	if is_instance_valid(route_overlay):route_overlay.queue_free()
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES);var vertices:=0
	var adjacent: Array=[]
	for edge in definition["edges"]:
		if edge[0]==state["node"]:adjacent.append(edge[1])
		elif edge[1]==state["node"]:adjacent.append(edge[0])
	for edge in definition["edges"]:
		var trail: Array=state["trail"];var walked:=false
		for i in range(1,trail.size()):
			if [trail[i-1],trail[i]]==edge or [trail[i],trail[i-1]]==edge:walked=true
		var chosen: bool=state["node"] in edge and selected_node in edge and selected_node in adjacent
		if not chosen and not walked:continue
		var color:=Color("#e1bf79") if chosen else Color("#709c8e")
		var a:=node_position(edge[0]);var b:=node_position(edge[1]);var right:=Vector3(b.z-a.z,0,a.x-b.x).normalized()*.055
		for step in range(30):
			if chosen and step%3==0:continue
			var points: Array[Vector3]=[a.lerp(b,step/30.0)-right,a.lerp(b,step/30.0)+right,a.lerp(b,(step+1)/30.0)-right,a.lerp(b,(step+1)/30.0)+right]
			for index in [0,1,2,1,3,2]:
				var p: Vector3=points[index];p.y=surface_height(p.x,p.z)+.07;st.set_color(color.srgb_to_linear());st.add_vertex(p);vertices+=1
	if vertices==0:return
	st.generate_normals();route_overlay=MeshInstance3D.new();route_overlay.mesh=st.commit()
	var mat:=FieldAssets.material().duplicate() as StandardMaterial3D;mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	route_overlay.material_override=mat;route_overlay.visible=not scenic_view;add_child(route_overlay)

func animate_wind(clock: float) -> void:
	if is_instance_valid(smoke_material):smoke_material.set_shader_parameter("drift_time",clock)
	if is_instance_valid(gate_standard):gate_standard.set_shader_parameter("wind_time",clock)

func _process(delta: float) -> void:
	if not paused and not reduced_motion:
		time+=delta
		if is_instance_valid(harbor):harbor.step_tide(time)
		if is_instance_valid(steppe_camp):steppe_camp.fire_material.set_shader_parameter("fire_time",time)
		if is_instance_valid(guild_lifters):
			guild_lifters.set_blend_shape_value(0, smoothstep(-.73, .74, sin(time * .80 - 1.1)))
	if is_instance_valid(market):market.animate(self,time)
	if is_instance_valid(water_material):water_material.set_shader_parameter("field_time",time)
	animate_wind(time)
	if is_instance_valid(actors):
		actors.animate(delta,paused)
		if western_pass and scenic_view and actors.moving() and time-stream_capture_time>.17:
			reflect_stream(camera,YumenPass.water_level(YumenPass.CHUTE_HEAD))
		if is_instance_valid(harbor):harbor.berth_convoy(actors)
	if follow_convoy and is_instance_valid(actors) and not paused:
		var tail := actors.point_behind(LogisticsActors.CART_SPACING*actors.field_scale).origin
		var focus := actors.convoy.position.lerp(tail,0.55) + Vector3.UP*0.45
		if actors.crews.has(actors.selected):
			var group: Dictionary = actors.crews[actors.selected]
			var bodies: MultiMeshInstance3D = group["bodies"]
			var center := bodies.multimesh.get_instance_transform(1)
			focus = bodies.to_global(center * Vector3(0,1.12,0)) - Vector3.UP*0.3
		camera_target=camera_target.lerp(focus,minf(1,delta*4));update_camera()
