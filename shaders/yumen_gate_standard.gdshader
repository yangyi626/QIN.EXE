shader_type spatial;
render_mode cull_disabled;

uniform sampler2D cloth : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform float wind_time = 0.0;

void vertex() {
	// Rings tie the head of each banner to its crosspiece. The split ends
	// carry the strongest wave, with a separate phase on the two towers.
	float drop = UV.y;
	float gust = sin(wind_time * 1.65 - drop * 4.4 + VERTEX.x * .67);
	float ripple = sin(9.4 * UV.x + drop * 5.7 - wind_time * 3.1);
	VERTEX.x += drop * drop * (.103 * gust + .025 * ripple);
	VERTEX.z += drop * (.136 * gust + .043 * ripple);
	VERTEX.y += drop * drop * (.032 * gust + .016 * ripple);
}

void fragment() {
	vec3 fabric_normal = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	NORMAL = faceforward(fabric_normal, -VIEW, fabric_normal);
	ALBEDO = texture(cloth, UV).rgb;
	ROUGHNESS = .94;
	SPECULAR = .18;
}
