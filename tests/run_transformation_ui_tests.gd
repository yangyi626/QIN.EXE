extends SceneTree
var game: ImperialTransformation
var passed:=0
var failed:=0
func _init() -> void:call_deferred("run")
func check(value: bool,label: String) -> void:
 if value:passed+=1
 else:failed+=1;printerr("FAIL: "+label)
func button(id: String) -> Button:
 for b in game.controls:
  if is_instance_valid(b) and b.is_visible_in_tree() and b.get_meta("action_id","")==id:return b
 return null

func click_on_screen(id: String) -> void:
 var control:=button(id)
 check(is_instance_valid(control),"visible control "+id)
 if control==null:return
 var target:=control.get_global_transform_with_canvas()*(control.size*.5)
 var mouse:=InputEventMouseMotion.new()
 mouse.position=target
 root.push_input(mouse,true)
 for pressed in [true,false]:
  var event:=InputEventMouseButton.new()
  event.button_index=MOUSE_BUTTON_LEFT
  event.pressed=pressed
  event.position=target
  root.push_input(event,true)

func verify_original(question: String,id: String) -> void:
 button("question:"+question).pressed.emit()
 await process_frame
 var room:=game.court_room
 button("proof:"+id).pressed.emit()
 await process_frame
 var inset:=game.modal_panel.find_children("*","SubViewport",true,false)
 check(inset.size()==1 and inset[0].world_3d==room.view_3d.find_world_3d(),"the "+id+" original is framed inside its own investigation room")
 button("accept_proof").pressed.emit()
 await process_frame
 check(game.court_room==room and id in game.view["known"],"filing "+id+" retains the room and records the original")

func finish_operation(campaign: TransformationCampaign,options: Array) -> void:
 campaign.propose("steady")
 var draft: Dictionary=campaign.state["draft"]
 campaign.confirm(draft["id"],draft["revision"])
 campaign.act("inspect",campaign.operation().sites()[0])
 for option in options:campaign.act("configure",option)
 campaign.act("launch")
 for turn in range(10):
  if campaign.operation().state["status"]!="running":break
  campaign.act("advance")
 check(campaign.operation().state["status"]=="won","operation can still be completed after its live investigation")
 campaign.return_to_map()

