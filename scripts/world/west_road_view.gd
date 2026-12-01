class_name WestRoadView
extends FieldInvestigationView
## Inspects the same crossing, cart and bank used by the supply column.
const EYE := Vector3(3.67,1.23,-3.29)
const FOCUS := Vector3(1.53,-.36,1.52)
const CREEK_EYE := Vector3(-1.13,-1.51,-3.68)
const CREEK_FOCUS := Vector3(.09,-.56,1.84)
const ROAD_REPORT := Vector3(.29,.77,-.425)
const TRADE_MAP := Vector3(-.27,.745,-.429)
var below_bridge := false
var chapter: Dictionary
var board: TerrainBoard
var repaired:=false
var elapsed:=0.0

func build_scene() -> void:
	board=TerrainBoard.new()
	view_3d.add_child(board)
	board.build(chapter,{"prepared":{"bridge":true} if repaired else {}},false,true)
	board.set_process(false)
	for marker: Node3D in board.markers.values():marker.hide()
	camera=Camera3D.new()
	camera.fov=49.0
	camera.near=.045
	camera.far=board.camera.far
	view_3d.add_child(camera)
	camera.current=true
	var route_map:=MeshInstance3D.new()
	route_map.mesh=FieldAssets.mesh("yumen_trade_chart")
	route_map.transform=YumenPass.survey_cart_pose().translated_local(TRADE_MAP)
	view_3d.add_child(route_map)
	for id in ["road","trade"]:
		var focus:=YumenPass.cart_point(ROAD_REPORT if id=="road" else TRADE_MAP)
		var lens_offset:=YumenPass.survey_cart_pose().basis*Vector3(.035,.16,-.59)
		proof_views[id]=[focus+lens_offset,focus,43.]

func set_repaired(value: bool) -> void:
	if repaired==value:return
	repaired=value
	if repaired:board.visible_preparations["bridge"]=true
	else:board.visible_preparations.erase("bridge")
	board.refresh_bridge()
	if below_bridge:refresh_reflection()
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func set_below_bridge(value: bool) -> void:
	if below_bridge==value:return
	below_bridge=value
	yaw=0.0
	board.water_material.set_shader_parameter("reflect_bridge",below_bridge)
	for pin in pins:
		var visible_here: bool=not below_bridge or pin["id"]=="look"
		pin.button.visible=visible_here
		if is_instance_valid(pin.caption):pin.caption.visible=visible_here
		if is_instance_valid(pin.leader):pin.leader.visible=visible_here
	aim()
	if view_3d.render_target_update_mode==SubViewport.UPDATE_DISABLED:
		view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE

func aim() -> void:
	var focus := CREEK_FOCUS if below_bridge else FOCUS
	var eye := CREEK_EYE if below_bridge else EYE
	camera.fov=43.8 if below_bridge else 53.0
	camera.position=focus+(eye-focus).rotated(Vector3.UP,yaw*(.11 if below_bridge else .29))
	camera.look_at(focus)
	if below_bridge:refresh_reflection()
	project_points()

func refresh_reflection() -> void:
	board.reflect_stream(camera,YumenPass.water_level(YumenPass.SITES.bridge.y))

func point_at(id: String) -> Vector3:
	if id=="road":return YumenPass.cart_point(ROAD_REPORT)
	if id=="trade":return YumenPass.surface_at(YumenPass.TRADER)+Vector3.UP*.46
	return board.node_position("bridge")+Vector3(-.73,.14,-.34).rotated(Vector3.UP,YumenPass.BRIDGE_ANGLE)

func next_label() -> String:
	return "回桥头核查" if below_bridge else "沿溪看桥底"

func walk_next(_reduce_motion: bool) -> void:
	set_below_bridge(not below_bridge)
	view_3d.render_target_update_mode=SubViewport.UPDATE_ONCE
	station_changed.emit()

func inspect_bridge(parent: Control,rect: Rect2) -> void:
	var center:=board.node_position("bridge")
	still_view(parent,rect,center+Vector3(1.72,.83,-2.34),center+Vector3(.04,-.20,0),44)

func animate_scene(delta: float,_speaking: bool) -> void:
	elapsed+=delta
	board.water_material.set_shader_parameter("field_time",elapsed)
	board.animate_wind(elapsed)
