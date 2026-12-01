class_name DazeAssembly
extends Node3D
## The witnesses across the muddy lane and the envoy they are addressing.
const ENVOY := Vector3(-.987,.014,5.52)
const CROWD := [
	[Vector3(-4.40,0,3.91),"porter",true,1.03,1.06],
	[Vector3(-3.21,0,3.82),"miller",true,1.05,.85],
	[Vector3(-5.46,0,3.23),"miller",false,.96,1.09],
	[Vector3(-5.76,0,2.59),"porter",true,.95,.99],
	[Vector3(-4.15,0,2.09),"miller",false,.94,.49],
	[Vector3(-1.97,0,2.34),"porter",true,.91,.32],
	[Vector3(-6.16,0,2.64),"porter",false,.98,1.16],
	[Vector3(-4.49,0,1.63),"miller",false,1.04,.86],
	[Vector3(-3.12,0,.94),"porter",true,.89,.59],
	[Vector3(-2.52,0,.97),"miller",false,.94,.25],
	[Vector3(-3.73,0,.72),"porter",false,.90,.72],
]
# The lean and wrist angle belong to a gesture, not to the torch animation.
const ARM_REST := [Vector3(-.09,.06,-.24),Vector3(.10,-.04,.19),Vector3(.25,.09,-.34),
	Vector3(-.16,.14,.48),Vector3(-.22,-.21,.27),Vector3(.35,-.05,-.54),
	Vector3(.14,.19,-.27),Vector3(-.17,-.03,.25),Vector3(.20,.13,.29),
	Vector3(.12,-.09,-.19),Vector3(-.10,.24,.27)]
const VILLAGE_HEADS := ["porter","miller","reedcutter","weaver","reedcutter","weaver",
	"porter","miller","porter","weaver","miller"]
var envoy: MeshInstance3D
var dome:=MeshInstance3D.new()
var heads: Array[MeshInstance3D]=[]
var shoulders: Array[Node3D]=[]
var fires: Array[OmniLight3D]=[]
var torch_material:=ShaderMaterial.new()
var smoke:=ShaderMaterial.new()
var image_material:=ShaderMaterial.new()
var dome_material:=ShaderMaterial.new()
var resolved:=false
var mood:=0.

func piece(id: String,parent: Node3D,at: Vector3) -> MeshInstance3D:
	var mesh_node:=MeshInstance3D.new()
	mesh_node.mesh=FieldAssets.mesh(id)
	mesh_node.position=at
	parent.add_child(mesh_node)
	return mesh_node

# The head, shoulder and wick are above the bent pelvis in the authored stance.
func upper_socket(point: Vector3,broad: bool) -> Vector3:
	var pelvis:=Vector3.UP*.90
	var crouch:=.14 if broad else .115
	return pelvis-Vector3.UP*crouch+(point-pelvis).rotated(Vector3.RIGHT,.255 if broad else .34)

