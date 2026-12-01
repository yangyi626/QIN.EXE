class_name EuropeValley
extends Node3D
## The surveyed reach above the transport roads is visible from the stream and the town.
const EYE := Vector3(-2.15,.73,-6.8)
const AIM := EYE + Vector3(0,.6552,-8.0)
const FOV := 44.0
const FAR_PIER := Vector3(-8.22,9.05,-62.7)
const AXIS := Vector3(.497,0,.86774)
const SPAN := 3.08
const BAYS := 17
const FALL := .006
const HALL_SITE := Vector3(11.46,0,-.19)
const HALL_ANGLE := -2.12
const HALL_SCALE := .49
const VIEWS := ["河谷全景","水道桥下","城外驿路"]
var view_index := 0
var at_footing := false
var creek_stone := ShaderMaterial.new()
var pier_stone := ShaderMaterial.new()
var council: RomanCouncil
var camera_solids: Array[Dictionary]=[]

static func pier_top(i: int) -> Vector3:
	return FAR_PIER + AXIS * SPAN * i - Vector3.UP * FALL * i

func build(board: TerrainBoard) -> void:
	name="EuropeRiverValley"
	creek_stone.shader=preload("res://shaders/europe_creek_stone.gdshader")
	creek_stone.set_shader_parameter("limestone",preload("res://assets/models/environment/europe_travertine.jpg"))
	creek_stone.set_shader_parameter("weathering",preload("res://assets/models/environment/europe_lichen_rock.jpg"))
	creek_stone.set_shader_parameter("pits",preload("res://assets/models/environment/europe_travertine_n.jpg"))
	pier_stone.shader=preload("res://shaders/europe_pier_stone.gdshader")
	pier_stone.set_shader_parameter("limestone",preload("res://assets/models/environment/europe_travertine.jpg"))
	pier_stone.set_shader_parameter("pores",preload("res://assets/models/environment/europe_travertine_n.jpg"))
	pier_stone.set_shader_parameter("lichen",preload("res://assets/models/environment/europe_lichen_rock.jpg"))
	var hills:=MeshInstance3D.new()
	hills.name="LimestoneWatershed"
	hills.mesh=FieldAssets.mesh("europe_valley_ranges")
	hills.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var ridges:=hills.mesh.surface_get_material(0).duplicate() as StandardMaterial3D
	ridges.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	hills.material_override=ridges
	add_child(hills)
	board.static_models.get_or_add("europe_bluff",[]).append(Transform3D.IDENTITY)
	build_aqueduct(board)
	build_settlements(board)
	plant_valley(board)
	for model: String in ["europe_stream_oak","europe_bluff","europe_aqueduct_arch","europe_aqueduct_pier","europe_courtyard_house","europe_hill_tower"]:
		var mesh:=FieldAssets.mesh(model)
		var shape:=mesh.generate_triangle_mesh()
		for pose: Transform3D in board.static_models.get(model,[]):
			camera_solids.append({"box":pose*mesh.get_aabb(),"inverse":pose.affine_inverse(),"shape":shape})
	var shell:=FieldAssets.mesh("roman_council_hall")
	camera_solids.append({"box":council.transform*shell.get_aabb(),"inverse":council.transform.affine_inverse(),"shape":shell.generate_triangle_mesh()})

func clear_camera(eye: Vector3,focus: Vector3) -> Vector3:
	var direction:=eye.direction_to(focus)
	var inside:=eye+direction*.85
	for solid in camera_solids:
		var bounds: AABB=solid["box"]
		if not bounds.grow(.12).has_point(eye) and not bounds.has_point(inside):continue
		var inverse: Transform3D=solid["inverse"]
		var hit: Dictionary=solid["shape"].intersect_segment(inverse*inside,inverse*(eye-direction*.08))
		if not hit.is_empty():
			var surface: Vector3=inverse.affine_inverse()*hit["position"]
			eye=surface+direction*.12
	return eye

