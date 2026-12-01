extends SceneTree
var passed:=0
var failed:=0
func _init() -> void:call_deferred("run")
func check(value: bool,label: String) -> void:
 if value:passed+=1
 else:failed+=1;printerr("FAIL: "+label)
func finish(game) -> void:
 while game.directing:game.next_beat()
func settle(game) -> void:
 game.field.actors.animate(10,false)
# The dummy renderer discards uploaded MultiMesh transforms. Capture the exact batch
# arguments there and read back from the renderer when running with graphics.
class SurveyBoard extends TerrainBoard:
 func batch(id: String,transforms: Array) -> MultiMeshInstance3D:
  var drawn:=super.batch(id,transforms)
  if DisplayServer.get_name()=="headless" and definition["id"]=="monsoon":
   drawn.set_meta("survey_placements",transforms.duplicate())
  return drawn

func survey_pose(drawn: MultiMeshInstance3D,index: int) -> Transform3D:
 if drawn.has_meta("survey_placements"):return drawn.transform*drawn.get_meta("survey_placements")[index]
 return drawn.transform*drawn.multimesh.get_instance_transform(index)

func check_infirmary_path(region: TerrainBoard,bed: TriangleMesh) -> void:
 var treads: Array[Mesh]=[]
 var canes: Array[Mesh]=[]
 for id in MonsoonBankPath.TREADS:treads.append(FieldAssets.mesh(id))
 for id in MonsoonValley.BANK_CANES:canes.append(FieldAssets.mesh(id))
 var stones:=0
 var culms:=0
 var worst_gap:=0.
 var highest_tread:=0.
 var exposed_roots:=0.
 var wood_tops: Array[float]=[]
 for drawn in region.get_children():
  if not drawn is MultiMeshInstance3D:continue
  var batch:MultiMesh=drawn.multimesh
  var is_tread:=batch.mesh in treads
  var is_cane:=batch.mesh in canes
  var walk:bool=batch.mesh==FieldAssets.mesh("monsoon_shore_walk")
  var stair:bool=batch.mesh==FieldAssets.mesh("monsoon_landing_stair")
  if not (is_tread or is_cane or walk or stair):continue
  var shape:=batch.mesh.generate_triangle_mesh()
  var buried_rim:=PackedVector3Array()
  if is_tread:
   for surface_index in batch.mesh.get_surface_count():
    var vertices:PackedVector3Array=batch.mesh.surface_get_arrays(surface_index)[Mesh.ARRAY_VERTEX]
    for point in vertices:
     if point.y<-.055 and point not in buried_rim:buried_rim.append(point)
  for n in batch.instance_count:
   var pose:Transform3D=survey_pose(drawn,n)
   if walk or stair:
    var x:float=-.302 if walk else -.22
    var probe:=MonsoonValley.on_veranda(x,0,1.388)
    var local:=pose.affine_inverse()
    var surface:=shape.intersect_segment(local*(probe+Vector3.UP),local*(probe+Vector3.DOWN))
    if not surface.is_empty():wood_tops.append((pose*Vector3(surface.position)).y)
   elif is_cane:
    var p:=pose.origin
    var soil:=bed.intersect_segment(p+Vector3.UP*2,p-Vector3.UP*2)
    exposed_roots=maxf(exposed_roots,absf(p.y-soil.position.y) if not soil.is_empty() and p.y>=MonsoonValley.WATERLINE else INF)
    culms+=1
   else:
    stones+=1
    if buried_rim.is_empty():worst_gap=INF
    for point in buried_rim:
     var p:=pose*point
     var soil:=bed.intersect_segment(p+Vector3.UP,p-Vector3.UP)
     worst_gap=maxf(worst_gap,p.y-soil.position.y if not soil.is_empty() else INF)
    for xx:float in [-.3,0.,.28]:
     var p:=pose*Vector3(xx,0,0)
     var soil:=bed.intersect_segment(p+Vector3.UP,p-Vector3.UP)
     var cap:=shape.intersect_segment(Vector3(xx,1,0),Vector3(xx,-1,0))
     if soil.is_empty() or cap.is_empty():
      worst_gap=INF
     else:
      highest_tread=maxf(highest_tread,(pose*Vector3(cap.position)).y-soil.position.y)
 check(stones>=18 and worst_gap<.001 and highest_tread<.10,"the rain-worn flags are embedded at the centre and both edges of each tread")
 check(culms>35 and exposed_roots<.002,"individual cane bases follow the rendered dry bank throughout the near groves")
 check(wood_tops.size()==2 and absf(wood_tops[1]-wood_tops[0])<.012,"the shore walk joins an actual stair tread at the same elevation")
 print("MONSOON BANK stones=",stones," exposed_base=",worst_gap," maximum_exposed=",highest_tread," roots=",culms," root_error=",exposed_roots," joint_y=",wood_tops)

