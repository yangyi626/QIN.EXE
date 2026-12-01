class_name HarborLandingView
extends FieldInvestigationView
## Read the instruments and documents on the working dock of the actual harbor.
const EYE := HarborCoast.LANDING_EYE
const FOCUS := HarborCoast.LANDING_AIM
var chapter: Dictionary
var board: TerrainBoard
var elapsed:=0.0
var at_pilot:=false
var presenting:=false
var voicing:=false
var gesture:=0.0

func build_scene() -> void:
	board=TerrainBoard.new()
	view_3d.add_child(board)
	board.build(chapter,{},false)
	board.set_process(false)
	board.sunlight.rotation_degrees=Vector3(-35,128,0)
	board.sunlight.light_color=Color("#ffe8ce")
	var reflected_light:=OmniLight3D.new()
	reflected_light.position=HarborCoast.wharf_point(HarborNavigator.STATION+Vector3(-.52,1.91,1.05))
	reflected_light.light_color=Color("#ffdfb9")
	reflected_light.light_energy=.47
	reflected_light.omni_range=2.65
	view_3d.add_child(reflected_light)
	camera=Camera3D.new()
	camera.fov=48
	camera.near=.06
	camera.far=board.camera.far
	view_3d.add_child(camera)
	camera.current=true
	for id in ["city_terms","route"]:
		var focus:=point_at(id)
		var offset:=HarborCoast.wharf_point(Vector3(.10,.39,.27))-HarborCoast.INNER
		proof_views[id]=[focus+offset,focus,39.]

func proof_closeup(id: String,annotation: bool) -> Array:
	if id!="soundings":return super.proof_closeup(id,annotation)
	var navigator:=board.harbor.navigator
	var focus:=navigator.sheet_center()
	return [focus+navigator.global_basis*Vector3(.03,.32,.42),focus,38.]

func stage_cue(cue: Dictionary,reduced_motion: bool) -> void:
	super.stage_cue(cue,reduced_motion)
	voicing=cue.get("actor","")=="navigator"
	var question: String=cue.get("question_id","")
	if question in ["soundings","city_terms","route"]:
		set_pilot(question=="soundings",reduced_motion)

func next_label() -> String:
	return "回海图案" if at_pilot else "走近远洋校尉"

func walk_next(reduce_motion: bool) -> void:
	set_pilot(not at_pilot,reduce_motion)
	station_changed.emit()

func aim() -> void:
	var focus:=HarborNavigator.STATION+Vector3(.02,1.31,.11) if at_pilot else FOCUS
	var eye:=HarborNavigator.STATION+Vector3(.78,1.53,1.27) if at_pilot else EYE
	camera.fov=42.0 if at_pilot else 48.0
	var local:=focus+(eye-focus).rotated(Vector3.UP,yaw*(.68 if at_pilot else .56))
	camera.position=HarborCoast.wharf_point(local)
	camera.look_at(HarborCoast.wharf_point(focus))
	board.harbor.reflect_from(camera,true)
	project_points()

func point_at(id: String) -> Vector3:
	if id=="soundings":return board.harbor.navigator.sheet_center()
	var item: Vector3={"city_terms":Vector3(.30,.86,.18),"route":Vector3(-.24,.855,-.296)}[id]
	return HarborCoast.wharf_point(HarborCoast.TABLE+item.rotated(Vector3.UP,HarborCoast.TABLE_ANGLE))

func set_pilot(enabled: bool,instant: bool) -> void:
	at_pilot=enabled
	for pin in pins:
		var visible_here:bool=not at_pilot or pin.id=="soundings"
		pin.button.visible=visible_here
		if is_instance_valid(pin.caption):pin.caption.visible=visible_here
		if is_instance_valid(pin.leader):pin.leader.visible=visible_here
	yaw=0
	show_log(enabled,instant)
	aim()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func show_log(enabled: bool,instant: bool) -> void:
	presenting=enabled
	if instant:
		gesture=float(enabled)
		board.harbor.navigator.present(gesture)
		project_points()
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func project_points() -> void:
	super.project_points()
	for pin in pins:
		if at_pilot and pin.id=="soundings":
			var leaf:=position+camera.unproject_position(point_at("soundings"))*size/Vector2(view_3d.size)
			var marker:=(leaf+Vector2(165,-62)).clamp(Vector2(68,157),Vector2(size.x-75,size.y-230))
			pin.button.position=marker-pin.button.size*.5
			if is_instance_valid(pin.caption):pin.caption.position=marker+Vector2(-55,27)
			if is_instance_valid(pin.leader):pin.leader.points=PackedVector2Array([leaf,marker])

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if not motion and (gesture!=float(presenting) or board.harbor.navigator.lids.get_blend_shape_value(0)>0. or float(board.harbor.navigator.skin.get_shader_parameter("articulation"))>0.):
		show_log(presenting,true)
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,speaking: bool) -> void:
	elapsed+=delta
	var previous:=gesture
	gesture=move_toward(gesture,float(presenting),delta*1.04)
	board.harbor.navigator.present(smoothstep(0.,1.,gesture),elapsed,speaking and voicing)
	if gesture!=previous:project_points()
	board.harbor.step_tide(elapsed)
