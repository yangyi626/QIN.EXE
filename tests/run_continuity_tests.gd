extends SceneTree
var passed:=0
var failed:=0
func _init() -> void:call_deferred("run")
func check(value: bool,label: String) -> void:
	if value:passed+=1
	else:failed+=1;printerr("FAIL: "+label)
func finish(game: ContinuousExpedition) -> void:
	var n:=0
	while game.directing and n<20:game.next_beat();n+=1

func finger_clearances(hall: RomanCouncil) -> Array[float]:
	var nearest: Array[float]=[INF,INF,INF,INF]
	var paper:=hall.letter.mesh.generate_triangle_mesh()
	var to_letter:=hall.letter.global_transform.affine_inverse()*hall.writing_arm.global_transform
	var mesh:=hall.writing_arm.mesh
	for surface in mesh.get_surface_count():
		if mesh.surface_get_material(surface).resource_name!="Skin":continue
		var points: PackedVector3Array=mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
		for vertex in points:
			var p:=to_letter*vertex
			if p.z<-.033 or p.z>.030 or p.x<-.075 or p.x>=.039:continue
			var digit:=0 if p.x<-.046 else (1 if p.x<-.022 else (2 if p.x<.003 else 3))
			var hit:=paper.intersect_segment(Vector3(p.x,.15,p.z),Vector3(p.x,0,p.z))
			if hit:nearest[digit]=minf(nearest[digit],p.y-Vector3(hit.position).y)
	return nearest

func correspondence_fits(council: RomanCouncilView) -> bool:
	# Match the narrow panel used by the playable court's evidence dialog.
	var holder:=Control.new()
	root.add_child(holder)
	council.show_proof_object("letters",holder,false,Rect2(0,0,319,352))
	var view:=holder.find_children("*","SubViewport",true,false)[0] as SubViewport
	var lens:=view.get_camera_3d()
	var margin:=Rect2(Vector2(6,6),Vector2(view.size)-Vector2(12,12))
	var fits:=view.world_3d==council.view_3d.find_world_3d()
	for roll: MeshInstance3D in [council.hall.letter,council.hall.ochre_letter]:
		var bounds:=roll.mesh.get_aabb()
		for corner in 8:
			var point:=roll.to_global(bounds.get_endpoint(corner))
			fits=fits and not lens.is_position_behind(point) and margin.has_point(lens.unproject_position(point))
	holder.queue_free()
	return fits

