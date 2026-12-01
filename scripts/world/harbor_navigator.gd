class_name HarborNavigator
extends Node3D
## The navigator holds the loose sounding sheet from the bound log kept on the chart table.
const STATION := Vector3(-.96,0,-.48)
var head: MeshInstance3D
var lids: MeshInstance3D
var reading: MeshInstance3D
var eyes:=ShaderMaterial.new()
var skin:=ShaderMaterial.new()
var amount:=0.0

func _ready() -> void:
	var sailor:=preload("res://assets/models/harbor_navigator.glb").instantiate() as Node3D
	add_child(sailor)
	head=sailor.find_child("Face",true,false) as MeshInstance3D
	head.scale=Vector3(.94,.97,.94)
	eyes.shader=preload("res://shaders/harbor_eyes.gdshader")
	eyes.set_shader_parameter("pigment",preload("res://assets/models/environment/harbor_pilot_eyes.jpg"))
	skin.shader=preload("res://shaders/harbor_pilot_skin.gdshader")
	skin.set_shader_parameter("skin",preload("res://assets/models/environment/harbor_pilot_skin.jpg"))
	for surface in head.mesh.get_surface_count():
		if head.mesh.surface_get_material(surface).resource_name=="Brown eyes":
			head.set_surface_override_material(surface,eyes)
		elif head.mesh.surface_get_material(surface).resource_name=="Navigator skin":
			head.set_surface_override_material(surface,skin)
	lids=head.get_node("Lids") as MeshInstance3D
	reading=sailor.find_child("Reading",true,false) as MeshInstance3D
	lids.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for mesh in [head,lids,reading,sailor.find_child("Dress",true,false)]:
		mesh.layers=3
	present(0.)

func present(value: float,elapsed: float=0.,speaking: bool=false) -> void:
	amount=clampf(value,0.,1.)
	reading.set_blend_shape_value(0,amount)
	eyes.set_shader_parameter("reading",amount*(.34 if speaking else 1.))
	var syllable:=smoothstep(-.54,.84,sin(elapsed*15.2)+.43*sin(elapsed*25.7)) if speaking else 0.
	skin.set_shader_parameter("articulation",syllable)
	head.rotation.x=.018+(.12 if speaking else .23)*amount+(.013*sin(elapsed*2.7) if speaking else 0.)
	head.rotation.y=.06-.24*amount+.018*sin(elapsed*.77)
	var blink:=fposmod(elapsed,4.73)
	lids.set_blend_shape_value(0,smoothstep(3.11,3.205,blink)*(1.-smoothstep(3.24,3.37,blink)))

func sheet_center() -> Vector3:
	# Midpoint of the actual leaf at x=0, v=.5 in the two authored poses.
	return to_global(Vector3(.007*amount,1.118+.0715*amount,.2475+.054*amount))
