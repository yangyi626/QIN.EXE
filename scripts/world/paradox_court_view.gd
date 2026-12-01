class_name ParadoxCourtView
extends InvestigationWalk
## The original comparison is present only if the Antarctic expedition secured it.
const COLUMN:=Vector3(.248,0,-.60)
const SEAL:=Vector3(-.40,.91,.073)
const SLIPS:=Vector3(.145,.827,.045)
const COUNCIL:=Vector3(-2.43,.80,-2.71)
const ARCHIVE:=Vector3(3.59,.961,-.55)
const HEARTHS:=[Vector3(-1.77,1.01,-4.81),Vector3(-4.40,1.01,-3.96),Vector3(4.23,1.01,-3.92),Vector3(-2.52,1.01,4.62),Vector3(2.49,1.01,4.62)]
var circuit_definition: Dictionary={}
var truth_secured:=false
var archive_lid: MeshInstance3D
var archive_original: MeshInstance3D
var charge:=ShaderMaterial.new()
var fire:=ShaderMaterial.new()
var vestments: MeshInstance3D
var hands: MeshInstance3D
var neck_rest:=Vector3.ZERO
var council:=ParadoxCouncil.new()
var emperor: HeroPerformer
var recorder: OmniLight3D
var hearth_lights: Array[OmniLight3D]=[]

func build_scene() -> void:
	model("core_chamber")
	model("core_furnishings")
	if circuit_definition.has("edges"):
		var board:=CoreSwitchboard.new()
		board.position=Vector3(-1.28,.966,-5.53)
		view_3d.add_child(board)
		board.build(circuit_definition)
	model("core_memory_column",COLUMN)
	var tube:=CylinderMesh.new()
	tube.top_radius=.121
	tube.bottom_radius=.121
	tube.height=.505
	tube.radial_segments=64
	var glass:=MeshInstance3D.new()
	glass.mesh=tube
	glass.position=COLUMN+Vector3.UP*1.163
	charge.shader=preload("res://shaders/core_memory.gdshader")
	glass.material_override=charge
	view_3d.add_child(glass)
	archive_lid=model("core_archive_lid",Vector3(3.59,.973,-.748))
	archive_original=model("core_original",Vector3(3.59,.837,-.55))
	archive_original.visible=truth_secured
	if truth_secured:archive_lid.rotation.x=-1.64
	emperor=HeroPerformer.create("emperor")
	emperor.position=Vector3(-.34,-.32,.76)
	emperor.rotation.y=PI
	view_3d.add_child(emperor)
	emperor.sit()
	vestments=MeshInstance3D.new()
	vestments.mesh=FieldAssets.mesh("core_seated_vestments")
	emperor.add_child(vestments)
	hands=MeshInstance3D.new()
	hands.mesh=FieldAssets.mesh("core_court_hands")
	emperor.add_child(hands)
	neck_rest=emperor.joints["Head"].position
	for piece in ["Robe","LeftArm","LeftForearm","LeftHand","RightArm","RightForearm","RightHand"]:
		(emperor.joints[piece] as MeshInstance3D).mesh=null
	fit_court_coronet()
	emperor.look_toward(-.09,.045,0.)
	view_3d.add_child(council)
	build_lighting()
	stations=[
		{"eye":Vector3(.46,1.41,1.72),"focus":Vector3(-.10,1.093,-.33),"label":"回御案"},
		{"eye":Vector3(-1.78,1.58,-.39),"focus":Vector3(-2.53,1.15,-3.17),"via":[Vector3(-1.17,1.54,1.59),Vector3(-1.32,1.5,.38)],"label":"到会签席"},
		{"eye":Vector3(2.70,1.40,.39),"focus":Vector3(3.59,.92,-.55),"via":[Vector3(-1.41,1.46,-1.01),Vector3(.77,1.49,-1.91),Vector3(2.28,1.47,-1.47)],"label":"核对归档匣"},
		{"eye":Vector3(.34,1.47,-5.05),"focus":Vector3(.06,1.23,2.12),"via":[Vector3(1.85,1.50,-1.58)],"label":"从核心回望"}]
	stations[0]["via"]=[Vector3(1.46,1.53,-1.87),Vector3(1.27,1.49,.47)]
	proof_views={"permissions":[Vector3(.39,1.26,.86),Vector3(.08,.825,.17),38.],"council":[Vector3(-2.34,1.17,-2.20),COUNCIL,36.],"origin":[Vector3(3.70,1.36,-.04),ARCHIVE,41.]}
	proof_details={"permissions":[Vector3(.17,1.28,.26),SLIPS,37.]}
	actor_shots={"terminal":[Vector3(.88,1.34,.53),COLUMN+Vector3.UP*1.17],"meng":[Vector3(-2.01,1.32,-2.30),Vector3(-2.56,1.20,-3.20)]}
	start_camera(37.)

