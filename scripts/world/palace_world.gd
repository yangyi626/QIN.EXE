class_name PalaceWorld
extends Node3D
## Real third-person locomotion/camera and proximity; never changes campaign state.
signal interaction_requested(id: String)
signal movement_observed
const SPEED := 4.6
const DEFAULT_PITCH := 0.045
const TARGETS := {
	"zhao":Vector3(-4,0,0),"meng":Vector3(4,0,-1),
	"yan":Vector3(-4,0,-4),
	"accounts":Vector3(7.70,0,-5.45),"desk":Vector3(0,0,-9.65),
	"terminal":XianyangHall.RELAY,"door":Vector3(0,0,12)
}
var player: CharacterBody3D
var avatar: Node3D
var camera: Camera3D
var hall: XianyangHall
var solid_footprints: Array[Rect2] = []
var dispatches: Dictionary[String, MeshInstance3D] = {}
var target_id := "zhao"
var active := false
var blocked := false
var yaw := 0.0
var pitch := DEFAULT_PITCH
var distance := 6.8
var orbiting := false
var click_destination := Vector3.ZERO
var walking_to_click := false
var click_interaction := ""
var walk_time := 0.0
var moving := false
var travel := 0.0
var last_sent_position := Vector3.ZERO
var marker: MeshInstance3D
var destination_marker: MeshInstance3D
var target_label: Label3D
var actors: Dictionary = {}
var interaction_points: Dictionary = {}
var gold: StandardMaterial3D
var time := 0.0
var last_snapshot := -1.0
var pickup_flash := 0.0
var input_enabled := true
var orbit_pixels := Vector2.ZERO
var navigation_grid: AStarGrid2D
var path_points: Array[Vector3] = []
var path_index := 0
var grouped_at_accounts := false
var npc_bodies: Dictionary = {}
var staging: Tween
var material_cache: Dictionary = {}
var software_renderer := false
var adapter := ""
var waiting_for_discussion := false

func _ready() -> void:
	name = "WalkablePalace"
	adapter=RenderingServer.get_video_adapter_name()
	if OS.has_feature("web"):
		var web_adapter: Variant=JavaScriptBridge.eval("(()=>{const gl=document.querySelector('canvas')?.getContext('webgl2');const ext=gl?.getExtension('WEBGL_debug_renderer_info');return ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'';})()",true)
		if web_adapter is String and not web_adapter.is_empty():adapter=web_adapter
	software_renderer="swiftshader" in adapter.to_lower() or "llvmpipe" in adapter.to_lower() or "software" in adapter.to_lower()
	gold = material(Color("#ad8852"),0.46,0.47)
	hall = XianyangHall.new()
	add_child(hall)
	hall.furnish(true, not software_renderer)
	build_collisions()
	build_player()
	build_people()
	build_targets()
	build_navigation()
	update_camera(1.0)
	set_physics_process(false)

