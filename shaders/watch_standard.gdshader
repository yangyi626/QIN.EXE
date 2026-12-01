shader_type spatial;
render_mode cull_disabled;
uniform float wind_time = 0.0;
void vertex() {
	float fly = UV.x;
	float gust = sin(6.7 * fly - wind_time * 2.2 + UV.y * 0.8);
	VERTEX.z += fly * fly * (0.056 * gust + 0.021 * sin(13.0 * fly - wind_time * 3.1));
	VERTEX.y += 0.018 * fly * gust;
}
void fragment() {
	float weft = sin(385.0 * UV.y) * 0.025;
	ALBEDO = vec3(0.080, 0.085, 0.096) * (1.0 + weft);
	ROUGHNESS = 0.93;
	SPECULAR = 0.18;
}
