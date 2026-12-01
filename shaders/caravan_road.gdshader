shader_type spatial;
render_mode cull_disabled;
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float trail_opacity : hint_range(0.0,1.0) = 1.0;
varying vec2 land;
void vertex() {
	land=VERTEX.xz;
}
void fragment() {
	float across=abs(UV.x);
	float rut=1.0-smoothstep(.028,.15,abs(across-.48));
	vec3 stones=texture(gravel,land*.43).rgb;
	float grain=dot(stones,vec3(.30,.55,.15));
	float edges=smoothstep(.66,1.0,across+(.45-grain)*.11);
	ALBEDO=mix(stones*1.15,vec3(.46,.36,.245),.44)*(1.0-.13*rut);
	ALPHA=(1.0-edges)*trail_opacity;
	ROUGHNESS=.95;
}
