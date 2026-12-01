class_name ExpeditionLandscape
extends RefCounted
## Sites are marked at the cart's wheel contact or the ship's berth.
const SITES := {
	"steppe":{"start":Vector2(-7.4,3.0),"fork":Vector2(-4.5,1.4),"bridge":Vector2(-1.7,1.4),"ridge":Vector2(-5.0,-4.6),"market":Vector2(0.3,-3.9),"water":Vector2(2.5,1.4),"watch":Vector2(3.9,-2.4),"goal":Vector2(7.4,0.5)},
	"markets":{"start":Vector2(-10.2,-1.30),"fork":Vector2(-4.0,-1.45),"ridge":Vector2(-1.3,-1.95),"market":Vector2(2.30,-1.67),"watch":Vector2(2.65,1.48),"bridge":Vector2(-2.95,2.28),"water":Vector2(0.0,3.52),"goal":Vector2(8.2,1.46)},
	"monsoon":{"start":Vector2(-3.65,5.90),"fork":Vector2(-4.9,1.55),"bridge":Vector2(1.52,1.55),"ridge":Vector2(-5.55,-4.7),"market":Vector2(2.45,-4.7),"water":Vector2(5.73,1.55),"watch":Vector2(3.2,-4.35),"goal":Vector2(9.10,1.55)},
	"europe":{"start":Vector2(-8.5,4.1),"fork":Vector2(-4.4,2.35),"bridge":Vector2(-.45,2.35),"ridge":Vector2(-4.35,-4.58),"market":Vector2(2.34,-4.58),"watch":Vector2(4.1,-3.7),"water":Vector2(4.25,2.35),"goal":Vector2(8.35,1.8)},
	"americas":{"start":Vector2(-8.45,2.4),"fork":Vector2(-4.8,2.1),"bridge":Vector2(-.8,3.05),"ridge":Vector2(-3.8,-1.8),"market":Vector2(.4,-3.4),"watch":Vector2(3.5,-1.9),"water":Vector2(4.7,3.5),"goal":Vector2(8.15,.65)}
}
# Each island footprint gives a centre in XZ and the two shoreline radii.
const COAST := [Vector4(7.5,8.4,4.6,4.45),Vector4(10.9,10.65,4.9,3.6),
	Vector4(-9.7,7.3,4.70,3.0),Vector4(-13.9,8.7,6.3,4.2),
	Vector4(-3.0,-24.0,3.7,3.6),Vector4(4.6,8,2.9,2.6),
	Vector4(20,-15,3.5,2.9),Vector4(17.7,4.30,4.6,3.64),Vector4(23.6,3.55,5.1,4.1),Vector4(32.2,1.2,6.7,4.7)]

# The outer bank opens east at the lower crossing, leaving room to turn a medicine skiff.
static func floodplain(z: float) -> float:
	return 1.32*exp(-pow((z-1.55)/3.3,2))

# Stations measured along the upstream reach: camera distance, river centre and bank half-width.
const EUROPE_REACH := [Vector3(0,-.44,1.32),Vector3(4,-.78,1.16),Vector3(6,-.9,1.18),
	Vector3(8.4,-2.25,1.30),Vector3(14.3,-6.6,2.16),Vector3(27.5,-11.26,2.35),
	Vector3(40,-12.1,2.25),Vector3(52,-16.3,2.0),Vector3(83,-15.2,1.9)]

static func upstream_profile(z: float) -> Vector2:
	var d:=-6.8-z
	for i in range(1,EUROPE_REACH.size()):
		var a: Vector3=EUROPE_REACH[i-1]
		var b: Vector3=EUROPE_REACH[i]
		if d<=b.x:
			var point:=a.lerp(b,smoothstep(a.x,b.x,d))
			return Vector2(point.y,point.z)
	return Vector2(-15.2,1.9)

static func river(region: String, z: float) -> float:
	match region:
		"steppe":
			var u:=z-1.4
			return -1.7+.125*u+1.32*sin(u*.34)-.44*sin(u*.71)+.25*sin(u*.94)
		"monsoon":return floodplain(z)+.2+1.23*sin((z-1.55)*.24)+.13*(z-1.55)+2.48*smoothstep(3.3,12.0,z)+.82*smoothstep(7.9,10.8,z)
		"europe":
			var lower:=-.45+1.27*sin((z-2.35)*.19)-.09*(z-2.35)
			return lerpf(lower,upstream_profile(z).x,smoothstep(6.15,7.1,-z)) if z< -6.15 else lower
	return 0.0

static func river_width(region: String,z: float) -> float:
	match region:
		"steppe":return .94+.19*cos(z*.43)+.13*sin(z*.91)
		"monsoon":return floodplain(z)*.80+2.0+.35*sin(z*.18)+1.62*smoothstep(2.4,11.0,z)
		"europe":
			var lower:=1.25+.20*cos(z*.21)
			return lerpf(lower,upstream_profile(z).y,smoothstep(6.15,7.1,-z)) if z< -6.15 else lower
	return 1.0

static func hill(x: float,z: float,cx: float,cz: float,rx: float,rz: float) -> float:
	return exp(-pow((x-cx)/rx,2)-pow((z-cz)/rz,2))

static func lee_waterline(x: float) -> float:
	return 7.34+.24*exp(-pow((x-18.55)/1.68,2))-.31*smoothstep(21.1,23.15,x)+.12*sin(.57*(x-16.5))

