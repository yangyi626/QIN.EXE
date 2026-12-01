class_name MonsoonInfirmaryView
extends FieldInvestigationView
## The evidence remains in the same infirmary and at the same landing used by the marching column.
const VIEWS := [
	[Vector3(4.56,1.45,3.92),Vector3(0,-.36,1.42),"回看军医营"],
	[Vector3(2.05,-.38,4.13),Vector3(.15,-.87,2.62),"看药船吃水"],
	[Vector3(-.89,-.26,4.31),Vector3(-1.34,-.78,2.18),"沿水线看湿岸"],
]
var viewpoint := 0
var showing_sample := false
var dialogue_active := false
var demonstrating := false
var gesture_time := 0.0
var hands_shot := 0.0
var sample_shot := 0.0
var sampling := 0.0
var chapter: Dictionary
var board: TerrainBoard

func build_scene() -> void:
	board=TerrainBoard.new()
	view_3d.add_child(board)
	board.build(chapter,{},false)
	board.set_scenic_view(true)
	board.set_process(false)
	camera=board.camera
	camera.fov=48
	camera.near=.035
	var bounce:=OmniLight3D.new()
	bounce.position=board.monsoon_valley.physician.to_global(Vector3(-.48,1.76,1.1))
	bounce.omni_range=1.10
	bounce.light_energy=.27
	bounce.light_color=Color("#f2e2c9")
	view_3d.add_child(bounce)
	var water:=point_at("water")
	var register:=MonsoonValley.on_veranda(-1.069,.301,.426)
	var ships:=point_at("ships")
	var covenant:=point_at("covenant")
	proof_views={
		"water":[MonsoonValley.on_veranda(-1.16,.85,.93),water.lerp(register,.5),41.],
		"ships":[ships+Vector3(.11,.38,.24).rotated(Vector3.UP,MonsoonValley.HOUSE_ANGLE),ships,39.],
		"covenant":[covenant+Vector3(.08,.43,.23).rotated(Vector3.UP,MonsoonValley.HOUSE_ANGLE),covenant,38.]
	}

func aim() -> void:
	var target: Vector3 = VIEWS[viewpoint][1]
	var origin: Vector3 = VIEWS[viewpoint][0]
	var focus:=MonsoonValley.on_veranda(target.x,target.y,target.z)
	var eye:=MonsoonValley.on_veranda(origin.x,origin.y,origin.z)
	var regular_eye:=focus+(eye-focus).rotated(Vector3.UP,yaw*.72)
	var physician:=board.monsoon_valley.physician
	var desk_eye:=Vector3(.41,1.88,2.62).lerp(Vector3(.23,1.72,1.98),hands_shot)
	var desk_focus:=Vector3(-.064,1.020,.26).lerp(Vector3(-.17,.871,.60),hands_shot)
	camera.position=regular_eye.lerp(physician.to_global(desk_eye),sample_shot)
	camera.look_at(focus.lerp(physician.to_global(desk_focus),sample_shot),Vector3.UP)
	camera.fov=lerpf(48.,lerpf(44.,38.,hands_shot),sample_shot)
	board.monsoon_valley.update_reflection(camera,sample_shot<.96)
	project_points()

func set_viewpoint(index: int) -> void:
	viewpoint = clampi(index,0,VIEWS.size()-1)
	yaw = 0
	aim()
	view_3d.render_target_update_mode = SubViewport.UPDATE_ONCE

func next_label() -> String:
	return VIEWS[(viewpoint+1)%VIEWS.size()][2]

func walk_next(_reduce_motion: bool) -> void:
	stop_court_cue()
	set_viewpoint((viewpoint+1)%VIEWS.size())
	station_changed.emit()

func project_points() -> void:
	super.project_points()
	for pin in pins:
		var subject := point_at(pin.id)
		var shown := not dialogue_active and (viewpoint == 0 or (not camera.is_position_behind(subject) and Rect2(Vector2(24,96),Vector2(view_3d.size)-Vector2(48,244)).has_point(camera.unproject_position(subject))))
		pin.button.visible = shown
		if is_instance_valid(pin.caption): pin.caption.visible = shown
		if is_instance_valid(pin.leader): pin.leader.visible = shown

func point_at(id: String) -> Vector3:
	match id:
		"water":return board.monsoon_valley.physician.to_global(MonsoonPhysician.JAR_WATER)
		"ships":return MonsoonValley.on_skiff(Vector3(.03,.175,.63))
		"covenant":return MonsoonValley.on_veranda(MonsoonValley.DOCK_TALLY.x,MonsoonValley.DOCK_TALLY.y+.008,MonsoonValley.DOCK_TALLY.z)
	return MonsoonValley.VERANDA

func respond(cue: Dictionary) -> void:
	showing_sample=cue.get("question_id","")=="water"
	demonstrating=showing_sample and cue.get("actor","")=="meng"
	gesture_time=0.

func update_room(delta:float,active:bool,motion:bool,speaking:bool) -> void:
	if active and dialogue_active!=speaking:
		dialogue_active=speaking
		project_points()
	if active and not motion:
		var target:=float(showing_sample and speaking)
		var still:=float(demonstrating and speaking)
		if sample_shot!=target or sampling!=still or hands_shot!=still or board.monsoon_valley.physician.pouring.visible:
			sample_shot=target
			hands_shot=still
			sampling=still
			board.monsoon_valley.physician.present(still)
			aim()
			view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,speaking: bool) -> void:
	var target:=float(showing_sample and speaking)
	var raising:=speaking and demonstrating
	if raising:gesture_time+=delta
	var reach:=float(raising and gesture_time<2.55)
	var pouring:=raising and gesture_time>1.20 and gesture_time<1.82
	var physician:=board.monsoon_valley.physician
	var detail:=smoothstep(.35,1.02,gesture_time)*(1.-smoothstep(2.95,3.72,gesture_time)) if raising else 0.
	if sample_shot!=target or sampling!=reach or hands_shot!=detail or physician.pouring.visible!=pouring:
		hands_shot=detail
		sample_shot=move_toward(sample_shot,target,delta*2.7)
		sampling=move_toward(sampling,reach,delta*(1.01 if raising else 1.8))
		physician.present(smoothstep(.10,1.,sampling),pouring)
		aim()
	if pouring:physician.water_skin.set_shader_parameter("phase",gesture_time)
	board.time+=delta
	board.water_material.set_shader_parameter("field_time",board.time)
