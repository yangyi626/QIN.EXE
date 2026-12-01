class_name TidalReflection
extends RefCounted
## Reflect a perspective camera about a horizontal water plane, preserving its frame.
static func render(view: SubViewport,mirror: Camera3D,lens: Camera3D,level: float, resolution_scale := .55, max_width := 768) -> void:
	var extent:=lens.get_viewport().get_visible_rect().size
	var width:=clampi(roundi(extent.x*resolution_scale),240,max_width)
	view.size=Vector2i(width,maxi(1,roundi(width*extent.y/maxf(1,extent.x))))
	mirror.fov=lens.fov
	mirror.far=lens.far
	mirror.near=lens.near
	var eye:=lens.global_position
	eye.y=2*level-eye.y
	var forward:=-lens.global_basis.z
	forward.y=-forward.y
	var up:=lens.global_basis.y
	up.y=-up.y
	mirror.look_at_from_position(eye,eye+forward,-up)
	view.render_target_update_mode=SubViewport.UPDATE_ONCE