func run() -> void:
 game=load("res://scenes/imperial_transformation.tscn").instantiate();root.add_child(game);await process_frame
 game.get_node("/root/GameConnection").set_online(false)
 var untouched:=game.saved.duplicate(true);game.show_demo();await process_frame
 check(game.core.state.is_empty() and game.saved==untouched,"opening demonstration does not replace a retained campaign with a fresh one")
 game.show_title();game.new_game();await process_frame
 check(game.mode=="opening" and game.core.state["grain"]==2400,"new campaign introduces identity before spending any resource")
 button("opening_enter").pressed.emit();button("opening_enter").pressed.emit();await process_frame
 check(game.opening_page==2 and game.saved["presentation"]["opening_page"]==2,"background progress is saved separately from actual army orders")
 button("opening_enter").pressed.emit();await process_frame
 check(game.mode=="court" and game.saved["presentation"]["mode"]=="court","entering actual court does not resume stale opening presentation")
 button("continue_court").pressed.emit()
 check(game.court_room is CommandTentView,"the first audience starts in Zhao's physical command tent")
 await verify_original("grain","receipt")
 check(game.court_room is GrainStoreView,"asking about the shortage takes the player to the receiving ledger")
 var legacy:=game.core.export_save()
 legacy["dialogue"][-1].erase("question_id")
 game.show_title()
 game.saved=legacy
 game.resume_game()
 check(game.court_room is GrainStoreView and "receipt" in game.view["known"],"saves predating the question identifier recover the physical investigation")
 var saved_before_walk:=game.core.export_save()
 await process_frame
 click_on_screen("court_place:road")
 await process_frame
 check(game.court_room is WestRoadView,"the road button receives pointer input over the 3D room")
 click_on_screen("court_walk")
 await process_frame
 var crossing:=game.court_room as WestRoadView
 check(crossing!=null and crossing.below_bridge and game.core.export_save()==saved_before_walk,"the creek view uses the actual Yumen crossing and does not affect chapter progress")
 game.open_decree();await process_frame
 check(button("seal")!=null and game.modal=="decree","new shell exposes the real authored decree review")
 game.review_decree();await process_frame
 check(game.decree_reviewed() and button("seal").text.contains("按住"),"reviewed decree redraws into actual hold-to-seal rather than a stale review button")
 var draft: Dictionary=game.view["draft"].duplicate(true);game.close_modal();game.core.confirm(draft["id"],draft["revision"]);await process_frame
 check(game.mode=="operation" and game.core.state["grain"]==2100,"new shell reaches unresolved actual operation after once-only seal")
 var order_before_view:=game.core.export_save()
 button("field_observation").pressed.emit();await process_frame
 var overlook:=game.observation
 check(game.modal=="field_observation" and is_instance_valid(overlook) and overlook.terrain.western_pass,"the actual sealed order opens the authored Yumen terrain")
 check(game.board.paused and game.world_view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"viewing terrain suspends the deployment board")
 var angle: float=overlook.terrain.orbit_angle
 var turn:=InputEventMouseMotion.new();turn.button_mask=MOUSE_BUTTON_MASK_RIGHT;turn.relative=Vector2(130,12)
 overlook.move_camera(turn)
 check(not is_equal_approx(angle,overlook.terrain.orbit_angle),"the new terrain view accepts orbit input")
 button("observation_reset").pressed.emit()
 check(overlook.terrain.camera.position.distance_to(YumenPass.EYE)<.01,"reset returns to the authored Yumen camera")
 var escape:=InputEventKey.new();escape.pressed=true;escape.keycode=KEY_ESCAPE
 game._input(escape);await process_frame
 check(game.modal.is_empty() and game.observation==null and game.world_view.render_target_update_mode==SubViewport.UPDATE_ALWAYS and game.core.export_save()==order_before_view,"returning releases the terrain and preserves the full operation")
 game.select_site("bridge");game.deploy_tool("builders","bridge");game.deploy_tool("guard","camp");await process_frame
 check(game.board.current.state["escort"] and game.board.items.has("dynamic_escort"),"physical deployment appears as actual guard models")
 game.open_plan_details();await process_frame
 check(button("configure:route:ridge")!=null and not game.score_is_paused(),"deployment modal is readable without pausing the score")
 game.close_modal();game.core.act("launch");game.core.act("advance");await process_frame
 check(game.board.items["bridge_deck0"].visible and not game.board.items["bridge_deck1"].visible,"first construction turn visibly repairs only the first bridge span")
 var paused_turn: int=game.core.operation().state["turn"];game.paused=true;button("advance").pressed.emit()
 check(game.core.operation().state["turn"]==paused_turn,"paused shell blocks real time-advance inputs")
 game.paused=false
 var before:=game.core.export_save();game.show_demo();await process_frame;button("demo_back").pressed.emit();await process_frame
 check(game.core.export_save()==before and game.mode=="operation" and game.board.current.state["bridge"]==1,"replaying the demo returns to the exact in-progress real bridge")
 game.show_title();game.resume_game();await process_frame
 check(game.mode=="operation" and game.core.state["grain"]==2100,"returning to title and resuming does not duplicate order costs")
 for i in range(4):game.core.act("advance")
 game.core.return_to_map();await process_frame
 check(game.mode=="world" and button("camp")!=null,"world retains an always-reachable entry to every recruit")
 game.open_camp();await process_frame
 check(button("camp:zhangqian")!=null or button("adviser:zhangqian")!=null,"authored first recruit is exposed in the shared camp adapter")
 game.close_modal()
 var campaign:=game.core as TransformationCampaign
 game.begin_chapter(1);campaign.finish_intro()
 await verify_original("families","hostages")
 check(game.court_room is SteppeWatchView and game.court_room.showing_tally,"Ule's family question uses the existing tally staging")
 campaign.propose("steady")
 var second:Dictionary=campaign.state["draft"]
 campaign.confirm(second["id"],second["revision"])
 campaign.act("inspect","north")
 for plan in ["patrol_north:watch","reserve:east","pledge:yes"]:campaign.act("configure",plan)
 campaign.act("launch")
 for i in 3:campaign.act("advance")
 campaign.return_to_map()
 game.begin_chapter(2);button("continue_court").pressed.emit();await process_frame
 var guild:=game.court_room as MerchantGuildView
 check(guild!=null and guild.inspector.joints["Head"].mesh==FieldAssets.mesh("meng_quay_registered_head"),"the normal market audience uses the revised animated guild")
 button("question:ledger").pressed.emit();await process_frame
 check(game.court_room==guild and guild.speaker=="merchant","asking the merchant retains the room and uses its reply camera")
 button("proof:ledger").pressed.emit();await process_frame
 var readers:=game.modal_panel.find_children("*","SubViewport",true,false)
 check(readers.size()==1 and readers[0].world_3d==guild.view_3d.find_world_3d(),"the authored ledger opens a camera in the original physical room")
 button("accept_proof").pressed.emit();await process_frame
 check("ledger" in game.view["known"] and game.court_room==guild and not is_instance_valid(readers[0]),"accepting the proof records it and releases the inset")
 finish_operation(campaign,["port:alternate","price:4","volume:70","escort:yes"])
 game.begin_chapter(3);button("continue_court").pressed.emit()
 await process_frame
 var infirmary:=game.court_room as MonsoonInfirmaryView
 check(infirmary!=null and infirmary.camera.position.distance_to(MonsoonValley.EYE)<.02,"the main clinic enters from the surveyed stone path")
 var before_triage:=campaign.export_save()
 for i in range(3):
  click_on_screen("court_walk")
  await process_frame
 check(infirmary.viewpoint==MonsoonInfirmaryView.TRIAGE_STATION and campaign.export_save()==before_triage,
  "the canvas tent is inspectable without changing the evidence or the deployment")
 await verify_original("water","water")
 check(game.court_room==infirmary and infirmary.demonstrating and infirmary.viewpoint==MonsoonInfirmaryView.TRIAGE_STATION,
  "the real sample demonstration keeps the selected waiting area for the return")
 finish_operation(campaign,["source:upstream","drain:downstream","isolate:yes"])
 game.begin_chapter(4);button("continue_court").pressed.emit()
 await verify_original("letters","letters")
 check(game.court_room is RomanCouncilView and game.court_room.at_desk,"the question reframes the moving letter at its handover desk")
 button("court_walk").pressed.emit()
 button("question:letters").pressed.emit()
 var council:=game.court_room as RomanCouncilView
 check(council.at_desk,"asking the same question again returns to the letter handover after walking away")
 council.update_room(.08,true,true,true)
 check(council.hall.mouth.get_blend_shape_value(0)>.50 and
  council.hall.blue_pose.mesh!=council.hall.red_pose.mesh and
  council.hall.blue_pose.get_blend_shape_value(0)>0.,
  "the scribe speaks and the distinct listener meshes respond during the handover")
 council.respond({"actor":"meng"})
 council.update_room(.08,true,true,true)
 check(is_zero_approx(council.hall.mouth.get_blend_shape_value(0)),
  "another actor's cue leaves the scribe's mouth closed")
 council.update_room(.01,true,false,true)
 check(is_zero_approx(council.hall.blue_pose.get_blend_shape_value(0)) and
  is_zero_approx(council.hall.red_pose.get_blend_shape_value(0)),
  "reduced motion restores the authored listening poses")
 finish_operation(campaign,["autonomy:yes","trade:yes","review:yes","garrison:no"])
 game.begin_chapter(5);button("continue_court").pressed.emit()
 await verify_original("soundings","soundings")
 check(game.court_room is HarborLandingView and game.court_room.at_pilot,"the navigator presents the log at the original wharf")
 game.show_title();game.queue_free();await create_timer(1).timeout
 print("Transformation UI acceptance: %d passed, %d failed"%[passed,failed]);quit(0 if failed==0 else 1)
