class_name MonsoonBankRoots
extends RefCounted
## Exposed roots follow the surveyed slope from an existing tree all the way into the silt.

static func build(board: TerrainBoard, parent: Node3D, trees: Array[Vector3]) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bark := StandardMaterial3D.new()
	bark.albedo_texture = preload("res://assets/models/environment/europe_trunk.jpg")
	bark.albedo_color = Color("#928269")
	bark.roughness = .87
	st.set_material(bark)
	for i in trees.size():
		var tree := trees[i]
		for branch in 4:
			var angle := -.98 + .66 * branch + .14 * sin(i + branch * 2.4)
			var direction := Vector2(cos(angle), sin(angle))
			var span := (.94 + .22 * sin(i * 2.1 + branch * 1.35)) * tree.z
			var trunk := Vector2(tree.x,tree.y)
			var fork := root(st,board,trunk,direction,span,.073*tree.z,.21*tree.z,branch*1.9,0.0)
			var fork_xz := Vector2(fork.x,fork.z)
			root(st,board,fork_xz,direction.rotated(.55 if branch%2==0 else -.67),span*.48,
					.030*tree.z,0.0,branch,fork.y-board.height_at(fork.x,fork.z))
	st.generate_normals()
	st.index()
	var exposed := MeshInstance3D.new()
	exposed.name = "ExposedBankRoots"
	exposed.layers = MonsoonValley.REFLECTION_LAYER
	exposed.mesh = st.commit()
	parent.add_child(exposed)

static func root(st: SurfaceTool,board: TerrainBoard,start: Vector2,direction: Vector2,
		length_m: float,radius: float,high: float,phase: float,lift: float) -> Vector3:
	var path := PackedVector3Array()
	var fork := Vector3.ZERO
	for i in 17:
		var t := float(i)/16
		var xz := start + direction * length_m * t + direction.orthogonal() * (.076*length_m*sin(t*TAU+phase)*sin(t*PI))
		var offset := high*pow(1-t,3) + .056*length_m*sin(t*PI) - .052*t*t + lift*(1-t)
		var point := Vector3(xz.x,board.height_at(xz.x,xz.y)+offset,xz.y)
		path.append(point)
		if i == 9: fork = point
	var rings: Array[PackedVector3Array] = []
	for i in path.size():
		var t := float(i)/16
		var tangent := (path[mini(i+1,16)]-path[maxi(i-1,0)]).normalized()
		var across := tangent.cross(Vector3.UP).normalized()
		var up := across.cross(tangent)
		var ring := PackedVector3Array()
		for j in 9:
			var a := TAU*j/8.0
			var width := radius * lerpf(1.0,.055,pow(t,.76)) * (1+.09*cos(3*a+phase))
			ring.append(path[i]+width*(across*cos(a)+up*sin(a)*1.16))
		rings.append(ring)
	for i in 16:
		for j in 8:
			for corner: Vector2i in [Vector2i(0,0),Vector2i(1,0),Vector2i(0,1),Vector2i(1,0),Vector2i(1,1),Vector2i(0,1)]:
				var row := i+corner.y
				var col := j+corner.x
				st.set_uv(Vector2(col/8.0, float(row)/16*length_m*3.4))
				st.add_vertex(rings[row][col])
	return fork