func run() -> void:
	var game: ContinuousExpedition=load("res://scenes/continuous_expedition.tscn").instantiate()
	root.add_child(game);await process_frame
	game.get_node("/root/GameConnection").set_online(false)
	game.new_game();game.prologue.finish();game.begin_chapter(0);finish(game)
	game.journey["autoplay"]=false
	check_west_investigations(game)
	game.show_exploration("grain")
	var store:=game.scene_back as GrainStoreView
	check(store!=null and store.view_3d.own_world_3d and is_instance_valid(store.witness),"grain investigation opens the physical store and its witness")
	var receipt_button:=game.play_layer.get_node("hotspot_receipt") as Button
	var front:=receipt_button.position
	store.turn(.45)
	var expected:=store.position+store.camera.unproject_position(GrainStoreView.POINTS["receipt"])+Vector2(-50,55)
	check((receipt_button.position+receipt_button.size*.5).distance_to(expected)<1 and receipt_button.position.distance_to(front)>2,"receipt hotspot follows the bamboo ledger when the player turns")
	store.turn(-.45)
	var place_id: int=game.scene_back.get_instance_id()
	game.ask_at_scene("grain")
	check(game.in_world_dialogue and game.play_layer.visible and game.conversation.visible,"question is spoken over the actual persistent place")
	check(game.scene_back.get_instance_id()==place_id,"question does not replace the grain tent")
	game.next_beat()
	check(game.scene_back.get_instance_id()==place_id and game.spoken_actor.text=="蒙毅","the witness answers in the same scene")
	finish(game)
	check(game.scene_back.get_instance_id()==place_id and game.mode=="explore","the scene stays in place when conversation returns control")
	var before:=game.core.export_save()
	game.open_proof("receipt");game._process(.1)
	check(game.overlay.visible and game.play_layer.visible and game.canvas.get_child(game.canvas.get_child_count()-2)==game.overlay,"book overlays the same scene with mouse priority")
	check(not game.soundtrack.paused and not game.room.stream_paused,"reading keeps music and room playback running")
	check(game.core.export_save()==before and "receipt" not in game.view["known"],"opening book does not grant or execute anything")
	game.book_marks={"sent":true,"received":true,"needed":true};game.book_page=1;game.draw_book()
	check(game.core.export_save()==before,"marking actual ledger columns and turning a page does not invent canonical evidence")
	game.toggle_book_pause();game._process(.1)
	check(game.soundtrack.paused and game.room.stream_paused,"explicit pause in a book really pauses music and room")
	game.close_modal();game._process(.1)
	check(game.paused and game.soundtrack.paused,"closing book preserves an explicit pause")
	game.toggle_pause();game._process(.1)
	var track:=game.soundtrack.current
	var channel:=game.soundtrack.active_index
	game.open_proof("receipt");game._process(.1)
	check(not game.soundtrack.paused and game.soundtrack.current==track and game.soundtrack.active_index==channel,"reading does not restart or replace the music channel")
	game.close_modal();game.core.inspect("receipt")
	check(game.in_world_dialogue and game.spoken_actor.text=="秦始皇 · 你","accepting proof is followed by an in-place emperor response")
	finish(game)
	check(game.scene_back.get_instance_id()==place_id and "receipt" in game.view["known"],"witness response leaves the actual known proof in the same place")
	game.ask_at_scene("grain");game.journey["autoplay"]=true
	game.voice.stop();game.speech_length=0;game.sequence_age=100
	var index:=game.sequence_index
	game.paused=true;game._process(.01)
	check(game.sequence_index==index,"continuous conversation never advances while paused")
	game.paused=false;game._process(.01)
	check(game.sequence_index==index+1,"finished continuous speech moves to the answer without another click")
	finish(game);game.open_decree();game._process(.1)
	check(not game.soundtrack.paused,"decree reading also keeps the score alive")
	game.close_modal();game.core.propose("steady")
	var draft: Dictionary=game.view["draft"].duplicate(true)
	game.core.confirm(draft["id"],int(game.view["revision"]))
	game.voice.stop();game.speech_length=0;game.sequence_age=100;game._process(.01)
	check(game.sequence_index==1 and game.view["history"].size()==1,"courier presentation continues automatically without another settlement")
	finish(game);game._process(100)
	check(game.report_ready and game.view["phase"]=="result" and game.view["history"].size()==1,"automatic connective scenes stop at the real report and wait for the player")
	game.new_game();game.prologue.finish();game.core.state.completed=["west","steppe","markets"];game.begin_chapter(3);finish(game)
	var clinic:=game.scene_back as MonsoonInfirmaryView
	check(clinic!=null and clinic.board.actors==null and clinic.board.monsoon_valley!=null,"fourth chapter investigation opens the actual riverbank without deploying the army")
	var water_control:=game.play_layer.get_node("hotspot_water") as Button
	var start_pin:=water_control.position
	clinic.turn(.38)
	check(water_control.position.distance_to(start_pin)>2 and water_control.position.distance_to(game.play_layer.get_node("hotspot_ships").position)>50,"intake and transport controls stay attached to distinct locations after orbit")
	var berth := game.play_layer.get_node("clinic_berth") as Button
	berth.pressed.emit()
	check(clinic.viewpoint==1 and game.journey.investigation_stations.monsoon==1 and game.play_layer.get_node("hotspot_ships").visible,"skiff inspection keeps the manifest available and saves the berth viewpoint")
	var berth_eye := clinic.camera.position
	berth.pressed.emit()
	check(clinic.viewpoint==2 and clinic.camera.position.distance_to(berth_eye)>1.0,"the low bank inspection reaches a separate eye position")
	berth.pressed.emit()
	var shelter:=MonsoonValley.at_triage(Vector3(0,.70,.89))
	check(clinic.viewpoint==MonsoonInfirmaryView.TRIAGE_STATION and not clinic.camera.is_position_behind(shelter)
		and game.journey.investigation_stations.monsoon==clinic.viewpoint,"the covered waiting area has its own grounded viewpoint and can be saved")
	berth.pressed.emit()
	check(clinic.viewpoint==0 and water_control.visible and berth.text==clinic.next_label(),"returning to the infirmary restores the water intake and berth action")
	game.ask_at_scene("water")
	var doctor:=clinic.board.monsoon_valley.physician
	clinic.update_room(.55,true,true,true)
	check(clinic.showing_sample and clinic.sample_shot==1. and is_zero_approx(doctor.lift) and not water_control.visible and clinic.board.monsoon_valley.mirror_view.render_target_update_mode==SubViewport.UPDATE_DISABLED,"the emperor's water question cuts to the same desk with the dipper lowered")
	var rest:=doctor.cup_center()
	game.next_beat()
	clinic.update_room(1.38,true,true,true)
	var sample:=doctor.cup_center()
	var jar:=doctor.to_global(MonsoonPhysician.JAR_WATER)
	var cup_px:=clinic.position+clinic.camera.unproject_position(sample)*clinic.size/Vector2(clinic.view_3d.size)
	var jar_px:=clinic.position+clinic.camera.unproject_position(jar)*clinic.size/Vector2(clinic.view_3d.size)
	var subtitle_panel:=game.conversation.get_child(0) as Control
	check(clinic.demonstrating and game.sequence[game.sequence_index].actor=="meng" and doctor.pouring.visible and doctor.dipper.get_blend_shape_value(0)>.99 and sample.y-rest.y>.12,"the physician raises and pours the specimen during Meng Yi's spoken reply")
	check(cup_px.y>93 and cup_px.y<jar_px.y and jar_px.y<subtitle_panel.position.y-10 and cup_px.x>0 and jar_px.x<clinic.size.x,"the lifted sample and the open jar are both visible above dialogue controls")
	clinic.update_room(2.15,false,true,true)
	check(doctor.pouring.visible and is_equal_approx(clinic.gesture_time,1.38),"pausing the sampling scene holds the hand and the stream")
	clinic.update_room(.02,true,false,true)
	check(doctor.lift==1. and not doctor.pouring.visible,"reduced motion shows a held water sample")
	clinic.update_room(3.8,true,true,true)
	check(is_zero_approx(doctor.lift) and not doctor.pouring.visible,"the dipper returns to the jar after one demonstration")
	finish(game)
	clinic.update_room(.6,true,true,false)
	check(is_zero_approx(clinic.sample_shot) and clinic.viewpoint==0 and water_control.visible and clinic.board.water_material.get_shader_parameter("reflect_bank"),"the inquiry returns to the saved infirmary viewpoint after the reply")
	game.open_proof("water")
	check(game.scene_back==clinic and game.modal=="proof" and game.view.offered.has("water"),"asking at the intake opens the real water record over the same model")
	game.close_modal()
	game.new_game();game.prologue.finish();game.core.state.completed=["west","steppe","markets","monsoon"];game.begin_chapter(4);finish(game)
	var council:=game.scene_back as RomanCouncilView
	check(council!=null and is_instance_valid(council.hall.witness),"the fifth chapter opens the furnished municipal hall")
	var letters:=game.play_layer.get_node("hotspot_letters") as Button
	var seals:=letters.position
	council.turn(.39)
	var projected:=council.position+council.camera.unproject_position(council.point_at("letters"))+Vector2(-22,-27)
	check((letters.position+letters.size*.5).distance_to(projected)<1 and letters.position.distance_to(seals)>3,"sealed letters stay attached to the desk under orbit")
	var voting:=game.play_layer.get_node("hotspot_voting") as Button
	var charter:=game.play_layer.get_node("hotspot_charter") as Button
	check(voting.position.distance_to(letters.position)>70 and charter.position.distance_to(letters.position)>55,"the voting diptych, two letters and charter have distinct investigation targets")
	var desk_button:=game.play_layer.get_node("council_desk") as Button
	var stamp:=council.point_at("letters")
	var ochre_stamp:=council.hall.ochre_seal()
	var contact:=finger_clearances(council.hall)
	check(contact.min()>=0.0 and contact.max()<.0015,"all four pads meet the top winding of the physical letter within 1.5 mm")
	desk_button.pressed.emit()
	council.update_room(.45,true,true,false)
	var halfway:=council.hall.reach
	council.update_room(1.,true,true,false)
	check(council.at_desk and game.journey.investigation_stations.europe==1 and letters.visible and not voting.visible and not charter.visible,"the close desk view persists and keeps its letter target available")
	check(halfway>0 and halfway<1 and absf(council.point_at("letters").distance_to(stamp)-RomanCouncil.LETTER_TRAVEL)<.0001 and is_equal_approx(council.hall.writing_arm.get_blend_shape_value(0),1.),"the hand and the selectable wax seal advance together")
	check(council.hall.ochre_seal().is_equal_approx(ochre_stamp),"the other directive remains at its original place on the desk")
	check(correspondence_fits(council),"both physical rolls fit completely in the same-world proof panel")
	desk_button.pressed.emit()
	council.update_room(.1,true,true,false)
	council.update_room(.1,true,false,false)
	check(not council.at_desk and voting.visible and charter.visible and council.point_at("letters").distance_to(stamp)<.0001,"reduced motion completes the return and restores both other evidence targets")
	game.ask_at_scene("letters");finish(game);game.open_proof("letters")
	check(game.scene_back==council and game.modal=="proof" and "letters" in game.view.offered,"the original correspondence opens over the same Roman hall")
	game.close_modal()
	game.new_game();game.prologue.finish();game.core.state.completed=["west","steppe","markets","monsoon","europe"];game.begin_chapter(5);finish(game)
	var landing:=game.scene_back as HarborLandingView
	check(landing!=null and landing.board.actors==null and landing.board.harbor.moored.size()==3,"the sixth chapter opens the chart wharf and its three moored ships without a second expedition")
	var separated:=true
	var follows_chart:=true
	var route_pin:=game.play_layer.get_node("hotspot_route") as Button
	for angle in [-.71,.71,.71]:
		landing.turn(angle)
		var centers:Array[Vector2]=[]
		for pin: Dictionary in landing.pins:
			var projected_pin:=landing.position+landing.camera.unproject_position(landing.point_at(pin.id))+Vector2(pin.offset)
			var center:Vector2=pin.button.position+pin.button.size*.5
			if center.distance_to(projected_pin)>1 or pin.leader.points[0].distance_to(projected_pin-Vector2(pin.offset))>1:follows_chart=false
			for previous in centers:
				if previous.distance_to(center)<58:separated=false
			centers.append(center)
	check(follows_chart and separated and is_instance_valid(route_pin),"the sounding book, sealed reply and route chart remain separately selectable across the wharf orbit")
	var sailor:=landing.board.harbor.navigator
	var pilot_button:=game.play_layer.get_node("harbor_pilot") as Button
	var leaf:=landing.point_at("soundings")
	pilot_button.pressed.emit()
	landing.update_room(.49,true,true,false)
	var raising:=sailor.amount
	check(landing.at_pilot and raising>.1 and raising<.9 and is_equal_approx(sailor.reading.get_blend_shape_value(0),raising) and leaf.distance_to(landing.point_at("soundings"))>.025,"hands and sounding sheet rise together as the player approaches the navigator")
	landing.update_room(.2,false,true,false)
	check(is_equal_approx(sailor.amount,raising) and not route_pin.visible,"pausing holds the reading pose and focuses input on the sounding sheet")
	landing.update_room(1.,true,true,false)
	var evidence_button:=game.play_layer.get_node("hotspot_soundings") as Button
	check(is_equal_approx(sailor.amount,1.) and game.journey.investigation_stations.americas==1 and evidence_button.position.y+evidence_button.size.y<655,"the close reading station persists and its button is clear of the bottom controls")
	evidence_button.hide()
	landing.voicing=true
	var widest:=0.0
	for frame in 15:
		landing.update_room(1./30.,true,true,true)
		widest=maxf(widest,sailor.skin.get_shader_parameter("articulation"))
	check(not evidence_button.visible and widest>.7,"the pilot speaks on his own cue while conversation controls keep the sounding pin hidden")
	landing.voicing=false
	landing.update_room(.1,true,true,true)
	check(is_zero_approx(sailor.skin.get_shader_parameter("articulation")),"the navigator listens with closed lips during the other speakers' lines")
	sailor.present(1.,3.23)
	check(sailor.lids.get_blend_shape_value(0)>.98,"the navigator closes his eyelids over the modelled eyes")
	pilot_button.pressed.emit()
	landing.update_room(0.,true,false,false)
	check(not landing.at_pilot and route_pin.visible and is_zero_approx(sailor.amount) and is_zero_approx(sailor.lids.get_blend_shape_value(0)),"reduced motion restores the open eyes, lowered sheet and all chart-table evidence")
	game.ask_at_scene("soundings");finish(game);game.open_proof("soundings")
	check(game.scene_back==landing and game.modal=="proof" and "soundings" in game.view.offered,"a sounding record opens over the same wharf after the pilot answers")
	game.close_modal()
	check_penglai_chart(game)
	check_daze_register(game)
	check_antarctic_archive(game)
	check_paradox_court(game)
	check_steppe_investigation(game)
	check_guild_investigation(game)
	await check_hero_encounters(game)
	game.show_title();game.queue_free();await create_timer(1).timeout
	print("Scene continuity acceptance: %d passed, %d failed" % [passed,failed]);quit(0 if failed==0 else 1)

