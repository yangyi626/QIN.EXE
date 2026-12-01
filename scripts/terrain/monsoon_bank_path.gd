class_name MonsoonBankPath
extends RefCounted
## The western strand leads to the third riser of the existing infirmary stairs.
const CENTRES := [Vector2(-1.81,7.24),Vector2(-1.28,7.62),Vector2(-.80,8.22),
		Vector2(-.18,8.83),Vector2(.69,9.58),Vector2(1.17,9.96),Vector2(1.58,10.45),
		Vector2(1.94,11.12),Vector2(1.91,11.83),Vector2(1.38,12.55)]
const TREADS := ["monsoon_path_flag","monsoon_path_shale","monsoon_path_cobble"]

static func center_x(z: float) -> float:
	for i in range(1,CENTRES.size()):
		var a: Vector2 = CENTRES[i-1]
		var b: Vector2 = CENTRES[i]
		if z<=b.y: return lerpf(a.x,b.x,clampf((z-a.y)/(b.y-a.y),0,1))
	return CENTRES.back().x

static func offset(x: float,z: float) -> float:
	return absf(x-center_x(z))*.79

static func wear(x: float,z: float) -> float:
	if z<7.0 or z>12.8: return 0
	var ends := smoothstep(7.0,7.27,z)*(1.-smoothstep(12.45,12.8,z))
	return ends*(1.-smoothstep(.33,.56,offset(x,z)))

static func grade(x: float,z: float,bed: float) -> float:
	if z<6.85 or z>13.05 or x< -3.3 or x>3.65:return bed
	var shoulder := offset(x,z)
	var ends := smoothstep(6.85,7.26,z)*(1.-smoothstep(12.45,13.05,z))
	var shelf := .307-.105*minf(z-7.24,4.17)-.044*(x-center_x(z))
	return lerpf(bed,shelf,ends*(1.-smoothstep(.31,.98,shoulder)))

static func build(board: TerrainBoard,ground: TriangleMesh) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 24119
	# Leave enough daylight between the root clusters to read the worn centre and the low risers.
	for species: String in ["monsoon_bank_slab","monsoon_bank_boulder","monsoon_taro","monsoon_fern","monsoon_bank_shrub"]+MonsoonValley.BANK_CANES:
		var remaining: Array = []
		var footprint := FieldAssets.mesh(species).get_aabb().size
		for pose: Transform3D in board.static_models.get(species,[]):
			var p := pose.origin
			var radius := .09 if species in MonsoonValley.BANK_CANES else .37*maxf(footprint.x,footprint.z)
			if p.z<7.09 or p.z>12.75 or offset(p.x,p.z)>.48+radius*pose.basis.x.length():remaining.append(pose)
		if not remaining.is_empty():board.static_models[species]=remaining
		else:board.static_models.erase(species)
	var route := Curve2D.new()
	for i in CENTRES.size():
		var tangent: Vector2 = (CENTRES[mini(i+1,CENTRES.size()-1)]-CENTRES[maxi(0,i-1)])*.105
		route.add_point(CENTRES[i],-tangent,tangent)
	route.bake_interval = .04
	var distance := .11
	var row := 0
	while distance<route.get_baked_length()-.09:
		var mid := route.sample_baked(distance)
		var along := (route.sample_baked(distance+.07)-route.sample_baked(distance-.07)).normalized()
		var across := Vector2(along.y,-along.x)
		var breadth := rng.randf_range(.53,.76)
		var run := rng.randf_range(.17,.31)
		var shift := rng.randf_range(-.072,.072)
		if row%5 in [1,4]:
			var split := rng.randf_range(.39,.61)
			tread(board,ground,mid+across*(shift-breadth*(1.-split)*.5),along,breadth*split-.013,run,row,rng)
			tread(board,ground,mid+across*(shift+breadth*split*.5)+along*.024,along,breadth*(1.-split)-.014,run*.91,row+1,rng)
		else:
			tread(board,ground,mid+across*shift,along,breadth,run,row,rng)
		distance+=run+rng.randf_range(.044,.16)
		row+=1
	for i in range(110):
		var d := rng.randf_range(.14,route.get_baked_length()-.08)
		var mid := route.sample_baked(d)
		var axis := (route.sample_baked(d+.05)-route.sample_baked(d-.05)).normalized()
		var side := 1. if i%2 else -1.
		var at := mid+axis.orthogonal()*side*rng.randf_range(.36,.71)
		var probe := Vector3(at.x,0,at.y)
		var hit := ground.intersect_segment(probe+Vector3.UP*6,probe+Vector3.DOWN*3)
		if hit.is_empty() or hit.position.y<MonsoonValley.WATERLINE+.02:continue
		var yaw := rng.randf_range(0,TAU)
		var size_value := rng.randf_range(.55,1.22)
		if i%12==2:
			MonsoonValley.at_level(board,"monsoon_fern",hit.position,.60*size_value,yaw)
		else:
			MonsoonValley.at_level(board,"monsoon_path_sedge",hit.position,size_value,yaw)
	for shoal_z: float in [7.91,8.76,9.68,10.19,11.30]:
		var inland := center_x(shoal_z)
		var river := board.river_x(shoal_z)
		for k in 11:
			var x := (river+inland)*.5
			if board.height_at(x,shoal_z)>MonsoonValley.WATERLINE:inland=x
			else:river=x
		for n in range(9):
			var reach := rng.randf_range(-.27,.38)
			var probe := Vector3(inland+reach,0,shoal_z+rng.randf_range(-.25,.25))
			var hit := ground.intersect_segment(probe+Vector3.UP*6,probe+Vector3.DOWN*3)
			if hit.is_empty() or absf(hit.position.y-MonsoonValley.WATERLINE)>.25:continue
			var radius := rng.randf_range(.21,.59) if n in [0,1] else rng.randf_range(.09,.25)
			var bedding := Basis(Vector3.UP,.51+rng.randf_range(-.31,.31))*Basis(Vector3.FORWARD,-.17)
			bedding *= Basis.from_scale(Vector3(radius*1.32,radius*.95,radius*.83))
			var block := "monsoon_bank_boulder" if n%3!=1 else "monsoon_bank_slab"
			board.static_models.get_or_add(block,[]).append(Transform3D(bedding,hit.position+Vector3.UP*radius*.025))
	var foot := MonsoonValley.VERANDA
	MonsoonValley.at_level(board,"monsoon_shore_walk",foot,1.,MonsoonValley.HOUSE_ANGLE)

