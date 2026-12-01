extends SubViewport
## A live look at the terrain from the current operation. It owns no campaign state.

const VIEWS := {
	"west": ["玉门峡谷"],
	"steppe": ["雪原营外"],
	"markets": ["商市街口", "驼队近景", "码头会所"],
	"monsoon": ["季风河谷"],
	"europe": ["河谷全景", "水道桥下", "城外驿路"],
	"americas": ["海岬全景", "渔栈泊位", "登陆验船"],
}

var terrain: TerrainBoard
var view_index := 0

func open(config: Dictionary, reduced: bool) -> void:
	size = Vector2i(1216,684)
	own_world_3d = true
	render_target_update_mode = SubViewport.UPDATE_ALWAYS
	if not OS.has_feature("web"):
		msaa_3d = Viewport.MSAA_2X
	terrain = TerrainBoard.new()
	add_child(terrain)
	terrain.reduced_motion = reduced
	terrain.build(config, {}, false)
	terrain.set_scenic_view(true)

func views() -> Array:
	return VIEWS[terrain.definition.id]

func next_view() -> void:
	view_index = (view_index+1)%views().size()
	match terrain.definition.id:
		"markets":
			if view_index == 2 or terrain.at_guild_quay:
				Caravanserai.toggle_quay_view(terrain)
			elif view_index == 1:
				var eye := Caravanserai.location(1.18,5.37)+Vector3.UP*.66
				var aim := Caravanserai.location(1.58,8.05)+Vector3.UP*.49
				terrain.set_scenic_camera(eye,aim)
		"europe":
			terrain.europe_valley.next_view(terrain)
		"americas":
			terrain.harbor.next_view(terrain)

func reset_view() -> void:
	view_index = 0
	terrain.set_scenic_view(true)

func move_camera(event: InputEvent) -> void:
	if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_RIGHT:
		terrain.orbit_angle = wrapf(terrain.orbit_angle-event.relative.x*.004,-PI,PI)
		terrain.pitch_adjustment = clampf(terrain.pitch_adjustment-event.relative.y*.004,-.10,.80)
		terrain.update_camera()
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			terrain.zoom = maxf(1.45,terrain.zoom*.90)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			terrain.zoom = minf(25.0,terrain.zoom*1.11)
		else:
			return
		terrain.update_camera()