func check_court_hands(room: ParadoxCourtView) -> void:
	var skin: PackedVector3Array=room.hands.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var desk:=FieldAssets.mesh("core_furnishings").generate_triangle_mesh()
	var pads: Array[Vector2]=[Vector2(.030,.280),Vector2(.055,.275),Vector2(.072,.291),Vector2(.083,.330),Vector2(-.020,.332),
		Vector2(-.634,.279),Vector2(-.657,.270),Vector2(-.677,.285),Vector2(-.691,.322),Vector2(-.589,.335)]
	var lowest:=PackedFloat32Array()
	lowest.resize(pads.size())
	lowest.fill(INF)
	for local_point in skin:
		var world:=room.hands.to_global(local_point)
		for i in pads.size():
			if pads[i].distance_squared_to(Vector2(world.x,world.z))<.000022:
				lowest[i]=minf(lowest[i],world.y)
	for i in pads.size():
		var at:=Vector3(pads[i].x,.85,pads[i].y)
		var hit:=desk.intersect_segment(at,at-Vector3.UP*.08)
		var clearance: float=lowest[i]-float(hit.position.y) if hit else INF
		check(clearance>=0. and clearance<.0015,"each distal pad rests at the lacquer surface: "+str(i))
	var old_neck:=room.emperor.joints["Head"].position
	var hand_pose:=room.hands.global_transform
	room.elapsed=2.03
	room.pose_witness(false)
	check(room.vestments.get_blend_shape_value(0)>.99 and room.emperor.joints["Head"].position.y-old_neck.y>.003,"the head rises with the embroidered shoulders")
	check(room.hands.global_transform==hand_pose and room.hands.mesh.get_blend_shape_count()==0,"breathing preserves the fingers' contacts")
	room.update_room(0.,true,false,false)
	check(is_zero_approx(room.vestments.get_blend_shape_value(0)) and room.emperor.joints["Head"].position.is_equal_approx(old_neck),"reduced motion returns collar and head to rest")
	var portrait:=room.emperor.joints["Head"] as MeshInstance3D
	var surfaces: Array[String]=[]
	for i in portrait.mesh.get_surface_count():
		surfaces.append(portrait.mesh.surface_get_material(i).resource_name)
	surfaces.sort()
	check(surfaces==["Face and swept hair","Imperial eyes","Imperial portrait","Neck","Trimmed whiskers"] and not room.emperor.joints["Pendents"].visible,"the court coronet retains the gallery face, eyes and neck")

func check_penglai_chart(game: ContinuousExpedition) -> void:
	var history:=SevenCampaignCore.new()
	history.start(game.data)
	for i in 4:
		history.enter_chapter(i)
		history.finish_intro()
		history.scan()
		history.inspect("scan")
		history.propose("steady")
		history.confirm(history.state.draft.id,history.state.revision)
		history.return_to_map()
	var unlocked:=history.export_save()
	for option: int in [0,1]:
		game.new_game()
		game.prologue.finish()
		game.core.restore(game.data,unlocked)
		game.map_options.get_node("hidden_penglai").pressed.emit()
		finish(game)
		var room:=game.interlude_field as PenglaiHarbor
		check(is_instance_valid(room) and room.station==0 and room.chart.visible and not room.signed_chart.visible,"the preserved fleet reaches the original unsigned Penglai chart")
		if not is_instance_valid(room):return
		var chart_pose:=room.chart.global_transform
		var revision: int=game.view.revision
		game.toolrow.get_node("penglai_view").pressed.emit()
		room.update_room(.1,true,false,false)
		var table_on_left:=room.camera.unproject_position(room.chart.global_position).x<room.view_3d.size.x*.50
		var hoard_on_right:=room.camera.unproject_position(room.chests.global_position).x>room.view_3d.size.x*.50
		var bow:=room.boat.to_global(Vector3(0,.90,-2.63))
		var stern:=room.boat.to_global(Vector3(0,.90,2.63))
		check(room.station==1 and table_on_left and hoard_on_right and room.camera.is_position_in_frustum(room.chests.global_position) and room.camera.is_position_in_frustum(bow) and room.camera.is_position_in_frustum(stern),"the terrace reverse frames both ends of the moored boat, Tang He's table and the treasure shore")
		game.toolrow.get_node("penglai_view").pressed.emit()
		room.update_room(.1,true,false,false)
		check(room.station==2 and room.camera.is_position_in_frustum(room.chart.position) and room.camera.is_position_in_frustum(room.head.global_position),"the chart desk frames the gallery officer and his actual chart")
		check(game.view.revision==revision and room.chart.global_transform==chart_pose,"inspecting the island leaves the chart unsigned and the campaign intact")
		game.show_title()
		game.resume_game()
		room=game.interlude_field as PenglaiHarbor
		check(is_instance_valid(room) and room.station==2,"Penglai restores the table from the saved voyage")
		game.open_hidden_decree(option)
		game.review_decree()
		check(room.chart.visible and not game.view.flags.get("ocean_chart",false),"reviewing the chart does not sign or transfer it")
		game.close_modal()
		game.core.resolve_interlude(option,game.view.revision)
		var chart_taken:=option==0
		room.update_room(0.,true,false,false)
		check(room.signed_chart.visible==chart_taken and room.signed_chart.get_parent()==room.boat and room.chart.visible!=chart_taken,"only the verified chart is signed and stowed aboard")
		check(room.station==room.result_station(room.outcome) and bool(game.view.flags.get("ocean_chart",false))==chart_taken and ("tanghe" in game.view.roster)==chart_taken,"the physical outcome matches recruitment and the ocean route")
		game.show_title()
		game.resume_game()
		room=game.interlude_field as PenglaiHarbor
		check(room.station==room.result_station(room.outcome) and room.signed_chart.visible==chart_taken,"the resolved voyage retains its chart and camera after reload")
		game.core.leave_interlude()
		check(not is_instance_valid(game.interlude_field),"leaving Penglai returns to the map and releases the island")

