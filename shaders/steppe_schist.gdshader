shader_type spatial;
render_mode cull_disabled;

uniform sampler2D beds : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D chips : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D crust : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 position_local;
varying vec3 normal_local;

void vertex() {
	position_local = VERTEX;
	normal_local = NORMAL;
}

void fragment() {
	vec3 p = position_local;
	vec3 n = normalize(normal_local);
	vec3 weights = pow(abs(n), vec3(3.0));
	weights /= max(dot(weights, vec3(1.0)), 0.001);
	float course = .47 * p.x - .21 * p.z - p.y;
	vec3 stone = texture(beds, vec2(p.z * .37, course * 1.23)).rgb * weights.x
		+ texture(beds, vec2(p.x * .34 + .16 * p.z, p.z * .94)).rgb * weights.y
		+ texture(beds, vec2(p.x * .38, course * 1.23)).rgb * weights.z;
	vec3 grain = texture(chips, vec2(p.x * .82 + p.z * 1.33, course * 1.55)).rgb;
	vec3 frost = texture(crust, p.xz * .78).rgb;
	float patches = texture(crust, p.xz * .29 + vec2(.32, .56)).r;
	float upward = smoothstep(.45, .86, n.y);
	float cover = upward * smoothstep(.35, .61, patches + .12 * sin(course * 7.1 + .75 * p.z));
	ALBEDO = mix((stone * .94 + grain * .23) * COLOR.rgb, frost * vec3(.92, .94, .96), .72 * cover);
	ROUGHNESS = .91;
	SPECULAR = .16;
}
