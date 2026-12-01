class_name RomanCouncilView
extends FieldInvestigationView
## The two sealed letters, voting diptych and charter remain on their physical surfaces.
const EYE := Vector3(-.49,1.23,2.98)
const FOCUS := Vector3(-.69,1.02,-1.68)
const HALL_FOV := 39.0
var hall: RomanCouncil
var flame: OmniLight3D
var elapsed:=0.0
var at_desk:=false
var gesture:=0.0
var offering:=false
var voice_actor: String
var voice_age:=0.0
var attention:=0.0

func build_scene() -> void:
	hall=RomanCouncil.new()
	view_3d.add_child(hall)
	# The hillside and trees can be seen through both sides of the open stone portal.
	var slope:=hall.prop("roman_outer_hill",Vector3.ZERO)
	slope.scale.y=.58
	var hillside:=slope.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
	hillside.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	hillside.albedo_color=Color(.78,.76,.71)
	slope.material_override=hillside
	slope.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	build_lights()
	camera=Camera3D.new()
	camera.fov=HALL_FOV
	camera.near=.045
	camera.far=48.0
	view_3d.add_child(camera)
	camera.current=true
	for id in ["voting","charter"]:
		var focus:=point_at(id)
		var offset:=Vector3(.15,.31,.46) if id=="voting" else Vector3(.08,.41,.31)
		proof_views[id]=[focus+offset,focus,40.]

func proof_closeup(id: String,annotation: bool) -> Array:
	if id!="letters":return super.proof_closeup(id,annotation)
	var focus:=hall.letter_pair_center()
	return [focus+Vector3(-.090,.68,.78),focus,47.]

func stage_cue(cue: Dictionary,reduced_motion: bool) -> void:
	super.stage_cue(cue,reduced_motion)
	var question: String=cue.get("question_id","")
	if question in ["letters","voting","charter"]:
		set_desk(question=="letters",reduced_motion)

func respond(cue: Dictionary) -> void:
	voice_actor=cue.get("actor","")
	voice_age=0.0

func stop_court_cue() -> void:
	super.stop_court_cue()
	voice_actor=""
	hall.mouth.set_blend_shape_value(0,0.)
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func next_label() -> String:
	return "回议约厅" if at_desk else "走近递信案"

func walk_next(reduce_motion: bool) -> void:
	set_desk(not at_desk,reduce_motion)
	station_changed.emit()

func build_lights() -> void:
	var world:=WorldEnvironment.new()
	var env:=Environment.new()
	env.background_mode=Environment.BG_COLOR
	env.background_color=Color("#d9e1e1")
	env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color=Color("#b6bdc6")
	env.ambient_light_energy=.21
	env.ambient_light_sky_contribution=0
	env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
	world.environment=env
	view_3d.add_child(world)
	add_lamp(Vector3(-3.46,2.15,-4.87),Color("#d7e3f7"),.74,7.2)
	add_lamp(Vector3(-.60,2.12,1.02),Color("#fbecd7"),.83,4.0)
	var door_bounce:=add_lamp(Vector3(-2.78,1.45,-3.25),Color("#cec5b6"),.42,3.3)
	door_bounce.shadow_enabled=false
	var reflected:=add_lamp(Vector3(1.41,1.28,-2.08),Color("#e7ad70"),.60,3.4)
	reflected.shadow_enabled=false
	flame=add_lamp(Vector3(2.25,1.40,-1.39),Color("#ffc582"),.68,3.4)

func add_lamp(at: Vector3,tint: Color,energy: float,radius: float) -> OmniLight3D:
	var lamp:=OmniLight3D.new()
	lamp.position=at
	lamp.light_color=tint
	lamp.light_energy=energy
	lamp.omni_range=radius
	lamp.omni_attenuation=1.13
	lamp.shadow_enabled=true
	lamp.shadow_bias=.06
	lamp.shadow_normal_bias=.48
	view_3d.add_child(lamp)
	return lamp

func aim() -> void:
	var focus:=Vector3(.61,1.085,-.035) if at_desk else FOCUS
	var eye:=Vector3(.83,1.18,1.55) if at_desk else EYE
	camera.fov=37.0 if at_desk else HALL_FOV
	camera.position=focus+(eye-focus).rotated(Vector3.UP,yaw*(.48 if at_desk else .67))
	camera.look_at(focus,Vector3.UP)
	project_points()

func set_desk(enabled: bool,instant: bool) -> void:
	at_desk=enabled
	yaw=0
	set_offering(enabled,instant)
	aim()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func set_offering(enabled: bool,instant: bool) -> void:
	offering=enabled
	if instant:
		gesture=1.0 if enabled else 0.0
		hall.present_letter(smoothstep(0.,1.,gesture))
		project_points()
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if not motion and (gesture!=float(offering) or hall.lids.get_blend_shape_value(0)>0.0):
		set_offering(offering,true)
		hall.lids.set_blend_shape_value(0,0.0)
	if not motion and (attention>0.0 or hall.mouth.get_blend_shape_value(0)>0.0):
		attention=0.
		hall.mouth.set_blend_shape_value(0,0.)
		hall.pose_listeners(0.,0.)
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	super.update_room(delta,active,motion,speaking)

func project_points() -> void:
	super.project_points()
	for pin in pins:
		var visible_here: bool=not at_desk or pin.id=="letters"
		if at_desk and pin.id=="letters":
			var stamp:=position+camera.unproject_position(point_at("letters"))*size/Vector2(view_3d.size)
			var marker:=stamp+Vector2(-103,-65)
			pin.button.position=marker-pin.button.size*.5
			if is_instance_valid(pin.caption):pin.caption.position=marker+Vector2(-55,27)
			if is_instance_valid(pin.leader):pin.leader.points=PackedVector2Array([stamp,marker])
		pin.button.visible=visible_here
		if is_instance_valid(pin.caption):pin.caption.visible=visible_here
		if is_instance_valid(pin.leader):pin.leader.visible=visible_here

func point_at(id: String) -> Vector3:
	return hall.point_at(id)

func animate_scene(delta: float,speaking: bool) -> void:
	elapsed+=delta
	var talking:=speaking and voice_actor=="roman"
	voice_age+=delta
	var speech:=clampf(.33+.31*sin(voice_age*14.)+.22*sin(voice_age*21.2),0.,1.) if talking else 0.
	hall.mouth.set_blend_shape_value(0,speech)
	attention=move_toward(attention,1.0 if speaking and at_desk else 0.0,delta*1.3)
	hall.pose_listeners(elapsed,attention)
	var previous:=gesture
	gesture=move_toward(gesture,1.0 if offering else 0.0,delta*1.12)
	if previous!=gesture:
		hall.present_letter(smoothstep(0.,1.,gesture))
		project_points()
	hall.head.rotation.y=lerpf(-.12,.36,gesture)+(.045*sin(elapsed*1.34) if speaking else .014*sin(elapsed*.48))
	hall.head.rotation.x=.03+.085*sin(gesture*PI)+(.021*sin(elapsed*2.44) if speaking else 0.0)
	var blink_time:=fposmod(elapsed,4.37)
	hall.lids.set_blend_shape_value(0,smoothstep(2.78,2.87,blink_time)*(1.0-smoothstep(2.90,3.04,blink_time)))
	flame.light_energy=.68+.045*sin(elapsed*4.3)+.028*sin(elapsed*7.13)
	hall.brazier_flame.set_shader_parameter("fire_time",elapsed)