func weather_piers(board: TerrainBoard,batch: MultiMesh,poses: Array) -> void:
	var stonework:=batch.mesh.duplicate() as ArrayMesh
	for face in stonework.get_surface_count():
		if stonework.surface_get_material(face).resource_name=="Dressed travertine":
			stonework.surface_set_material(face,pier_stone)
	batch.mesh=stonework
	batch.use_colors=true
	batch.use_custom_data=true
	batch.instance_count=poses.size()
	for i in poses.size():
		var p: Vector3=poses[i].origin
		var grade_x:=board.height_at(p.x+.5,p.z)-board.height_at(p.x-.5,p.z)
		var grade_z:=board.height_at(p.x,p.z+.5)-board.height_at(p.x,p.z-.5)
		var elevation:=p.y-board.height_at(p.x,p.z)
		batch.set_instance_color(i,Color.WHITE)
		batch.set_instance_custom_data(i,Color(clampf((elevation+1.)/6.,0.,1.),.5+grade_x/6.,.5+grade_z/6.,1.))

func build_aqueduct(board: TerrainBoard) -> void:
	var along:=AXIS.normalized()
	var basis:=Basis(along,Vector3.UP,along.cross(Vector3.UP))
	var deck:=basis
	deck.x.y=-FALL/SPAN
	var ground:=board.terrain.mesh.generate_triangle_mesh()
	for i in range(BAYS+1):
		var top:=pier_top(i)
		var spring:=top-Vector3.UP*2.36
		if i<BAYS:
			board.static_models.get_or_add("europe_aqueduct_arch",[]).append(Transform3D(deck,top))
		var grade:=board.height_at(top.x,top.z)
		var foot:=Vector3(top.x,grade+.34,top.z)
		# Set the upper plinth above the turf. On the steep abutments keep the
		# whole bottom course embedded, including its downhill outside corner.
		for side:float in [-.58,0.,.58]:
			for face:float in [-.75,0.,.75]:
				var corner:=foot+basis*Vector3(side,0,face)
				var hit:=ground.intersect_segment(corner+Vector3.UP*5,corner-Vector3.UP*5)
				if not hit.is_empty():foot.y=minf(foot.y,hit.position.y+1.29-.14)
		var base:=foot.y+.27
		if base>=spring.y:continue
		board.static_models.get_or_add("europe_aqueduct_foot",[]).append(Transform3D(basis,foot))
		plant_pier_toe(board,ground,basis,foot,i)
		board.static_models.get_or_add("europe_aqueduct_impost",[]).append(Transform3D(basis,spring))
		var height:=spring.y-.16-base
		if height<=0:continue
		var count:=ceili(height)
		var lift:=height/count
		var shaft:=basis*Basis.from_scale(Vector3(1,lift,1))
		for course in count:
			var origin:=Vector3(top.x,base+(course+1)*lift,top.z)
			board.static_models.get_or_add("europe_aqueduct_pier",[]).append(Transform3D(shaft.rotated(Vector3.UP,PI) if (course+i)%2 else shaft,origin))

func plant_pier_toe(board: TerrainBoard,ground: TriangleMesh,basis: Basis,foot: Vector3,index: int) -> void:
	var random:=RandomNumberGenerator.new()
	random.seed=941+index*183
	for patch in 9:
		var bearing:=random.randf_range(-PI,PI)
		var edge:=Vector3(cos(bearing),0,sin(bearing))
		var radius:=1.0/maxf(absf(edge.x)/.59,absf(edge.z)/.76)
		var toe:=edge*(radius+random.randf_range(.16,.83))
		var ledge:=index%3!=0 and patch%4==1
		for blade in random.randi_range(3,8):
			var local:=toe+Vector3(random.randfn(0,.19),0,random.randfn(0,.16))
			if absf(local.x)<.60 and absf(local.z)<.77:continue
			var spot:=foot+basis*local
			var hit:=ground.intersect_segment(spot+Vector3.UP*5,spot-Vector3.UP*5)
			if hit.is_empty():continue
			var chip:=blade%4==0 or (ledge and blade==1)
			var model: String="europe_stream_slab" if chip else ("europe_bank_seedgrass" if patch%3==0 else "europe_bank_fescue")
			var scale_value:=random.randf_range(.13,.39) if chip else random.randf_range(.46,.99)
			if ledge and blade==0:scale_value=random.randf_range(.58,1.08)
			var orient:=Basis(Vector3.UP,random.randf_range(-PI,PI))
			if chip:
				orient=Basis(Quaternion(Vector3.UP,Vector3(hit.normal).normalized()))*orient
			spot=hit.position
			spot.y-=.022*scale_value if chip else .009
			board.static_models.get_or_add(model,[]).append(Transform3D(orient.scaled(Vector3.ONE*scale_value),spot))

