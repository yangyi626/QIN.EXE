extends SceneTree
## Rebuild the harbour seabed chart from Godot's imported reef and actual terrain triangles.
const ORIGIN := Vector2(-13,-13)
const EXTENT := Vector2(46,28)
const SIZE := Vector2i(1472,896)

const SHORE_LEVELS := [-.23,-.15,-.07]
const BAND_METRES := 1.28

# Eight-neighbour distances retain narrow, deep joints whose bottoms stay submerged.
func distance_to(mask: PackedByteArray, target: int) -> PackedFloat32Array:
	var field:=PackedFloat32Array()
	field.resize(mask.size())
	for i in mask.size():
		field[i]=0.0 if mask[i]==target else 64.
	for direction:int in [1,-1]:
		for row in SIZE.y:
			var y:=row if direction==1 else SIZE.y-1-row
			var prev:=y-direction
			for col in SIZE.x:
				var x:=col if direction==1 else SIZE.x-1-col
				var index:=y*SIZE.x+x
				var value:=field[index]
				if col>0:value=minf(value,field[index-direction]+1.)
				if prev>=0 and prev<SIZE.y:
					var above:=prev*SIZE.x+x
					value=minf(value,field[above]+1.)
					if x>0:value=minf(value,field[above-1]+sqrt(2.))
					if x<SIZE.x-1:value=minf(value,field[above+1]+sqrt(2.))
				field[index]=value
	return field

func bake_shore_bands(heights: PackedByteArray) -> Error:
	var pixels:=PackedByteArray()
	pixels.resize(heights.size()*3)
	for band in SHORE_LEVELS.size():
		var mask:=PackedByteArray()
		mask.resize(heights.size())
		var threshold:float=(SHORE_LEVELS[band]+.95)*255./1.6
		for i in heights.size():mask[i]=int(heights[i]>=threshold)
		var to_land:=distance_to(mask,1)
		var to_water:=distance_to(mask,0)
		for i in heights.size():
			var signed_distance:float=(to_land[i]-to_water[i])*EXTENT.x/SIZE.x
			pixels[3*i+band]=roundi(255.*clampf(.5+signed_distance/(2.*BAND_METRES),0.,1.))
	var atlas:=Image.create_from_data(SIZE.x,SIZE.y,false,Image.FORMAT_RGB8,pixels)
	return atlas.save_png(ProjectSettings.globalize_path("res://assets/models/environment/harbor_shore_distance.png"))

func _init() -> void:call_deferred("bake")

func bake() -> void:
	var config: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://data/expedition_play.json")).chapters.americas
	var mission:=ExpeditionMission.new()
	mission.start(config,"steady",["builders","guard"])
	var board:=TerrainBoard.new()
	root.add_child(board)
	board.build(mission.definition,mission.state,false)
	var land:=board.terrain.mesh.generate_triangle_mesh()
	var reef_mesh:=FieldAssets.mesh("harbor_tide_reef")
	# The first surface contains the basalt. Shells and weed leave the seabed datum alone.
	var surface:=ArrayMesh.new()
	surface.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,reef_mesh.surface_get_arrays(0))
	var reef:=surface.generate_triangle_mesh()
	var bounds:=reef_mesh.get_aabb()
	var bytes:=PackedByteArray()
	bytes.resize(SIZE.x*SIZE.y)
	for row in SIZE.y:
		for col in SIZE.x:
			var xz:=ORIGIN+(Vector2(col,row)+Vector2(.5,.5))*EXTENT/Vector2(SIZE)
			var start:=Vector3(xz.x,16,xz.y)
			var end:=Vector3(xz.x,-7,xz.y)
			var hit:=land.intersect_segment(start,end)
			var floor_y:float=hit.position.y if hit else -2.
			if xz.x>=bounds.position.x and xz.y>=bounds.position.z and xz.x<=bounds.end.x and xz.y<=bounds.end.z:
				hit=reef.intersect_segment(start,end)
				if hit:floor_y=maxf(floor_y,hit.position.y)
			bytes[row*SIZE.x+col]=roundi(clampf((floor_y+.95)/1.60,0.,1.)*255.)
	var image:=Image.create_from_data(SIZE.x,SIZE.y,false,Image.FORMAT_L8,bytes)
	var result:=image.save_png(ProjectSettings.globalize_path("res://assets/models/environment/harbor_seabed.png"))
	if result==OK:result=bake_shore_bands(bytes)
	board.queue_free()
	await process_frame
	quit(result)
