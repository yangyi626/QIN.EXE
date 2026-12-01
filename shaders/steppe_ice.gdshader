shader_type spatial;
render_mode cull_disabled;
uniform sampler2D ice : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec2 place;

void vertex() {
	place = VERTEX.xz;
}

void fragment() {
	vec2 uv = vec2(place.x * .22 + place.y * .035, place.y * .49 - place.x * .07);
	vec3 crystal = texture(ice, uv).rgb;
	float cloud = texture(ice, vec2(-uv.y * .49, uv.x * .55) + vec2(.57, .39)).r;
	float depth = smoothstep(.035, .49, COLOR.r);
	float grain = dot(crystal, vec3(.29, .54, .17));
	float rime = smoothstep(.25, .46, grain + .34 * (cloud - .2) + .09 * (1.0 - depth));
	vec3 glass = crystal * vec3(.43, .48, .51);
	vec3 crust = vec3(.23, .24, .24) + crystal * .58;
	ALBEDO = mix(glass, crust, rime);
	ROUGHNESS = mix(.31, .81, rime);
	SPECULAR = mix(.35, .13, rime);
}