func build_settlements(board: TerrainBoard) -> void:
	var random:=RandomNumberGenerator.new()
	random.seed=207614
	# Tile roofs step down the west bank. The cadastral lanes leave clear space between plots.
	for row in 4:
		for lot in 6:
			var x:=-12.1-lot*1.73+random.randf_range(-.27,.27)
			var z:=-43.5+row*2.21+random.randf_range(-.36,.36)
			if absf(x-board.river_x(z))<ExpeditionLandscape.river_width("europe",z)*1.84:continue
			board.instance("europe_courtyard_house",Vector3(x,0,z),random.randf_range(.76,1.07),.18+random.randf_range(-.33,.33))
			if lot%3==1:board.instance("europe_cypress",Vector3(x-.90,0,z+.70),random.randf_range(.78,1.16),x)
	board.instance("europe_hill_tower",Vector3(-14.8,0,-49.8),.92,.21)
	for i in 27:
		var z:=random.randf_range(-64.5,-43)
		var x:=random.randf_range(-17.7,-9.25)
		if absf(board.river_x(z)-x)<ExpeditionLandscape.river_width("europe",z)*1.35:continue
		board.instance("europe_courtyard_house",Vector3(x,0,z),random.randf_range(.62,1.1),random.randf_range(-.43,.4))
	for i in 31:
		var z:=random.randf_range(-59,-28.2)
		var x:=board.river_x(z)+(1 if i%2 else -1)*random.randf_range(3.1,6.7)
		board.instance("europe_cypress",Vector3(x,0,z),random.randf_range(.43,1.01),z)
	for site: Vector4 in [Vector4(-9.3,2.52,.71,-.3),Vector4(2.60,-6.35,.77,.2),Vector4(4.90,-7.0,.62,.41),
			Vector4(5.18,3.62,.69,-.27),Vector4(5.44,-4.9,.65,-.15),Vector4(12.8,2.31,.81,-.35),
			Vector4(13.24,-2.52,.87,.71),Vector4(14.5,1.09,.93,-.9)]:
		board.instance("europe_courtyard_house",Vector3(site.x,0,site.y),site.z,site.w)
	board.instance("europe_hill_tower",Vector3(6.87,0,-5.66),.67,.42)
	council=RomanCouncil.new()
	council.name="MunicipalCouncil"
	council.position=Vector3(HALL_SITE.x,board.height_at(HALL_SITE.x,HALL_SITE.z),HALL_SITE.z)
	council.rotation.y=HALL_ANGLE
	council.scale=Vector3.ONE*HALL_SCALE
	add_child(council)
	for i in 5:
		board.instance("europe_dry_stone_wall",Vector3(-13.4-i*2.44,0,-31.2-.48*i),.77,.18)
	for i in 6:
		var p:=Vector3(1.52+random.randf_range(-1.2,1.21),0,-20.87+random.randf_range(-1.64,1.64))
		board.instance("europe_grazing_sheep",p,random.randf_range(.54,.70),random.randf_range(-2.8,2.8))
	var shepherd:=Vector3(-.16,board.height_at(-.16,-21.08),-21.08)
	MonsoonValley.attendant(board,"worker",shepherd,.40,-.55)

