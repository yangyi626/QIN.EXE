class_name FieldAssets
extends RefCounted
## Shared Qin field models in metres. Imported meshes take precedence over
## procedural field props and use their own materials.

const MAT_MATTE := 0
const MAT_WOOD := 1
const MAT_METAL := 2
const MAT_GLOW := 3
const MAT_STONE := 4

static var cache: Dictionary = {}
static var solid: StandardMaterial3D
static var materials: Dictionary = {}
static var buckets: Dictionary = {}
static func material() -> StandardMaterial3D:
	if solid == null:
		solid = StandardMaterial3D.new()
		solid.vertex_color_use_as_albedo = true
		solid.roughness = 0.90
	return solid

static func surface_material(kind: int) -> StandardMaterial3D:
	if materials.has(kind):
		return materials[kind]
	var mat := StandardMaterial3D.new()
	mat.vertex_color_use_as_albedo = true
	mat.vertex_color_is_srgb = false
	match kind:
		MAT_MATTE:
			mat.roughness = 0.88
			mat.metallic = 0.02
		MAT_WOOD:
			mat.roughness = 0.74
			mat.metallic = 0.05
		MAT_METAL:
			mat.roughness = 0.48
			mat.metallic = 0.40
		MAT_STONE:
			mat.roughness = 0.96
		MAT_GLOW:
			mat.roughness = 0.35
			mat.metallic = 0.1
			mat.emission_enabled = true
			mat.emission = Color("#ff9f43")
			mat.emission_energy_multiplier = 2.2
	if kind == MAT_WOOD:
		mat.albedo_texture = preload("res://assets/models/surfaces/timber.jpg")
		mat.albedo_color = Color(1.35,1.27,1.18)
	elif kind == MAT_STONE:
		mat.albedo_texture = preload("res://assets/models/surfaces/cliff.jpg")
		mat.albedo_color = Color(1.46,1.42,1.34)
	elif kind == MAT_MATTE:
		mat.albedo_texture = surface_texture()
	materials[kind] = mat
	return mat

# Bake local planar UVs with the vertex colors. A wagon keeps its grain as it
# moves or turns, and repeated instances share the same mipmapped swatch.
static func model_uv(point: Vector3, normal: Vector3) -> Vector2:
	var axis := normal.abs()
	if axis.y >= maxf(axis.x, axis.z): return Vector2(point.z, point.x)
	if axis.x >= axis.z: return Vector2(point.z, point.y)
	return Vector2(point.x, point.y)

static func surface_texture() -> ImageTexture:
	var img := Image.create(128,128,false,Image.FORMAT_RGB8)
	for y in range(128):
		for x in range(128):
			var u := TAU*x/128.0
			var v := TAU*y/128.0
			var shade := 0.91 + 0.045*cos(16*u+0.3*sin(v)) + 0.045*cos(16*v)
			img.set_pixel(x,y,Color(shade,shade,shade))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func _try_load_external(id: String) -> ArrayMesh:
	for ext in ["glb", "gltf", "tres", "res"]:
		var path := "res://assets/models/%s.%s" % [id, ext]
		if not ResourceLoader.exists(path):
			continue
		var res := load(path)
		if res is ArrayMesh:
			return res
		if res is PackedScene:
			var inst: Node = (res as PackedScene).instantiate()
			var found := _find_mesh(inst)
			inst.free()
			if found != null:
				return found
	return null

static func _find_mesh(node: Node) -> ArrayMesh:
	if node is MeshInstance3D and (node as MeshInstance3D).mesh is ArrayMesh:
		return (node as MeshInstance3D).mesh as ArrayMesh
	for child in node.get_children():
		var found := _find_mesh(child)
		if found != null:
			return found
	return null

static func mesh(id: String) -> ArrayMesh:
	if cache.has(id):
		return cache[id]
	var external := _try_load_external(id)
	if external != null:
		cache[id] = external
		return external
	buckets = {MAT_MATTE: [], MAT_WOOD: [], MAT_METAL: [], MAT_GLOW: [], MAT_STONE: []}
	match id:
		"soldier": soldier()
		"worker": worker("builders")
		"medic": worker("medicine")
		"porter": worker("ropes")
		"leg", "soldier_leg": leg()
		"wagon": wagon()
		"ship": ship(true)
		"skiff": ship(false)
		"wheel": wheel()
		"horse": horse()
		"horse_leg": horse_leg()
		"sack": sack()
		"tent": tent()
		"tower": tower()
		"stone": stone()
		"outcrop": outcrop()
		"tree": tree()
		"grass": grass()
		"crate": crate()
		"well": well()
		"banner": banner()
	var built := ArrayMesh.new()
	var surface_index := 0
	for kind in [MAT_WOOD, MAT_MATTE, MAT_METAL, MAT_GLOW, MAT_STONE]:
		var list: Array = buckets[kind]
		if list.is_empty():
			continue
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for item in list:
			if item[0] is PackedVector3Array:
				var verts: PackedVector3Array = item[0]
				var norms: PackedVector3Array = item[1]
				var face_color: Color = item[2]
				for idx in range(verts.size()):
					st.set_uv(model_uv(verts[idx],norms[idx]))
					st.set_color(face_color.srgb_to_linear().lerp(face_color,0.20))
					st.set_normal(norms[idx])
					st.add_vertex(verts[idx])
			else:
				var shape: PrimitiveMesh = item[0]
				var transform: Transform3D = item[1]
				var color: Color = item[2]
				var arrays: Array = shape.get_mesh_arrays()
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
				var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
				if indices.is_empty():
					indices = PackedInt32Array(range(vertices.size()))
				var inv_t := transform.basis.inverse().transposed()
				for index in indices:
					var world_v: Vector3 = transform * vertices[index]
					var shade := clampf(0.84 + world_v.y * 0.10, 0.78, 1.06)
					var shaded := Color(color.r * shade, color.g * shade, color.b * shade, color.a)
					var n := (inv_t * normals[index]).normalized()
					st.set_uv(model_uv(world_v,n))
					st.set_color(shaded.srgb_to_linear().lerp(shaded,0.20))
					st.set_normal(n)
					st.add_vertex(world_v)
		st.index()
		st.commit(built)
		built.surface_set_material(surface_index, surface_material(kind))
		surface_index += 1
	cache[id] = built
	buckets = {}
	return built

