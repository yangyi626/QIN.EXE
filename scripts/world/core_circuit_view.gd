class_name CoreCircuitView
extends TextureRect

var board:=CoreSwitchboard.new()
var chamber:=SubViewport.new()

func configure(definition: Dictionary,links: Array) -> void:
	if not chamber.get_parent():
		mouse_filter=Control.MOUSE_FILTER_IGNORE
		expand_mode=TextureRect.EXPAND_IGNORE_SIZE
		stretch_mode=TextureRect.STRETCH_SCALE
		chamber.own_world_3d=true
		chamber.size=Vector2i(CoreSwitchboard.EXTENT)
		chamber.msaa_3d=Viewport.MSAA_2X
		chamber.transparent_bg=true
		add_child(chamber)
		chamber.add_child(board)
		board.build(definition)
		var eye:=Camera3D.new()
		eye.projection=Camera3D.PROJECTION_ORTHOGONAL
		eye.size=CoreSwitchboard.EXTENT.y*CoreSwitchboard.UNIT
		chamber.add_child(eye)
		eye.position=Vector3.UP*1.5
		eye.look_at(Vector3.ZERO,Vector3.FORWARD)
		var light:=DirectionalLight3D.new()
		chamber.add_child(light)
		light.rotation_degrees=Vector3(-54,30,0)
		light.light_color=Color("#ffdfad")
		light.light_energy=1.42
		var fill:=DirectionalLight3D.new()
		chamber.add_child(fill)
		fill.rotation_degrees=Vector3(-41,-140,0)
		fill.light_color=Color("#a4c3d4")
		fill.light_energy=.72
		texture=chamber.get_texture()
	board.sync(links)
	chamber.render_target_update_mode=SubViewport.UPDATE_ONCE
