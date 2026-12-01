class_name FieldInvestigationView
extends TextureRect
## A persistent location with camera-projected evidence and shared pause/touch controls.
signal station_changed
var view_3d: SubViewport
var camera: Camera3D
var yaw:=0.0
var can_look:=true
var dragging:=false
var touch_index:=-1
var pins: Array[Dictionary]=[]
var proof_views: Dictionary={}
var proof_details: Dictionary={}
var court_voice_left:=0.0

func _ready() -> void:
	expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode=TextureRect.STRETCH_SCALE
	mouse_filter=Control.MOUSE_FILTER_PASS
	view_3d=SubViewport.new()
	view_3d.own_world_3d=true
	view_3d.size=Vector2i(size)
	view_3d.msaa_3d=Viewport.MSAA_2X
	view_3d.render_target_update_mode=SubViewport.UPDATE_WHEN_VISIBLE
	add_child(view_3d)
	texture=view_3d.get_texture()
	build_scene()
	aim()

func build_scene() -> void:
	pass

func respond(_cue: Dictionary) -> void:
	pass

func stage_cue(cue: Dictionary,_reduced_motion: bool) -> void:
	respond(cue)
	court_voice_left=clampf(str(cue.get("text","")).length()/7.5,1.2,15.0)

func stop_court_cue() -> void:
	court_voice_left=0.0

func play_court(delta: float,active: bool,motion: bool) -> void:
	update_room(delta,active,motion,court_voice_left>0.0)
	if active:court_voice_left=maxf(0.0,court_voice_left-delta)

func next_label() -> String:
	return ""

func walk_next(_reduce_motion: bool) -> void:
	pass

func is_walking() -> bool:
	return false

func bind_point(id: String,button: Button,caption: Label,leader: Line2D,offset: Vector2) -> void:
	pins.append({"id":id,"button":button,"caption":caption,"leader":leader,"offset":offset})
	project_points()

func project_points() -> void:
	for pin in pins:
		var at:=position+camera.unproject_position(point_at(pin["id"]))*size/Vector2(view_3d.size)
		var center: Vector2=at+pin["offset"]
		center=center.clamp(Vector2(38,132),Vector2(size.x-38,size.y-168))
		pin["button"].position=center-pin["button"].size*.5
		if is_instance_valid(pin["caption"]):pin["caption"].position=center+Vector2(-55,27)
		if is_instance_valid(pin["leader"]):pin["leader"].points=PackedVector2Array([at,center])

func aim() -> void:
	pass

func point_at(_id: String) -> Vector3:
	return Vector3.ZERO

func turn(radians: float) -> void:
	yaw=clampf(yaw+radians,-.71,.71)
	aim()
	if view_3d.render_target_update_mode==SubViewport.UPDATE_DISABLED:view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func _gui_input(event: InputEvent) -> void:
	if not can_look:return
	if event is InputEventMouseButton and event.button_index==MOUSE_BUTTON_RIGHT:
		dragging=event.pressed
		if event.double_click:
			yaw=0
			aim()
		accept_event()
	elif event is InputEventMouseMotion and dragging:
		turn(-event.relative.x*.003)
		accept_event()
	elif event is InputEventScreenTouch and (touch_index==-1 or touch_index==event.index):
		touch_index=event.index if event.pressed else -1
	elif event is InputEventScreenDrag and event.index==touch_index:
		turn(-event.relative.x*.003)
		accept_event()

func update_room(delta: float,active: bool,motion: bool,speaking: bool) -> void:
	can_look=active and not speaking
	if not can_look:
		dragging=false
		touch_index=-1
	if not active or not motion:
		if view_3d.render_target_update_mode==SubViewport.UPDATE_WHEN_VISIBLE:view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
		return
	view_3d.render_target_update_mode=SubViewport.UPDATE_WHEN_VISIBLE
	animate_scene(delta,speaking)

func animate_scene(_delta: float,_speaking: bool) -> void:
	pass

func proof_closeup(id: String,annotation: bool) -> Array:
	return proof_details.get(id,proof_views.get(id,[])) if annotation else proof_views.get(id,[])

func show_proof_object(id: String,parent: Control,annotation: bool=false,rect:=Rect2(995,219,370,363)) -> bool:
	var shot:=proof_closeup(id,annotation)
	if shot.is_empty():return false
	still_view(parent,rect,shot[0],shot[1],shot[2])
	return true

func still_view(parent: Control,rect: Rect2,eye: Vector3,focus: Vector3,field_of_view: float) -> void:
	var picture:=TextureRect.new()
	picture.position=rect.position
	picture.size=rect.size
	picture.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	picture.mouse_filter=Control.MOUSE_FILTER_IGNORE
	parent.add_child(picture)
	var closeup:=SubViewport.new()
	closeup.size=Vector2i(rect.size)
	closeup.world_3d=view_3d.find_world_3d()
	closeup.render_target_update_mode=SubViewport.UPDATE_ONCE
	picture.add_child(closeup)
	var lens:=Camera3D.new()
	lens.fov=field_of_view
	lens.position=eye
	closeup.add_child(lens)
	lens.look_at(focus,Vector3.UP)
	lens.current=true
	picture.texture=closeup.get_texture()
