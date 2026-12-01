class_name InvestigationWalk
extends FieldInvestigationView
## Survey positions, approach paths and evidence cameras live in the same metre-scale set.
var stations: Array[Dictionary]=[]
var actor_shots: Dictionary={}
var speaking_camera:=false
var station:=0
var travelling:=false
var distance:=0.0
var elapsed:=0.0
var path:=Curve3D.new()
var eye:=Vector3.ZERO
var focus:=Vector3.ZERO
var departure_focus:=Vector3.ZERO
var witness: HeroPerformer
var speaker:=""
var voice_age:=0.0
var voice_duration:=0.0

func model(id: String,where: Vector3=Vector3.ZERO,heading: float=0,scale_factor: float=1) -> MeshInstance3D:
	var item:=MeshInstance3D.new()
	item.mesh=FieldAssets.mesh(id)
	item.position=where
	item.rotation.y=heading
	item.scale=Vector3.ONE*scale_factor
	view_3d.add_child(item)
	return item

func start_camera(fov: float) -> void:
	camera=Camera3D.new()
	camera.fov=fov
	camera.near=.035
	camera.far=160
	view_3d.add_child(camera)
	camera.current=true
	eye=stations[0]["eye"]
	focus=stations[0]["focus"]

func restore_station(index: int) -> void:
	station=clampi(index,0,stations.size()-1)
	finish_walk()
	pose_witness(false)

func next_station() -> int:
	return (station + 1) % stations.size()

func next_label() -> String:
	return stations[next_station()]["label"]

func walk_next(reduce_motion: bool) -> void:
	var dest := next_station()
	walk_to(dest, stations[dest].get("via", []), reduce_motion)

func is_walking() -> bool:
	return travelling

func stage_cue(cue: Dictionary,_reduced_motion: bool) -> void:
	respond(cue)

func stop_court_cue() -> void:
	voice_age=voice_duration
	speaking_camera=false

func play_court(delta: float,active: bool,motion: bool) -> void:
	var speaking:=motion and actor_shots.has(speaker) and voice_age<voice_duration
	update_room(delta,active,motion,speaking)

func walk_to(dest: int, via: Array, reduce_motion: bool) -> void:
	if travelling:return
	station=dest
	yaw=0
	path.clear_points()
	path.add_point(eye)
	for point: Vector3 in via:path.add_point(point)
	path.add_point(stations[station]["eye"])
	distance=0.0
	departure_focus=focus
	travelling=true
	if reduce_motion:finish_walk()
	station_changed.emit()

func finish_walk() -> void:
	eye=stations[station]["eye"]
	focus=stations[station]["focus"]
	travelling=false
	aim()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	station_changed.emit()

func advance_walk(delta: float) -> void:
	if not travelling:return
	distance+=delta*2.15
	var length:=path.get_baked_length()
	if distance>=length:
		finish_walk()
		return
	eye=path.sample_baked(distance,true)
	focus=departure_focus.lerp(stations[station]["focus"],smoothstep(0,length,distance))
	aim()

func aim() -> void:
	if speaking_camera and actor_shots.has(speaker):
		var shot: Array=actor_shots[speaker]
		camera.position=shot[0]
		camera.look_at(shot[1])
		project_points()
		return
	camera.position=eye
	var look:=(focus-eye).rotated(Vector3.UP,yaw*.82)
	camera.look_at(eye+look)
	project_points()

func project_points() -> void:
	super.project_points()
	for pin in pins:
		var subject:=point_at(pin["id"])
		var on_screen:=not camera.is_position_behind(subject) and Rect2(Vector2(18,83),Vector2(view_3d.size)-Vector2(36,230)).has_point(camera.unproject_position(subject))
		var control: Button=pin["button"]
		control.modulate.a=1.0 if on_screen else 0.0
		control.mouse_filter=Control.MOUSE_FILTER_STOP if on_screen else Control.MOUSE_FILTER_IGNORE
		control.focus_mode=Control.FOCUS_ALL if on_screen else Control.FOCUS_NONE
		if is_instance_valid(pin["leader"]):pin["leader"].modulate.a=control.modulate.a
		if is_instance_valid(pin["caption"]):pin["caption"].modulate.a=control.modulate.a

func respond(cue: Dictionary) -> void:
	speaker=cue.get("actor","")
	voice_age=0
	if speaking_camera:aim()
	voice_duration=clampf(str(cue.get("text","")).length()/7.5,1.2,15.0)

func face_pose(talking: bool,yaw_head: float,pitch_head: float) -> void:
	witness.look_toward(yaw_head,pitch_head,0)
	var blink:=maxf(0,1-absf(fmod(elapsed+.72,4.61)-.115)/.11)
	for id in ["LeftLid","RightLid"]:
		(witness.joints[id] as MeshInstance3D).set_blend_shape_value(0,blink)
	var articulation:=clampf(.37+.35*sin(12.7*voice_age)+.25*sin(20.6*voice_age),0,1) if talking and voice_age<voice_duration else 0.0
	(witness.joints["Mouth"] as MeshInstance3D).set_blend_shape_value(0,articulation)

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	if active and speaking_camera!=speaking:
		speaking_camera=speaking
		aim()
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	if active and not motion:
		if travelling:finish_walk()
		if elapsed!=0:
			elapsed=0
			voice_age=voice_duration
			pose_witness(false)
			view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	super.update_room(delta,active,motion,speaking)

func animate_scene(delta: float,speaking: bool) -> void:
	elapsed+=delta
	voice_age+=delta
	advance_walk(delta)
	pose_witness(speaking)

func pose_witness(_speaking: bool) -> void:
	pass
