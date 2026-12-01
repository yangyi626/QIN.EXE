class_name RomanCouncil
extends Node3D
## The chapter investigation and the building at the destination share this furnishing plan.
const SEAT := Vector3(.845,0,-.18)
const TABLE := Vector3(.14,0,-.22)
const TABLE_YAW := -.16
const VOTING := Vector3(-1.55,0,-1.57)
const LETTER := Vector3(.48,.894,.29)
const CHARTER := Vector3(1.05,.863,.62)
const WAX_CENTER := Vector3(.066,.048,.045)
const LETTER_TRAVEL := .132
var witness: Node3D
var head: Node3D
var lids: MeshInstance3D
var writing_arm: MeshInstance3D
var letter: MeshInstance3D
var ochre_letter: MeshInstance3D
var desk_frame: Node3D
var reach := 0.0
var brazier_flame: ShaderMaterial

func prop(model: String,where: Vector3,angle: float=0.0,scale_value: float=1.0) -> MeshInstance3D:
	var item:=MeshInstance3D.new()
	item.name=model
	item.mesh=FieldAssets.mesh(model)
	item.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	item.position=where
	item.rotation.y=angle
	item.scale=Vector3.ONE*scale_value
	add_child(item)
	return item

func person(model: PackedScene,where: Vector3,angle: float) -> Node3D:
	var body:=model.instantiate() as Node3D
	body.position=where
	body.rotation.y=angle
	add_child(body)
	return body

func _ready() -> void:
	apply_stone(prop("roman_council_hall",Vector3.ZERO))
	apply_stone(prop("roman_open_portal",Vector3.ZERO))
	var table:=prop("roman_writing_table",TABLE,TABLE_YAW)
	table.scale.x=.78
	build_furnishings()

func apply_stone(shell: MeshInstance3D) -> void:
	for surface in shell.mesh.get_surface_count():
		var base:=shell.mesh.surface_get_material(surface) as StandardMaterial3D
		if base.resource_name not in ["Coursed limestone","Worn soffit","Pale limestone","Corbel stone","Hall flagstones","Spandrel stone"]:continue
		var limestone:=ShaderMaterial.new()
		limestone.shader=preload("res://shaders/roman_hall_stone.gdshader")
		limestone.set_shader_parameter("stone",base.albedo_texture)
		limestone.set_shader_parameter("grain",preload("res://assets/models/environment/europe_travertine.jpg"))
		limestone.set_shader_parameter("tint",Color("#a69a85") if base.resource_name=="Hall flagstones" else Color("#989692"))
		shell.set_surface_override_material(surface,limestone)

func build_furnishings() -> void:
	prop("roman_voting_seat",VOTING,.08)
	prop("roman_curule_chair",SEAT)
	var brazier:=prop("roman_bronze_brazier",Vector3(2.25,0,-1.40))
	var glow:=StandardMaterial3D.new()
	glow.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	glow.albedo_color=Color.TRANSPARENT
	for surface in brazier.mesh.get_surface_count():
		if brazier.mesh.surface_get_material(surface).resource_name=="Embers":
			brazier.set_surface_override_material(surface,glow)
	var fire:=prop("watch_hearth_flame",brazier.position+Vector3.UP*1.19)
	fire.scale=Vector3(.33,.21,.33)
	fire.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	brazier_flame=ShaderMaterial.new()
	brazier_flame.shader=preload("res://shaders/watch_fire.gdshader")
	brazier_flame.set_shader_parameter("turbulence",preload("res://assets/models/environment/watch_turbulence.png"))
	fire.material_override=brazier_flame
	witness=person(preload("res://assets/models/roman_secretary.glb"),SEAT,-.57)
	head=witness.get_node("Head")
	head.rotation.y=-.12
	lids=head.get_node("Lids")
	lids.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for surface in lids.mesh.get_surface_count():
		var lid_material:=lids.mesh.surface_get_material(surface).duplicate() as StandardMaterial3D
		lid_material.disable_receive_shadows=true
		lids.set_surface_override_material(surface,lid_material)
	writing_arm=witness.get_node("WritingArm")
	desk_frame=Node3D.new()
	desk_frame.position=TABLE+Vector3(LETTER.x*.78,.842,LETTER.z).rotated(Vector3.UP,TABLE_YAW)
	desk_frame.rotation.y=TABLE_YAW
	add_child(desk_frame)
	letter=prop("roman_sealed_letter",Vector3.ZERO)
	letter.reparent(desk_frame,false)
	letter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	ochre_letter=prop("roman_ochre_letter",Vector3(.367,0,.023),.095)
	ochre_letter.reparent(desk_frame,false)
	ochre_letter.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	person(preload("res://assets/models/roman_delegate_blue.glb"),Vector3(-3.36,0,-4.52),.39)
	person(preload("res://assets/models/roman_delegate_red.glb"),Vector3(-2.33,0,-4.57),.11)

func present_letter(amount: float) -> void:
	reach=clampf(amount,0.,1.)
	writing_arm.set_blend_shape_value(0,reach)
	letter.position.z=reach*LETTER_TRAVEL

func letter_pair_center() -> Vector3:
	return desk_frame.transform*(letter.position.lerp(ochre_letter.position,.5)+Vector3(0,.034,.008))

func ochre_seal() -> Vector3:
	return desk_frame.transform*(ochre_letter.transform*WAX_CENTER)

func point_at(id: String) -> Vector3:
	if id=="voting":return VOTING+Vector3(-.08,.622,.04).rotated(Vector3.UP,.08)
	if id=="letters":return desk_frame.transform*(letter.position+WAX_CENTER)
	var local: Vector3=CHARTER
	local.x*=.78
	return TABLE+local.rotated(Vector3.UP,TABLE_YAW)
