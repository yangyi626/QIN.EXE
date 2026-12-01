class_name CoreSwitchboard
extends Node3D
## All wires and controls share the campaign's normalized node coordinates.
const UNIT:=.0014
const EXTENT:=Vector2(1048,508)
var contacts: Array[Node3D]=[]
var wires: Array[StandardMaterial3D]=[]

static func surface(tone: Color,metal: float) -> StandardMaterial3D:
	var material:=StandardMaterial3D.new()
	material.albedo_color=tone
	material.metallic=metal
	material.roughness=.53
	return material

func part(parent: Node3D,mesh: Mesh,at: Vector3,material: Material) -> MeshInstance3D:
	var piece:=MeshInstance3D.new()
	piece.mesh=mesh
	piece.material_override=material
	piece.position=at
	parent.add_child(piece)
	return piece

func rail(parent: Node3D,a: Vector3,b: Vector3,width: float,height: float,material: Material) -> void:
	var mesh:=BoxMesh.new()
	mesh.size=Vector3(width,height,a.distance_to(b))
	var strip:=part(parent,mesh,(a+b)*.5,material)
	strip.look_at(b,Vector3.UP,true)

func build(definition: Dictionary) -> void:
	var bed:=MeshInstance3D.new()
	bed.mesh=FieldAssets.mesh("core_switchbed")
	add_child(bed)
	var terminals: Dictionary={}
	var brass:=surface(Color("#aa8352"),.6)
	var oxide:=surface(Color("#564539"),.42)
	var socket:=CylinderMesh.new()
	socket.top_radius=.045
	socket.bottom_radius=.048
	socket.height=.012
	for node in definition["nodes"]:
		var xy: Array=node["pos"]
		var at:=Vector3((16.+float(xy[0])*1000.-EXTENT.x*.5)*UNIT,.013,(25.+float(xy[1])*480.-EXTENT.y*.5)*UNIT)
		terminals[node["id"]]=at
		part(self,socket,at,brass)
	for pair in definition["edges"]:
		var a: Vector3=terminals[pair[0]]
		var b: Vector3=terminals[pair[1]]
		var along:=a.direction_to(b)
		var normal:=along.cross(Vector3.UP)
		rail(self,a,b,.012,.005,oxide)
		var enamel:=surface(Color("#595349"),.20)
		wires.append(enamel)
		rail(self,a+Vector3.UP*.004,b+Vector3.UP*.004,.005,.004,enamel)
		var tip:=a.lerp(b,.77)+Vector3.UP*.006
		for flank in [-1.,1.]:
			rail(self,tip-along*.020+normal*.012*flank,tip,.006,.005,enamel)
		var hinge:=Node3D.new()
		hinge.position=a.lerp(b,.59)+Vector3.UP*.008
		add_child(hinge)
		hinge.look_at(hinge.position+along,Vector3.UP,true)
		var lever:=Node3D.new()
		hinge.add_child(lever)
		rail(lever,Vector3.ZERO,Vector3.BACK*.040,.012,.009,brass)
		contacts.append(lever)
	sync([])

func sync(links: Array) -> void:
	for i in contacts.size():
		var live:=i in links
		contacts[i].rotation.x=0. if live else -1.02
		var trace:=wires[i]
		trace.albedo_color=Color("#ffcb87") if live else Color("#8b8270")
		trace.emission_enabled=live
		trace.emission=Color("#df9949")
		trace.emission_energy_multiplier=.66