func material(color: Color, metallic: float=0.0, roughness: float=0.7) -> StandardMaterial3D:
	var key:=str(color)+str(metallic)+str(roughness)
	if material_cache.has(key):return material_cache[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metallic
	m.roughness = roughness
	if software_renderer:m.shading_mode=BaseMaterial3D.SHADING_MODE_PER_VERTEX
	material_cache[key]=m
	return m

func mesh(parent: Node3D, shape: Mesh, pos: Vector3, mat: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = shape
	m.material_override = mat
	parent.add_child(m)
	m.position = pos
	return m

func cylinder(parent: Node3D,pos: Vector3,bottom: float,top: float,height: float,mat: Material,sides: int=16) -> MeshInstance3D:
	var shape := CylinderMesh.new()
	shape.bottom_radius = bottom
	shape.top_radius = top
	shape.height = height
	shape.radial_segments = sides
	shape.rings = 0
	return mesh(parent,shape,pos,mat)

func solid(center: Vector3, dimensions: Vector3, blocks_path: bool = true) -> StaticBody3D:
	var body := StaticBody3D.new()
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = dimensions
	collision.shape = shape
	body.add_child(collision)
	body.position = center
	body.collision_layer = 3
	add_child(body)
	if blocks_path:
		var half_size := Vector2(dimensions.x, dimensions.z) * 0.5
		solid_footprints.append(Rect2(Vector2(center.x, center.z) - half_size, half_size * 2.0).grow(0.34))
	return body

func build_collisions() -> void:
	solid(Vector3(0, -0.20, 0), Vector3(23.5, 0.40, 36), false)
	for side in [-1, 1]:
		solid(Vector3(side * 11.32, 3.6, -0.8), Vector3(0.4, 7.2, 36.0))
		for i in XianyangHall.PILLAR_Z.size():
			var z:float=XianyangHall.PILLAR_Z[i]
			var suffix:="West" if side<0 else "East"
			var column:=hall.find_child("Column%d%s"%[i,suffix],true,false) as MeshInstance3D
			var width:=column.scale.x
			solid(Vector3(column.position.x, .195, z), Vector3(1.66*width, .39, 1.66*width))
			solid(Vector3(column.position.x, 3.25, z), Vector3(1.22*width, 5.80, 1.22*width), false)
	solid(Vector3(0, 3.5, -18.4), Vector3(23, 7.0, .45))
	var survey:=hall.find_child("RouteTable",true,false) as MeshInstance3D
	var bounds:=survey.get_aabb()
	solid(survey.position+bounds.get_center(),bounds.size)
	solid(Vector3(0, .52, -11.25), Vector3(3.56, .90, 1.24))
	solid(Vector3(7.82, .52, -6.05), Vector3(2.81, .90, 1.24))
	solid(Vector3(0, 1.0, -12.21), Vector3(.92, 1.3, .84))
	for fixture_name in ["RouteHearth","RouteLantern"]:
		var fixture:=hall.find_child(fixture_name,true,false) as MeshInstance3D
		var footprint:=fixture.transform*fixture.get_aabb()
		solid(footprint.get_center(),footprint.size)
	solid(XianyangHall.HEARTH + Vector3.UP * 1.10, Vector3(1.48, 2.20, 1.48))
	solid(XianyangHall.RELAY + Vector3.UP * 1.55, Vector3(1.35, 3.10, 1.35))
	# A continuous sloped collider follows the four 14.2 cm nosings up to the dais.
	var ramp := solid(Vector3(0, .221, -12.57), Vector3(8.76, .15, 1.57), false)
	ramp.rotation.x = atan2(.568, 1.47)
	solid(Vector3(0, .284, -16.0), Vector3(8.72, .568, 5.47), false)

func floor_height(at: Vector3) -> float:
	if absf(at.x) < 4.36:
		return clampf((-at.z - 11.85) / 1.47, 0, 1) * 0.568
	return 0.0

func restored_position(at: Vector3) -> Vector3:
	# Saves authored against the former column grid can lie inside a new plinth.
	if not navigation_grid:
		return at
	for radius in range(0, 8):
		for dx in range(-radius, radius + 1):
			for dz in range(-radius, radius + 1):
				if maxi(absi(dx), absi(dz)) != radius:
					continue
				var candidate := at + Vector3(dx * 0.5, 0, dz * 0.5)
				var cell := Vector2i(roundi(candidate.x * 2), roundi(candidate.z * 2))
				if navigation_grid.is_in_boundsv(cell) and not navigation_grid.is_point_solid(cell):
					candidate.y = floor_height(candidate) + .05
					return candidate
	return Vector3(0, .05, 7)

func figure(role: String,robe_color: Color) -> Node3D:
	if role in ["emperor", "zhao", "meng"]:
		var performer := HeroPerformer.create("meng_quay" if role == "meng" else role)
		performer.name = role
		if role == "emperor": performer.scale = Vector3.ONE * 1.11
		return performer
	var model_id: String = {"meng":"senior","yan":"senior","attendant":"attendant"}.get(role,"young")
	var scene := load("res://assets/models/court_%s.glb" % model_id) as PackedScene
	var figure_root := scene.instantiate() as Node3D
	figure_root.name = role
	if role in ["yan","attendant"]:
		var robe := figure_root.get_node("Robe") as MeshInstance3D
		for surface in robe.mesh.get_surface_count():
			var fabric := robe.mesh.surface_get_material(surface) as StandardMaterial3D
			if fabric and fabric.resource_name in ["Ash silk","Black silk"]:
				var dyed := fabric.duplicate() as StandardMaterial3D
				dyed.albedo_color = robe_color.lightened(0.18)
				robe.set_surface_override_material(surface,dyed)
	# Court portraits face +Z, which is also the forward direction of the
	# existing conversation and locomotion controller.
	figure_root.scale = Vector3.ONE * 1.06
	return figure_root

func build_player() -> void:
	player = CharacterBody3D.new()
	player.name = "EmperorController"
	player.position = Vector3(0,0.05,7)
	player.floor_snap_length = 0.4
	player.floor_max_angle = deg_to_rad(48)
	add_child(player)
	var collision := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.33
	capsule.height = 1.9
	collision.shape = capsule
	collision.position.y = 0.96
	player.add_child(collision)
	avatar = figure("emperor",Color("#17262c"))
	avatar.rotation.y = PI
	player.add_child(avatar)
	camera = Camera3D.new()
	camera.fov = 53
	camera.near = 0.15
	camera.far = 70
	add_child(camera)
	camera.current = true
	var player_label := world_label("秦始皇 · 你",Vector3(0,2.7,0),Color("#e7ca8b"))
	player_label.hide()
	player.add_child(player_label)
	last_sent_position = player.position

func world_label(text: String,pos: Vector3,color: Color) -> Label3D:
	var label := Label3D.new()
	label.text = text
	label.position = pos
	label.font = load("res://assets/fonts/NotoSansCJKsc-Regular.otf")
	label.font_size = 32
	label.pixel_size = 0.007
	label.modulate = color
	label.outline_size = 10
	label.outline_modulate = Color("#151c20")
	label.layers = 8
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.no_depth_test = false
	return label

func build_people() -> void:
	for id in ["zhao","meng","yan"]:
		var colors := {"zhao":Color("#343c43"),"meng":Color("#686359"),"yan":Color("#513436")}
		var person := figure(id,colors[id])
		person.position = TARGETS[id]
		person.rotation.y = 0.4 if id == "zhao" else -0.5
		add_child(person)
		actors[id] = person
		var label := world_label({"zhao":"赵明","meng":"蒙毅","yan":"严高"}[id],Vector3(0,0.2,0),Color("#e6ddc9"))
		person.add_child(label)
		if person is HeroPerformer:
			var dispatch := MeshInstance3D.new()
			dispatch.mesh = FieldAssets.mesh("yumen_dispatch")
			person.add_child(dispatch)
			dispatches[id] = dispatch
			XianyangHall.hold_dispatch(person, dispatch, id, time, false)
		var static_body := StaticBody3D.new()
		static_body.position = person.position+Vector3(0,1,0)
		var shape := CollisionShape3D.new()
		var sphere_shape := SphereShape3D.new()
		sphere_shape.radius = 0.52
		shape.shape = sphere_shape
		static_body.add_child(shape)
		add_child(static_body)
		npc_bodies[id]=static_body
	for x in [-8,8]:
		var guard := figure("guard",Color("#28292b"))
		guard.position = Vector3(x,0,10)
		guard.rotation.y = PI
		add_child(guard)
		cylinder(guard,Vector3(0.6,1.4,0),0.025,0.025,2.8,gold,8)
	for side in [-1,1]:
		for z in [3.8,7.3]:
			var attendant:=figure("attendant",Color("#403d38") if z<5 else Color("#393f45"))
			attendant.position=Vector3(side*6.7,0,z)
			attendant.rotation.y=side*0.38
			add_child(attendant)

func build_targets() -> void:
	for id in TARGETS:
		interaction_points[id] = TARGETS[id]
		if id in ["accounts","desk","terminal"]:
			var label := world_label({"accounts":"账案 · 粮数与路报","desk":"御案 · 拟诏盖玺","terminal":"2076 · 视界"}[id],TARGETS[id]+Vector3(0,2.0,0),Color("#d3c299"))
			add_child(label)
	var ring_mat := material(Color("#e4c076"))
	ring_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring_mat.emission_enabled = true
	ring_mat.emission = Color("#cba565")
	var torus := TorusMesh.new()
	torus.inner_radius = 0.58
	torus.outer_radius = 0.64
	marker = mesh(self,torus,Vector3.ZERO,ring_mat)
	marker.position.y = 0.06
	destination_marker = mesh(self,torus,Vector3.ZERO,material(Color("#80d6ce")))
	destination_marker.scale = Vector3.ONE*0.5
	destination_marker.hide()
	target_label = world_label("下一步",Vector3.ZERO,Color("#efd096"))
	add_child(target_label)
	set_target("zhao")

func build_navigation() -> void:
	navigation_grid=AStarGrid2D.new()
	navigation_grid.region=Rect2i(-21,-28,43,57)
	navigation_grid.cell_size=Vector2(0.5,0.5)
	navigation_grid.diagonal_mode=AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	navigation_grid.update()
	for x in range(-21,22):
		for z in range(-28,29):
			var p:=Vector2(x*0.5,z*0.5)
			var solid:=false
			for footprint in solid_footprints:
				if footprint.has_point(p):
					solid = true
					break
			for npc in actors:
				var pos: Vector3=target_point(npc)
				if p.distance_to(Vector2(pos.x,pos.z))<0.9:solid=true
			navigation_grid.set_point_solid(Vector2i(x,z),solid)

func set_target(id: String) -> void:
	if id!=target_id:waiting_for_discussion=false
	target_id = id
	var available := TARGETS.has(id)
	marker.visible = available
	target_label.visible = false
	if available:
		marker.position = target_point(id)+Vector3(0,0.06,0)
		target_label.position = target_point(id)+Vector3(0,3.18,0)
		target_label.text = "◆ 目标"

func target_point(id: String) -> Vector3:
	if id in actors:return actors[id].position
	return TARGETS.get(id,Vector3.ZERO)

func stage_discussion(grouped: bool) -> void:
	if grouped==grouped_at_accounts:return
	grouped_at_accounts=grouped
	if staging!=null and staging.is_valid():staging.kill()
	staging=create_tween().set_parallel(true)
	for id in actors:
		if id=="yan":continue
		var destination: Vector3=Vector3(3.5,0,-5.1) if id=="zhao" else Vector3(9.30,0,-4.12)
		if not grouped:destination=TARGETS[id]
		staging.tween_property(actors[id],"position",destination,1.5)
		npc_bodies[id].position=destination+Vector3(0,1,0)

func discussion_ready() -> bool:
	return staging==null or not staging.is_valid() or not staging.is_running()

func activate(value: bool) -> void:
	active = value
	set_physics_process(value)
	if not value:
		waiting_for_discussion = false
		orbiting = false
		walking_to_click = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func start_walk(destination: Vector3, interaction: String="") -> void:
	if blocked: return
	# Courtiers move to the accounts during this audience. Route around their
	# current bodies rather than the places they stood at the start of the game.
	build_navigation()
	click_destination = Vector3(clampf(destination.x,-10.5,10.5),0,clampf(destination.z,-14.0,13.8))
	var start:=Vector2i(roundi(player.position.x*2),roundi(player.position.z*2))
	var end:=Vector2i(roundi(click_destination.x*2),roundi(click_destination.z*2))
	if navigation_grid.is_in_boundsv(start):navigation_grid.set_point_solid(start,false)
	if not navigation_grid.is_in_boundsv(start) or not navigation_grid.is_in_boundsv(end) or navigation_grid.is_point_solid(end):return
	var ids:=navigation_grid.get_id_path(start,end)
	path_points.clear()
	for point in ids:path_points.append(Vector3(point.x*0.5,0,point.y*0.5))
	if path_points.is_empty():return
	path_points.append(click_destination)
	path_index=mini(1,path_points.size()-1)
	walking_to_click = true
	click_interaction = interaction
	destination_marker.position = click_destination + Vector3.UP * (floor_height(click_destination) + .065)
	destination_marker.show()

func walk_to_target() -> void:
	if not TARGETS.has(target_id):return
	if not discussion_ready():
		waiting_for_discussion=true
		return
	waiting_for_discussion=false
	var destination: Vector3 = target_point(target_id)
	if target_id == "accounts": destination=Vector3(7.66,0,-4.62)
	if target_id == "desk": destination=Vector3(0,0,-8.2)
	if target_id == "terminal": destination = XianyangHall.RELAY + Vector3(0, 0, 1.39)
	if actors.has(target_id):
		var to_player := (player.position-destination).normalized()
		if to_player.length()<0.1: to_player=Vector3.BACK
		destination += to_player*1.35
	start_walk(destination,target_id)

func can_interact() -> bool:
	return TARGETS.has(target_id) and player.position.distance_to(target_point(target_id)) < 2.5 and not blocked

func interact() -> void:
	if not active or blocked:return
	if can_interact():
		walking_to_click = false
		destination_marker.hide()
		interaction_requested.emit(target_id)

func handle_key(event: InputEventKey) -> bool:
	if not active or event.echo or not event.pressed:return false
	if event.keycode == KEY_E:
		interact()
		return true
	if event.keycode == KEY_R and not blocked:
		yaw=avatar.rotation.y-PI
		return true
	return false

func handle_mouse(event: InputEvent) -> void:
	if not active or blocked:return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_RIGHT: orbiting=event.pressed
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP: distance=clampf(distance-0.6,4.3,10)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN: distance=clampf(distance+0.6,4.3,10)
		elif event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			var from := camera.project_ray_origin(event.position)
			var dir := camera.project_ray_normal(event.position)
			var space := get_world_3d().direct_space_state
			var q := PhysicsRayQueryParameters3D.create(from,from+dir*65)
			q.exclude = [player.get_rid()]
			var hit := space.intersect_ray(q)
			if not hit.is_empty():
				var p: Vector3 = hit["position"]
				if TARGETS.has(target_id) and p.distance_to(target_point(target_id))<2.8:walk_to_target()
				elif p.y<0.4:start_walk(p)
	elif event is InputEventMouseMotion and orbiting:
		yaw -= event.relative.x*0.006
		pitch = clampf(pitch+event.relative.y*0.004,0.15,0.8)

func _physics_process(delta: float) -> void:
	time += delta
	if waiting_for_discussion and discussion_ready() and not blocked:walk_to_target()
	var axis := Vector2.ZERO
	if not blocked and input_enabled:
		axis = Vector2(float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))-float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)),float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN))-float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)))
	var direction := Vector3.ZERO
	if axis.length()>0.01:
		waiting_for_discussion=false
		walking_to_click = false
		destination_marker.hide()
		direction = Vector3(axis.x,0,axis.y).rotated(Vector3.UP,yaw).normalized()
	elif walking_to_click and not blocked:
		var goal: Vector3=path_points[path_index] if path_index<path_points.size() else click_destination
		var gap := goal-player.position
		gap.y=0
		if gap.length()<0.18 and path_index<path_points.size()-1:
			path_index+=1
		elif gap.length()<0.18 or (not click_interaction.is_empty() and can_interact()):
			walking_to_click = false
			destination_marker.hide()
			if not click_interaction.is_empty():interact()
		else:direction=gap.normalized()
	var previous := player.position
	player.velocity.x = direction.x*SPEED
	player.velocity.z = direction.z*SPEED
	if not player.is_on_floor():player.velocity.y -= 16*delta
	else:player.velocity.y = -0.1
	player.move_and_slide()
	player.position.x = clampf(player.position.x,-10.8,10.8)
	player.position.z = clampf(player.position.z,-14.3,14.0)
	if player.position.y < -0.5:player.position.y=0.05
	moving = direction.length()>0.1 and player.position.distance_to(previous)>0.003
	if moving:
		travel += player.position.distance_to(previous)
		walk_time += delta*8
		avatar.rotation.y = lerp_angle(avatar.rotation.y,atan2(direction.x,direction.z),minf(delta*10,1))
		movement_observed.emit()
	avatar.position.y = absf(sin(walk_time))*0.035 if moving else sin(time*1.8)*0.008
	var emperor := avatar as HeroPerformer
	emperor.sovereign_blink(time)
	emperor.walk(walk_time, 1.0 if moving else 0.0)
	emperor.look_toward(sin(time * .64) * .033, sin(time * .83) * .012, sin(walk_time) * .032 if moving else .0)
	for id in actors:
		var person: Node3D=actors[id]
		var relative:=player.position-person.position
		if relative.length()<8:
			person.rotation.y=lerp_angle(person.rotation.y,atan2(relative.x,relative.z),minf(delta*2,1))
		if person is HeroPerformer:
			XianyangHall.hold_dispatch(person, dispatches[id], id, time, blocked and id == target_id)
		elif blocked and id==target_id:
			person.get_node("RightArm").rotation.x=-0.4+sin(time*1.4)*0.1
		else:person.get_node("RightArm").rotation.x=sin(time*1.2)*0.015
	if TARGETS.has(target_id):marker.position=target_point(target_id)+Vector3(0,0.06,0)
	marker.scale = Vector3.ONE*(1+sin(time*3)*0.08)
	hall.animate(time)
	update_camera(delta)
	if time-last_snapshot>0.2:
		last_snapshot=time
		trace()

