shader_type spatial;
render_mode cull_disabled;

uniform sampler2D portrait : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec4 neck_color : source_color = vec4(.63, .421, .312, 1.0);
varying vec3 head_position;

void vertex() {
	head_position = VERTEX;
}

void fragment() {
	// This is the same lip boundary used by the fitted mouth in build_roman_secretary.py.
	float x = UV.x * 1000.0 - 501.0;
	float row = UV.y * 914.0;
	float u = clamp(x / 86.0, -1.0, 1.0);
	float arch = pow(max(0.0, 1.0 - u * u), 1.13);
	float seam = 628.8 + 5.4 * u * u + .6 * u;
	if (head_position.z > .039 && abs(x) <= 86.0 && row >= seam - 3.5 - 15.0 * arch && row <= seam + 3.2 + 25.0 * arch) {
		discard;
	}
	float front = smoothstep(-.065, .026, head_position.z);
	float collar = smoothstep(.88, .998, UV.y) * smoothstep(.116, .235, abs(UV.x - .5));
	vec3 skin = texture(portrait, UV).rgb * vec3(.92, .96, .98);
	ALBEDO = mix(neck_color.rgb, skin, front * (1.0 - collar));
	ROUGHNESS = .83;
}
