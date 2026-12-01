class_name HeroPerformer
extends Node3D
## The articulated characters share joint names and metres. All grip targets are in actor space.
var curtain_rows: Array[MeshInstance3D]=[]
var sovereign_lids: MeshInstance3D
var sovereign_eyes: ShaderMaterial
var witness_eyes: ShaderMaterial
var eye_center: Vector3
var joints: Dictionary[String, Node3D] = {}

static func create(role: String) -> HeroPerformer:
	var source := "res://assets/models/hero_%s.glb" % role
	var actor := (load(source) as PackedScene).instantiate() as Node3D
	actor.set_script(HeroPerformer)
	var performer := actor as HeroPerformer
	for part in performer.find_children("*", "MeshInstance3D", true, false):
		performer.joints[str(part.name)] = part
	if role=="emperor":
		var head:=performer.joints["Head"] as MeshInstance3D
		head.mesh=FieldAssets.mesh("xianyang_sovereign_head")
		performer.sovereign_eyes=ShaderMaterial.new()
		performer.sovereign_eyes.shader=preload("res://shaders/imperial_eyes.gdshader")
		performer.sovereign_eyes.set_shader_parameter("iris",preload("res://assets/models/materials/xianyang_iris.jpg"))
		performer.bind_sovereign_eyes()
		performer.sovereign_lids=MeshInstance3D.new()
		performer.sovereign_lids.mesh=FieldAssets.mesh("xianyang_sovereign_lids")
		head.add_child(performer.sovereign_lids)
		var pendents:=performer.joints["Pendents"] as MeshInstance3D
		pendents.mesh=null
		for edge:float in [-.1575,.1260]:
			var row:=MeshInstance3D.new()
			row.mesh=FieldAssets.mesh("xianyang_crown_curtain")
			pendents.add_child(row)
			row.position=Vector3(0,.3819,edge)-pendents.position
			performer.curtain_rows.append(row)
	if role=="shahe":
		(performer.joints["Head"] as MeshInstance3D).mesh=FieldAssets.mesh("shahe_registered_head")
		performer.bind_witness_eyes(Vector3(.034,.144,.086),.64)
		(performer.joints["LeftLid"] as MeshInstance3D).mesh=FieldAssets.mesh("shahe_left_lid")
		(performer.joints["RightLid"] as MeshInstance3D).mesh=FieldAssets.mesh("shahe_right_lid")
		(performer.joints["Mouth"] as MeshInstance3D).mesh=FieldAssets.mesh("shahe_mouth")
	if role=="meng_quay":
		var head:=performer.joints["Head"] as MeshInstance3D
		head.mesh=FieldAssets.mesh("meng_quay_registered_head")
		head.position.y-=.022
		performer.bind_witness_eyes(Vector3(.029,.141,.071),.46)
		performer.witness_eyes.set_shader_parameter("sclera_grade",Vector3(1.10,1.04,1.31))
		performer.witness_eyes.set_shader_parameter("cornea",Vector3(.032,.016,.136))
		(performer.joints["LeftLid"] as MeshInstance3D).mesh=FieldAssets.mesh("meng_quay_left_lid")
		(performer.joints["RightLid"] as MeshInstance3D).mesh=FieldAssets.mesh("meng_quay_right_lid")
		(performer.joints["Mouth"] as MeshInstance3D).mesh=FieldAssets.mesh("meng_quay_mouth")
	if performer.joints.has("SittingHem"):
		performer.joints["SittingHem"].hide()
	return performer

func sovereign_blink(clock: float) -> void:
	var blink:=maxf(0.,1.-absf(fposmod(clock+.53,4.17)-.135)/.108)
	sovereign_lids.set_blend_shape_value(0,blink)

func bind_sovereign_eyes() -> void:
	var head:=joints.Head as MeshInstance3D
	for i in head.mesh.get_surface_count():
		if head.mesh.surface_get_material(i).resource_name=="Imperial eyes":
			head.set_surface_override_material(i,sovereign_eyes)
			break

func bind_witness_eyes(center: Vector3, saturation: float) -> void:
	var head := joints.Head as MeshInstance3D
	for surface in head.mesh.get_surface_count():
		if head.mesh.surface_get_material(surface).resource_name == "Witness eyes":
			eye_center = center
			witness_eyes = ShaderMaterial.new()
			witness_eyes.shader = preload("res://shaders/witness_eyes.gdshader")
			witness_eyes.set_shader_parameter("eye_atlas",preload("res://assets/models/materials/brown_iris.png"))
			witness_eyes.set_shader_parameter("iris_saturation",saturation)
			head.set_surface_override_material(surface,witness_eyes)
			break

