class_name CommandTentView
extends FieldInvestigationView
## The documents, witness, and lamp share the table's surveyed coordinates.
const EYE := Vector3(0,1.425,3.75)
const FOCUS := Vector3(0,.449,.391)
const LAMP := Vector3(.5792,.895,-.0225)
const RECORD := Vector3(.1316,.822,1.0296)
const CASE := Vector3(1.1745,.823,.4360)
var witness: HeroPerformer
var dispatch: MeshInstance3D
var lamp: OmniLight3D
var confessed:=false
var composure:=0.0
var target_composure:=0.0
var answering:=false
var voicing:=false
var lowering:=0.0
var close_fraction:=0.0
var elapsed:=0.0

func build_scene() -> void:
	var tent:=MeshInstance3D.new()
	tent.mesh=FieldAssets.mesh("yumen_command_tent")
	view_3d.add_child(tent)
	witness=HeroPerformer.create("zhao")
	witness.position=Vector3(.095,-.284,-.65)
	witness.rotation.y=.64
	view_3d.add_child(witness)
	witness.sit()
	dispatch=MeshInstance3D.new()
	dispatch.mesh=FieldAssets.mesh("yumen_dispatch")
	dispatch.scale=Vector3(1.12,1.50,1.0)
	witness.add_child(dispatch)
	lowering=1.0 if confessed else 0.0
	composure=target_composure
	pose(false)
	var env:=Environment.new()
	env.background_mode=Environment.BG_SKY
	var sky:=ProceduralSkyMaterial.new()
	sky.sky_top_color=Color("#998ea1")
	sky.sky_horizon_color=Color("#ffd4a3")
	sky.ground_horizon_color=Color("#c29b84")
	sky.ground_bottom_color=Color("#967f72")
	env.sky=Sky.new()
	env.sky.sky_material=sky
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#e0d2c5")
	env.ambient_light_energy=.34
	env.ambient_light_sky_contribution=0
	var world:=WorldEnvironment.new()
	world.environment=env
	view_3d.add_child(world)
	var sun:=DirectionalLight3D.new()
	sun.light_color=Color("#ffe0b7")
	sun.light_energy=.52
	sun.rotation_degrees=Vector3(-22,53,0)
	sun.shadow_enabled=true
	sun.directional_shadow_max_distance=22
	view_3d.add_child(sun)
	var entrance:=SpotLight3D.new()
	entrance.light_color=Color("#f9e2ca")
	entrance.light_energy=1.06
	entrance.spot_range=7
	entrance.spot_angle=58
	entrance.position=Vector3(1.03,2.47,2.04)
	view_3d.add_child(entrance)
	entrance.look_at(witness.position+Vector3.UP*1.18)
	var rim:=SpotLight3D.new()
	rim.position=Vector3(1.82,2.11,-2.05)
	rim.light_color=Color("#b3cfe7")
	rim.light_energy=.79
	rim.spot_range=4.3
	rim.spot_angle=42
	view_3d.add_child(rim)
	rim.look_at(witness.position+Vector3.UP*1.28)
	lamp=OmniLight3D.new()
	lamp.position=LAMP+Vector3.UP*.05
	lamp.light_color=Color("#ffab61")
	lamp.omni_range=2.2
	lamp.light_energy=.64
	view_3d.add_child(lamp)
	var flame:=MeshInstance3D.new()
	var bulb:=SphereMesh.new()
	bulb.radius=.010
	bulb.height=.043
	flame.mesh=bulb
	flame.position=LAMP
	var oil:=StandardMaterial3D.new()
	oil.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	oil.albedo_color=Color("#ffedb0")
	flame.material_override=oil
	flame.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view_3d.add_child(flame)
	camera=Camera3D.new()
	camera.fov=49.38
	camera.near=.035
	view_3d.add_child(camera)
	camera.current=true

func respond(cue: Dictionary) -> void:
	answering=cue.get("actor","")=="zhao"
	if answering:
		recall_response(str(cue.get("art","")).get_file().get_basename())

func stage_cue(cue: Dictionary,reduced_motion: bool) -> void:
	super.stage_cue(cue,reduced_motion)
	voicing=answering

func recall_response(portrait: String) -> void:
	match portrait:
		"zhao_trusted":target_composure=1.0
		"zhao_exposed":target_composure=-1.0
		"zhao_confess":target_composure=0.0
		_:return
	confessed=true

func pose(talking: bool) -> void:
	var breath:=.007*sin(elapsed*2.1)
	dispatch.position=Vector3(0,1.235-.18*lowering+breath,.277+.032*lowering)
	dispatch.rotation=Vector3(-.21-.58*lowering+.13*composure,.035*sin(elapsed*.85),.052-.068*lowering+.045*composure)
	for side in ["Left","Right"]:
		var sign_x: float=-1 if side=="Left" else 1
		var grip_target:=dispatch.transform*Vector3(sign_x*.147,.006,.004)
		witness.reach(side,grip_target-Vector3(-sign_x*.012,-.073,.009),Vector3(sign_x*.47,.94,.046))
	var blink:=maxf(0,1.0-absf(fmod(elapsed+.6,4.31)-.125)/.112)
	for id in ["LeftLid","RightLid"]:
		(witness.joints[id] as MeshInstance3D).set_blend_shape_value(0,blink)
	var voice_shape:=clampf(.36+.44*sin(elapsed*12.1)+.20*sin(elapsed*21.8),0,1) if talking else 0.0
	(witness.joints["Mouth"] as MeshInstance3D).set_blend_shape_value(0,voice_shape)
	witness.look_toward(-.32+.08*lowering+.14*composure+.036*sin(elapsed*.67),-.012+.17*lowering-.12*composure+breath,.045*lowering-.055*composure)

func point_at(id: String) -> Vector3:
	if id=="talk":return witness.to_global(Vector3(0,1.58,.072))
	return RECORD if id=="scan" else CASE

func aim() -> void:
	var eye:=FOCUS+(EYE-FOCUS).rotated(Vector3.UP,yaw*.53)
	var near_eye:=witness.to_global(Vector3(.23,1.55,1.24))
	var near_focus:=witness.to_global(Vector3(-.095,1.40,.058))
	camera.position=eye.lerp(near_eye,close_fraction)
	camera.look_at(FOCUS.lerp(near_focus,close_fraction))
	project_points()

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if active and not motion:
		var still_close:=1.0 if speaking and answering else 0.0
		var still_lower:=1.0 if confessed else 0.0
		if still_close!=close_fraction or still_lower!=lowering or composure!=target_composure or elapsed!=0:
			close_fraction=still_close
			lowering=still_lower
			composure=target_composure
			elapsed=0
			pose(false)
			aim()
			view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,speaking: bool) -> void:
	elapsed+=delta
	lowering=move_toward(lowering,1.0 if confessed else 0.0,delta*1.65)
	composure=move_toward(composure,target_composure,delta*2.0)
	close_fraction=lerpf(close_fraction,1.0 if speaking and answering else 0.0,1.0-exp(-delta*5.8))
	pose(speaking and answering and voicing)
	lamp.light_energy=.64+.024*sin(elapsed*7.0)
	aim()