static func add(shape: PrimitiveMesh, at: Vector3, color: Color, rotation: Vector3 = Vector3.ZERO, scale: Vector3 = Vector3.ONE, mat_kind: int = MAT_WOOD) -> void:
	buckets[mat_kind].append([shape, Transform3D(Basis.from_euler(rotation) * Basis.from_scale(scale), at), color])

static func add_quad(a: Vector3, b: Vector3, c: Vector3, d: Vector3, color: Color, mat_kind: int = MAT_WOOD, double_sided: bool = false) -> void:
	# Godot treats clockwise triangles as front-facing. Non-planar cloth and stone
	# need a separate normal on each half of the quad.
	var vertices := PackedVector3Array([a, b, c, a, c, d])
	var normals := PackedVector3Array()
	for i in [0, 3]:
		var normal := (vertices[i + 2] - vertices[i]).cross(vertices[i + 1] - vertices[i]).normalized()
		normals.append_array(PackedVector3Array([normal, normal, normal]))
	if double_sided:
		for i in [2, 1, 0, 5, 4, 3]:
			vertices.append(vertices[i])
			normals.append(-normals[i])
	buckets[mat_kind].append([vertices, normals, color])

static func box(at: Vector3, size: Vector3, color: Color, rotation: Vector3 = Vector3.ZERO, mat_kind: int = MAT_WOOD) -> void:
	var shape := BoxMesh.new()
	shape.size = size
	add(shape, at, color, rotation, Vector3.ONE, mat_kind)

static func ellipsoid(at: Vector3, size: Vector3, color: Color, rotation: Vector3 = Vector3.ZERO, mat_kind: int = MAT_MATTE) -> void:
	var shape := SphereMesh.new()
	shape.radius = 0.5
	shape.height = 1.0
	shape.radial_segments = 12
	shape.rings = 5
	add(shape, at, color, rotation, size, mat_kind)

static func cylinder(at: Vector3, radius: float, height: float, color: Color, rotation: Vector3 = Vector3.ZERO, top: float = -1.0, mat_kind: int = MAT_WOOD, sides: int = 12) -> void:
	var shape := CylinderMesh.new()
	shape.top_radius = radius if top < 0.0 else top
	shape.bottom_radius = radius
	shape.height = height
	shape.radial_segments = sides
	shape.rings = 0
	add(shape, at, color, rotation, Vector3.ONE, mat_kind)

static func beam(a: Vector3, b: Vector3, width: float, color: Color, mat_kind: int = MAT_WOOD) -> void:
	var length := a.distance_to(b)
	if length < 0.001:
		return
	var shape := CylinderMesh.new()
	shape.top_radius = width
	shape.bottom_radius = width
	shape.height = length
	shape.radial_segments = 8
	shape.rings = 0
	var up: Vector3 = (b - a).normalized()
	var right: Vector3 = Vector3.FORWARD.cross(up).normalized()
	if right.length_squared() < 0.1:
		right = Vector3.RIGHT
	var basis := Basis(right, up, right.cross(up).normalized())
	buckets[mat_kind].append([shape, Transform3D(basis, (a + b) * 0.5), color])

static func tapered_box(at: Vector3, bottom_w: float, bottom_d: float, top_w: float, top_d: float, h: float, color: Color, mat_kind: int = MAT_WOOD) -> void:
	var y0 := at.y - h * 0.5
	var y1 := at.y + h * 0.5
	var bw := bottom_w * 0.5
	var bd := bottom_d * 0.5
	var tw := top_w * 0.5
	var td := top_d * 0.5
	var b0 := Vector3(at.x - bw, y0, at.z - bd)
	var b1 := Vector3(at.x + bw, y0, at.z - bd)
	var b2 := Vector3(at.x + bw, y0, at.z + bd)
	var b3 := Vector3(at.x - bw, y0, at.z + bd)
	var t0 := Vector3(at.x - tw, y1, at.z - td)
	var t1 := Vector3(at.x + tw, y1, at.z - td)
	var t2 := Vector3(at.x + tw, y1, at.z + td)
	var t3 := Vector3(at.x - tw, y1, at.z + td)
	add_quad(b0, b1, t1, t0, color, mat_kind)
	add_quad(b1, b2, t2, t1, color.darkened(0.05), mat_kind)
	add_quad(b2, b3, t3, t2, color.darkened(0.08), mat_kind)
	add_quad(b3, b0, t0, t3, color.darkened(0.05), mat_kind)
	add_quad(t0, t1, t2, t3, color.lightened(0.06), mat_kind)

# ---------------- CHARACTERS ----------------