static func tread(board: TerrainBoard,ground: TriangleMesh,mid: Vector2,along: Vector2,
		width: float,run: float,index: int,rng: RandomNumberGenerator) -> void:
	var ray := Vector3(mid.x,0,mid.y)
	var hit := ground.intersect_segment(ray+Vector3.UP*6,ray+Vector3.DOWN*3)
	if hit.is_empty():return
	var bearing := atan2(along.x,along.y)+rng.randf_range(-.13,.13)
	var cross_axis := Vector3.RIGHT.rotated(Vector3.UP,bearing)
	var long_axis := Vector3.BACK.rotated(Vector3.UP,bearing)
	# Follow the measured crossfall at this stone, especially where the strand
	# rejoins the ungraded ground at either end.
	var cross_slope := ground_slope(ground,ray,cross_axis,width*.35)
	var long_slope := ground_slope(ground,ray,long_axis,run*.33)
	cross_axis.y = clampf(cross_slope,-.50,.50)
	long_axis.y = clampf(long_slope,-.38,.38)
	var up := long_axis.cross(cross_axis).normalized()
	var frame := Basis(cross_axis.normalized(),up,cross_axis.normalized().cross(up))
	frame *= Basis.from_scale(Vector3(width,rng.randf_range(.82,1.20),run))
	var position: Vector3 = hit.position+Vector3.UP*rng.randf_range(-.012,.008)
	board.static_models.get_or_add(TREADS[index%TREADS.size()],[]).append(Transform3D(frame,position))

static func ground_slope(ground: TriangleMesh,center: Vector3,axis: Vector3,radius: float) -> float:
	var a := center-axis*radius
	var b := center+axis*radius
	var low := ground.intersect_segment(a+Vector3.UP*6,a+Vector3.DOWN*3)
	var high := ground.intersect_segment(b+Vector3.UP*6,b+Vector3.DOWN*3)
	if low.is_empty() or high.is_empty():return 0
	return (high.position.y-low.position.y)/(2*radius)
