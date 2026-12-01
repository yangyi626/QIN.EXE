class_name UpperCrossing
extends MeshInstance3D
## The supply road above the repairable bridge crosses between two dry abutments.
var west: Vector3
var east: Vector3
const HALF_WIDTH:=.64
const CROWN:=.18

func build(board: TerrainBoard) -> void:
	var z:=board.node_position("market").z
	var center:=board.river_x(z)
	var half_span:=ExpeditionLandscape.river_width(board.definition["id"],z)*1.58+.23
	west=Vector3(center-half_span,board.height_at(center-half_span,z)+.014,z)
	east=Vector3(center+half_span,board.height_at(center+half_span,z)+.014,z)
	var frame:=Basis((east-west)/4.0,Vector3.UP,Vector3.BACK)
	transform=Transform3D(frame,(west+east)*.5)
	mesh=FieldAssets.mesh("bamboo_service_bridge" if board.definition["id"]=="monsoon" else "valley_road_bridge")

func contains(at: Vector3) -> bool:
	return at.x>=west.x and at.x<=east.x and absf(at.z-west.z)<HALF_WIDTH

func deck_height(x: float) -> float:
	var u:=clampf(inverse_lerp(west.x,east.x,x),0,1)
	return lerpf(west.y,east.y,u)+CROWN*4.0*u*(1.0-u)

func center_formation(unit: Node3D) -> void:
	var amount:=smoothstep(west.x-1.15,west.x+.06,unit.position.x)*(1.0-smoothstep(east.x-.06,east.x+1.15,unit.position.x))
	if amount==0 or absf(unit.position.z-west.z)>1.80:return
	var offset:=clampf(unit.position.z-west.z,-1.2,1.2)
	unit.position.z=lerpf(unit.position.z,west.z+.23*offset,amount)
	unit.position.y=deck_height(unit.position.x)+.035 if contains(unit.position) else unit.position.y
