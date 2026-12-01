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
	float lee=smoothstep(16.05,18.11,shore.x)*(1.-smoothstep(26.6,29.48,shore.x))
		*smoothstep(3.74,5.16,shore.y)*(1.-smoothstep(8.26,9.14,shore.y));
	float dune=smoothstep(.20,.76,wrack);
	float sand_layer=(1.-dune)*lee;
	vec3 grit=beach*vec3(.86,.90,.95);
	float sand_ripples=.96+.04*sin(ground.x*16.9+ground.z*29.+2.2*sin(ground.x*4.3));
	ALBEDO=mix(mix(mix(beach,stone,gravel*.65),canopy,smoothstep(.09,.68,wrack)),
		mix(grit*sand_ripples,canopy,.2*dune),sand_layer);
	ALBEDO*=mix(vec3(1.),vec3(.62,.76,.79),wet);
	NORMAL_MAP=texture(sand_normal,shore*.65).rgb;
	NORMAL_MAP_DEPTH=.45;
	ROUGHNESS=mix(.92,.44,wet);
}