func aim_witness_eyes(target: Vector3) -> void:
	if witness_eyes == null:
		return
	var local: Vector3 = joints.Head.to_local(target)
	for sign in [-1.0,1.0]:
		var ray := local - Vector3(eye_center.x * sign,eye_center.y,eye_center.z)
		var angle := Vector2(ray.x,-ray.y) / maxf(.24,ray.z)
		var shift := (angle * Vector2(.103,.090)).clamp(Vector2(-.064,-.042),Vector2(.064,.056))
		witness_eyes.set_shader_parameter("left_gaze" if sign < 0.0 else "right_gaze",shift)

func blink_witness(amount: float) -> void:
	for id in ["LeftLid","RightLid"]:
		var lid := joints[id] as MeshInstance3D
		if lid.get_blend_shape_count() > 1 and lid.mesh.get_blend_shape_name(1) == &"MidBlink":
			# Follow the globe in two arcs so the closed lid lies flat past the iris.
			lid.set_blend_shape_value(0,maxf(0.0,2.0*amount-1.0))
			lid.set_blend_shape_value(1,1.0-absf(2.0*amount-1.0))
		else:
			lid.set_blend_shape_value(0,amount)

func look_at_memorial(target: Vector3) -> void:
	var local: Vector3=joints.Head.to_local(target)
	for side in [-1,1]:
		var ray: Vector3=(local-Vector3(.036*side,.1472,.090)).normalized()
		var offset:=Vector2(ray.x*.012,ray.y*.012).limit_length(.0047)
		sovereign_eyes.set_shader_parameter("left_offset" if side<0 else "right_offset",offset)

func look_toward(yaw: float, pitch: float, sway: float) -> void:
	joints["Head"].rotation = Vector3(pitch, yaw, sway * .16)
	if not curtain_rows.is_empty():
		for row in curtain_rows:
			row.rotation=Vector3(-pitch*.96,0,-sway*.19)
	elif joints.has("Pendents"):
		joints["Pendents"].rotation = Vector3(-pitch * .81, 0, -sway * .62)

func walk(phase: float, amount: float) -> void:
	for side in ["Left", "Right"]:
		var swing := sin(phase) * (1.0 if side == "Right" else -1.0)
		joints[side + "Leg"].rotation.x = -.32 * swing * amount
		joints[side + "Shin"].rotation.x = .37 * maxf(0, -swing) * amount
		joints[side + "Foot"].rotation.x = .12 * swing * amount
		joints[side + "Arm"].rotation.x = .21 * swing * amount
		joints[side + "Forearm"].rotation.x = -.12 - .14 * maxf(swing, 0) * amount

func sit() -> void:
	joints["StandingHem"].hide()
	joints["SittingHem"].show()
	for side in ["Left", "Right"]:
		joints[side + "Leg"].rotation.x = -1.29
		joints[side + "Shin"].rotation.x = 1.28

func reach(side: String, wrist_target: Vector3, pole: Vector3) -> void:
	var upper := joints[side + "Arm"]
	var lower := joints[side + "Forearm"]
	var hand := joints[side + "Hand"]
	var first := lower.position
	var second := hand.position
	var shoulder := upper.position
	var axis := shoulder.direction_to(wrist_target)
	var distance := clampf(shoulder.distance_to(wrist_target), absf(first.length() - second.length()) + .001, first.length() + second.length() - .001)
	var along := (first.length_squared() - second.length_squared() + distance * distance) / (2 * distance)
	var lateral := (pole - shoulder).slide(axis).normalized()
	var elbow := shoulder + axis * along + lateral * sqrt(maxf(0, first.length_squared() - along * along))
	var upper_rotation := Quaternion(first.normalized(), shoulder.direction_to(elbow))
	var lower_rotation := Quaternion(second.normalized(), elbow.direction_to(shoulder + axis * distance))
	upper.quaternion = upper_rotation
	lower.quaternion = upper_rotation.inverse() * lower_rotation
	hand.quaternion = lower_rotation.inverse()

func grip(side: String) -> Node3D:
	return joints[side + "Hand"]