static func soldier() -> void:
	var iron := Color("#516166")
	var steel := Color("#74807d")
	var bronze := Color("#c6a45e")
	var crimson := Color("#973e32")
	var dark_cloth := Color("#23282a")
	var skin := Color("#c49674")
	# Armored torso + layered lamellar plates
	tapered_box(Vector3(0, 1.07, 0), 0.36, 0.24, 0.44, 0.29, 0.52, iron, MAT_METAL)
	box(Vector3(0, 0.81, 0), Vector3(0.45, 0.12, 0.31), crimson, Vector3.ZERO, MAT_MATTE)
	box(Vector3(0, 0.82, -0.16), Vector3(0.14, 0.11, 0.04), bronze, Vector3.ZERO, MAT_METAL)
	for row in range(4):
		var y := 0.91 + row * 0.095
		for col in range(4):
			var c := iron.lightened(0.14) if (col + row) % 2 == 0 else steel
			box(Vector3(-0.145 + col * 0.096, y, -0.15), Vector3(0.082, 0.07, 0.028), c, Vector3.ZERO, MAT_METAL)
	# Layered shoulder pauldrons, arms & pleated war-skirt tassets
	for x in [-1, 1]:
		ellipsoid(Vector3(x * 0.26, 1.24, 0), Vector3(0.22, 0.18, 0.28), steel, Vector3(0, 0, -x * 0.25), MAT_METAL)
		ellipsoid(Vector3(x * 0.28, 1.15, 0), Vector3(0.18, 0.14, 0.25), bronze.darkened(0.15), Vector3(0, 0, -x * 0.22), MAT_METAL)
		beam(Vector3(x * 0.28, 1.12, 0), Vector3(x * 0.32, 0.82, -0.09), 0.062, dark_cloth, MAT_MATTE)
		cylinder(Vector3(x * 0.31, 0.90, -0.06), 0.068, 0.14, iron, Vector3(0.2, 0, -x * 0.1), 0.062, MAT_METAL)
		ellipsoid(Vector3(x * 0.32, 0.79, -0.10), Vector3(0.095, 0.11, 0.095), skin, Vector3.ZERO, MAT_MATTE)
		tapered_box(Vector3(x * 0.14, 0.67, 0), 0.19, 0.31, 0.15, 0.26, 0.26, iron, MAT_METAL)
	# Neck, sculpted head & Qin bronze helmet with crimson plume
	cylinder(Vector3(0, 1.38, 0), 0.068, 0.13, skin, Vector3.ZERO, 0.064, MAT_MATTE)
	ellipsoid(Vector3(0, 1.52, -0.005), Vector3(0.25, 0.31, 0.25), skin, Vector3.ZERO, MAT_MATTE)
	ellipsoid(Vector3(0, 1.63, 0.01), Vector3(0.29, 0.22, 0.30), iron, Vector3.ZERO, MAT_METAL)
	tapered_box(Vector3(0, 1.56, 0.12), 0.27, 0.07, 0.23, 0.06, 0.18, iron.darkened(0.1), MAT_METAL)
	cylinder(Vector3(0, 1.75, 0.02), 0.045, 0.10, bronze, Vector3.ZERO, 0.022, MAT_METAL)
	ellipsoid(Vector3(0, 1.82, 0.05), Vector3(0.08, 0.14, 0.18), crimson.lightened(0.1), Vector3(-0.35, 0, 0), MAT_MATTE)
	box(Vector3(0, 1.54, -0.128), Vector3(0.14, 0.022, 0.016), Color("#2c1e18"), Vector3.ZERO, MAT_MATTE)
	# Qin bronze Ge-halberd (shaft + spear tip + perpendicular dagger-axe blade)
	beam(Vector3(-0.34, 0.55, -0.13), Vector3(-0.34, 2.30, -0.13), 0.019, Color("#6b4628"), MAT_WOOD)
	var tip := PrismMesh.new()
	tip.size = Vector3(0.075, 0.24, 0.028)
	add(tip, Vector3(-0.34, 2.40, -0.13), Color("#cdd4cc"), Vector3.ZERO, Vector3.ONE, MAT_METAL)
	box(Vector3(-0.34, 2.18, -0.22), Vector3(0.025, 0.075, 0.24), Color("#c6a45e"), Vector3(0.12, 0, 0), MAT_METAL)
	box(Vector3(-0.34, 2.22, -0.13), Vector3(0.05, 0.12, 0.055), bronze, Vector3.ZERO, MAT_METAL)
	# Curved embossed Qin shield
	tapered_box(Vector3(0.39, 1.00, -0.11), 0.08, 0.34, 0.07, 0.28, 0.48, iron, MAT_METAL)
	ellipsoid(Vector3(0.435, 1.01, -0.11), Vector3(0.04, 0.16, 0.14), bronze, Vector3.ZERO, MAT_METAL)
	# Overlapping folds widen below the shoulder and break up the rear silhouette.
	for panel in range(5):
		var left := panel / 5.0
		var right := (panel + 1) / 5.0
		var hem_a := Vector3(lerpf(-0.24, 0.24, left), 0.69 + absf(left - 0.5) * 0.14, 0.26 + (panel % 2) * 0.06)
		var hem_b := Vector3(lerpf(-0.24, 0.24, right), 0.69 + absf(right - 0.5) * 0.14, 0.26 + ((panel + 1) % 2) * 0.06)
		add_quad(Vector3(lerpf(-0.18, 0.18, left), 1.30, 0.14), Vector3(lerpf(-0.18, 0.18, right), 1.30, 0.14), hem_b, hem_a, crimson, MAT_MATTE, true)

static func worker(kind: String) -> void:
	var cloth := Color("#8f7250") if kind == "builders" else Color("#c2bea6") if kind == "medicine" else Color("#576f5e")
	var trim := cloth.darkened(0.22)
	var skin := Color("#c49674")
	var wood := Color("#6d4d31")
	tapered_box(Vector3(0, 1.02, 0), 0.36, 0.25, 0.40, 0.27, 0.54, cloth, MAT_MATTE)
	box(Vector3(0, 0.75, 0), Vector3(0.44, 0.12, 0.31), trim, Vector3.ZERO, MAT_MATTE)
	tapered_box(Vector3(0, 0.62, 0), 0.42, 0.29, 0.38, 0.26, 0.18, cloth.darkened(0.08), MAT_MATTE)
	for x in [-1, 1]:
		beam(Vector3(x * 0.24, 1.18, 0), Vector3(x * 0.29, 0.80, -0.09), 0.06, cloth, MAT_MATTE)
		ellipsoid(Vector3(x * 0.29, 0.78, -0.10), Vector3(0.095, 0.11, 0.095), skin, Vector3.ZERO, MAT_MATTE)
	cylinder(Vector3(0, 1.35, 0), 0.065, 0.11, skin, Vector3.ZERO, 0.06, MAT_MATTE)
	ellipsoid(Vector3(0, 1.48, 0), Vector3(0.25, 0.31, 0.24), skin, Vector3.ZERO, MAT_MATTE)
	if kind == "builders":
		# Conical bamboo hat + carpenter mallet
		cylinder(Vector3(0, 1.66, 0.01), 0.27, 0.12, Color("#b99d68"), Vector3.ZERO, 0.02, MAT_WOOD, 14)
		beam(Vector3(-0.32, 0.72, -0.11), Vector3(-0.32, 1.66, -0.11), 0.024, wood, MAT_WOOD)
		box(Vector3(-0.32, 1.70, -0.11), Vector3(0.26, 0.15, 0.10), Color("#4f5956"), Vector3.ZERO, MAT_METAL)
	elif kind == "medicine":
		# Scholar cloth cap + herbal medicine chest with bronze clasp + gourd
		cylinder(Vector3(0, 1.63, 0.01), 0.15, 0.16, Color("#3e4845"), Vector3.ZERO, 0.13, MAT_MATTE, 12)
		box(Vector3(0.34, 0.86, -0.03), Vector3(0.17, 0.26, 0.34), wood, Vector3.ZERO, MAT_WOOD)
		box(Vector3(0.34, 1.00, -0.03), Vector3(0.11, 0.045, 0.24), Color("#c6a45e"), Vector3.ZERO, MAT_METAL)
		ellipsoid(Vector3(-0.24, 0.84, 0.14), Vector3(0.11, 0.15, 0.11), Color("#c79b52"), Vector3.ZERO, MAT_WOOD)
	else:
		# Headband + coiled heavy tow rope
		ellipsoid(Vector3(0, 1.59, 0.01), Vector3(0.27, 0.12, 0.26), trim, Vector3.ZERO, MAT_MATTE)
		var coil := TorusMesh.new()
		coil.inner_radius = 0.095
		coil.outer_radius = 0.16
		coil.rings = 14
		coil.ring_segments = 10
		add(coil, Vector3(0.30, 1.12, 0.02), Color("#cbb788"), Vector3(PI * 0.5, 0.15, 0), Vector3.ONE, MAT_MATTE)

