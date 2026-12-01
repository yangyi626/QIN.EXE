class_name HeroGallery
extends Window
## One live model per open gallery. The reference and orbit share a neutral viewing light.
var role := "huoqubing"
var allow_switch := true
var image: TextureRect
var drawing: TextureRect
var reference_label: Label
var role_button: Button
var distance_button: Button
var light_button: Button
var viewport_3d: SubViewport
var world: Node3D
var camera: Camera3D
var actor: HeroPerformer
var key: DirectionalLight3D
var ambient: Environment
var orbit := .34
var tilt := .035
var full_length := false
var warm := false
var dragging := false

static func open_on(parent: Node, character: String, switchable: bool = true) -> HeroGallery:
	var gallery := HeroGallery.new()
	gallery.role = character
	gallery.allow_switch = switchable
	if parent is Control:
		gallery.theme = (parent as Control).theme
	parent.add_child(gallery)
	gallery.popup_centered_ratio(.87)
	return gallery

func _ready() -> void:
	title = "人物模型"
	exclusive = true
	transient = true
	borderless = true
	visible = false
	close_requested.connect(hide)
	visibility_changed.connect(func():
		if not visible:queue_free()
	)
	window_input.connect(func(event: InputEvent):
		if event.is_action_pressed("ui_cancel"):
			set_input_as_handled()
			hide()
	)
	var background := PanelContainer.new()
	add_child(background)
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var margin := MarginContainer.new()
	for edge in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + edge, 12)
	background.add_child(margin)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 9)
	margin.add_child(content)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	content.add_child(row)
	reference_label = Label.new()
	reference_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reference_label.add_theme_font_size_override("font_size", 21)
	row.add_child(reference_label)
	if allow_switch:
		role_button = action(row, "", switch_role)
	light_button = action(row, "换殿内灯", toggle_light)
	distance_button = action(row, "看全身", toggle_distance)
	action(row, "返回", hide)
	var panels := HBoxContainer.new()
	panels.size_flags_vertical = Control.SIZE_EXPAND_FILL
	panels.add_theme_constant_override("separation", 10)
	content.add_child(panels)
	image = TextureRect.new()
	image.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	image.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	image.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	image.size_flags_stretch_ratio = .64
	panels.add_child(image)
	drawing = TextureRect.new()
	drawing.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	drawing.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	drawing.mouse_default_cursor_shape = Control.CURSOR_DRAG
	drawing.gui_input.connect(orbit_input)
	drawing.resized.connect(resize_view)
	panels.add_child(drawing)
	viewport_3d = SubViewport.new()
	viewport_3d.own_world_3d = true
	viewport_3d.msaa_3d = Viewport.MSAA_2X
	viewport_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
	drawing.add_child(viewport_3d)
	drawing.texture = viewport_3d.get_texture()
	world = Node3D.new()
	viewport_3d.add_child(world)
	var environment := WorldEnvironment.new()
	ambient = Environment.new()
	ambient.background_mode = Environment.BG_COLOR
	ambient.background_color = Color("#393b3c")
	ambient.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ambient.ambient_light_color = Color("#ebe1da")
	ambient.ambient_light_energy = .76
	environment.environment = ambient
	world.add_child(environment)
	key = DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-34, 144, 0)
	key.light_energy = .86
	world.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-26, -24, 0)
	rim.light_color = Color("#d0dfed")
	rim.light_energy = .46
	world.add_child(rim)
	camera = Camera3D.new()
	camera.fov = 25
	world.add_child(camera)
	camera.current = true
	var hint := Label.new()
	hint.text = "拖动模型查看侧面与背面"
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	content.add_child(hint)
	load_character()
	resize_view()

func action(row: HBoxContainer, caption: String, callback: Callable) -> Button:
	var button := Button.new()
	button.text = caption
	button.pressed.connect(callback)
	row.add_child(button)
	return button

func switch_role() -> void:
	role = "emperor" if role == "huoqubing" else "huoqubing"
	load_character()

func load_character() -> void:
	if is_instance_valid(actor):
		actor.hide()
		actor.queue_free()
	actor = HeroPerformer.create(role)
	world.add_child(actor)
	var royal := role == "emperor"
	image.texture = load("res://assets/participation/emperor_address.jpg" if royal else "res://assets/portraits/huoqubing.jpg")
	reference_label.text = "秦始皇 · 朝堂原画" if royal else "霍去病 · 图鉴原画"
	if allow_switch:
		role_button.text = "看霍去病" if royal else "看秦始皇"
	orbit = -.63 if royal else -.47
	frame_model()

func toggle_light() -> void:
	warm = not warm
	ambient.ambient_light_energy = .51 if warm else .76
	key.light_color = Color("#ffd8ac") if warm else Color.WHITE
	key.rotation_degrees.y = 119 if warm else 144
	light_button.text = "换日光" if warm else "换殿内灯"
	frame_model()

func toggle_distance() -> void:
	full_length = not full_length
	distance_button.text = "看半身" if full_length else "看全身"
	frame_model()

func resize_view() -> void:
	if not is_instance_valid(viewport_3d):
		return
	viewport_3d.size = Vector2i(drawing.size.round()).max(Vector2i(32, 32))
	frame_model()

func orbit_input(event: InputEvent) -> void:
	var motion := Vector2.ZERO
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		dragging = event.pressed
	elif event is InputEventMouseMotion and dragging:
		motion = event.relative
	elif event is InputEventScreenDrag:
		motion = event.relative
	if motion != Vector2.ZERO:
		orbit = wrapf(orbit - motion.x * .009, -PI, PI)
		tilt = clampf(tilt + motion.y * .003, -.26, .32)
		frame_model()

func frame_model() -> void:
	if not is_instance_valid(camera):
		return
	var focus := Vector3.UP * (.96 if full_length else 1.585)
	var distance := 4.69 if full_length else 1.62
	var aspect := float(viewport_3d.size.x) / viewport_3d.size.y
	distance *= maxf(1.0, .95 / aspect)
	camera.position = focus + Vector3(sin(orbit) * cos(tilt), sin(tilt), cos(orbit) * cos(tilt)) * distance
	camera.look_at(focus)
	viewport_3d.render_target_update_mode = SubViewport.UPDATE_ONCE
