class_name Caravanserai
extends RefCounted
## The street looks east from the dyers' stalls to the harbour gate.
const ORIGIN := Vector3(-8.2,.28,-1.5)
const EYE := ORIGIN + Vector3(0,.88,0)
const AIM := EYE + Vector3(7.5,.6496,0)
const FOV := 40.0
const GATE_DEPTH := 13.0
const GATE_CENTER := 3.08
# In local metres. The pose exporter uses these same stride length and sample count.
const STRIDE := .69
const GAIT_SAMPLES := 12
const STEP_PERIOD := 1.12

var camels: Array[MeshInstance3D] = []
var camel_origins: Array[Vector3] = []
var camel_steps := PackedFloat32Array()
var camel_arrival := -1.0
var last_frame_time := -1.0
var last_reduced_motion := false
var skipped_walk := false

func arrive(board: TerrainBoard, across: float, depth: float, scale_value: float, heading: float, steps: float) -> void:
	var animal := MeshInstance3D.new()
	animal.name = "PackCamel%d" % (camels.size()+1)
	animal.mesh = FieldAssets.mesh("caravan_camel_pace")
	var at := location(across,depth)
	at.y = board.height_at(at.x,at.z)
	animal.transform = Transform3D(Basis(Vector3.UP,heading-PI*.5).scaled(Vector3.ONE*scale_value),at)
	board.add_child(animal)
	camels.append(animal)
	camel_origins.append(at)
	camel_steps.append(steps)

func begin_visit(clock: float) -> void:
	if camel_arrival<0.0:
		camel_arrival=clock

func animate(board: TerrainBoard, clock: float) -> void:
	if clock==last_frame_time and board.reduced_motion==last_reduced_motion:
		return
	last_frame_time=clock
	last_reduced_motion=board.reduced_motion
	skipped_walk=skipped_walk or board.reduced_motion
	for i in camels.size():
		var animal := camels[i]
		var elapsed := maxf(0.0,clock-camel_arrival-.32-i*.52)
		var walking := clampf(elapsed/STEP_PERIOD,0,camel_steps[i])
		if camel_arrival<0.0:
			walking=0.0
		if skipped_walk:
			walking=camel_steps[i]
		var at := camel_origins[i]-animal.basis.z*(walking*STRIDE)
		at.y=board.height_at(at.x,at.z)
		animal.position=at
		if animal.get_blend_shape_count()<=GAIT_SAMPLES:
			continue
		var activity := smoothstep(0,.22,walking)*(1.0-smoothstep(camel_steps[i]-.25,camel_steps[i],walking))
		var frame := fposmod(walking+i*.33,1.0)*GAIT_SAMPLES
		var sample := floori(frame)
		var weight := frame-sample
		for j in GAIT_SAMPLES:
			var blend := float(j==sample)*(1.0-weight)+float(j==(sample+1)%GAIT_SAMPLES)*weight
			animal.set_blend_shape_value(j,activity*blend)
		var rest := .52+.43*sin(clock*1.34+i*1.9)
		animal.set_blend_shape_value(GAIT_SAMPLES,0.0 if board.reduced_motion else (1.0-activity)*rest)


static func location(across: float, depth: float) -> Vector3:
	return ORIGIN+Vector3(depth,0,across)

static func furnish(board: TerrainBoard, model: String, across: float, depth: float, size: float, yaw: float) -> void:
	board.instance(model,location(across,depth),size,yaw-PI*.5)

