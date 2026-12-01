class_name YumenPass
extends RefCounted
## Metre-space survey of the western pass. The reference camera looks down the valley.
const EYE := Vector3(-0.8, 2.58, 20.15)
const AIM := Vector3(-0.8, 0.9876, 1.95)
const FOV := 42.0
const BRIDGE_ANGLE := 0.32
const BRIDGE_HALF_LENGTH := 3.2
const BRIDGE_HALF_WIDTH := 0.85
const WAGON_TRACK := 0.944
const CART := Vector2(4.20,2.53)
const CART_BEARING := .19
const TRADER := Vector2(-4.84,6.57)
# Limits of the short bedrock chute between the deep trestle pool and the upper ford.
const CHUTE_FOOT := 2.75
const CHUTE_HEAD := 6.25
# Centre station, longitudinal spread and lateral shift of the upper bend, in metres.
const UPPER_BEND := Vector3(7.9, 3.1, .79)
const RIVER_STATIONS := [-85, -29, -11, -0.5303, 1.7682, 3.1237, 4.5112, 5.6009, 6.6314, 7.6661, 8.3763, 9.2262, 9.918, 10.6109, 11.3237, 12.0591, 12.6846, 13.2448, 14.1195, 25, 80]
const RIVER_CENTRE := [-9, -6.2, -2.5, 0.2295, 0.7112, 0.9115, 1.292, 1.5227, 1.4254, 1.2754, 1.6478, 2.1295, 2.6949, 3.2985, 3.8046, 4.3156, 4.9919, 5.5071, 6.2962, 7.25, 8.6]
const WET_WIDTH := [1.2, 1.04, 0.95, 1.2521, 1.3625, 1.252, 1.1833, 0.9251, 1.3462, 1.8721, 1.6639, 1.7696, 1.6812, 1.6876, 1.7524, 1.7941, 1.8964, 1.8735, 1.6872, 1.81, 2.0]
const SITES := {
	"start":Vector2(-5.0,5.5), "fork":Vector2(-3.35,2.98), "bridge":Vector2(0,1.84),
	"ridge":Vector2(-7.85,-10.42), "market":Vector2(8.6,-8.0), "water":Vector2(7.8,3.9),
	"watch":Vector2(5.9,-2.3), "goal":Vector2(9.42,-3.17)
}

static func profile(z: float, values: Array) -> float:
	var index := clampi(RIVER_STATIONS.bsearch(z),1,RIVER_STATIONS.size()-1)
	var fraction := clampf(inverse_lerp(RIVER_STATIONS[index-1], RIVER_STATIONS[index], z),0,1)
	return lerpf(values[index-1], values[index], fraction)

static func river(z: float) -> float:
	return profile(z, RIVER_CENTRE)-.46*exp(-pow((z-2.0)/3.7,2))-UPPER_BEND.z*exp(-pow((z-UPPER_BEND.x)/UPPER_BEND.y,2))

static func wet_width(z: float) -> float:
	return profile(z,WET_WIDTH)*(1.0+.48*exp(-pow((z-1.25)/4.7,2)))

static func gorge_depth(z: float) -> float:
	var run:=inverse_lerp(CHUTE_FOOT,CHUTE_HEAD,z)
	return 1.43*(1.-.46*smoothstep(.02,.47,run)-.54*smoothstep(.53,.99,run))

static func water_level(z: float) -> float:
	return -.57-maxf(0,1.4-z)*.028-gorge_depth(z)

static func surface_at(site: Vector2) -> Vector3:
	return Vector3(site.x,height(site.x,site.y),site.y)

static func survey_cart_pose() -> Transform3D:
	var heading := Basis(Vector3.UP,CART_BEARING)
	var axle := surface_at(CART)+heading.x*.033
	var left := axle-heading.z*WAGON_TRACK*.5
	var right := axle+heading.z*WAGON_TRACK*.5
	left.y=height(left.x,left.z)
	right.y=height(right.x,right.z)
	var across := (right-left).normalized()
	var normal := across.cross(heading.x).normalized()
	var basis := Basis(normal.cross(across),normal,across)
	return Transform3D(basis,(left+right)*.5-basis*Vector3(.033,-.012,0))

static func cart_point(local: Vector3) -> Vector3:
	return survey_cart_pose()*local