func check_daze_register(game: ContinuousExpedition) -> void:
	var history:=SevenCampaignCore.new()
	history.start(game.data)
	for i in 4:
		history.enter_chapter(i)
		history.finish_intro()
		history.propose("iron")
		history.confirm(history.state.draft.id,history.state.revision)
		history.return_to_map()
	var crisis:=history.export_save()
	for option: int in [0,1,2]:
		game.new_game()
		game.prologue.finish()
		game.core.restore(game.data,crisis)
		game.map_options.get_node("hidden_daze").pressed.emit()
		finish(game)
		var room:=game.interlude_field as DazeRegister
		check(is_instance_valid(room) and room.station==0 and room.is_visible_in_tree() and room.camera.is_position_in_frustum(room.assembly.envoy.global_position) and room.camera.is_position_in_frustum(room.assembly.heads[0].global_position),"the mandatory Daze crisis opens on the envoy and torchbearers together in the village")
		if not is_instance_valid(room):return
		if option==0:
			var initial_eye:=room.camera.position
			var initial_screen:=room.camera.unproject_position(room.assembly.envoy.global_position)
			room.turn(.4)
			check(room.camera.position.distance_to(initial_eye)>1.0,"the opening turn moves around the near villagers and changes their overlap")
			check(room.camera.unproject_position(room.assembly.envoy.global_position).distance_to(initial_screen)>20.,"turning in the village reframes the physical envoy")
			room.turn(-.4)
			check(room.camera.position.distance_to(initial_eye)<.001 and room.camera.unproject_position(room.assembly.envoy.global_position).distance_to(initial_screen)<1.,"turning back restores the opening composition")
		var grain_before:=int(game.view.grain)
		for station in range(1,room.station_count()):
			game.toolrow.get_node("daze_view").pressed.emit()
		room.update_room(0.,true,false,false)
		check(room.visible and room.register.visible and not room.sealed_register.visible and room.camera.is_position_in_frustum(room.register.position),"the physical household copy can be inspected before the decree")
		game.show_title()
		game.resume_game()
		room=game.interlude_field as DazeRegister
		check(room.station==4 and int(game.view.grain)==grain_before,"the inspection restores without spending seed grain")
		game.core.resolve_interlude(option,game.view.revision)
		var cost:=int(game.data.interludes.daze.choices[option].cost)
		check(grain_before-int(game.view.grain)==cost,"the physical set follows the original Daze cost once")
		if option==1:
			check(game.view.phase=="ending" and game.view.ending.code=="uprising" and not is_instance_valid(game.interlude_field),"the levy closes the physical archive and reaches the canonical uprising ending")
			continue
		var returned:=option==0
		check(room.station==room.result_station(room.outcome) and room.register.visible==returned and room.sealed_register.visible!=returned,"the physical result distinguishes the public and restricted registers")
		check((room.register.position==room.PUBLIC_COPY)==returned and (room.grain.position==room.PUBLIC_SACK)==returned,"the grain and public copy move together only for redress")
		game.journey.erase("daze_station")
		game.save_journey()
		game.show_title()
		game.resume_game()
		room=game.interlude_field as DazeRegister
		check(room.station==room.result_station(room.outcome) and int(game.view.grain)==grain_before-cost,"older resolved saves without a Daze camera restore at the correct physical outcome")
		game.core.leave_interlude()
		check(game.view.phase=="map" and not is_instance_valid(game.interlude_field),"leaving the resolved archive returns control to the campaign")

func check_antarctic_archive(game: ContinuousExpedition) -> void:
	game.new_game()
	game.prologue.finish()
	var history:=SevenCampaignCore.new()
	history.start(game.data)
	for i in 6:
		history.enter_chapter(i)
		history.finish_intro()
		history.scan()
		history.inspect("scan")
		history.propose("steady")
		history.confirm(history.state.draft.id,history.state.revision)
		history.return_to_map()
	var unlocked:=history.export_save()
	for option: int in [0,1]:
		game.new_game()
		game.prologue.finish()
		game.core.restore(game.data,unlocked)
		game.map_options.get_node("hidden_antarctica").pressed.emit()
		finish(game)
		var room:=game.ice_chamber
		check(is_instance_valid(room) and room.outcome.is_empty(),"the hidden voyage opens its physical archive before a decree")
		if not is_instance_valid(room):return
		game.preference_panel.reduced_motion=false
		game.toolrow.get_node("polar_view").pressed.emit()
		room.update_room(.32,true,true,false)
		check(room.movement>0 and room.movement<1 and room.station==1,"the envoy can approach the exhibited original")
		room.update_room(.1,true,false,false)
		check(room.movement==1. and room.camera.position.is_equal_approx(room.destination_eye()),"reduced motion settles at the actual case")
		game.toolrow.get_node("polar_view").pressed.emit()
		room.update_room(0.,true,false,false)
		check(room.station==2 and room.camera.is_position_in_frustum(Vector3(.145,.017,.04)),"the 2076 plate is visible from its inspection station")
		game.toolrow.get_node("polar_view").pressed.emit()
		room.update_room(.42,true,true,false)
		check(room.envoy.position.distance_to(AntarcticChamber.WINDOW_MARK)>.1 and room.envoy.position.distance_to(AntarcticChamber.HATCH_MARK)>.1 and maxf(room.envoy.get_blend_shape_value(0),room.envoy.get_blend_shape_value(1))>.1,"the envoy takes a step toward the doorway during the approach")
		room.update_room(.1,true,false,false)
		var from_lens:=room.lid.to_local(room.camera.global_position)
		var face:=room.lid.to_local(room.neck.global_position+Vector3.UP*.14)
		check(room.envoy.position==AntarcticChamber.HATCH_MARK and absf(room.neck.rotation.y)>.8 and room.lid.mesh.generate_triangle_mesh().intersect_segment(from_lens,face).is_empty(),"the hatch frames the envoy's glance clear of the open lid")
		game.show_title()
		game.resume_game()
		room=game.ice_chamber
		check(is_instance_valid(room) and room.station==3 and room.envoy.position==AntarcticChamber.HATCH_MARK,"the reverse hatch station survives returning to the title")
		game.open_hidden_decree(option)
		game.review_decree()
		check(room.outcome.is_empty() and not game.view.flags.get("truth_key",false),"reviewing an Antarctic choice leaves the original in situ")
		game.close_modal()
		game.core.resolve_interlude(option,game.view.revision)
		room.update_room(.1,true,false,false)
		var secured: bool=option==0
		var destination:=AntarcticChamber.TRANSFER if secured else AntarcticChamber.ARCHIVE
		check(room==game.ice_chamber and room.original.position==destination and room.envoy.position==AntarcticChamber.WINDOW_MARK and bool(game.view.flags.get("truth_key",false))==secured,"the settled choice determines who holds the original")
		check(is_zero_approx(room.lid.rotation.x)!=secured,"only sealing the cabin closes the source chest")
		game.show_title()
		game.resume_game()
		check(game.ice_chamber.station==1 and game.ice_chamber.original.position==destination,"a resolved voyage reopens at its correct case")
		game.core.leave_interlude()
		check(not is_instance_valid(game.ice_chamber),"the hidden chamber leaves the scene on returning to the map")