static func leg() -> void:
	beam(Vector3.ZERO, Vector3(0, -0.32, 0.025), 0.072, Color("#333a38"), MAT_MATTE)
	beam(Vector3(0, -0.32, 0.025), Vector3(0, -0.56, -0.02), 0.056, Color("#4b3e2b"), MAT_MATTE)
	box(Vector3(0, -0.58, -0.06), Vector3(0.14, 0.11, 0.24), Color("#232827"), Vector3.ZERO, MAT_WOOD)

# ---------------- VEHICLES & MOUNTS ----------------

static func wagon() -> void:
	var wood := Color("#6b4a30")
	var oak := Color("#a57f50")
	var iron := Color("#516166")
	var bronze := Color("#b89552")
	var canvas := Color("#ccb892")
	# Chassis bed & planks
	box(Vector3(0, 0.55, 0), Vector3(1.20, 0.11, 1.94), wood, Vector3.ZERO, MAT_WOOD)
	for i in range(9):
		box(Vector3(0, 0.625, -0.84 + i * 0.21), Vector3(1.14, 0.04, 0.175), oak.darkened(0.08 if i % 2 == 0 else 0.0), Vector3.ZERO, MAT_WOOD)
	# Iron axles + hubcaps
	for z in [-0.65, 0.65]:
		cylinder(Vector3(0, 0.43, z), 0.046, 1.64, iron, Vector3(0, 0, PI * 0.5), 0.046, MAT_METAL, 10)
	# Side rails & corner iron straps
	for x in [-0.59, 0.59]:
		for y in [0.76, 0.99]:
			box(Vector3(x, y, 0), Vector3(0.065, 0.095, 2.02), oak, Vector3.ZERO, MAT_WOOD)
		for z in [-0.96, 0.0, 0.96]:
			box(Vector3(x, 0.88, z), Vector3(0.085, 0.60, 0.075), wood, Vector3.ZERO, MAT_WOOD)
		box(Vector3(x, 0.88, -0.96), Vector3(0.095, 0.12, 0.095), bronze, Vector3.ZERO, MAT_METAL)
	# Rear tailgate
	for y in [0.76, 0.98]:
		box(Vector3(0, y, 0.97), Vector3(1.20, 0.085, 0.075), oak, Vector3.ZERO, MAT_WOOD)
	# Arched bamboo ribs & partial canvas canopy at rear half (leaves front open for grain sacks!)
	var arch_steps := 8
	for seg in range(arch_steps):
		var a0 := float(seg) / arch_steps * PI
		var a1 := float(seg + 1) / arch_steps * PI
		var p0 := Vector3(cos(a0) * 0.58, 1.00 + sin(a0) * 0.54, 0.15)
		var p1 := Vector3(cos(a1) * 0.58, 1.00 + sin(a1) * 0.54, 0.15)
		var q0 := Vector3(cos(a0) * 0.58, 1.00 + sin(a0) * 0.54, 0.96)
		var q1 := Vector3(cos(a1) * 0.58, 1.00 + sin(a1) * 0.54, 0.96)
		var seam := p0.lerp(q0, 0.18)
		var seam_end := p1.lerp(q1, 0.18)
		add_quad(p0, p1, seam_end, seam, Color("#854833"), MAT_MATTE, true)
		add_quad(seam, seam_end, q1, q0, canvas, MAT_MATTE, true)
		beam(q0, q1, 0.018, wood)
	# The front yoke joins the shafts above the draught horse.
	beam(Vector3(-0.45, 0.66, -2.37), Vector3(0.45, 0.66, -2.37), 0.04, wood)
	# Shafts & yoke bar
	for x in [-0.45, 0.45]:
		box(Vector3(x, 0.62, -1.75), Vector3(0.068, 0.078, 1.85), oak, Vector3(-0.05, 0, 0), MAT_WOOD)
	beam(Vector3(-0.56, 0.90, -0.92), Vector3(0.56, 0.90, -0.92), 0.028, iron, MAT_METAL)

static func wheel() -> void:
	# Outer iron tire + wooden felloe + bronze hub + 12 spokes
	var tire := TorusMesh.new()
	tire.inner_radius = 0.31
	tire.outer_radius = 0.37
	tire.rings = 16
	tire.ring_segments = 6
	add(tire, Vector3.ZERO, Color("#333b3d"), Vector3(0, 0, PI * 0.5), Vector3.ONE, MAT_METAL)
	var felloe := TorusMesh.new()
	felloe.inner_radius = 0.26
	felloe.outer_radius = 0.32
	felloe.rings = 16
	felloe.ring_segments = 6
	add(felloe, Vector3.ZERO, Color("#6b4b30"), Vector3(0, 0, PI * 0.5), Vector3.ONE, MAT_WOOD)
	cylinder(Vector3.ZERO, 0.095, 0.17, Color("#a5844c"), Vector3(0, 0, PI * 0.5), 0.095, MAT_METAL, 12)
	for i in range(12):
		var angle: float = i * TAU / 12.0
		beam(Vector3.ZERO, Vector3(0, cos(angle) * 0.29, sin(angle) * 0.29), 0.019, Color("#a98350"), MAT_WOOD)