func plant_valley(board: TerrainBoard) -> void:
	var random:=RandomNumberGenerator.new()
	random.seed=51437
	board.static_models.get_or_add("europe_stream_oak",[]).append(Transform3D.IDENTITY)
	board.instance("europe_ancient_oak",Vector3(13.6,0,-6.81),.81,.16)
	for i in 62:
		var z:=random.randf_range(-53,-13)
		var x:=random.randf_range(-34,-15) if i%3 else random.randf_range(12.5,31)
		if absf(board.river_x(z)-x)<3.1:continue
		board.instance("europe_pasture_oak",Vector3(x,0,z),random.randf_range(.67,1.47),random.randf_range(-PI,PI))
	# Orchard clumps gather at the limestone foundations; the conduit stays visible above them.
	for i in 54:
		var pier:=pier_top(random.randi_range(0,14))
		var p:=pier+Vector3(random.randf_range(-2.8,2.8),0,random.randf_range(-2.9,2.9))
		var inspection:=pier_top(10)+Vector3(-4.1,0,2.1)
		var around:=Vector2(p.x,p.z)
		var nearest:=Geometry2D.get_closest_point_to_segment(around,Vector2(inspection.x,inspection.z),Vector2(pier_top(9).x,pier_top(9).z))
		if around.distance_to(nearest)<2.0:continue
		var tree_size:=random.randf_range(.25,.57)
		var tree_turn:=random.randf_range(-PI,PI)
		var station:=clampi(roundi((p-FAR_PIER).dot(AXIS)/SPAN),0,BAYS)
		var trunk:=p-pier_top(station)
		if absf(trunk.dot(AXIS))<1.0 and absf(trunk.dot(AXIS.cross(Vector3.UP)))<1.25:continue
		board.instance("europe_pasture_oak",p,tree_size,tree_turn)
	for i in 3:
		board.instance("europe_dry_stone_wall",Vector3(2.44+i*1.93,0,-16.92-.46*i),.61,.24)
	for p: Vector3 in [Vector3(-7.7,0,1.6),Vector3(-10.7,0,1.9),Vector3(3.9,0,4.04),Vector3(11.8,0,3.94),Vector3(13.6,0,-2.31)]:
		board.instance("europe_cypress",p,.77,p.x)
	# Alternating shallow gravel bars, with smaller stones at the waterline.
	for i in 860:
		var z:=random.randf_range(-52,-7.6)
		var width:=ExpeditionLandscape.river_width("europe",z)
		var edge:=random.randf_range(.66,1.89)
		var x:=board.river_x(z)+(-1.0 if i%2 else 1.0)*width*edge
		var size_3d:=random.randf_range(.10,.45)
		var turn:=random.randf_range(-PI,PI)
		var bar:=.5+.5*sin(.77*z+1.8*sin(z*.26)+signf(x-board.river_x(z))*1.9)
		var slab:=i%4==0
		if slab:
			size_3d*=.76+.86*bar
			turn=.52+.41*sin(z*.43)+turn*.16
		elif i%13==0:
			size_3d*=1.55
		else:
			size_3d*=.42+.65*bar
		board.instance("europe_stream_slab" if slab else "europe_stream_boulder",Vector3(x,0,z),size_3d,turn,-.043*size_3d)
	for i in 1250:
		var z:=random.randf_range(-40,-7.5)
		var x:=board.river_x(z)+(-1.0 if i%2 else 1.0)*random.randf_range(1.27,13.4)*ExpeditionLandscape.river_width("europe",z)
		if board.height_at(x,z)<-.12:continue
		board.instance("europe_meadow_tuft",Vector3(x,0,z),random.randf_range(.30,.83),random.randf_range(-PI,PI),-.014)

func next_view(board: TerrainBoard) -> void:
	view_index=(view_index+1)%VIEWS.size()
	at_footing=false
	frame_view(board)

func toggle_footing(board: TerrainBoard) -> void:
	if view_index!=1:return
	at_footing=not at_footing
	frame_view(board)

func frame_view(board: TerrainBoard) -> void:
	var eye:=EYE
	var aim:=AIM
	if view_index==1 and at_footing:
		var pier:=pier_top(9)
		var along:=AXIS.normalized()
		eye=pier+along*5.5+along.cross(Vector3.UP)*3.7
		eye.y=board.height_at(eye.x,eye.z)+1.30
		aim=pier-along*1.1
		aim.y=board.height_at(pier.x,pier.z)+1.90
	elif view_index==1:
		var pier:=pier_top(10)
		eye=Vector3(pier.x-4.1,0,pier.z+2.1)
		eye.y=board.height_at(eye.x,eye.z)+.95
		aim=pier_top(9)-Vector3.UP*2.9
	elif view_index==2:
		eye=board.node_position("watch")+Vector3(-.86,1.05,.76)
		aim=Vector3(HALL_SITE.x,board.height_at(HALL_SITE.x,HALL_SITE.z)+.95,HALL_SITE.z)
	board.set_scenic_camera(eye,aim)