func check_council_gesture(room: ParadoxCourtView) -> void:
	var bench:=room.council
	check(bench.meng.joints["Head"].mesh==FieldAssets.mesh("meng_quay_registered_head"),"the final council uses the same re-sculpted face as the guild")
	room.respond({"actor":"meng","text":"请逐项具名复核，再收回权限。"})
	room.update_room(.57,true,true,true)
	check(bench.lift>.99 and bench.slip.position.is_equal_approx(ParadoxCouncil.RAISED),"Meng raises the signed slip on his spoken cue")
	check(bench.sleeve.get_blend_shape_value(0)>.99 and bench.meng.joints["Mouth"].get_blend_shape_value(0)>0,"the same witness moves his sleeve and speaks")
	check(bench.clerk.get_parent()!=bench.listener.get_parent() and not bench.clerk.rotation.is_equal_approx(bench.listener.rotation),"the clerk and listening witness have different bodies and eyelines")
	var elapsed := room.elapsed
	room.elapsed = 4.72-.69+.12-.06
	room.update_room(0.,true,true,true)
	check(bench.meng.joints["LeftLid"].get_blend_shape_value(1)>.99,
		"the final council blink follows Meng's fitted halfway lid during the line")
	room.elapsed = elapsed
	room.respond({"actor":"terminal","text":"请核对。"})
	room.update_room(.1,true,true,true)
	check(is_zero_approx(bench.lift) and is_zero_approx(bench.meng.joints["Mouth"].get_blend_shape_value(0)),"the terminal's reply leaves Meng listening")
	room.update_room(0.,true,false,false)
	check(bench.slip.position==ParadoxCouncil.LOWERED and is_zero_approx(bench.sleeve.get_blend_shape_value(0)),"reduced motion preserves the grip at rest")

func check_paradox_court(game: ContinuousExpedition) -> void:
	game.new_game()
	game.prologue.finish()
	game.core.state.completed=["west","steppe","markets","monsoon","europe","americas"]
	game.begin_chapter(6)
	finish(game)
	var room:=game.scene_back as ParadoxCourtView
	check(room!=null and room.stations.size()==4,"the final audience opens inside the four-station court")
	if not room:return
	check_court_hands(room)
	check_council_gesture(room)
	check(not room.archive_original.visible and is_zero_approx(room.archive_lid.rotation.x),"the archive stays closed without the Antarctic original")
	var index:=0
	for id in ["permissions","council","origin"]:
		room.restore_station(index)
		var pin:=game.play_layer.get_node("hotspot_"+id) as Button
		check(pin.modulate.a>.99 and pin.mouse_filter==Control.MOUSE_FILTER_STOP,"the physical exhibit is reachable at station "+id)
		if id=="council":
			for witness in [room.council.clerk,room.council.listener]:
				var crown: Vector2=room.camera.unproject_position(witness.to_global(Vector3.UP*.30))
				check(Rect2(36,83,room.size.x-72,room.size.y-230).has_point(crown),"the witness remains in the frame above the co-signing table")
		index+=1
	room.walk_next(false)
	check(room.travelling and room.station==3,"the archive walkway leads to the reverse view")
	room.advance_walk(15.)
	check(not room.travelling,"the reverse approach settles in the same hall")
	game.new_game()
	game.prologue.finish()
	game.core.state.completed=["west","steppe","markets","monsoon","europe","americas"]
	game.core.state.flags["truth_key"]=true
	game.begin_chapter(6)
	finish(game)
	room=game.scene_back as ParadoxCourtView
	check(room.archive_original.visible and room.archive_lid.rotation.x<-1.5,"the secured Antarctic original is physically present in its open case")
	game.open_decree()
	game.draft_choice="steady"
	game.review_decree()
	game.selected_kit=["builders","guard"]
	game.start_mission()
	var table:=game.play_layer.get_node("CoreCircuitTable") as CoreCircuitView
	check(table.board.contacts.size()==game.mission.definition.edges.size(),"every campaign link has a physical switch")
	var before:=table.board.contacts[1].rotation.x
	game.mission_action("toggle","1")
	check(table==game.play_layer.get_node("CoreCircuitTable") and absf(table.board.contacts[1].rotation.x-before)>.9,"a rewired route moves its existing contact")
	for k in table.board.contacts.size():
		check(is_zero_approx(table.board.contacts[k].rotation.x)==(k in game.mission.state.links),"contact follows saved link "+str(k))

func check_hero_encounters(game: ContinuousExpedition) -> void:
	game.new_game()
	game.prologue.finish()
	game.begin_chapter(0)
	game.next_beat()
	game.update_hero_encounter(0)
	var court := game.hero_encounter
	check(is_instance_valid(court) and court.role == "emperor", "the emperor's opening beat uses the court model")
	if is_instance_valid(court):
		var head:=court.actor.joints["Head"] as MeshInstance3D
		var sockets:Array[Vector3]=[]
		for row in court.actor.curtain_rows:
			sockets.append(head.to_local(row.global_position))
		court.pose(.35)
		var petitioner: Vector2=court.actor.sovereign_eyes.get_shader_parameter("left_offset")
		court.pose(2.785)
		check(court.reading_sleeve.get_blend_shape_value(1)>.999 and court.reading_sleeve.get_blend_shape_value(0)<.001 and court.actor.to_local(court.actor.grip("Left").global_position).distance_to(Vector3(-.0795,1.2445,.3825))<.001,"the halfway sleeve follows the bent elbow as the left hand approaches the memorial")
		court.pose(4.59)
		var reading: Vector2=court.actor.sovereign_eyes.get_shader_parameter("left_offset")
		var other_eye: Vector2=court.actor.sovereign_eyes.get_shader_parameter("right_offset")
		check(reading.y<petitioner.y-.0005 and reading.x>other_eye.x,"the emperor lowers both eyes and converges on the near memorial")
		var hanging:=sockets.size()==2 and absf(sockets[0].z-sockets[1].z)>.27
		for i in sockets.size():
			var row:=court.actor.curtain_rows[i]
			hanging=hanging and head.to_local(row.global_position).distance_to(sockets[i])<.0002 and row.global_basis.y.dot(Vector3.UP)>.999
		check(hanging,"both bead curtains stay on their crown edges and hang vertically as the emperor inclines his head")
		check(absf(court.seal.global_position.y - .740) < .001, "the seal reaches the slip on the desk")
		var slip := court.hall.find_child("ImperialMemorial", true, false) as MeshInstance3D
		check(is_instance_valid(slip), "the audience uses the same writing slips as the navigable throne room")
		if slip:
			var paper := slip.get_aabb()
			var mark := slip.to_local(court.seal.global_position)
			check(absf(mark.y - paper.end.y) < .002 and mark.x > paper.position.x and mark.x < paper.end.x and mark.z > paper.position.z and mark.z < paper.end.z, "the impression lands within the actual writing surface at full press")
		var campaign := game.core.export_save()
		for target in [XianyangHall.View.SURVEY, XianyangHall.View.ENTRANCE, XianyangHall.View.PETITION, XianyangHall.View.DAIS]:
			game.cycle_court_view()
			check(court.court_view == target, "the chapter court exposes viewpoint %d" % target)
			if target==XianyangHall.View.SURVEY:
				var board:=court.hall.find_child("SurveyMap",true,false) as MeshInstance3D
				var map_y:=court.camera.unproject_position(board.global_position).y/court.view_3d.size.y
				check(map_y>.60 and map_y<.81 and court.camera.is_position_in_frustum(court.actor.global_position+Vector3.UP),"the relief is in the foreground with the seated emperor down the same aisle")
		check(not court.camera.get_cull_mask_value(2), "the sovereign's own crown leaves his reverse eyeline clear")
		game.cycle_court_view()
		check(court.camera.get_cull_mask_value(2) and game.core.export_save() == campaign, "returning to the seated close-up restores the sovereign and leaves the campaign untouched")
		game.toggle_pause()
		var elapsed := court.time
		game.update_hero_encounter(.2)
		check(is_equal_approx(court.time, elapsed), "pausing the audience holds both hands and the seal")
		game.toggle_pause()
	game.next_beat()
	game.update_hero_encounter(0)
	check(game.hero_encounter == null, "the following speaker restores the chapter artwork")
	game.new_game()
	game.prologue.finish()
	game.core.state.completed = ["west", "steppe"]
	game.open_camp()
	game.modal_panel.get_node("adviser_huoqubing").pressed.emit()
	game.update_hero_encounter(0)
	var camp := game.hero_encounter
	check(is_instance_valid(camp) and is_instance_valid(camp.mount) and camp.legs.size() == 4, "the unlocked interview opens Huo with his articulated mount")
	game.actions.get_node("recruit_answer_0").pressed.emit()
	game.update_hero_encounter(.1)
	check(game.view.recruit_round == 1 and camp == game.hero_encounter, "answering the first question retains the camp and horse")
	game.actions.get_node("recruit_answer_0").pressed.emit()
	game.actions.get_node("recruit_return").pressed.emit()
	game.update_hero_encounter(0)
	check(game.view.phase == "map" and game.hero_encounter == null, "finishing recruitment retires the encounter viewport")

