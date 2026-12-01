class_name GrainStoreView
extends FieldInvestigationView
## A persistent 3D investigation room. Hotspots follow the artefacts under the camera.
const EYE := Vector3(0,1.48,3.10)
const FOCUS := Vector3(0,.762,.12)
const LAMP := Vector3(-.049,1.655,-2.45)
const POINTS := {"grain":Vector3(.83,1.39,.40),"receipt":Vector3(.145,.79,.226),"sacks":Vector3(-2.16,.64,-1.79)}
var witness: Node3D
var light: OmniLight3D
var left_arm: Node3D
var right_arm: Node3D
var elapsed:=0.0

func build_scene() -> void:
	var room:=MeshInstance3D.new()
	room.name="GrainStore"
	room.mesh=FieldAssets.mesh("front_grain_store")
	view_3d.add_child(room)
	witness=(preload("res://assets/models/meng_yi_granary.glb") as PackedScene).instantiate()
	witness.name="MengYi"
	witness.position=Vector3(.83,0,.40)
	witness.rotation.y=-.12
	witness.scale=Vector3.ONE*.975
	view_3d.add_child(witness)
	left_arm=witness.get_node("DeskArm")
	right_arm=witness.get_node("RightArm")
	var head:=witness.get_node("Head") as Node3D
	head.rotation=Vector3(.15,-.21,.015)
	build_lights()
	camera=Camera3D.new()
	camera.fov=42
	camera.near=.045
	camera.far=21
	view_3d.add_child(camera)
	camera.current=true
	var receipt: Vector3=POINTS.receipt
	proof_views={"receipt":[receipt+Vector3(.11,.70,.39),receipt,43.]}

func build_lights() -> void:
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("#35291e")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#adb4bf")
	env.ambient_light_energy=.32
	env.ambient_light_sky_contribution=0
	env.reflected_light_source=Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	view_3d.add_child(world)
	var window:=SpotLight3D.new()
	window.position=Vector3(-1.65,2.32,1.47)
	window.light_color=Color("#ffe9d4")
	window.light_energy=1.78
	window.spot_range=8.0
	window.spot_angle=56
	window.spot_attenuation=.62
	window.shadow_enabled=true
	window.shadow_bias=.018
	view_3d.add_child(window)
	window.look_at(Vector3(.28,.71,.25),Vector3.UP)
	light=OmniLight3D.new()
	light.position=LAMP+Vector3.UP*.08
	light.light_color=Color("#ffa45f")
	light.omni_range=4.4
	light.light_energy=.91
	light.shadow_enabled=true
	view_3d.add_child(light)
	var flame:=MeshInstance3D.new()
	var bulb:=SphereMesh.new()
	bulb.radius=.031
	bulb.height=.113
	flame.mesh=bulb
	var fire:=StandardMaterial3D.new()
	fire.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	fire.albedo_color=Color("#fff0bb")
	flame.material_override=fire
	flame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	flame.position=LAMP
	view_3d.add_child(flame)

func show_sacks(parent: Control,rect: Rect2) -> void:
	still_view(parent,rect,Vector3(-1.35,1.24,-.22),Vector3(-2.39,.56,-1.63),36)

func aim() -> void:
	camera.position=FOCUS+(EYE-FOCUS).rotated(Vector3.UP,yaw)
	camera.look_at(FOCUS,Vector3.UP)
	project_points()

func point_at(id: String) -> Vector3:
	return POINTS[id]

func animate_scene(delta: float,speaking: bool) -> void:
	elapsed+=delta
	light.light_energy=.91+.024*sin(elapsed*4.4)+.018*cos(elapsed*3.7)
	left_arm.rotation.z=(.014 if speaking else .002)*sin(elapsed*(2.4 if speaking else .8))
	right_arm.rotation.x=.006*sin(elapsed*.83)
