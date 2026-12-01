shader_type spatial;
render_mode diffuse_burley;

uniform float clock = 0.0;
varying vec3 local_position;

void vertex() {
	local_position = VERTEX;
}

void fragment() {
	vec3 flowing = local_position * vec3(135.0, 109.0, 135.0);
	flowing.y += clock * (abs(local_position.y - 1.13) < 0.27 ? 21.0 : 1.2);
	vec3 p = fract(floor(flowing) * vec3(0.1031, 0.11369, 0.13787));
	p += dot(p, p.yzx + 19.19);
	float grains = fract((p.x + p.y) * p.z);
	float glow = smoothstep(0.83, 1.0, grains);
	vec3 jade = mix(vec3(0.08, 0.29, 0.28), vec3(0.34, 0.76, 0.65), grains);
	ALBEDO = jade;
	ROUGHNESS = 0.48;
	EMISSION = jade * (0.20 + 0.75 * glow);
}
