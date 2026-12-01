shader_type spatial;

uniform sampler2D limestone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D weathering : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D pits : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float water_level = -.30;
varying vec3 place;
varying vec3 rock_normal;
void vertex() {
	place=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;
	rock_normal=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment() {
	vec3 weights=pow(abs(normalize(rock_normal)),vec3(3.0));
	weights/=max(dot(weights,vec3(1.0)),.001);
	vec3 base=texture(limestone,place.zy*.87).rgb*weights.x
		   +texture(limestone,place.xz*.87).rgb*weights.y
		   +texture(limestone,place.xy*.87).rgb*weights.z;
	vec3 flecks=texture(weathering,place.xz*vec2(.53,1.63)+place.y*vec2(.22,.51)).rgb;
	float flood=place.y-water_level+.014*sin(place.x*4.7+place.z*1.6);
	float dry=smoothstep(.006,.18,flood);
	float crown=smoothstep(.25,.89,rock_normal.y);
	float colony=smoothstep(.14,.33,flecks.r)*crown*smoothstep(.025,.23,flood);
	ALBEDO=mix(base*mix(vec3(.27,.30,.28),vec3(.53,.53,.48),dry),flecks*.75,.34*colony);
	ROUGHNESS=mix(.30,.83,dry);
	SPECULAR=mix(.52,.29,dry);
	NORMAL_MAP=texture(pits,UV*.91).rgb;
	NORMAL_MAP_DEPTH=.28;
}