func _ready() -> void:
	piece("daze_elm_bank",self,Vector3.ZERO)
	piece("daze_lane_edges",self,Vector3.ZERO)
	smoke.shader=preload("res://shaders/daze_flare.gdshader")
	smoke.set_shader_parameter("vapor",preload("res://assets/models/environment/penglai_fog.jpg"))
	torch_material.shader=preload("res://shaders/penglai_brazier.gdshader")
	torch_material.set_shader_parameter("wick_lift",.183)
	torch_material.set_shader_parameter("turbulence",preload("res://assets/models/environment/penglai_fog.jpg"))
	image_material.shader=preload("res://shaders/daze_envoy.gdshader")
	dome_material.shader=preload("res://shaders/daze_gold_dome.gdshader")
	dome_material.set_shader_parameter("cloud",preload("res://assets/models/environment/penglai_fog.jpg"))
	for i in CROWD.size():
		var entry:Array=CROWD[i]
		var kind:String=entry[1]
		var broad:=kind=="miller"
		var body:=piece("daze_"+kind,self,entry[0])
		body.rotation.y=entry[4]
		body.scale=Vector3.ONE*float(entry[3])
		var neck:=Vector3(0,(507.-86.)*(.00358 if broad else .00340),.035)
		heads.append(piece("daze_"+str(VILLAGE_HEADS[i])+"_head",body,upper_socket(neck,broad)))
		if i in [2,7]:piece("daze_reed_cape",body,Vector3.ZERO)
		if i in [0,1,2,3,6,9]:piece("daze_"+kind+"_handle",body,Vector3.ZERO)
		var shoulder:=Node3D.new()
		shoulder.position=upper_socket(Vector3(.125,1.40 if broad else 1.35,.015),broad)
		body.add_child(shoulder)
		shoulders.append(shoulder)
		var holding:bool=entry[2]
		piece("daze_"+kind+("_torch_arm" if holding else "_listening_arm"),shoulder,-shoulder.position)
		if holding:
			var wick:=upper_socket(Vector3(.439,2.179 if broad else 2.029,.176),broad)-shoulder.position
			var strip:=QuadMesh.new()
			strip.size=Vector2(.255,.404)
			var flame:=MeshInstance3D.new()
			flame.mesh=strip
			flame.material_override=torch_material
			flame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			flame.position=wick
			shoulder.add_child(flame)
			var plume:=MeshInstance3D.new()
			var sheet:=QuadMesh.new()
			sheet.size=Vector2(1.15,1.26)
			plume.mesh=sheet
			plume.material_override=smoke
			plume.position=wick
			plume.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			shoulder.add_child(plume)
			var lamp:=OmniLight3D.new()
			lamp.position=wick+Vector3.UP*.08
			lamp.light_color=Color("#fa6d38")
			lamp.omni_range=3.05
			lamp.light_specular=.78
			shoulder.add_child(lamp)
			fires.append(lamp)
	envoy=piece("daze_envoy_robe",self,ENVOY)
	envoy.rotation.y=PI-.292
	envoy.scale=Vector3(1.025,1.013,1.)
	var binding:=image_material.duplicate() as ShaderMaterial
	binding.set_shader_parameter("binding",.75)
	for surface in envoy.mesh.get_surface_count():
		var cloth:=envoy.mesh.surface_get_material(surface)
		envoy.set_surface_override_material(surface,binding if cloth.resource_name.contains("binding") else image_material)
	var sphere:=SphereMesh.new()
	sphere.radial_segments=96
	sphere.rings=48
	dome.mesh=sphere
	dome.position=Vector3(-1.075,.574,5.22)
	dome.scale=Vector3(2.50,3.10,1.74)
	dome.material_override=dome_material
	dome.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dome)
	var light:=OmniLight3D.new()
	light.light_color=Color("#68e8ed")
	light.light_energy=1.60
	light.omni_range=2.7
	light.position=ENVOY+Vector3.UP*.81
	add_child(light)
	animate(0.,0.)

func animate(elapsed: float,delta: float) -> void:
	mood=move_toward(mood,1. if resolved else 0.,delta*1.2)
	for i in heads.size():
		var rhythm:=sin(elapsed*(.63+.032*i)+i*1.4)
		heads[i].rotation=Vector3(.10+.028*rhythm,-.02+.071*rhythm,.016*cos(elapsed*.69+i))
		var lift:=.23*mood if CROWD[i][2] else 0.
		shoulders[i].rotation=ARM_REST[i]+Vector3(.04*rhythm,0.,-.023*rhythm-lift)
	for i in fires.size():fires[i].light_energy=.87+.13*sin(elapsed*7.2+i*2.56)
	smoke.set_shader_parameter("pulse",elapsed)
	torch_material.set_shader_parameter("fire_time",elapsed)
	image_material.set_shader_parameter("pulse",elapsed)
	dome_material.set_shader_parameter("pulse",elapsed)