static func lee_beach(x: float,z: float,land: float,noise: float) -> float:
	var reach:=smoothstep(16.05,18.11,x)*(1.0-smoothstep(26.60,29.48,x))
	var frontage:=smoothstep(3.74,5.16,z)*(1.0-smoothstep(8.26,9.14,z))
	var inland:=lee_waterline(x)-z
	var shelf:=clampf(-.15+.333*inland,-1.58,.57)
	shelf-=.62*smoothstep(.53,1.47,-inland)
	shelf+=.024*sin(2.7*x+4.1*z)+.039*noise
	return lerpf(land,shelf,reach*frontage)

static func height(region: String,x: float,z: float,noise: float) -> float:
	var n:=noise*.13+.055*sin(x*.76+z*.42)
	if region=="americas":
		var land := -1.65
		for i in range(COAST.size()):
			var mass: Vector4=COAST[i]
			var v:=Vector2((x-mass.x)/mass.z,(z-mass.y)/mass.w)
			var radius:=v.length()+.062*sin(atan2(v.y,v.x)*3.0+i)+.035*sin(x*1.8+z*.83)
			var crest:=.92+.38*sin(i*1.6)+.28*sin(x*.48+z*.62)
			var h:=lerpf(crest,-1.65,smoothstep(.24,1.24,radius))
			land=maxf(land,h+noise*.18*(1-smoothstep(.72,1.20,radius)))
		return lee_beach(x,z,land,noise)
	if region=="markets":
		var shelf:=.28+.008*noise
		var coast:=5.18+.075*x+.18*sin(x*.6)+1.85*smoothstep(1.3,5.7,x)
		var harbor:=lerpf(shelf,-1.25,smoothstep(coast-.34,coast+1.1,z))
		var folds:=.64+.19*sin(z*.67+x*.22)+.12*cos(z*1.16-x*.52)+.14*noise
		return harbor+10.7*folds*hill(x,z,49,-20,12,33)+8.0*folds*hill(x,z,24,-39,21,13)
	var bank:=.0
	match region:
		"steppe":
			bank=.17+.19*sin(x*.16+z*.12)+n*.65+1.03*hill(x,z,-6,-5.6,4.3,3.2)
			bank+=1.55*hill(x,z,15,-16,12,5)+1.25*hill(x,z,-20,-21,16,5)
		"monsoon":
			bank=.53+n+.34*sin(x*.25-z*.12)+1.32*hill(x,z,-6.0,-4.8,3.8,3.25)
			bank+=5.1*hill(x,z,-13,-15,10,4.7)+4.5*hill(x,z,14,-19,12,6)
			var radius := Vector2(x,z-3).length()
			var shore_distance := absf(x-river(region,z))-river_width(region,z)
			var outer := smoothstep(15.,29.,radius)*smoothstep(1.2,8.8,shore_distance)
			var bearing := atan2(x,3.-z)
			var spur := sin(bearing*6.0+.075*radius+.62*sin(bearing*9.0))
			var gully := exp(-6.8*pow(sin(11*bearing-.13*radius),2))
			bank+=outer*(2.1+1.16*spur+.60*sin(x*.48+z*.19)-.82*gully+.30*noise)
		"europe":
			bank=.25+n+.73*hill(x,z,-6,-4.6,4.2,4.1)+.80*hill(x,z,8,-1.7,6,4)
			bank+=2.5*hill(x,z,14,-12,8,4.8)+1.4*hill(x,z,-12,-15,7,6)
			bank+=2.4*hill(x,z,5,-37,12,14)+10.8*hill(x,z,-9.8,-67,8,12)
			bank+=11.1*hill(x,z,16.3,-19.2,5.0,8.3)+2.8*hill(x,z,-17,-39,11,11)
	var dist:=absf(x-river(region,z))/river_width(region,z)
	if region=="europe" and z< -7.0:
		var flood_meadow:=-.14+.026*sin(z*.65+x*.4)+noise*.025
		var upstream:=lerpf(-.51,flood_meadow,smoothstep(.56,1.36,dist))
		upstream=lerpf(upstream,bank,smoothstep(1.17,4.1,dist))
		return lerpf(lerpf(-.79,bank,smoothstep(.68,1.53,dist)),upstream,smoothstep(7.0,9.4,-z))
	if region=="steppe":
		var shore:=dist+.12*noise+.048*sin(z*2.65+x*.52)
		return lerpf(-.56,bank,smoothstep(.44,1.70,shore))
	if region=="monsoon":
		var shore:=dist+.06*noise+.029*sin(z*2.28+x*.80)
		var bed := lerpf(-.79,bank,smoothstep(.66,1.54,shore))
		if x < river(region,z) and z > 3.8 and z < 12.6:
			# Recesses alternate with gravel tongues inside the low-water reach.
			var reach := smoothstep(3.8,4.7,z) * (1.0-smoothstep(11.6,12.6,z))
			var lip := smoothstep(-.61,-.34,bed) * (1.0-smoothstep(-.13,.19,bed))
			bed += reach*lip*(.067*sin(4.9*z+.8*x)+.035*sin(9.1*z-.7*x)-.045)
		return MonsoonValley.triage_grade(x,z,MonsoonBankPath.grade(x,z,bed))
	return lerpf(-.79,bank,smoothstep(.68,1.53,dist))

static func bridge_half_span(region: String) -> float:
	match region:
		"monsoon":return 4.48
		"europe":return 2.45
		"steppe":return 1.85
	return 1.45