func check_west_investigations(game: ContinuousExpedition) -> void:
	var tent:=game.scene_back as CommandTentView
	check(tent!=null and tent.witness.joints.has("Mouth"),"first audience places its articulated witness behind the command table")
	if tent==null:return
	for id in ["LeftLid","RightLid","Mouth"]:
		check((tent.witness.joints[id] as MeshInstance3D).get_blend_shape_count()==1,"Zhao has the facial target for "+id)
	tent.respond({"actor":"zhao","art":"zhao_confess.jpg"})
	var high:=tent.dispatch.position.y
	tent.update_room(.8,true,false,true)
	check(tent.dispatch.position.y<high-.14 and tent.close_fraction==1,"reduced motion presents the lowered dispatch and witness as a still pose")
	for side in ["Left","Right"]:
		var sign_x: float=-1 if side=="Left" else 1
		var fingers:=tent.witness.grip(side).to_global(Vector3(-sign_x*.012,-.073,.009))
		var edge:=tent.dispatch.to_global(Vector3(sign_x*.147,.006,.004))
		check(fingers.distance_to(edge)<.008,"folded report remains between the "+side+" fingers")
	var time:=tent.elapsed
	tent.update_room(.5,false,true,true)
	check(tent.elapsed==time,"pausing during testimony holds the witness, hands and lamp")
	tent.respond({"actor":"zhao","art":"zhao_trusted.jpg"})
	tent.update_room(.1,true,false,true)
	var private_gaze:=tent.witness.joints["Head"].rotation
	tent.respond({"actor":"zhao","art":"zhao_exposed.jpg"})
	tent.update_room(.1,true,false,true)
	check(private_gaze.distance_to(tent.witness.joints["Head"].rotation)>.2,"private reassurance and a firm public challenge have different gaze and posture")
	game.show_exploration("road")
	var crossing:=game.scene_back as WestRoadView
	check(crossing!=null and crossing.board.actors==null and crossing.board.broken_rails.visible,"bridge investigation uses the physical crossing without deploying the column")
	if crossing==null:return
	var initial: Vector2=crossing.pins[0]["button"].position
	crossing.turn(.36)
	check(crossing.pins[0]["button"].position.distance_to(initial)>2 and crossing.pins[1]["button"].position.distance_to(crossing.pins[2]["button"].position)>50,"cart report, trail and broken span have distinct projected positions after a turn")
	var bank_button:=game.play_layer.get_node("bridge_bank") as Button
	var state_before:=game.core.export_save()
	bank_button.pressed.emit()
	check(crossing.below_bridge and crossing.camera.position.y<crossing.board.node_position("bridge").y and crossing.camera.position.y>YumenPass.water_level(crossing.camera.position.z), "the creek camera stands between the water and the real bridge deck")
	check(not game.play_layer.get_node("hotspot_road").visible and game.play_layer.get_node("hotspot_look").visible and game.core.export_save()==state_before, "from the stream the break stays inspectable without offering an offscreen report or spending evidence")
	game.show_exploration("command")
	game.show_exploration("road")
	crossing=game.scene_back as WestRoadView
	check(crossing.below_bridge and crossing.board.stream_mirror_camera.cull_mask==2, "returning to the crossing restores its bank and reflects the shared span")
	game.play_layer.get_node("bridge_bank").pressed.emit()
	check(not crossing.below_bridge and game.play_layer.get_node("hotspot_road").visible and game.play_layer.get_node("hotspot_trade").visible,"return to the bridgehead restores both roadside witnesses")
	game.play_layer.get_node("hotspot_look").pressed.emit()
	check(game.modal=="observation" and game.modal_panel.find_children("*","SubViewport",true,false).size()==1,"inspecting the break opens a live view of the same structure")
	game.close_modal()