static func build(board: TerrainBoard) -> void:
	var orientation:=Transform3D(Basis(Vector3.UP,-PI*.5),ORIGIN)
	for model in ["caravanserai_gate","caravanserai_galleries","caravanserai_harbour_street"]:
		var shell:=MeshInstance3D.new()
		shell.mesh=FieldAssets.mesh(model)
		shell.name=model
		shell.transform=orientation
		board.add_child(shell)
		var geometry:=TriangleMesh.new()
		geometry.create_from_faces(orientation*shell.mesh.get_faces())
		board.camera_obstacles.append(geometry)

	# The gate faces the square. A break in the southern gallery leads down to the old quay.
	furnish(board,"souk_carpet_shop",-.84,2.34,1.0,0.0)
	furnish(board,"souk_coppersmith",1.67,2.58,1.0,0.0)
	for stall: Vector4 in [Vector4(-2.05,5.35,.82,1.74),Vector4(-1.30,9.48,.69,1.79),
			Vector4(-1.03,11.28,.62,1.79),Vector4(-.72,12.59,.73,.15),Vector4(4.69,11.39,.63,-1.63)]:
		furnish(board,"souk_dyer",stall.x,stall.y,stall.z,stall.w)
	for stall: Vector4 in [Vector4(-1.60,7.63,.77,1.76),Vector4(.64,12.52,.64,-.06),Vector4(5.84,8.65,.69,-1.53)]:
		furnish(board,"souk_potter",stall.x,stall.y,stall.z,stall.w)
	for tree: Vector4 in [Vector4(-1.39,7.57,.77,.2),Vector4(2.90,6.22,1.09,-2.27),
			Vector4(-3.27,11.27,.88,1.73),Vector4(-.18,15.79,.77,.4),Vector4(.77,17.15,.68,2.3),
			Vector4(5.35,14.25,.83,1.42),Vector4(6.60,11.40,1.01,2.51),Vector4(-4.07,15.71,.91,-1.19)]:
		furnish(board,"date_palm",tree.x,tree.y,tree.z,tree.w)
	board.market = Caravanserai.new()
	board.market.arrive(board,.68,7.60,.455,-1.30,3.5)
	board.market.arrive(board,2.70,8.12,.50,2.95,1.90)
	# Each pair faces a seller or the display. Leave the through route open.
	populate_street(board)
	quay(board)
	guild_quay(board)

static func align_formation(root: Node3D) -> void:
	# Keep a three-abreast escort inside the jambs while the convoy passes.
	var depth:=root.position.x-ORIGIN.x
	var mix_amount:=smoothstep(GATE_DEPTH-1.8,GATE_DEPTH-.65,depth)*(1.0-smoothstep(GATE_DEPTH+1.55,GATE_DEPTH+2.5,depth))
	if mix_amount<=0.0:return
	var center:=ORIGIN.z+GATE_CENTER
	var flank:=clampf(root.position.z-center,-1.1,1.1)
	root.position.z=lerpf(root.position.z,center+flank*.20,mix_amount)
	var heading:=-PI*.5 if -sin(root.rotation.y)>=0.0 else PI*.5
	root.rotation.y=lerp_angle(root.rotation.y,heading,mix_amount)

static func populate_street(board: TerrainBoard) -> void:
	var groups := {
		"souk_trader":[Vector4(-2.32,5.50,.44,1.29),Vector4(-1.93,7.75,.41,1.96),
			Vector4(-1.30,9.33,.42,1.68),Vector4(.32,12.64,.41,1.1),Vector4(5.38,10.55,.42,-1.63)],
		"souk_customer":[Vector4(-1.19,5.90,.42,-1.88),Vector4(-.96,6.54,.41,2.16),
			Vector4(-.97,8.04,.43,-1.52),Vector4(-.58,10.83,.41,-1.8),
			Vector4(-.22,12.18,.46,3.04),Vector4(3.92,10.41,.43,1.66),
			Vector4(4.27,11.44,.42,2.27),Vector4(5.76,13.92,.42,-2.35)],
		"souk_assistant":[Vector4(-2.08,6.40,.38,.45),Vector4(-1.65,8.51,.42,-.20),
			Vector4(-1.01,11.40,.39,1.74),Vector4(1.18,11.83,.41,-1.52),
			Vector4(4.39,9.96,.41,-.32),Vector4(4.89,12.18,.41,-2.05)],
		"guild_wharf_carrier":[Vector4(4.59,13.63,.42,.24),Vector4(-.13,14.65,.43,2.75)]
	}
	for asset in groups:
		for person: Vector4 in groups[asset]:
			furnish(board,asset,person.x,person.y,person.z,person.w)