static func ship(sails: bool) -> void:
	var timber := Color("#694930")
	var dark_hull := Color("#483220")
	var deck_col := Color("#a88959")
	var bronze := Color("#c6a45e")
	var sail_col := Color("#dfd0ab")
	var roof_col := Color("#2f3e3d")
	# Smooth lofted Qin warship / barge hull
	var stations := 12
	var prev_ring: Array[Vector3] = []
	for i in range(stations + 1):
		var t := float(i) / stations
		var z := lerpf(-2.25, 2.05, t)
		var profile := sin(clampf(t, 0.02, 0.98) * PI)
		var half_w := 0.08 + pow(profile, 0.65) * 0.78
		var sheer := pow(absf(t - 0.5) * 2.0, 2.2) * 0.34
		var keel_y := 0.06 + sheer * 0.45
		var chine_y := 0.28 + sheer * 0.65
		var gunwale_y := 0.68 + sheer
		var ring: Array[Vector3] = [
			Vector3(-half_w * 0.95, gunwale_y, z),
			Vector3(-half_w * 0.78, chine_y, z),
			Vector3(0.0, keel_y, z),
			Vector3(half_w * 0.78, chine_y, z),
			Vector3(half_w * 0.95, gunwale_y, z),
		]
		if not prev_ring.is_empty():
			for s in range(4):
				var hull_c := dark_hull if (s == 1 or s == 2) else timber
				add_quad(prev_ring[s], prev_ring[s + 1], ring[s + 1], ring[s], hull_c, MAT_WOOD, true)
			# Raised sheer strake and a contrasting wale trace the hull silhouette.
			for end in [0,4]:
				var a: Vector3 = prev_ring[end]; var b: Vector3 = ring[end]
				add_quad(a,b,b+Vector3.UP*0.115,a+Vector3.UP*0.115,Color("#944b36"),MAT_WOOD,true)
			# Deck planking between port and starboard gunwales
			add_quad(prev_ring[0], prev_ring[4], ring[4], ring[0], deck_col, MAT_WOOD, true)
		prev_ring = ring
	# Bronze upturned prow figurehead & rudder oar
	beam(Vector3(0, 0.42, -2.22), Vector3(0, 1.08, -2.42), 0.055, bronze, MAT_METAL)
	ellipsoid(Vector3(0, 1.12, -2.45), Vector3(0.14, 0.16, 0.24), bronze, Vector3(0.25, 0, 0), MAT_METAL)
	beam(Vector3(0, 0.55, 1.98), Vector3(0, 0.05, 2.48), 0.032, dark_hull, MAT_WOOD)
	if not sails:
		return
	# Multi-tier Qin Louchuan cabin pavilion with upturned eaves at stern
	tapered_box(Vector3(0, 0.94, 1.18), 1.02, 0.95, 0.94, 0.88, 0.50, timber, MAT_WOOD)
	tapered_box(Vector3(0, 1.28, 1.18), 1.26, 1.18, 0.55, 0.45, 0.22, roof_col, MAT_WOOD)
	box(Vector3(0, 1.40, 1.18), Vector3(0.58, 0.05, 0.07), bronze, Vector3.ZERO, MAT_METAL)
	# Twin masts with billowing curved battened junk sails
	for z in [-0.72, 0.42]:
		var mast_h := 3.35 if z < 0.0 else 2.85
		cylinder(Vector3(0, 0.45 + mast_h * 0.5, z), 0.042, mast_h, dark_hull, Vector3.ZERO, 0.024, MAT_WOOD, 10)
		var sail_w := 1.18 if z < 0.0 else 0.96
		var sail_y0 := 1.22
		var sail_y1 := 1.22 + (1.82 if z < 0.0 else 1.42)
		var rows := 5
		for r in range(rows):
			var v0 := float(r) / rows
			var v1 := float(r + 1) / rows
			var y0 := lerpf(sail_y0, sail_y1, v0)
			var y1 := lerpf(sail_y0, sail_y1, v1)
			var bulge0 := sin(v0 * PI) * 0.16
			var bulge1 := sin(v1 * PI) * 0.16
			add_quad(
				Vector3(0.04, y0, z - bulge0),
				Vector3(sail_w * (1.0 - 0.28 * v0), y0 + 0.08 + v0 * 0.19, z + sail_w * 0.44 - bulge0 * 0.6),
				Vector3(sail_w * (1.0 - 0.28 * v1), y1 + 0.08 + v1 * 0.19, z + sail_w * 0.44 - bulge1 * 0.6),
				Vector3(0.04, y1, z - bulge1),
				sail_col if r != rows - 1 else Color("#a6533b"), MAT_MATTE, true
			)
			# Bamboo battens across sail
			beam(Vector3(0.03, y0, z - bulge0), Vector3(sail_w * (1.0 - 0.28 * v0), y0 + 0.08 + v0 * 0.19, z + sail_w * 0.44 - bulge0 * 0.6), 0.016, Color("#7e6540"), MAT_WOOD)
		# Rigging stay
		beam(Vector3(0, sail_y1 + 0.15, z), Vector3(0, 0.78, z - 1.05), 0.010, Color("#b8a378"), MAT_MATTE)