func run() -> void:
 var game: PhysicalExpedition=load("res://scenes/physical_expedition.tscn").instantiate()
 root.add_child(game);await process_frame
 game.get_node("/root/GameConnection").set_online(false)
 game.new_game();game.prologue.finish();game.begin_chapter(0);finish(game)
 game.open_decree();game.draft_choice="steady";game.review_decree();game.selected_kit=["builders","guard"];game.start_mission()
 game.set_process(false);game.field.set_process(false)
 var b:=game.field;var a:=b.actors
 check(is_instance_valid(b.camera) and b.terrain.mesh.get_surface_count()==1,"actual lit 3D scene is attached to the playable mission")
 # An instance count can be correct even when its procedural mesh failed to build.
 for id in ["wagon","wheel","horse","horse_leg","sack","ship","skiff","soldier","soldier_leg","leg","worker","medic","porter","tent","tower","well","crate","banner","stone","outcrop","tree","grass"]:
  var shape := FieldAssets.mesh(id)
  check(shape!=null and shape.get_surface_count()>0 and shape.get_aabb().has_volume(),"renderable field model: "+id)
 # Verify the field batches retain the imported, textured meshes after loading the scene.
 for id in ["soldier","soldier_leg","worker","medic","porter","horse","horse_leg","wagon","ship","skiff","tent","tower","outcrop","stone","tree","frontier_gate","pass_spur","pass_trestle","river_plume","monsoon_bamboo","valley_aqueduct","palace_capital"]:
  var imported := FieldAssets._try_load_external(id)
  check(imported!=null and not imported.resource_path.is_empty() and FieldAssets.mesh(id).resource_path==imported.resource_path,"uses authored model: "+id)
 var bounds:=b.terrain.mesh.get_aabb()
 check(bounds.size.x>100 and bounds.size.z>100 and b.height_at(-10.7,-7.2)>2.5 and b.node_position("ridge").y>b.height_at(b.river_x(b.node_position("ridge").z),b.node_position("ridge").z)+1.0,"continuous terrain extends beyond the orders and the pass has real relief")
 game.toggle_scenic()
 check(b.scenic_view and b.camera.projection==Camera3D.PROJECTION_PERSPECTIVE and not a.selection_ring.visible and not b.markers["bridge"].visible,"scenery view frames the live landscape with a perspective camera")
 check(game.field_view.size==Vector2i(1440,810) and game.field_image.size==Vector2(1440,810),"western landscape uses the full design aspect in the actual mission")
 check(b.camera.global_position.distance_to(YumenPass.EYE)<0.02 and is_equal_approx(b.camera.fov,YumenPass.FOV),"western vista opens at the surveyed camera")
 var upper_level:=YumenPass.water_level(8.0)
 check(b.stream_mirror_camera.cull_mask==2 and absf(b.stream_mirror_camera.global_position.y-(2*upper_level-b.camera.global_position.y))<.001,"the main vista reflects the upper ford at its own water level")
 check(upper_level-YumenPass.water_level(YumenPass.SITES.bridge.y)>1.3 and b.height_at(YumenPass.river(8.),8.)<upper_level-.25,"the flooded upper bend keeps a separate deep pool beneath the trestle")
 check(b.get_node("yumen_canyon").mesh.get_aabb().size.z>75 and b.get_node("yumen_fort").mesh.get_aabb().size.z>9,"the canyon and gate have independently modelled depth")
 var roof: TriangleMesh=b.get_node("yumen_fort").mesh.generate_triangle_mesh()
 var covered:=true
 for spot in [Vector3(8.45,8.5,-5.38),Vector3(10.1,8.5,-4.87),Vector3(13.21,8.5,-3.72),Vector3(11.0,8.5,-5.64)]:
  covered=covered and not roof.intersect_segment(spot,spot-Vector3.UP*2.25).is_empty()
 check(covered,"four gatehouse pitches shelter the gallery on both sides of the ridge")
 var gallery: ArrayMesh
 var expected:=FieldAssets._try_load_external("yumen_gallery_watch")
 for instance in b.find_children("*","MultiMeshInstance3D",true,false):
  var batch:=instance as MultiMeshInstance3D
  if batch.multimesh and batch.multimesh.mesh==expected and batch.get_layer_mask_value(2):
   gallery=batch.multimesh.mesh
   break
 var visible_faces:=0
 var supported_boots:=0
 if gallery:
  var heads: Array[Vector3]=[Vector3.ZERO,Vector3.ZERO,Vector3.ZERO]
  var count: Array[int]=[0,0,0]
  var soles: Array[Vector3]=[Vector3(0,INF,0),Vector3(0,INF,0),Vector3(0,INF,0)]
  for surface in gallery.get_surface_count():
   var material:=gallery.surface_get_material(surface).resource_name
   if material not in ["Painted skin","Boots and belt"]:continue
   var points:PackedVector3Array=gallery.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
   for point in points:
    var index:=0 if point.x<7.8 else (1 if point.x<9.5 else 2)
    if material=="Painted skin":
     heads[index]+=point;count[index]+=1
    elif point.y<soles[index].y:soles[index]=point
  for i in heads.size():
   if count[i] and roof.intersect_segment(b.camera.global_position,heads[i]/count[i]).is_empty():visible_faces+=1
   var foot:=soles[i]
   var support:=roof.intersect_segment(foot+Vector3.UP*.06,foot-Vector3.UP*.065)
   if not support.is_empty() and absf(support.position.y-foot.y)<.035:supported_boots+=1
 check(visible_faces==3 and supported_boots==3,"three sentries have clear faces from the actual valley camera and boots supported by the gallery or tower")
 var wind_mat:=b.gate_standard
 var was_paused:=b.paused
 var no_motion:=b.reduced_motion
 if wind_mat:
  b.paused=false;b.reduced_motion=false;b._process(.11)
  var gust:float=wind_mat.get_shader_parameter("wind_time")
  b.paused=true;b._process(.21)
  var held:=is_equal_approx(wind_mat.get_shader_parameter("wind_time"),gust)
  b.paused=false;b.reduced_motion=true;b._process(.25)
  check(gust>0 and held and is_equal_approx(wind_mat.get_shader_parameter("wind_time"),gust),"the hanging gate standards follow the active field clock and hold during pause and reduced motion")
 else:check(false,"the gallery carries its wind-driven standards")
 b.paused=was_paused;b.reduced_motion=no_motion
 var crossing:=b.node_position("bridge")
 var trestle_survey:=FieldAssets.mesh("yumen_bridge_abutments").generate_triangle_mesh()
 var tie_hit:=trestle_survey.intersect_segment(Vector3(-.72,.29,.335),Vector3(-.72,-.16,.335))
 check(not tie_hit.is_empty() and tie_hit.position.y<.19 and tie_hit.position.y>-.14,
  "the retained timber spans the broken joint below the wheel deck")
 var parked_contact:=true
 for side in [-1,1]:
  var tire:=YumenPass.cart_point(Vector3(.033,-.012,side*YumenPass.WAGON_TRACK*.5))
  parked_contact=parked_contact and absf(tire.y-b.height_at(tire.x,tire.z))<.01
 check(parked_contact,"both wheels of the survey cart sit on the turnout beside the east approach")
 var landing_step:=0.
 for side in [-1,1]:
  for i in 35:
   var station:=Vector3(3.13+.04*i,0,side*YumenPass.WAGON_TRACK*.5)
   var contact:=crossing+station.rotated(Vector3.UP,YumenPass.BRIDGE_ANGLE)
   var next:=contact+(Vector3.RIGHT*.04).rotated(Vector3.UP,YumenPass.BRIDGE_ANGLE)
   landing_step=maxf(landing_step,absf(b.surface_height(next.x,next.z)-b.surface_height(contact.x,contact.z)))
 check(landing_step<.015,"both wheel tracks climb from the eastern sill to the road without dropping off the last board")
 var east_end:=crossing+Vector3.RIGHT.rotated(Vector3.UP,YumenPass.BRIDGE_ANGLE)*3.03
 check(b.over_bridge(east_end) and not b.over_bridge(east_end+Vector3(0,0,1.05)),"bridge footprint follows the full angled timber span")
 var timber_span:=b.bridge_planks.multimesh.mesh.get_aabb()
 var front_left:=a.wheel_frame(a.wagon_frame(0),0).origin
 var front_right:=a.wheel_frame(a.wagon_frame(0),1).origin
 check(absf(front_left.distance_to(front_right)-YumenPass.WAGON_TRACK)<.015 and timber_span.size.z>YumenPass.WAGON_TRACK+.30,"west cart wheel gauge matches the parked cart and leaves timber on both sides")
 game.toggle_scenic()
 check(not b.scenic_view and a.selection_ring.visible and b.markers["bridge"].visible and b.zoom==TerrainBoard.OVERVIEW_SIZE,"overview restores selection and all destinations")
 check(a.wagon_bodies.multimesh.visible_instance_count==3 and a.sacks.multimesh.visible_instance_count==12 and a.escort["bodies"].multimesh.visible_instance_count==12,"visible carts, sacks and formation start from actual supplies and strength")
 var escort_root: Node3D=a.escort["root"]
 var all_grounded:=true
 for index in range(12):
  var local: Vector3=a.escort["bodies"].multimesh.get_instance_transform(index).origin
  var at: Vector3=escort_root.to_global(local)
  if absf(at.x)>11.8 or absf(at.z)>7.2:all_grounded=false
 check(all_grounded,"all initial formation feet remain on the terrain slab")
 var first: Transform3D=a.wagon_bodies.multimesh.get_instance_transform(0)
 var last: Transform3D=a.wagon_bodies.multimesh.get_instance_transform(2)
 check(b.pick_unit(b.camera.unproject_position(first*Vector3(0,.7,0)))=="convoy" and b.pick_unit(b.camera.unproject_position(last*Vector3(0,.7,0)))=="convoy","every visible grain wagon can be selected, including the rear of the column")
 var node_button: Button
 for c in game.controls:
  if is_instance_valid(c) and c.get_meta("action_id","")=="node:watch":node_button=c
 check(game.over_field_button(node_button.position+node_button.size*.5),"destination labels take input priority over models beneath them")
 game.mission_action("move","goal")
 check(game.mission.state["turn"]==0 and not a.moving(),"invalid direct movement neither animates nor spends a turn")
 game.mission_action("move","fork")
 var start:=a.convoy.position
 game.mission_action("move","bridge")
 check(game.mission.state["turn"]==1 and a.travel==0,"rapid consecutive orders cannot skip physical travel or spend a second turn")
 a.animate(.4,false)
 check(a.convoy.position.distance_to(start)>.01 and a.convoy.position.distance_to(b.node_position("fork"))>.01,"accepted order moves the actual convoy between endpoints")
 var frozen:=a.convoy.position;var wheel:=a.wheel_phase
 a.animate(5,true)
 check(a.convoy.position==frozen and a.wheel_phase==wheel,"pause freezes position and wheels without cancelling the accepted order")
 settle(game)
 game.project_labels()
 var crew_at:=game.canvas_point(b.camera.unproject_position(a.crews["builders"]["root"].position+Vector3(0,.65,.3)))
 check(not game.over_field_button(crew_at),"destination labels move clear of the actual builder formation after arrival")
 check(a.convoy.position.distance_to(b.node_position("fork"))<.08,"convoy finishes on the actual destination terrain")
 game.select_unit("guard");game.mission_action("prepare","bridge")
 check(game.mission.state["turn"]==1,"wrong crew cannot silently use another crew's tools")
 game.select_unit("builders");game.mission_action("prepare","bridge")
 check(game.mission.state["prepared"].has("bridge") and not b.visible_preparations.has("bridge"),"rules commit once, while the broken bridge waits for the dispatched builders")
 check(b.broken_rails.visible and not b.bridge_splice.visible,"a dispatched crew leaves the split rails visible during travel")
 a.animate(1.4,false)
 check(a.crews["builders"]["root"].position.distance_to(a.dispatch_from)>.5 and not b.visible_preparations.has("bridge"),"builders physically arrive before their work repairs the deck")
 a.animate(1.0,false)
 check(b.bridge_splice.visible and not b.broken_rails.visible,"bridge repair also installs new supports and handrails")
 check(b.visible_preparations.has("bridge") and a.dispatch_age<1,"bridge repairs after work, before the crew finishes returning")
 settle(game)
 check(a.crews["builders"]["root"].position.distance_to(a.dispatch_from)<.08 and game.mission.state["tools"]["builders"]==1,"prepared crew returns and spends exactly one tool use")
 game.select_unit("convoy");game.mission_action("move","bridge");settle(game)
 var wheels_on_deck:=true
 for wheel_id in range(4):
  var wheel_center:Vector3=a.wheel_frame(a.wagon_frame(0),wheel_id).origin
  var wheel_contact:float=wheel_center.y-.37*a.wagon_scale
  wheels_on_deck=wheels_on_deck and b.over_bridge(wheel_center) and absf(wheel_contact-b.surface_height(wheel_center.x,wheel_center.z))<.045
 check(wheels_on_deck,"all four lead wheels of the grain cart land on the repaired inclined deck")
 var middle:=game.mission.export_save();var restored:=ExpeditionMission.new()
 check(restored.restore(game.chapter_play(),middle) and restored.state==game.mission.state,"accepted route remains exactly replayable without visual animation in the save")
 var view:=SubViewport.new();view.own_world_3d=true;root.add_child(view);var restored_board:=TerrainBoard.new();view.add_child(restored_board);restored_board.build(game.chapter_play(),restored.state);restored_board.set_process(false)
 check(restored_board.visible_preparations.has("bridge") and not restored_board.actors.moving(),"fresh scene restores the repaired bridge and final position without replaying the order")
 game.toggle_quality()
 check(game.field_view.size==Vector2i(786,420) and not b.sunlight.shadow_enabled and game.journey["fluid_terrain"],"fluid mode actually reduces the render target and shadow cost and persists")
 check(game.field_point(Vector2(100,80))==Vector2(75,60) and game.canvas_point(Vector2(75,60))==game.BOARD_RECT.position+Vector2(100,80),"quality change preserves the input and projected label coordinate mapping")
 game.toggle_follow()
 check(b.follow_convoy and b.zoom<17.5,"close view follows the actual convoy rather than creating another scenario")
 game.toggle_follow()
 game.select_unit("guard");game.toggle_follow()
 b._process(.5)
 var guard_bodies: MultiMeshInstance3D = a.crews["guard"]["bodies"]
 var guard_center := guard_bodies.to_global(guard_bodies.multimesh.get_instance_transform(1)*Vector3(0,1.12,0))
 check((b.camera_target+Vector3.UP*.3).distance_to(guard_center)<.05 and b.zoom<4,"close camera frames the selected guard formation")
 game.toggle_follow();game.select_unit("convoy")
 game.mission_action("move","water")
 var passed_sill:=false
 var kept_track:=true
 for step in range(160):
  if not a.moving():break
  a.animate(.022,false)
  for wheel_id in range(4):
   var axle:Vector3=a.wheel_frame(a.wagon_frame(0),wheel_id).origin
   var local:Vector3=(axle-crossing).rotated(Vector3.UP,-YumenPass.BRIDGE_ANGLE)
   if local.x>2.7 and local.x<3.65:
    passed_sill=true
    kept_track=kept_track and absf(absf(local.z)-YumenPass.WAGON_TRACK*.5)<.04
 check(passed_sill and kept_track,"the convoy turns toward the salt station only after each wheel clears the eastern sill")
 var saved_route:=TerrainBoard.new();view.add_child(saved_route);saved_route.build(game.chapter_play(),game.mission.state)
 check(saved_route.actors.route==a.route,"a convoy reloaded on the salt road retains the same approach behind its lead wagon")
 saved_route.queue_free()
 settle(game);game.mission_action("move","goal")
 check(game.mission.state["status"]=="won" and not game.result_shown and a.moving(),"final report waits until the physical convoy reaches the goal")
 settle(game);game._process(.01)
 check(game.result_shown and game.view["grain"]==2400 and game.view["history"].is_empty(),"arrival opens the actual result and rehearsal never charges the campaign")
 game.accept_plan();var draft: Dictionary=game.view["draft"].duplicate(true)
 game.close_modal();game.core.confirm(draft["id"],int(game.view["revision"]));finish(game)
 game.core.confirm(draft["id"],int(game.view["revision"]))
 check(game.view["history"].size()==1,"physical rehearsal and actual decree still settle the campaign only once")
 # A costly crossing has different model quantities, and restoring it preserves those costs.
 var bad:=ExpeditionMission.new();bad.start(game.play_data["chapters"]["west"],"steady",["ropes","guard"])
 bad.act("move","fork");bad.act("move","bridge")
 restored_board.queue_free();await process_frame
 var loss_board:=TerrainBoard.new();view.add_child(loss_board);loss_board.build(bad.definition,bad.state);loss_board.set_process(false)
 check(loss_board.actors.wagon_bodies.multimesh.visible_instance_count==2 and loss_board.actors.sacks.multimesh.visible_instance_count==8 and loss_board.actors.escort["bodies"].multimesh.visible_instance_count==8,"unprotected crossing visibly loses one cart, four sacks and formation strength")
 # All six regional definitions build their own terrain; overseas transport uses ships.
 for id in ["steppe","markets","monsoon","europe","americas"]:
  var m:=ExpeditionMission.new();m.start(game.play_data["chapters"][id],"gold",["builders","guard"])
  var region:=SurveyBoard.new();view.add_child(region);region.build(m.definition,m.state);region.set_process(false)
  check(region.definition["id"]==id and region.actors.seafaring()==(id=="americas") and (id!="americas" or region.actors.wheels.multimesh.visible_instance_count==0),"region retains its own terrain and transport model: "+id)
  if id == "steppe":
   var stones := FieldAssets.mesh("steppe_ranges").generate_triangle_mesh()
   var clear_staging := true
   for cart in range(4):
    var wagon := region.actors.wagon_frame(cart)
    for axle in [-.65, .65]:
     for side in [-.72, 0.0, .72]:
      var tire_point: Vector3 = wagon * Vector3(side,0,axle)
      var soil := region.height_at(tire_point.x,tire_point.z)
      var hit := stones.intersect_segment(Vector3(tire_point.x,soil+4,tire_point.z),Vector3(tire_point.x,soil+.07,tire_point.z))
      if not hit.is_empty():clear_staging = false
   check(clear_staging,"all four steppe wagons form up clear of the rock ledges")
  if id in ["monsoon","europe"]:
   var deck:=region.upper_crossing
   var abutments:bool=region.height_at(deck.west.x,deck.west.z)>-.1 and region.height_at(deck.east.x,deck.east.z)>-.1
   var midpoint:Vector3=(deck.west+deck.east)*.5
   var collision:=deck.mesh.generate_triangle_mesh()
   var hit:=collision.intersect_segment(deck.to_local(midpoint+Vector3.UP*4),deck.to_local(midpoint+Vector3.DOWN*3))
   check(abutments and not hit.is_empty() and absf(deck.to_global(hit.position).y+.035-region.surface_height(midpoint.x,midpoint.z))<.02,"upper road has grounded abutments and the wheel contact matches the actual deck: "+id)
  if id=="monsoon":
   var hull := FieldAssets.mesh("monsoon_medicine_skiff")
   var rendered_bed := region.terrain.mesh.generate_triangle_mesh()
   check_infirmary_path(region,rendered_bed)
   var berths:Array[Transform3D]=[]
   for drawn in region.get_children():
    if drawn is MultiMeshInstance3D and drawn.multimesh and drawn.multimesh.mesh==hull:
     for n in drawn.multimesh.instance_count:berths.append(survey_pose(drawn,n))
   check(berths.size()==2,"both medicine skiffs are deployed on the actual river")
   var visited_shaders:=0
   for pose in berths:
    var key:="berth" if pose.origin.distance_to(MonsoonValley.on_skiff(Vector3.ZERO))<.01 else "upstream_berth"
    var contact:Vector4=region.water_material.get_shader_parameter(key)
    var heading:=pose.basis.z.normalized()
    if Vector2(pose.origin.x,pose.origin.z).distance_to(Vector2(contact.x,contact.y))<.001 and Vector2(heading.x,heading.z).distance_to(Vector2(contact.z,contact.w))<.001:visited_shaders+=1
    var least_clearance:=INF
    for surface in hull.get_surface_count():
     var vertices:PackedVector3Array=hull.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
     for local_point in vertices:
      if local_point.y>=0:continue
      var p:=pose*local_point
      var hit:=rendered_bed.intersect_segment(Vector3(p.x,4,p.z),Vector3(p.x,-3,p.z))
      least_clearance=minf(least_clearance,p.y-hit.position.y if not hit.is_empty() else -INF)
    check(is_finite(least_clearance) and least_clearance>0,"the submerged skiff clears the rendered riverbed at berth "+str(pose.origin))
   check(visited_shaders==2,"both hulls disturb the river at their measured world positions and bearings")
   region.set_scenic_view(true)
   check(region.camera.position.distance_to(MonsoonValley.EYE)<.01,"main monsoon lens remains at the bank reference position")
   var entrance_angle:float=region.orbit_angle
   var previous_eye:Vector3=region.camera.position
   var largest_step:=0.0
   for degree in range(1,361):
    region.orbit_angle=entrance_angle+deg_to_rad(degree)
    region.update_camera()
    largest_step=maxf(largest_step,previous_eye.distance_to(region.camera.position))
    previous_eye=region.camera.position
   check(largest_step<.35 and previous_eye.distance_to(MonsoonValley.EYE)<.01,"the full river orbit clears the grove smoothly and returns to the reference lens")
   var mirror:=region.monsoon_valley.mirror_camera
   var mirrored_y:=2*MonsoonValley.WATERLINE-region.camera.position.y
   check(absf(mirror.global_position.y-mirrored_y)<.001 and not mirror.get_cull_mask_value(1) and mirror.get_cull_mask_value(2),"river reflection follows the scenic lens and excludes its own water surface")
   region.set_scenic_view(false)
   check(region.monsoon_valley.mirror_view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"strategy view suspends the bank reflection capture")
  if id=="europe":
   var valley:=region.europe_valley
   check(is_instance_valid(valley) and is_instance_valid(valley.council.witness),"the same furnished hall stands at the European road destination")
   region.set_scenic_view(true)
   var reach:=region.camera.position
   var near_pier:=region.camera.unproject_position(EuropeValley.pier_top(12))
   var far_pier:=region.camera.unproject_position(EuropeValley.pier_top(2))
   check(reach.distance_to(EuropeValley.EYE)<.01 and near_pier.x>far_pier.x and near_pier.y<far_pier.y,"the continuous stone channel recedes across the reference frame")
   var arch:=FieldAssets.mesh("europe_aqueduct_arch").generate_triangle_mesh()
   check(arch.intersect_segment(Vector3(1.54,-2.1,-1),Vector3(1.54,-2.1,1)).is_empty() and not arch.intersect_segment(Vector3(1.54,-.96,-1),Vector3(1.54,-.96,1)).is_empty(),"water can pass beneath the actual cut-through stone vault")
   valley.next_view(region)
   var under:=region.camera.position
   var intrados_complete:=true
   for depth:float in [-.39,0.,.39]:
    var center:=Vector3(1.54,-2.36,depth)
    for step in range(1,12):
     var radial:=Vector3(cos(step*PI/12),sin(step*PI/12),0)
     var joint:=arch.intersect_segment(center,center+radial*1.32)
     if joint.is_empty() or absf(center.distance_to(joint.position)-1.21)>.034:intrados_complete=false
   check(intrados_complete,"front, middle and back voussoirs follow the barrel radius across the opening")
   valley.toggle_footing(region)
   var pier:=EuropeValley.pier_top(9)
   var toe:=Vector3(pier.x,region.height_at(pier.x,pier.z)+.20,pier.z)
   var ground:=region.terrain.mesh.generate_triangle_mesh()
   check(valley.at_footing and region.camera.is_position_in_frustum(toe) and ground.intersect_segment(region.camera.position,toe).is_empty(),"the ground-level view shows the foot of the pier above the rendered slope")
   var weathered_batches:=0
   for item in region.get_children():
    if not item is MultiMeshInstance3D:continue
    var batch: MultiMesh=item.multimesh
    if not batch.use_custom_data or not batch.use_colors:continue
    for surface in batch.mesh.get_surface_count():
     if batch.mesh.surface_get_material(surface)==valley.pier_stone:weathered_batches+=1
   check(weathered_batches==2,"the shaft and plinth use stone tint and local ground height together")
   valley.toggle_footing(region)
   check(not valley.at_footing and region.camera.position.distance_to(under)<.01,"looking up from the footing restores the original arch view")
   valley.toggle_footing(region)
   valley.next_view(region)
   check(under.distance_to(reach)>15 and region.camera.position.distance_to(region.node_position("watch"))<3 and region.camera.is_position_in_frustum(valley.council.position+Vector3.UP*.7),"streambed and post-road viewpoints bring the player under the spans and before the council")
   valley.next_view(region)
   check(region.camera.position.distance_to(reach)<.01,"third view returns to the calibrated valley camera")
   region.set_scenic_view(false)
  if id=="markets":
   var gate:=region.get_node("caravanserai_gate") as MeshInstance3D
   var solid:=gate.mesh.generate_triangle_mesh()
   var inv:=gate.transform.affine_inverse()
   var lane_open:=true
   for approach in ["bridge","watch"]:
    for offset in [-.24,0.0,.24]:
     var axle:=Vector3(0,.32,offset)
     if not solid.intersect_segment(inv*(region.node_position(approach)+axle),inv*(region.node_position("goal")+axle)).is_empty():lane_open=false
   check(lane_open and not solid.intersect_segment(Vector3(2.04,.51,-12.0),Vector3(2.04,.51,-15.0)).is_empty(),"both laden-cart approaches pass through the opening between solid gate piers")
   var office:=region.get_node("GuildQuaysideArcade") as MeshInstance3D
   var office_solid:=office.mesh.generate_triangle_mesh()
   var office_inverse:=office.transform.affine_inverse()
   var passable:=true
   for edge:Array in region.definition.edges:
    var start_point:=region.node_position(edge[0])
    var end_point:=region.node_position(edge[1])
    var flank:=Vector3.UP.cross(start_point.direction_to(end_point)).normalized()
    for side:float in [-.30,0.,.30]:
     var margin:=flank*side+Vector3.UP*.29
     if not office_solid.intersect_segment(office_inverse*(start_point+margin),office_inverse*(end_point+margin)).is_empty():passable=false
   check(passable and region.guild_lifters.mesh==FieldAssets.mesh("guild_quay_lifters"),"the waterfront office shares the investigation crew and leaves every loaded-cart route open")
   region.set_scenic_view(true)
   var camels:=region.market.camels
   var origin:=camels[0].position
   region.market.animate(region,region.time+1.07)
   var mid_stride:=camels[0].position
   check(camels.size()==2 and camels[0].get_blend_shape_count()==13 and mid_stride.distance_to(origin)>.06,
    "the market shows its two pace models advancing through the square")
   region.market.animate(region,region.time+1.07)
   check(camels[0].position.is_equal_approx(mid_stride),"a frozen animation clock keeps the camel planted")
   region.reduced_motion=true
   region.market.animate(region,region.time+1.07)
   var settled:=camels[0].position
   region.reduced_motion=false
   region.market.animate(region,region.time+1.11)
   check(settled.distance_to(mid_stride)>.1 and camels[0].position.is_equal_approx(settled),
    "reduced motion goes to the resting position and turning it off does not rewind the walk")
   var square_eye:=region.camera.position
   Caravanserai.toggle_quay_view(region)
   check(region.at_guild_quay and region.camera.position.distance_to(square_eye)>2,"the regional scenic control reaches the guild on the water")
   Caravanserai.toggle_quay_view(region)
   check(not region.at_guild_quay and region.camera.position.distance_to(square_eye)<.01,"return from the guild restores the original market view")
  if id=="americas":
   region.set_scenic_view(true)
   check(not region.sea_lanes.visible,"scenic sailing view clears the tactical navigation lanes")
   var harbor:=region.harbor
   check(region.camera.position.distance_to(HarborCoast.EYE)<.01 and region.actors.wagon_bodies.multimesh.mesh==FieldAssets.mesh("harbor_sailing_junk"),"the sea convoy uses rigged junks in the surveyed harbor")
   check(harbor.reflection_lens==region.camera and not harbor.reflected_lens.get_cull_mask_value(1),"the sea reflects the working harbor while excluding water from its own reflection")
   harbor.next_view(region)
   var pier_eye:=region.camera.position
   harbor.toggle_reef(region)
   check(harbor.at_reef and region.camera.position.distance_to(HarborCoast.REEF_EYE)<.01,"the fishing berth offers a reef-level view of the same pier")
   harbor.toggle_reef(region)
   check(not harbor.at_reef and region.camera.position.distance_to(pier_eye)<.01,"leaving the reef returns to the fishing berth")
   var pier:=harbor.get_node("harbor_fishing_pier") as MeshInstance3D
   var bottom:=region.terrain.mesh.generate_triangle_mesh()
   var toe_count:=0
   var min_burial:=INF
   for surface in pier.mesh.get_surface_count():
    if pier.get_surface_override_material(surface)!=harbor.pilings:continue
    for vertex:Vector3 in pier.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
     if vertex.y> -2.:continue
     var toe:=pier.to_global(vertex)
     var contact:=bottom.intersect_segment(toe+Vector3.UP*7,toe-Vector3.UP*2)
     if contact:
      toe_count+=1
      min_burial=minf(min_burial,contact.position.y-toe.y)
   check(toe_count>=16 and min_burial>.2,"submerged pile tips sit below the rendered harbour bed")
   var bands:=Image.load_from_file("res://assets/models/environment/harbor_shore_distance.png")
   var heights:=Image.load_from_file("res://assets/models/environment/harbor_seabed.png")
   var threshold_order:=true
   var within_wash:=0
   for row in range(0,bands.get_height(),11):
    for col in range(0,bands.get_width(),11):
     var sample:=bands.get_pixel(col,row)
     threshold_order=threshold_order and sample.r<=sample.g+.004 and sample.g<=sample.b+.004
     if absf(sample.g-.5)<.12:within_wash+=1
   check(threshold_order and within_wash>10,"shore bands expand seaward on ebb and preserve a local ribbon of breaking water")
   var shelf:=FieldAssets.mesh("harbor_tide_reef").generate_triangle_mesh()
   var measured:=true
   for pt:Vector2 in [Vector2(10.20,1.30),Vector2(9.78,.99),Vector2(9.26,1.76)]:
    var ray:=Vector3(pt.x,2.,pt.y)
    var bed:=shelf.intersect_segment(ray,ray-Vector3.UP*4.)
    var texel:=Vector2i((pt+Vector2(13,13))*32.)
    var chart_height:=heights.get_pixelv(texel).r*1.6-.95
    measured=measured and not bed.is_empty() and absf(chart_height-bed.position.y)<.035
   check(measured,"shallow-water chart includes the rendered submerged steps at the inlet")
   var lee_measured:=true
   for x in [18.5,21.3,24.6,26.2]:
    var shore:=ExpeditionLandscape.lee_waterline(x)
    var inland:=Vector2(x,shore-.75)
    var water:=Vector2(x,shore+.78)
    for pt:Vector2 in [inland,water]:
     var ray:=Vector3(pt.x,2.,pt.y)
     var bed:=bottom.intersect_segment(ray,ray-Vector3.UP*4.)
     var texel:=Vector2i((pt+Vector2(13,13))*32.)
     var chart_height:=heights.get_pixelv(texel).r*1.6-.95
     lee_measured=lee_measured and not bed.is_empty() and absf(chart_height-bed.position.y)<.04
    lee_measured=lee_measured and region.height_at(inland.x,inland.y)>HarborCoast.SEA
    lee_measured=lee_measured and region.height_at(water.x,water.y)<HarborCoast.SEA
   check(lee_measured,"the tide atlas uses both sides of the new, continuous lee beach")

   harbor.next_view(region)
   check(region.camera.position.distance_to(HarborCoast.wharf_point(HarborLandingView.EYE))<.01,"the fleet and the landing inquiry can see the same chart table from the same berth")
   harbor.next_view(region)
   var fastened:=harbor.mooring_lines.size()==2
   for time in [0.,4.5,13.2]:
    harbor.step_tide(time)
    for index in harbor.mooring_lines.size():
     var line:=harbor.mooring_lines[index]
     var quay_tie: Vector3=HarborCoast.DOCK_CLEATS[index]+Vector3.UP*.117
     var ship_tie: Vector3=harbor.moored[0].transform*(HarborCoast.HULL_CLEATS[index]+Vector3.UP*.091)
     fastened=fastened and line.position.is_equal_approx(quay_tie)
     fastened=fastened and (line.transform*Vector3.BACK).is_equal_approx(ship_tie)
   harbor.step_tide(0.)
   check(fastened,"both lines stay tied to the deck and their moving hull as the tide changes")
   var plank:=HarborCoast.wharf_point(Vector3(1.59,.064,-1.90))
   var inbound:=harbor.moored[0]
   var inv_hull:=inbound.global_transform.affine_inverse()
   var hit:=inbound.mesh.generate_triangle_mesh().intersect_segment(inv_hull*(plank+Vector3.UP*.12),inv_hull*(plank-Vector3.UP*.14))
   check(not hit.is_empty() and absf(inbound.to_global(hit.position).y-plank.y)<.07,"the inner gangplank meets the rendered hull within a step")
   region.preparation_finished("bridge");region.preparation_finished("bridge")
   check(harbor.channel_marks.size()==1 and absf(harbor.channel_marks.bridge.position.y-HarborCoast.SEA)<.001,"repeating a patrol restores one visible channel buoy at the surface")
   check(not harbor.cargo_brow.visible,"the outer loading brow stays stowed until the flagship settles")
   var arrival:=m.state.duplicate(true)
   arrival["node"]="goal";arrival["trail"]=["start","fork","bridge","water","goal"];arrival["prepared"]={"bridge":true}
   var restored_berth:=TerrainBoard.new();view.add_child(restored_berth);restored_berth.build(m.definition,arrival);restored_berth._process(0)
   var brow:=restored_berth.harbor.cargo_brow
   var toe_local:=restored_berth.actors.point_behind(0).affine_inverse()*(brow.transform*Vector3(0,0,1))
   check(brow.visible and absf(absf(toe_local.x)-.42)<.005 and absf(toe_local.y-.59)<.005 and restored_berth.harbor.channel_marks.has("bridge"),"a reloaded arrival lays the ramp onto the actual lead ship and restores its patrol buoy")
   var early:=brow.transform*Vector3(0,0,1)
   restored_berth._process(5.2)
   var hull:=restored_berth.actors.point_behind(0)
   var tip:=brow.transform*Vector3(0,0,1)
   check(absf(early.y-tip.y)>.001 and (hull.affine_inverse()*tip).distance_to(toe_local)<.005,"the loading brow follows the flagship as the tide changes")
   check(absf(restored_berth.harbor.channel_marks.bridge.position.y-HarborCoast.surface_y(restored_berth.harbor.channel_marks.bridge.position,restored_berth.time))<.001,"the patrol buoy rides the same local swell as the water")
   restored_berth.queue_free()

   region.set_scenic_view(false)
   check(region.sea_lanes.visible,"the sailing overview restores the tactical lanes")
   var dock:=region.node_position("start")
   check(region.height_at(dock.x,dock.z)<-.1 and absf(region.actors.convoy.position.y+.2)<.01,"overseas convoy docks at sea level beside its island, with buildings left ashore")
  region.queue_free();await process_frame
 view.queue_free();game.show_title();game.queue_free();await create_timer(1.0).timeout
 print("Physical logistics acceptance: %d passed, %d failed" % [passed,failed]);quit(0 if failed==0 else 1)
