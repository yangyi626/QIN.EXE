shader_type spatial;

uniform sampler2D limestone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D pores : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D lichen : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 place;
varying float from_ground;

void vertex() {
	vec3 offset=(MODEL_MATRIX*vec4(VERTEX,0.0)).xyz;
	place=MODEL_MATRIX[3].xyz+offset;
	vec2 grade=(INSTANCE_CUSTOM.gb-.5)*6.0;
	from_ground=INSTANCE_CUSTOM.r*6.0-1.0+offset.y-dot(grade,offset.xz);
}

void fragment() {
	vec3 bed=texture(limestone,UV).rgb;
	vec2 patina_uv=vec2(place.x*.43+place.z*.36,place.y*.61+place.z*.06);
	vec3 crust=texture(lichen,patina_uv).rgb;
	float fleck=dot(crust,vec3(.32,.52,.16));
	float damp=1.0-smoothstep(-.07,.37+.43*fleck,from_ground);
	float colony=(1.0-smoothstep(.025,.14,fleck))*damp;
	vec3 stone=bed*COLOR.rgb*vec3(.76,.76,.75);
	ALBEDO=mix(stone,stone*vec3(.53,.55,.44),damp);
	ALBEDO=mix(ALBEDO,crust*vec3(.78,.81,.59),.32*colony);
	ROUGHNESS=mix(.87,.77,damp);
	SPECULAR=.30;
	NORMAL_MAP=texture(pores,UV).rgb;
	NORMAL_MAP_DEPTH=.52;
}
