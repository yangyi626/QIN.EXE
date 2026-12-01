shader_type spatial;
render_mode cull_disabled;
uniform sampler2D sand : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D basalt : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D forest : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D sand_normal : hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 ground;
void vertex() {
	ground=VERTEX;
}
void fragment() {
	vec2 shore=ground.xz;
	float wrack=ground.y+.073*sin(shore.x*2.24+shore.y*.69)+.045*sin(shore.y*3.2);
	float wet=1.-smoothstep(-.18,.14,wrack);
	vec3 beach=texture(sand,shore*.44).rgb;
	vec3 stone=texture(basalt,shore*.52).rgb;
	vec3 canopy=texture(forest,shore*.37).rgb;
	float gravel=smoothstep(.15,.65,beach.r+wet*.32);
	ALBEDO=mix(mix(beach,stone,gravel*.65),canopy,smoothstep(.09,.68,wrack));
	ALBEDO*=mix(vec3(1.),vec3(.62,.76,.79),wet);
	NORMAL_MAP=texture(sand_normal,shore*.65).rgb;
	NORMAL_MAP_DEPTH=.45;
	ROUGHNESS=mix(.92,.44,wet);
}
