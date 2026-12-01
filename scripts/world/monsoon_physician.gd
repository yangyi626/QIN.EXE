class_name MonsoonPhysician
extends Node3D
## The same water jar and dipper occupy the desk in the investigation and transport views.
const STATION := Vector3(-1.173,0,.131)
const SIZE := .42
const JAR_WATER := Vector3(-.18,.855,.71)
const CUP_LOW := Vector3(-.18,.878,.71)
const CUP_HIGH := Vector3(-.209,1.178,.648)
var dipper: MeshInstance3D
var neck := Node3D.new()
var water_skin:=ShaderMaterial.new()
var face_skin:=ShaderMaterial.new()
var pouring: MeshInstance3D
var lift := 0.0

func install() -> void:
	position=MonsoonValley.on_veranda(STATION.x,STATION.y,STATION.z)
	rotation.y=MonsoonValley.HOUSE_ANGLE
	scale=Vector3.ONE*SIZE
	var station:=add_model(self,"monsoon_physician_station")
	dipper=add_model(self,"monsoon_sampling_arm")
	water_skin.shader=preload("res://shaders/monsoon_sample_water.gdshader")
	for piece in [station,dipper]:
		for i in piece.mesh.get_surface_count():
			if piece.mesh.surface_get_material(i).resource_name=="Collected water":
				piece.set_surface_override_material(i,water_skin)
	add_child(neck)
	neck.position=Vector3(0,1.451,.085)
	var face:=add_model(neck,"monsoon_physician_head")
	face_skin.shader=preload("res://shaders/monsoon_physician_skin.gdshader")
	face_skin.set_shader_parameter("portrait",preload("res://assets/models/environment/monsoon_physician_face.jpg"))
	for i in face.mesh.get_surface_count():
		if face.mesh.surface_get_material(i).resource_name=="Physician portrait":
			face.set_surface_override_material(i,face_skin)
	face.scale=Vector3.ONE*1.09
	face.position=Vector3(0,-1.451*1.09,0)
	# The tilted front lip is directly over the jar. A short stream ends at the water.
	pouring=MeshInstance3D.new()
	var thread:=CylinderMesh.new()
	thread.top_radius=.0032
	thread.bottom_radius=.0022
	thread.radial_segments=7
	thread.rings=1
	var lip:=CUP_HIGH+Vector3(0,.022*cos(.36)-.055*sin(.36),.022*sin(.36)+.055*cos(.36))
	var end:=Vector3(lip.x,JAR_WATER.y,lip.z+.004)
	thread.height=lip.distance_to(end)
	var water:=StandardMaterial3D.new()
	water.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	water.albedo_color=Color(.71,.74,.65,.58)
	water.roughness=.18
	thread.material=water
	pouring.mesh=thread
	pouring.layers=MonsoonValley.REFLECTION_LAYER
	pouring.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pouring)
	pouring.position=(lip+end)*.5
	pouring.quaternion=Quaternion(Vector3.UP,(lip-end).normalized())
	present(0.)

func add_model(parent:Node3D,id:String) -> MeshInstance3D:
	var instance:=MeshInstance3D.new()
	instance.mesh=FieldAssets.mesh(id)
	instance.layers=MonsoonValley.REFLECTION_LAYER
	parent.add_child(instance)
	return instance

func present(amount:float,flow:bool=false) -> void:
	lift=clampf(amount,0.,1.)
	dipper.set_blend_shape_value(0,lift)
	neck.rotation=Vector3(.47-.12*lift,-.19-.09*lift,-.11+.025*lift)
	face_skin.set_shader_parameter("gaze",1.-.34*lift)
	pouring.visible=flow and lift>.985
	water_skin.set_shader_parameter("agitation",float(pouring.visible))

func cup_center() -> Vector3:
	return to_global(CUP_LOW.lerp(CUP_HIGH,lift))
