class_name ParadoxCouncil
extends Node3D
## The hand and its signed bamboo slip move together; only the silk sleeve deforms.
const SEAT:=Vector3(-2.50,-.39,-3.24)
const LOWERED:=Vector3(-.221,1.381,.209)
const RAISED:=Vector3(-.236,1.585,.232)
var meng: HeroPerformer
var sleeve: MeshInstance3D
var slip: MeshInstance3D
var clerk: MeshInstance3D
var listener: MeshInstance3D
var lift:=0.

func piece(parent: Node3D,id: String,at:=Vector3.ZERO) -> MeshInstance3D:
	var item:=MeshInstance3D.new()
	item.mesh=FieldAssets.mesh(id)
	item.position=at
	parent.add_child(item)
	return item

func _ready() -> void:
	meng=HeroPerformer.create("meng_quay")
	meng.position=SEAT
	meng.rotation.y=.20
	add_child(meng)
	# The same face, eyelids and mouth used at the port remain on the performing head.
	for key in meng.joints:
		if key not in ["Head","Mouth","LeftLid","RightLid"]:
			(meng.joints[key] as MeshInstance3D).mesh=null
	piece(meng,"council_meng_dress")
	sleeve=piece(meng,"council_presenting_sleeve")
	slip=piece(meng,"council_witness_slip",LOWERED)
	clerk=standing_witness("clerk","attendant",Vector3(-3.32,0,-4.06),.55,.972)
	listener=standing_witness("listener","senior",Vector3(-1.80,0,-3.98),.32,1.015)
	pose(0.,false,0.,0.)

func standing_witness(robe: String,face: String,at: Vector3,heading: float,stature: float) -> MeshInstance3D:
	var body:=piece(self,"council_"+robe+"_dress",at)
	body.rotation.y=heading
	body.scale=Vector3.ONE*stature
	return piece(body,"council_"+face+"_head",Vector3.UP*1.523)

func pose(time: float,answering: bool,age: float,duration: float) -> void:
	var remaining:=maxf(0.,duration-age)
	lift=smoothstep(0.,.44,age)*smoothstep(0.,.34,remaining) if answering else 0.
	sleeve.set_blend_shape_value(0,lift)
	slip.position=LOWERED.lerp(RAISED,lift)
	var breathing:=sin(time*1.26)
	meng.look_toward(.13+.05*lift,.10-.16*lift+.012*breathing,0.)
	meng.aim_witness_eyes(to_global(Vector3(.30,1.28,.50)) if answering else slip.global_position)
	var blink:=maxf(0.,1.-absf(fmod(time+.69,4.72)-.12)/.12)
	for lid in ["LeftLid","RightLid"]:meng.joints[lid].set_blend_shape_value(0,blink)
	var speech:=clampf(.45+.32*sin(age*14.)+.20*sin(age*21.),0.,1.) if answering and remaining>0. else 0.
	meng.joints["Mouth"].set_blend_shape_value(0,speech)
	clerk.rotation=Vector3(.17-.055*lift,-.16+.021*sin(time*.69),.016)
	listener.rotation=Vector3(.035+.013*sin(time*.81),-.29-.13*lift,-.019)