func update_camera(delta: float) -> void:
	var focus := player.position+Vector3(0,1.82,0)
	var offset := Vector3(0,sin(pitch)*distance+0.35,cos(pitch)*distance).rotated(Vector3.UP,yaw)
	var desired := focus+offset
	desired.x = clampf(desired.x,-10.9,10.9)
	desired.z = clampf(desired.z,-14.6,14.7)
	desired.y = clampf(desired.y,2.2,5.0)
	var candidate := desired if delta>=1 else camera.position.lerp(desired,1-exp(-delta*9))
	var query := PhysicsRayQueryParameters3D.create(focus, candidate, 2)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		candidate = hit.position - focus.direction_to(candidate) * .25
	camera.position = candidate
	camera.look_at(focus)
	hall.reflect(camera, time)

func trace() -> void:
	if OS.has_feature("web"):
		var targets := {}
		for id in TARGETS:
			var p: Vector3 = target_point(id)+Vector3(0,1,0)
			if not camera.is_position_behind(p):
				var s := camera.unproject_position(p)
				var scale:=1440.0/get_viewport().get_visible_rect().size.x
				targets[id] = [s.x*scale,s.y*scale]
		JavaScriptBridge.eval("window.qinPalace=%s;" % JSON.stringify({"active":active,"blocked":blocked,"player":[player.position.x,player.position.y,player.position.z],"camera":[camera.position.x,camera.position.y,camera.position.z],"yaw":yaw,"target":target_id,"near":can_interact(),"travel":travel,"moving":moving,"targets":targets,"fps":Engine.get_frames_per_second(),"renderer":adapter,"software_renderer":software_renderer}),true)
