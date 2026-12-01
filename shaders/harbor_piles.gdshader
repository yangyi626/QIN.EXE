shader_type spatial;
#include "res://shaders/harbor_tide.gdshaderinc"
uniform sampler2D wood : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D patina : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 place;
void vertex(){ place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; }
void fragment(){
	vec3 timber=texture(wood,UV).rgb;
	vec3 staining=texture(patina,place.xz*1.92+vec2(place.y*.26,place.y*1.7)).rgb;
	float grain=dot(timber,vec3(.30,.57,.13));
	float age=smoothstep(.02,.48,staining.g+.10*sin(place.x*4.+place.z*3.));
	vec3 dry=mix(timber*vec3(1.07,1.05,.98),vec3(grain*.95,grain*.99,grain),.29+.45*age);
	float limit=harbor_surface(place.xz)+.012*sin(16.*place.x+11.*place.z);
	float wet=1.-smoothstep(.01,.16,place.y-limit);
	float algae=(1.-smoothstep(-.04,.13,place.y+.045*sin(place.x*18.+place.z*13.)))*(.34+.52*age);
	ALBEDO=mix(dry,staining*vec3(.35,.48,.22),algae)*mix(1.,.65,wet);
	ROUGHNESS=mix(.88,.46,wet);
	SPECULAR=mix(.23,.43,wet);
}