func fit_court_coronet() -> void:
	var head:=emperor.joints["Head"] as MeshInstance3D
	var portrait:=ArrayMesh.new()
	for i in head.mesh.get_surface_count():
		var material:=head.mesh.surface_get_material(i)
		if material.resource_name not in ["Face and swept hair","Neck","Imperial portrait","Imperial eyes","Trimmed whiskers"]:continue
		var surface:=portrait.get_surface_count()
		portrait.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,head.mesh.surface_get_arrays(i))
		portrait.surface_set_material(surface,material)
	head.mesh=portrait
	emperor.bind_sovereign_eyes()
	emperor.joints["Pendents"].hide()
	var crown:=MeshInstance3D.new()
	crown.mesh=FieldAssets.mesh("core_court_coronet")
	head.add_child(crown)

func lamp(at: Vector3,color: Color,power: float,radius: float,shadows: bool=false) -> OmniLight3D:
	var light:=OmniLight3D.new()
	light.position=at
	light.light_color=color
	light.light_energy=power
	light.omni_range=radius
	light.shadow_enabled=shadows
	light.shadow_bias=.025
	view_3d.add_child(light)
	return light

func build_lighting() -> void:
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("#111e27")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#92a8b5")
	env.ambient_light_energy=.20
	env.ambient_light_sky_contribution=0
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	view_3d.add_child(world)
	fire.shader=preload("res://shaders/court_oil_fire.gdshader")
	for p:Vector3 in HEARTHS:
		var flame:=model("council_oil_flames",p)
		flame.material_override=fire
		flame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var light:=lamp(p+Vector3.UP*.17,Color("#ffad63"),1.48,3.15)
		hearth_lights.append(light)
	lamp(Vector3(-3.00,2.15,-2.48),Color("#dadce1"),.31,3.20)
	lamp(Vector3(-2.72,1.94,-2.05),Color("#ffe2c4"),.62,2.44)
	lamp(Vector3(-1.84,2.57,2.12),Color("#ffcf9e"),1.10,4.65,true)
	lamp(Vector3(1.72,3.86,-3.08),Color("#86b9d7"),.77,8.60,true)
	lamp(Vector3(3.13,1.95,-.02),Color("#ffd5a2"),.53,2.14)
	lamp(Vector3(-1.40,1.88,1.06),Color("#ffbb7a"),.74,1.90)
	lamp(Vector3(.08,1.67,.49),Color("#ffd7c3"),.27,1.06)
	recorder=lamp(COLUMN+Vector3(.04,1.08,.14),Color("#64f5aa"),.38,1.27)

func point_at(id: String) -> Vector3:
	match id:
		"permissions":return SLIPS
		"council":return COUNCIL
		"origin":return ARCHIVE if not truth_secured else archive_original.position+Vector3.UP*.022
	return COLUMN

func pose_witness(speaking: bool) -> void:
	council.pose(elapsed,speaking and speaker=="meng",voice_age,voice_duration)
	var inhale:=.5-.5*cos(elapsed*1.55)
	vestments.set_blend_shape_value(0,inhale)
	emperor.joints["Head"].position=neck_rest+Vector3.UP*(.0032*inhale)
	emperor.sovereign_blink(elapsed)
	emperor.look_toward(-.09-.014*inhale,.045+.009*inhale,0.)
	var replying:=speaking and speaker=="terminal" and voice_age<voice_duration
	var pulse:=.5+.5*sin(elapsed*(4.2 if replying else .94))
	charge.set_shader_parameter("memory_time",elapsed)
	charge.set_shader_parameter("response",pulse if replying else 0.)
	fire.set_shader_parameter("fire_time",elapsed)
	for i in hearth_lights.size():
		hearth_lights[i].light_energy=1.48+.085*sin(elapsed*5.1+i*1.73)+.046*sin(elapsed*7.4+i*.97)
	recorder.light_energy=.16+.04*pulse