func check_steppe_investigation(game: ContinuousExpedition) -> void:
	game.new_game()
	game.prologue.finish()
	game.core.state.completed = ["west"]
	game.begin_chapter(1)
	finish(game)
	var camp := game.scene_back as SteppeWatchView
	check(camp != null, "the second chapter opens the surveyed winter camp")
	if camp == null:
		return
	var vest: ArrayMesh=(camp.witness.joints.Robe as MeshInstance3D).mesh
	var iron_edge: Dictionary={}
	var facing_edge: Dictionary={}
	for surface in vest.get_surface_count():
		var name:=vest.surface_get_material(surface).resource_name
		if name not in ["Laced cuirass","Felt neckline"]:continue
		var arrays:=vest.surface_get_arrays(surface)
		var vertices:PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var edge:=iron_edge if name=="Laced cuirass" else facing_edge
		for index in arrays[Mesh.ARRAY_INDEX]:
			var point:=vertices[index]
			if absf(point.y-1.432)<.002:edge[point]=true
	var stitches:=0
	for point:Vector3 in iron_edge:
		for other:Vector3 in facing_edge:
			if point.distance_to(other)<.00003:
				stitches+=1
				break
	check(stitches==86,"Ule's felt facing joins the continuous front and rear rim of the cuirass in the speaking rig")
	var hand := camp.witness.grip("Left")
	var tally := hand.get_node("FamilyTally") as MeshInstance3D
	var rest := tally.global_position
	camp.respond({"actor":"steppe","question_id":"families","text":"这是各户交来的族牌，请与名册对照。"})
	camp.speaking_camera=true
	camp.aim()
	camp.voice_age=.5*camp.voice_duration
	camp.pose_witness(true)
	var view_size:=Vector2(camp.view_3d.size)
	# Keep the whole tablet above the live dialogue panel in the chapter canvas.
	var panel_top:=game.conversation.get_global_transform()*Vector2(38,562)
	var visible_frame:=Rect2(view_size*.06,view_size*.88)
	var tally_visible:=true
	for i in 8:
		var point:=tally.to_global(tally.get_aabb().get_endpoint(i))
		var projected:=camp.camera.unproject_position(point)
		var on_canvas:=camp.get_global_transform()*(projected*camp.size/view_size)
		tally_visible=tally_visible and not camp.camera.is_position_behind(point) and visible_frame.has_point(projected) and on_canvas.y<panel_top.y
	check(tally.global_position.y-rest.y>.45 and camp.mantle.get_blend_shape_value(0)>.98 and tally_visible,"the raised tally stays inside the witness frame and the fur lifts over his supporting arm")
	camp.voice_age=camp.voice_duration
	camp.pose_witness(true)
	check(tally.global_position.distance_to(rest)<.001 and camp.mantle.get_blend_shape_value(0)<.001,"the tally and its shoulder settle at the end of the reply")
	camp.respond({"actor":"steppe","question_id":"signal","text":"臣袖中仍留着旧营号令。"})
	camp.voice_age=.5*camp.voice_duration
	camp.pose_witness(true)
	check(tally.global_position.distance_to(rest)<.001 and camp.mantle.get_blend_shape_value(0)<.001,"the witness leaves the family tally at rest when asked about signal cords")
	camp.speaking_camera=false
	camp.aim()
	var scout_button := game.play_layer.get_node("camp_scout") as Button
	check(scout_button.visible, "the camp approach offers a close look at the mounted sentry")
	scout_button.pressed.emit()
	camp.finish_walk()
	check(camp.station == SteppeWatchView.SCOUT_STATION and not scout_button.visible and game.journey.investigation_stations.steppe == camp.station, "the scout approach is saved and clears the camera action")
	camp.walk_next(true)
	check(camp.station == 0 and scout_button.visible, "returning from the sentry restores the original evidence route")
	camp.walk_next(true)
	camp.walk_next(true)
	check(camp.flaps.all(func(flap: MeshInstance3D): return flap.get_blend_shape_value(0) > .99), "reduced-motion entry gathers both doors and lifts the side curtain in the still frame")
	check(is_equal_approx(camp.camera.fov,SteppeWatchView.INTERIOR_FOV)
		and camp.view_3d.has_node("TentWritingKit"), "the inside stop frames the fixed writing kit with the wider lens")
	camp.restore_station(0)
	check(camp.flaps.all(func(flap: MeshInstance3D): return flap.get_blend_shape_value(0) < .01), "restoring the approach lowers the curtains")
	check(is_equal_approx(camp.camera.fov,SteppeWatchView.OUTDOOR_FOV), "returning to the camp restores the exterior framing")
	camp.restore_station(2)
	check(camp.gathered == 1.0 and camp.flaps[2].get_blend_shape_value(0) == 1.0, "restoring the inside camera immediately opens its sightline to the hearth")
	var still_time := camp.elapsed
	var grip := camp.scouts[0].get_blend_shape_value(1)
	camp.update_room(.5, false, true, false)
	check(camp.elapsed == still_time and camp.flame.get_shader_parameter("fire_time") == camp.elapsed, "campfire, pennant and scouts stay still while the game is paused")
	check(camp.scouts[0].get_blend_shape_value(1) == grip, "the mounted lookout holds both reins still during pause")
	camp.update_room(.5, true, true, false)
	check(camp.scouts[0].find_blend_shape_by_name("Gather reins") == 1 and camp.scouts[0].get_blend_shape_value(1) > grip, "the mounted lookout resumes gathering the reins with both hands")
	check(camp.elapsed > still_time and camp.scouts[0].find_blend_shape_by_name("Look across camp") == 0, "a resumed camp advances the hearth and the mounted lookout")
	camp.restore_station(0)
	for point: Dictionary in game.chapter_play().scenes[0].points:
		check(camp.proof_views.has(point.proof), "the actual proof ID has a 3D object camera: " + str(point.proof))

func check_guild_windows(guild: MerchantGuildView) -> void:
	var store := guild.view_3d.get_node("GrainStore") as MeshInstance3D
	var portico := guild.view_3d.get_node("StonePortico") as MeshInstance3D
	var masonry := store.mesh.generate_triangle_mesh()
	var yard := portico.mesh.generate_triangle_mesh()
	var store_space := store.global_transform.affine_inverse()
	var yard_space := portico.global_transform.affine_inverse()
	var open_windows := 0
	var blocked_lintels := 0
	for along: float in MerchantGuildView.STORE_WINDOW_CENTERS:
		# Test between two oak bars, then through solid stone immediately above the same slot.
		var near := guild.quay(along+.03975,2.805,-8.78)
		var far := guild.quay(along+.03975,2.805,-10.64)
		var open_store := masonry.intersect_segment(store_space*near,store_space*far).is_empty()
		var open_yard := yard.intersect_segment(yard_space*near,yard_space*far).is_empty()
		if open_store and open_yard:
			open_windows += 1
		var rise := Vector3.UP*.24
		if not masonry.intersect_segment(store_space*(near+rise),store_space*(far+rise)).is_empty():
			blocked_lintels += 1
	check(open_windows == 3 and blocked_lintels == 3,
		"all three warehouse grilles open through both walls and retain their solid lintels")