static func height(x: float, z: float) -> float:
	var channel := river(z)
	var width := wet_width(z)
	var ripples := sin(x*2.7+0.34*sin(z))*cos(z*1.8)*0.036 + sin(x*0.65+z*0.39)*0.089
	var bank := 0.21 + 0.34*exp(-pow((x+4)/3.8,2)-pow((z-4)/6,2)) + ripples
	if x > channel: bank = 0.63 + 0.032*x - 0.030*z + ripples
	var distance := absf(x-channel)/width
	var bed := -0.57-0.35*maxf(0,1.0-pow(distance,1.7))
	if distance>=1.0: bed=lerpf(-0.57,bank,smoothstep(1.0,1.91,distance))
	var fall := maxf(0,1.4-z)*lerpf(.028,.29*exp(-pow((x+4)/10.5,2)),smoothstep(.90,1.80,distance))
	var shoulder := 4.6*exp(-pow((x+10.7)/2.6,2)-pow((z+7.2)/4,2))
	var saddle := 0.72*exp(-pow((x+7.85)/1.85,2)-pow((z+10.42)/3.1,2))
	var highland:=.84*exp(-pow((x+2.5+.60*(z-3))/2.1,2))*smoothstep(3,9,z)*(1.0-smoothstep(11,15,z))
	var natural := bed-fall+shoulder+saddle+highland-gorge_depth(z)*(1.0-smoothstep(.77,1.61,distance))
	# The stone-backed approach carries both wheel tracks across the eastern sill.
	var local := Vector3(x,0,z-SITES.bridge.y).rotated(Vector3.UP,-BRIDGE_ANGLE)
	var fill := smoothstep(2.85,3.16,local.x)*(1.-smoothstep(3.38,4.55,local.x))*(1.-smoothstep(.86,1.27,absf(local.z)))
	return lerpf(natural,.38+.042*local.x,fill)

static func deck_height(point: Vector3, centre: Vector3) -> float:
	return 0.38+0.042*(point-centre).rotated(Vector3.UP,-BRIDGE_ANGLE).x

static func guide_wagon(heading: Transform3D, center: Vector3) -> Transform3D:
	var cross_axis := Vector3.RIGHT.rotated(Vector3.UP,BRIDGE_ANGLE)
	var relative := (heading.origin-center).rotated(Vector3.UP,-BRIDGE_ANGLE)
	var forward := -heading.basis.z.normalized()
	var bearing := forward.dot(cross_axis)
	if absf(relative.z)>1.12 or absf(relative.x)>4.25 or absf(bearing)<.75:return heading
	var on_deck := 1.0-smoothstep(2.60,4.25,absf(relative.x))
	relative.z*=1.0-on_deck
	heading.origin=center+relative.rotated(Vector3.UP,BRIDGE_ANGLE)
	var aligned := forward.slerp(cross_axis*signf(bearing),on_deck)
	heading.basis=Basis(Vector3.UP,atan2(-aligned.x,-aligned.z)).scaled(heading.basis.get_scale())
	return heading