static func quay(board: TerrainBoard) -> void:
	# One long unloading platform with beams and mooring piles out in the water.
	for j in range(7):
		var bank:=location(6.58+j*.11,6.55)
		board.block(Vector3(bank.x,.17+j*.007,bank.z),Vector3(4.7,.18,.12),Color("#b89e7e"))
	for i in range(31):
		var depth:=4.15+i*.19
		var where:=location(7.60,depth)
		for j in range(2):
			var p:=Vector3(where.x,.20,where.z+(j-.5)*.78)
			board.block(p,Vector3(.178,.065,.775),Color("#91775a").lightened(.024*sin(i*3.1+j)))
	for i in range(6):
		var top:=location(7.6,4.25+i*1.08)
		for offset in [-.63,.63]:
			board.block(Vector3(top.x,-.24,top.z+offset),Vector3(.12,1.11,.12),Color("#574637"))
	var vessel:=location(8.99,6.58)
	var frame:=Basis(Vector3.UP,PI*.53).scaled(Vector3.ONE*.56)
	board.static_models.get_or_add("harbor_sailing_junk",[]).append(Transform3D(frame,Vector3(vessel.x,-.24,vessel.z)))
	for j in range(3):
		furnish(board,"crate",6.46+j*.24,4.78+.12*sin(j),.47,j*.24)

# The guild's shore office occupies the break between the southern galleries and the old wharf.
# Its two bays face the water. Office, cargo and quay share the same scale as the map's porters.
static func guild_quay(board: TerrainBoard) -> void:
	var origin := location(6.24, 4.93)
	origin.y = ORIGIN.y + .024
	var basis := Basis(Vector3.UP, -2.436).scaled(Vector3.ONE * .31)
	var pier := Vector3(2.5884, 0, .22225)
	var transform := Transform3D(basis, origin - basis * pier)
	var arcade := MeshInstance3D.new()
	arcade.name = "GuildQuaysideArcade"
	arcade.mesh = FieldAssets.mesh("guild_quayside_arcade")
	arcade.transform = transform
	board.add_child(arcade)
	var solid := TriangleMesh.new()
	solid.create_from_faces(transform * arcade.mesh.get_faces())
	board.camera_obstacles.append(solid)
	# Move the close-view desk forward into the shortened landside bay.
	var desk := transform.translated_local(Vector3(.649, 0, -.761) * 1.42)
	var accounts := MeshInstance3D.new()
	accounts.name = "GuildAccounts"
	accounts.mesh = FieldAssets.mesh("guild_accounts")
	accounts.transform = desk
	board.add_child(accounts)
	var merchant := HeroPerformer.create("shahe")
	accounts.add_child(merchant)
	MerchantGuildView.seat_merchant(merchant)
	merchant.aim_witness_eyes(accounts.to_global(MerchantGuildView.RIGHT_TALLY))
	for part: MeshInstance3D in merchant.find_children("*", "MeshInstance3D", true, false):
		part.visibility_range_end = 5.0

	var lifting_bay := transform.translated_local(Vector3(-2.31, 0, -.60) + Vector3(.649, 0, -.761) * .96)
	board.guild_lifters = MeshInstance3D.new()
	board.guild_lifters.mesh = FieldAssets.mesh("guild_quay_lifters")
	board.guild_lifters.transform = lifting_bay
	board.add_child(board.guild_lifters)

static func toggle_quay_view(board: TerrainBoard) -> void:
	board.at_guild_quay = not board.at_guild_quay
	if not board.at_guild_quay:
		board.set_scenic_camera(EYE, AIM)
		return
	var office := board.get_node("GuildQuaysideArcade") as MeshInstance3D
	var along := Vector3(.76113, 0, .64860)
	var seaward := Vector3(.64860, 0, -.76113)
	var base := Vector3(2.5884, 0, .22225)
	var eye := base - along * .83 + seaward * 7.8 + Vector3.UP * 2.65
	var focus := base - along * 2.6 + seaward * .48 + Vector3.UP * 1.78
	board.set_scenic_camera(office.to_global(eye), office.to_global(focus))