func check_guild_investigation(game: ContinuousExpedition) -> void:
	game.new_game()
	game.prologue.finish()
	# A lawful completed campaign prefix is necessary to exercise the normal save validator.
	var prefix := SevenCampaignCore.new()
	prefix.start(game.data)
	for chapter in [0, 1]:
		prefix.enter_chapter(chapter)
		prefix.finish_intro()
		prefix.propose("steady")
		prefix.confirm(prefix.state.draft.id, prefix.state.revision)
		prefix.return_to_map()
	check(game.core.restore(game.data, prefix.export_save()), "the approach to the guild is a restorable two-chapter campaign")
	game.begin_chapter(2)
	finish(game)
	game.paused = false
	game.journey.autoplay = false
	var guild := game.scene_back as MerchantGuildView
	check(guild != null and guild.lifters.get_blend_shape_count() == 1, "the third chapter opens the guild and its two-person lifting action")
	if guild == null:
		return
	check_guild_windows(guild)
	var paper := TriangleMesh.new()
	var accounts := FieldAssets.mesh("guild_accounts")
	for surface in accounts.get_surface_count():
		if accounts.surface_get_material(surface).resource_name == "Ruled tally":
			var page := SurfaceTool.new()
			page.create_from(accounts, surface)
			paper.create_from_faces(page.commit().get_faces())
	for side in ["Left", "Right"]:
		var fingertips := guild.witness.grip(side).to_global(Vector3(-.011 if side == "Left" else .011, -.034, .142))
		var tally := guild.LEFT_TALLY if side == "Left" else guild.RIGHT_TALLY
		check(fingertips.distance_to(tally) < .009, side + " hand rests on its part of the ruled tally")
		var hand := guild.witness.grip(side) as MeshInstance3D
		var touching := false
		for surface in hand.mesh.get_surface_count():
			var points: PackedVector3Array = hand.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			for vertex in hand.global_transform * points:
				if vertex.distance_to(tally) > .052:
					continue
				var hit := paper.intersect_segment(vertex + Vector3.UP * .12, vertex - Vector3.UP * .12)
				if not hit.is_empty() and absf(vertex.y - hit.position.y) < .0015:
					touching = true
					break
			if touching:
				break
		check(touching, side + " rendered finger surface contacts the physical account leaf")
	var robe := guild.witness.joints["SeatedSleeves"] as MeshInstance3D
	check(robe.get_blend_shape_count() == 2 and guild.witness.joints["RightArm"].mesh == null and guild.witness.joints["RightForearm"].mesh == null, "Shahe wears continuous cloth in place of the two rigid sleeves")
	MerchantGuildView.rest_hands(guild.witness,.024)
	check(is_equal_approx(robe.get_blend_shape_value(0),1.0) and is_zero_approx(robe.get_blend_shape_value(1)), "the sleeve follows the forward slide of the right hand")
	MerchantGuildView.rest_hands(guild.witness,-.024)
	check(is_equal_approx(robe.get_blend_shape_value(1),1.0) and is_zero_approx(robe.get_blend_shape_value(0)), "the sleeve follows the return of the right hand")
	MerchantGuildView.rest_hands(guild.witness,0.0)
	var chosen_head := guild.witness.joints["Head"] as MeshInstance3D
	check(chosen_head.mesh == FieldAssets.mesh("shahe_registered_head"), "the playable guild uses the re-sculpted head under its original pose rig")
	var merchant_eyes := guild.witness.witness_eyes
	var inspector_eyes := guild.inspector.witness_eyes
	check(merchant_eyes != null and inspector_eyes != null and merchant_eyes != inspector_eyes,
		"both witnesses have separate gaze materials")
	if merchant_eyes != null:
		guild.witness.aim_witness_eyes(chosen_head.to_global(Vector3(-1,.145,1)))
		var leftward: Vector2 = merchant_eyes.get_shader_parameter("left_gaze")
		guild.witness.aim_witness_eyes(chosen_head.to_global(Vector3(1,.145,1)))
		var rightward: Vector2 = merchant_eyes.get_shader_parameter("left_gaze")
		check(leftward.x < -.045 and rightward.x > .045, "Shahe follows a target on either side of the accounts")
	var previous_clock := guild.elapsed
	var previous_speaker := guild.speaker
	var previous_age := guild.voice_age
	var previous_duration := guild.voice_duration
	guild.elapsed = 4.61-.72+.115
	guild.speaker = "merchant"
	guild.voice_age = .05
	guild.voice_duration = 1.5
	guild.pose_witness(true)
	check(guild.witness.joints["LeftLid"].get_blend_shape_value(0)>.99 and guild.witness.joints["RightLid"].get_blend_shape_value(0)>.99, "both new lids follow the conversation blink")
	check(guild.witness.joints["Mouth"].get_blend_shape_value(0)>.5, "the new mouth moves during the same dialogue")
	guild.elapsed = previous_clock
	guild.speaker = previous_speaker
	guild.voice_age = previous_age
	guild.voice_duration = previous_duration
	guild.pose_witness(false)
	var armor_parts := {"Robe":"cuirass", "LeftArm":"left_arm", "RightArm":"right_arm",
		"StandingHem":"hem", "LeftForearm":"forearm", "RightForearm":"forearm"}
	var wears_quay_armor := true
	for joint in armor_parts:
		if guild.inspector.joints[joint].mesh != FieldAssets.mesh("meng_guild_"+armor_parts[joint]):
			wears_quay_armor = false
	check(wears_quay_armor, "the playable guild loads dedicated plates and cuffs on the existing articulated joints")
	check(guild.inspector.joints["Head"].mesh==FieldAssets.mesh("meng_quay_registered_head"),"the guild loads the head fitted to the guild costume study")
	var wrist_before := guild.inspector.grip("Right").global_position
	var shoulder_before := guild.inspector.joints["RightArm"].quaternion
	guild.speaker = "meng"
	guild.voice_age = .84
	guild.voice_duration = 1.5
	guild.pose_witness(true)
	check(guild.inspector.grip("Right").global_position.distance_to(wrist_before)>.035
		and not guild.inspector.joints["RightArm"].quaternion.is_equal_approx(shoulder_before),
		"the witness reaches toward the waybill with the replacement shoulder attached")
	guild.elapsed = 5.37-1.72+.11-.05
	guild.pose_witness(true)
	check(guild.inspector.joints["RightLid"].get_blend_shape_value(1)>.99,
		"the guild blink follows Meng's fitted halfway lid while he answers")
	guild.elapsed = previous_clock
	guild.speaker = previous_speaker
	guild.voice_age = previous_age
	guild.voice_duration = previous_duration
	guild.pose_witness(false)
	var load_start := guild.hoist_load.position
	var hull_start := guild.ships[0].position
	var initial_lift := guild.lifters.get_blend_shape_value(0)
	guild.update_room(2, true, true, false)
	var raised := guild.lifters.get_blend_shape_value(0)
	var load_raised := guild.hoist_load.position
	var hull_raised := guild.ships[0].position
	guild.update_room(.5, false, true, false)
	check(raised > initial_lift and is_equal_approx(raised, guild.lifters.get_blend_shape_value(0)), "the crew lift together and freeze on pause")
	var rope_half := Vector3.UP * guild.hoist_rope.scale.y * .5
	check(load_raised.y > load_start.y + .08 and guild.hoist_load.position == load_raised,
		"the warehouse load rises on its moving line and stays in place when paused")
	var anchor := MerchantGuildView.HOIST_ANCHOR
	check((guild.hoist_rope.position+rope_half).is_equal_approx(guild.quay(anchor.x,anchor.y,anchor.z))
		and (guild.hoist_rope.position-rope_half).is_equal_approx(guild.hoist_load.position),
		"the hoist rope stays attached to both the pulley and the suspended load")
	var lines_fit := guild.mooring_lines.size() == 4 and guild.ships.size() == 2
	for index in guild.mooring_lines.size():
		var line := guild.mooring_lines[index]
		var starts_at_dock := line.position.is_equal_approx(guild.dock_anchor(index))
		var ends_at_hull := (line.transform * Vector3.BACK).is_equal_approx(guild.hull_anchor(index))
		lines_fit = lines_fit and starts_at_dock and ends_at_hull
	check(lines_fit, "each mooring transforms between its own dock and moving hull cleats")
	check(hull_raised.distance_to(hull_start) > .01 and hull_raised == guild.ships[0].position,
		"the anchored ship follows the swell and freezes with its ropes on pause")
	game.open_questions()
	check(game.modal_panel.get_node("question_terms").disabled, "the escort agreement is locked before confrontation")
	game.close_modal()
	for id in ["ledger", "ports", "terms"]:
		if id == "terms":
			game.open_deduction()
			game.select_proof("ledger")
			game.select_proof("ports")
			game.submit_pair()
			game.modal_panel.get_node("approach_private").pressed.emit()
			finish(game)
			check(game.view.reversal, "the two inspected originals open the original confrontation")
		game.play_layer.get_node("hotspot_" + id).pressed.emit()
		finish(game)
		check(id in game.view.offered and id not in game.view.known, "asking the witness offers the " + id + " original")
		game.play_layer.get_node("hotspot_" + id).pressed.emit()
		var views := game.modal_panel.find_children("*", "SubViewport", true, false)
		check(game.modal == "proof" and views.size() == 1 and views[0].world_3d == guild.view_3d.find_world_3d(), id + " original can be inspected in the same physical guild")
		game.modal_panel.get_node("accept_proof").pressed.emit()
		finish(game)
		check(id in game.view.known, id + " enters the case file after reading")
	var begin := guild.eye
	game.play_layer.get_node("walk_site").pressed.emit()
	guild.update_room(.18, true, true, false)
	var mid_walk := guild.eye
	guild.update_room(.8, false, true, false)
	check(mid_walk.distance_to(begin) > .01 and guild.eye == mid_walk and guild.travelling, "the warehouse approach moves continuously and can pause in place")
	for frame in 180:
		guild.update_room(1.0 / 30, true, true, false)
	check(guild.station == 1 and not guild.travelling, "the storehouse approach reaches its stop")
	game.preference_panel.reduced_motion = true
	game.play_layer.get_node("walk_site").pressed.emit()
	check(guild.station == 2 and not guild.travelling, "reduced motion goes directly to the open quay bay")
	game.preference_panel.reduced_motion = false
	game.save_game()
	game.save_journey()
	game.show_title()
	game.resume_game()
	var reopened := game.scene_back as MerchantGuildView
	check(reopened != null and reopened.station == 2 and game.view.known.has("terms"), "loading the campaign restores the quay viewpoint and inspected escort agreement")
	game.preference_panel.reduced_motion = true
	game.play_layer.get_node("walk_site").pressed.emit()
	game.save_game()
	game.save_journey()
	game.show_title()
	game.resume_game()
	reopened = game.scene_back as MerchantGuildView
	check(reopened.station == 0, "walking after a load writes into the current journey for the next save")
	game.preference_panel.reduced_motion = false