static func horse() -> void:
	var hide := Color("#6b442d")
	var dark := Color("#23211e")
	var saddle := Color("#3a2a21")
	var bronze := Color("#c6a45e")
	# Barrel chest, muscular hindquarters & arched neck
	ellipsoid(Vector3(0, 0.90, 0.02), Vector3(0.50, 0.64, 1.18), hide, Vector3.ZERO, MAT_MATTE)
	ellipsoid(Vector3(0, 1.02, -0.44), Vector3(0.40, 0.54, 0.46), hide, Vector3(0.18, 0, 0), MAT_MATTE)
	ellipsoid(Vector3(0, 0.98, 0.42), Vector3(0.44, 0.56, 0.46), hide, Vector3(-0.12, 0, 0), MAT_MATTE)
	beam(Vector3(0, 1.05, -0.45), Vector3(0, 1.50, -0.68), 0.145, hide, MAT_MATTE)
	ellipsoid(Vector3(0, 1.50, -0.80), Vector3(0.22, 0.26, 0.52), hide, Vector3(0.28, 0, 0), MAT_MATTE)
	# A tapered jaw, muscular crest and paired cheeks merge neck into muzzle.
	ellipsoid(Vector3(0,1.30,-0.53),Vector3(0.34,0.63,0.37),hide,Vector3(-0.43,0,0))
	ellipsoid(Vector3(0,1.51,-0.70),Vector3(0.29,0.31,0.32),hide)
	ellipsoid(Vector3(0,1.42,-1.005),Vector3(0.215,0.185,0.21),hide.lightened(0.12))
	for side in [-1,1]:
		beam(Vector3(side*0.12,1.57,-0.73),Vector3(side*0.092,1.43,-1.0),0.016,saddle)
		beam(Vector3(side*0.10,1.44,-1.0),Vector3(side*0.22,1.10,-0.34),0.012,bronze)
	# Ears, eyes, mane & flowing tail
	for x in [-0.08, 0.08]:
		var ear := PrismMesh.new()
		ear.size = Vector3(0.065, 0.19, 0.095)
		add(ear, Vector3(x, 1.74, -0.65), dark, Vector3(-0.12, 0, x * 1.4), Vector3.ONE, MAT_MATTE)
		ellipsoid(Vector3(x * 1.35, 1.55, -0.82), Vector3(0.026, 0.032, 0.026), dark, Vector3.ZERO, MAT_MATTE)
	beam(Vector3(0, 1.56, -0.56), Vector3(0, 1.15, -0.32), 0.058, dark, MAT_MATTE)
	ellipsoid(Vector3(0,0.82,0.66),Vector3(0.15,0.65,0.15),dark,Vector3(-0.38,0,0))
	# Qin war saddle + bronze chest harness
	tapered_box(Vector3(0, 1.18, 0.0), 0.56, 0.62, 0.48, 0.52, 0.10, saddle, MAT_WOOD)
	box(Vector3(0, 1.24, -0.24), Vector3(0.44, 0.10, 0.06), bronze, Vector3.ZERO, MAT_METAL)
	box(Vector3(0, 1.23, 0.24), Vector3(0.44, 0.08, 0.06), bronze, Vector3.ZERO, MAT_METAL)
	for z in [-0.22, 0.22]:
		beam(Vector3(-0.28, 1.16, z), Vector3(0.28, 1.16, z), 0.022, bronze, MAT_METAL)

static func horse_leg() -> void:
	ellipsoid(Vector3(0,-0.10,0),Vector3(0.135,0.38,0.17),Color("#704d36"))
	ellipsoid(Vector3(0,-0.32,0.047),Vector3(0.12,0.125,0.135),Color("#614534"))
	beam(Vector3.ZERO, Vector3(0, -0.32, 0.055), 0.054, Color("#613e2a"), MAT_MATTE)
	beam(Vector3(0, -0.32, 0.055), Vector3(0, -0.67, -0.02), 0.036, Color("#413125"), MAT_MATTE)
	cylinder(Vector3(0, -0.70, -0.045), 0.062, 0.095, Color("#202424"), Vector3.ZERO, 0.052, MAT_WOOD, 10)

# ---------------- STRUCTURES & PROPS ----------------

static func sack() -> void:
	var burlap := Color("#ccb27e")
	var cord := Color("#6d5b3b")
	ellipsoid(Vector3(0, 0.21, 0), Vector3(0.42, 0.36, 0.62), burlap, Vector3.ZERO, MAT_MATTE)
	cylinder(Vector3(0, 0.34, -0.24), 0.075, 0.15, burlap.lightened(0.06), Vector3(0.48, 0, 0), 0.035, MAT_MATTE, 10)
	beam(Vector3(-0.20, 0.25, 0.0), Vector3(0.20, 0.25, 0.0), 0.014, cord, MAT_MATTE)
	beam(Vector3(-0.18, 0.24, 0.14), Vector3(0.18, 0.24, 0.14), 0.013, cord, MAT_MATTE)
	var tie := TorusMesh.new()
	tie.inner_radius = 0.035
	tie.outer_radius = 0.055
	tie.rings = 10
	tie.ring_segments = 8
	add(tie, Vector3(0, 0.32, -0.22), cord, Vector3(0.48, 0, 0), Vector3.ONE, MAT_MATTE)