static func add_landscape(board: TerrainBoard) -> void:
	for model in ["yumen_canyon", "yumen_fort"]:
		var landmark := MeshInstance3D.new()
		landmark.name=model
		landmark.layers=3
		landmark.mesh=FieldAssets.mesh(model)
		for surface in range(landmark.mesh.get_surface_count()):
			var base := landmark.mesh.surface_get_material(surface) as StandardMaterial3D
			if base == null:continue
			if base.resource_name == "Gate standard":
				board.gate_standard = ShaderMaterial.new()
				board.gate_standard.shader = preload("res://shaders/yumen_gate_standard.gdshader")
				board.gate_standard.set_shader_parameter("cloth",base.albedo_texture)
				landmark.set_surface_override_material(surface,board.gate_standard)
				continue
			var distant_range := base.resource_name.begins_with("Valley horizon")
			if not distant_range and not base.resource_name.begins_with("pass_") and base.resource_name not in ["Sandstone","Mesa haze"]:continue
			var surveyed := ShaderMaterial.new()
			surveyed.shader=preload("res://shaders/yumen_survey.gdshader")
			surveyed.set_shader_parameter("surface_color",base.albedo_texture)
			surveyed.set_shader_parameter("strata",preload("res://assets/models/environment/yumen_sandstone.jpg"))
			if distant_range:
				surveyed.set_shader_parameter("distant_range",true)
				surveyed.set_shader_parameter("distance_stone",preload("res://assets/models/environment/yumen_distant_rock.jpg"))
			elif base.resource_name in ["Sandstone","Mesa haze"]:
				surveyed.set_shader_parameter("hazy",base.resource_name=="Mesa haze")
				if base.resource_name=="Mesa haze":surveyed.set_shader_parameter("distance_stone",preload("res://assets/models/environment/yumen_distant_rock.jpg"))
				surveyed.set_shader_parameter("solid_stone",true)
			else:
				surveyed.set_shader_parameter("rugged",base.resource_name in ["pass_left_face","pass_right_spur","pass_curtain_base","pass_foreledge","pass_roadstone"])
			landmark.set_surface_override_material(surface,surveyed)
		board.add_child(landmark)
		board.camera_obstacles.append(landmark.mesh.generate_triangle_mesh())
	for model in ["yumen_gorge","yumen_overlook","yumen_merchant_track","yumen_gallery_watch","yumen_upstream_ranges"]:
		board.static_models.get_or_add(model,[]).append(Transform3D.IDENTITY)
	board.static_models.get_or_add("yumen_survey_cart",[]).append(survey_cart_pose())
	board.instance("caravan_camel",surface_at(TRADER),.35,2.63)
	board.instance("caravan_camel",surface_at(TRADER+Vector2(-.95,1.41)),.32,2.51)
	var beacon := Vector3(6.81,9.84,-24.25)
	board.instance("frontier_beacon",beacon,0.64,0.18,beacon.y-height(beacon.x,beacon.z))
	var smoke := MeshInstance3D.new()
	var plume := QuadMesh.new()
	plume.size=Vector2(4.8,4.3)
	smoke.mesh=plume
	smoke.position=beacon+Vector3(1.78,4.14,0)
	smoke.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	board.smoke_material=ShaderMaterial.new()
	board.smoke_material.shader=preload("res://shaders/yumen_beacon_smoke.gdshader")
	smoke.material_override=board.smoke_material
	board.add_child(smoke)
	var scatter := RandomNumberGenerator.new()
	scatter.seed=53610
	# Vegetation follows the high-water line. Pebble bars remain low enough to flood.
	for i in range(430):
		var z := scatter.randf_range(-6,17)
		var bank := -1 if i%2==0 else 1
		var width := wet_width(z)
		var x := river(z)+bank*width*scatter.randf_range(0.84,2.02)
		var at := Vector3(x,0,z)
		if board.over_bridge(at):continue
		if gorge_depth(z)>.42 and absf(x-river(z))/width<1.86:continue
		var small_stone := height(x,z)<-0.04 or i%5==0
		var scale_value := scatter.randf_range(.075,.35) if small_stone else scatter.randf_range(.10,.37)
		var model := "yumen_cobble" if small_stone else ("yumen_bunchgrass" if i%11==0 else "pass_reeds")
		board.instance(model,at,scale_value,scatter.randf()*TAU,-0.018)

	for i in 110:
		var z := scatter.randf_range(-11.0,16.0)
		var x := scatter.randf_range(8.5,15.5) if i%2==0 else scatter.randf_range(-15.0,-9.4)
		var model := "yumen_bunchgrass" if i%4==0 else "yumen_cobble"
		board.instance(model,Vector3(x,0,z),scatter.randf_range(.15,.61),scatter.randf()*TAU,-.035)

	# Taller wind-bent grasses grow in patches beyond the travelled wheel tracks.
	for tuft: Vector3 in [Vector3(-6.65,0,9.1),Vector3(-6.38,0,9.43),Vector3(-6.72,0,9.52),
			Vector3(-7.02,0,8.95),Vector3(-7.0,0,8.65),Vector3(2.7,0,12.8),Vector3(2.98,0,12.75),
			Vector3(-.94,0,10.44),Vector3(-.86,0,10.50),Vector3(3.55,0,8.96),Vector3(3.48,0,8.83)]:
		if height(tuft.x,tuft.z) < -0.34:continue
		board.instance("yumen_bunchgrass",tuft,scatter.randf_range(.52,.91),scatter.randf()*TAU)
	# Dry tufts occupy the shelves above the near bank, clear of the cart lane.
	for tuft: Vector4 in [Vector4(3.47,0,-2.63,.64),Vector4(3.22,0,-2.76,.44),
			Vector4(2.05,0,-2.04,.41),Vector4(2.47,0,-1.72,.38),Vector4(3.59,0,-1.79,.43),
			Vector4(2.51,0,-3.66,.55),Vector4(3.44,0,-3.65,.37),Vector4(-2.68,0,-3.35,.58)]:
		var position:=Vector3(tuft.x,0,tuft.z)
		var bearing:=fposmod(tuft.x*1.79+tuft.z*.86,TAU)
		board.instance("yumen_bunchgrass",position,tuft.w,bearing,.006)
	# Exposed stones at the ford sit partly below the water or soil to which they belong.
	for stone: Vector4 in [Vector4(.149,.129,12.76,.684),Vector4(1.927,.231,14.224,.348),
			Vector4(.903,.164,13.074,.125),Vector4(1.119,.183,13.379,.157),Vector4(2.15,.266,14.474,.145),
			Vector4(-.296,.153,10.635,.365),Vector4(.85,-.57,6.462,.284),Vector4(1.62,-.57,6.299,.227),
			Vector4(2.015,-.57,7.094,.243),Vector4(.733,-.57,4.61,.203)]:
		var scale_rock:=Vector3(stone.w,stone.w*1.54,stone.w*.83)
		var basis:=Basis(Vector3.UP,scatter.randf_range(-.42,.42))*Basis.from_scale(scale_rock)
		var relative:=absf(stone.x-river(stone.z))/wet_width(stone.z)
		var origin:=Vector3(stone.x,stone.y-.022-gorge_depth(stone.z)*(1.0-smoothstep(.77,1.61,relative)),stone.z)
		board.static_models.get_or_add("yumen_cobble",[]).append(Transform3D(basis,origin))