static func tent() -> void:
	var cloth := Color("#c6ac84")
	var dark_cloth := Color("#9e845e")
	var trim := Color("#6b2e28")
	var timber := Color("#694a2e")
	var bronze := Color("#c6a45e")
	# Curved tensioned pavilion roof
	for side in [-1, 1]:
		add_quad(
			Vector3(0.0, 2.18, -1.55), Vector3(0.0, 2.18, 1.55),
			Vector3(side * 1.38, 1.12, 1.58), Vector3(side * 1.38, 1.12, -1.58),
			cloth, MAT_MATTE, true
		)
		add_quad(
			Vector3(side * 1.24, 1.16, -1.42), Vector3(side * 1.24, 1.16, 1.42),
			Vector3(side * 1.16, 0.0, 1.42), Vector3(side * 1.16, 0.0, -1.42),
			dark_cloth, MAT_MATTE, true
		)
		# Decorative crimson eave valance
		box(Vector3(side * 1.34, 1.09, 0), Vector3(0.05, 0.12, 3.14), trim, Vector3.ZERO, MAT_MATTE)
	# Ridgepole, uprights, bronze finials & taut guy ropes
	beam(Vector3(0, 2.18, -1.58), Vector3(0, 2.18, 1.58), 0.048, timber, MAT_WOOD)
	for z in [-1.45, 1.45]:
		beam(Vector3(0, 0, z), Vector3(0, 2.34, z), 0.048, timber, MAT_WOOD)
		ellipsoid(Vector3(0, 2.40, z), Vector3(0.11, 0.14, 0.11), bronze, Vector3.ZERO, MAT_METAL)
		for x in [-1.68, 1.68]:
			beam(Vector3(0, 2.02, z), Vector3(x, 0, z * 1.22), 0.013, Color("#736245"), MAT_MATTE)
	# Tie back two triangular entrance panels to leave a readable dark doorway.
	for side in [-1,1]:
		var foot := Vector3(side*1.16,0.08,-1.44)
		var knot := Vector3(side*0.87,0.76,-1.49)
		var peak := Vector3(0,2.14,-1.51)
		var eave := Vector3(side*1.30,1.13,-1.51)
		add_quad(peak,eave,foot,knot,cloth.darkened(0.10),MAT_MATTE,true)
		beam(peak,knot,0.024,trim,MAT_MATTE)
		beam(knot,foot,0.019,trim,MAT_MATTE)
	# Rear wall & open front flaps
	add_quad(Vector3(-1.16, 0, 1.42), Vector3(1.16, 0, 1.42), Vector3(1.24, 1.16, 1.42), Vector3(-1.24, 1.16, 1.42), dark_cloth, MAT_MATTE, true)

static func tower() -> void:
	var earth := Color("#858170")
	var stone_col := Color("#6a6c63")
	var timber := Color("#6c4b30")
	var roof := Color("#374442")
	var bronze := Color("#c6a45e")
	# Tapered Qin rammed-earth watchtower base + stone foundation plinth
	tapered_box(Vector3(0, 0.16, 0), 1.66, 1.66, 1.54, 1.54, 0.32, stone_col, MAT_STONE)
	tapered_box(Vector3(0, 1.02, 0), 1.48, 1.48, 1.22, 1.22, 1.46, earth, MAT_STONE)
	# Cantilevered timber watch deck + railings
	box(Vector3(0, 1.80, 0), Vector3(1.68, 0.16, 1.68), timber, Vector3.ZERO, MAT_WOOD)
	for x in [-0.68, 0.68]:
		for z in [-0.68, 0.68]:
			beam(Vector3(x, 1.86, z), Vector3(x, 2.76, z), 0.052, timber, MAT_WOOD)
	for side in [-0.74, 0.74]:
		box(Vector3(0, 2.08, side), Vector3(1.56, 0.34, 0.075), timber.lightened(0.08), Vector3.ZERO, MAT_WOOD)
		box(Vector3(side, 2.08, 0), Vector3(0.075, 0.34, 1.56), timber.lightened(0.08), Vector3.ZERO, MAT_WOOD)
	# Layered Qin hip-and-gable overhanging tile roof + ridge ornament
	tapered_box(Vector3(0, 2.86, 0), 2.18, 2.18, 1.18, 1.18, 0.30, roof, MAT_WOOD)
	tapered_box(Vector3(0, 3.16, 0), 1.24, 1.24, 0.24, 0.85, 0.32, roof.lightened(0.05), MAT_WOOD)
	box(Vector3(0, 3.34, 0), Vector3(0.12, 0.09, 0.92), bronze, Vector3.ZERO, MAT_METAL)
	for side in [-1,1]:
		# Courses of tiles step from the ridge down to the projecting eaves.
		for tile in range(-3,4):
			var z := tile*0.26
			beam(Vector3(side*0.16,3.29,z*0.35), Vector3(side*1.08,2.74,z), 0.036,roof.lightened(0.16))
		for z in [-0.76,0.76]:
			beam(Vector3(side*0.48,1.54,z*0.84),Vector3(side*0.84,1.80,z),0.065,timber)
	# Glowing signal-fire brazier mounted on watch deck corner
	cylinder(Vector3(0.42, 2.12, 0.42), 0.16, 0.18, bronze, Vector3.ZERO, 0.22, MAT_METAL, 10)
	ellipsoid(Vector3(0.42, 2.28, 0.42), Vector3(0.24, 0.30, 0.24), Color("#ffad4c"), Vector3.ZERO, MAT_GLOW)

static func stone() -> void:
	# Multi-faceted sculpted low-poly boulder cluster
	var c1 := Color("#938575")
	var c2 := Color("#746f5d")
	var main := SphereMesh.new()
	main.radius = 0.5
	main.height = 1.0
	main.radial_segments = 7
	main.rings = 3
	add(main, Vector3(0, 0.04, 0), c1, Vector3(0.2, 0.55, 0.18), Vector3(1.22, 0.72, 0.94), MAT_STONE)
	add(main, Vector3(0.36, -0.08, 0.22), c2, Vector3(-0.3, 1.1, 0.25), Vector3(0.68, 0.48, 0.62), MAT_STONE)

static func outcrop() -> void:
	# A fractured sedimentary ledge, with continuous strata around all faces.
	var rim := PackedVector2Array([Vector2(-0.92,-0.34), Vector2(-0.48,-0.61), Vector2(0.42,-0.52), Vector2(0.94,-0.18), Vector2(0.77,0.40), Vector2(0.12,0.57), Vector2(-0.71,0.48)])
	var widths := [1.14, 1.0, 0.96, 1.01, 0.84, 0.78]
	var heights := [-0.24, 0.24, 0.31, 0.37, 0.71, 0.77]
	var tones := [Color("#866853"), Color("#a9815a"), Color("#d4ac79"), Color("#ac815c"), Color("#d5b388")]
	var previous := PackedVector3Array()
	for course in range(heights.size()):
		var ring := PackedVector3Array()
		for k in range(rim.size()):
			var edge := rim[k]
			ring.append(Vector3(edge.x * widths[course] + 0.10 * heights[course], heights[course] + edge.x * 0.12 + sin(k * 2.2) * 0.04, edge.y * widths[course]))
		if course > 0:
			for k in range(rim.size()):
				var next := (k + 1) % rim.size()
				add_quad(previous[k], previous[next], ring[next], ring[k], tones[course-1], MAT_STONE)
		previous = ring
	for k in range(1, rim.size()-1):
		var a := previous[0]; var b := previous[k]; var c := previous[k+1]
		var n := (c-a).cross(b-a).normalized()
		buckets[MAT_STONE].append([PackedVector3Array([a,b,c]), PackedVector3Array([n,n,n]), Color("#d6b789")])

static func tree() -> void:
	var bark := Color("#66533e")
	beam(Vector3.ZERO, Vector3(0.08, 1.46, 0), 0.078, bark)
	for i in range(7):
		var angle := i * 2.40
		var spread := 0.35 - i * 0.036
		var y := 0.72 + i * 0.17
		var tip := Vector3(cos(angle) * spread, y + 0.18, sin(angle) * spread)
		beam(Vector3(0.05, y - 0.26, 0), tip, 0.038, bark)
		var crown := SphereMesh.new()
		crown.radius = 0.5; crown.height = 1.0; crown.radial_segments = 7; crown.rings = 2
		var radius := 0.96 - i * 0.10
		add(crown, tip, Color("#3e6352").lerp(Color("#799368"), i/7.0), Vector3(0.06, angle, 0.09), Vector3(radius, 0.38, radius * 0.85), MAT_MATTE)

static func grass() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2076
	for i in range(19):
		var angle := i*2.39996
		var outward := Vector3(cos(angle),0,sin(angle))
		var across := Vector3(-outward.z,0,outward.x)
		var root := outward*rng.randf_range(0.004,0.09)
		var reach := rng.randf_range(0.07,0.23)
		var height := rng.randf_range(0.18,0.38)
		var half_width := rng.randf_range(0.006,0.013)
		var tint := Color("#75834f").lerp(Color("#c0ac72"),rng.randf())
		for j in range(4):
			var verts := PackedVector3Array()
			for t in [j/4.0,(j+1)/4.0]:
				var center: Vector3 = root+Vector3.UP*(height*t*(1.0-0.27*t))+outward*reach*t*t
				var width: float = half_width*(1.0-0.98*t)
				verts.append(center-across*width)
				verts.append(center+across*width)
			add_quad(verts[0],verts[1],verts[3],verts[2],tint,MAT_MATTE,true)

static func crate() -> void:
	var wood := Color("#926e47")
	var frame := Color("#5b462e")
	var iron := Color("#394345")
	box(Vector3(0, 0.28, 0), Vector3(0.58, 0.54, 0.58), wood, Vector3.ZERO, MAT_WOOD)
	for z in [-0.30, 0.30]:
		for y in [0.09, 0.47]:
			box(Vector3(0, y, z), Vector3(0.62, 0.065, 0.035), frame, Vector3.ZERO, MAT_WOOD)
		box(Vector3(0, 0.28, z), Vector3(0.055, 0.50, 0.035), frame, Vector3(0, 0, 0.72), MAT_WOOD)
	for x in [-0.29, 0.29]:
		for z in [-0.29, 0.29]:
			box(Vector3(x, 0.52, z), Vector3(0.08, 0.08, 0.08), iron, Vector3.ZERO, MAT_METAL)

static func well() -> void:
	var stone_col := Color("#8c8a79")
	var timber := Color("#705033")
	var roof := Color("#3d4a47")
	# Octagonal stone wellhead + dark water surface inside
	cylinder(Vector3(0, 0.24, 0), 0.62, 0.48, stone_col, Vector3.ZERO, 0.58, MAT_STONE, 8)
	cylinder(Vector3(0, 0.46, 0), 0.44, 0.05, Color("#1f3b40"), Vector3.ZERO, 0.44, MAT_METAL, 8)
	# Timber windlass + protective gable eaves
	for x in [-0.62, 0.62]:
		beam(Vector3(x, 0, 0), Vector3(x, 1.72, 0), 0.056, timber, MAT_WOOD)
	beam(Vector3(-0.68, 1.42, 0), Vector3(0.68, 1.42, 0), 0.042, timber.lightened(0.1), MAT_WOOD)
	beam(Vector3(0, 1.42, 0), Vector3(0, 0.62, 0), 0.014, Color("#c9ba8e"), MAT_MATTE)
	tapered_box(Vector3(0, 1.88, 0), 1.64, 0.92, 0.20, 0.92, 0.36, roof, MAT_WOOD)

static func banner() -> void:
	var pole := Color("#6a4a2d")
	var cloth := Color("#1e3133")
	var gold := Color("#d4b468")
	var crimson := Color("#8a2d27")
	# Pole, bronze spear finial & crossbar
	beam(Vector3.ZERO, Vector3(0, 2.34, 0), 0.026, pole, MAT_WOOD)
	var finial := PrismMesh.new()
	finial.size = Vector3(0.075, 0.19, 0.03)
	add(finial, Vector3(0, 2.43, 0), gold, Vector3.ZERO, Vector3.ONE, MAT_METAL)
	beam(Vector3(0, 2.18, 0), Vector3(0.76, 2.18, 0), 0.020, gold, MAT_METAL)
	# Billowing wave-segmented Qin imperial flag
	var segs := 6
	for i in range(segs):
		var u0 := float(i) / segs
		var u1 := float(i + 1) / segs
		var x0 := 0.04 + u0 * 0.70
		var x1 := 0.04 + u1 * 0.70
		var z0 := sin(u0 * PI * 2.0) * 0.075
		var z1 := sin(u1 * PI * 2.0) * 0.075
		add_quad(
			Vector3(x0, 1.54, z0), Vector3(x1, 1.54, z1),
			Vector3(x1, 2.16, z1), Vector3(x0, 2.16, z0),
			cloth, MAT_MATTE, true
		)
		# Gold bottom hem
		add_quad(
			Vector3(x0, 1.48, z0), Vector3(x1, 1.48, z1),
			Vector3(x1, 1.54, z1), Vector3(x0, 1.54, z0),
			gold, MAT_METAL, true
		)
	# Crimson silk tassel
	ellipsoid(Vector3(0.0, 2.26, 0.0), Vector3(0.07, 0.14, 0.07), crimson, Vector3.ZERO, MAT_MATTE)
