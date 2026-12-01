shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back;

uniform sampler2D turbulence : repeat_enable, filter_linear;
uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform float fire_time = 0.0;
varying vec3 local_eye;
varying vec3 local_position;

void vertex() {
	local_position = VERTEX;
	local_eye = (inverse(MODELVIEW_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
}

vec2 slice_uv(vec2 cell, float slice) {
	vec2 tile = vec2(mod(slice, 8.0), floor(slice / 8.0));
	return (tile * 66.0 + 1.5 + cell) / 528.0;
}

vec3 eddy(vec3 position) {
	// Periodic 64³ field in 8 × 8 slices. Gutters allow hardware filtering at every tile edge.
	vec3 cell = fract(position) * 64.0;
	float slice = floor(cell.z);
	return mix(texture(turbulence, slice_uv(cell.xy, slice)).rgb,
			texture(turbulence, slice_uv(cell.xy, mod(slice + 1.0, 64.0))).rgb, fract(cell.z));
}

void fragment() {
	vec3 ray = normalize(local_position - local_eye);
	vec3 sign_ray = step(vec3(0.0), ray) * 2.0 - 1.0;
	vec3 boundary = mix(vec3(-0.40, 0.055, -0.35), vec3(0.40, 1.15, 0.35), step(vec3(0.0), ray));
	vec3 far_wall = (boundary - local_position) / (sign_ray * max(abs(ray), vec3(0.0001)));
	float travel = min(min(far_wall.x, far_wall.y), far_wall.z);
	float depth = texture(scene_depth, SCREEN_UV).r;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		depth = depth * 2.0 - 1.0;
	#endif
	vec4 opaque = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	float front_depth = max(0.001, -VERTEX.z);
	// End at the visible log/rock even if its surface falls inside the fire volume.
	float to_opaque = length(local_position - local_eye) * (-opaque.z / opaque.w / front_depth - 1.0);
	travel = min(travel, to_opaque);
	if (travel <= 0.0001) { discard; }

	float step_length = travel / 28.0;
	vec3 p = local_position + ray * (step_length * 0.5);
	vec4 flame = vec4(0.0);
	for (int i = 0; i < 28; i++) {
		float y = max(0.0, p.y - 0.105);
		vec3 flow = vec3(p.x * 0.81, y * 0.58 - fire_time * 0.23, p.z * 0.78);
		vec3 noise_value = eddy(flow);
		float roll = noise_value.r;
		float detail = 0.71 * noise_value.g + 0.29 * noise_value.b;
		vec2 centre = vec2(0.06 * y + (roll - 0.5) * (0.15 + 0.29 * y), (detail - 0.5) * 0.18);
		vec2 cross_section = (p.xz - centre) * vec2(1.0, 1.12);
		float taper = smoothstep(0.1, 0.84, y);
		float middle = 0.176 - 0.178 * y - length(cross_section);
		float left = 0.117 - 0.159 * y - length(cross_section + vec2(0.145 - 0.045 * taper, 0.051));
		float right = 0.136 - 0.155 * y - length(cross_section - vec2(0.122 + 0.041 * taper, 0.025));
		float shape = max(middle, max(left, right)) + (roll - 0.48) * 0.195 + (detail - 0.50) * 0.091;
		shape -= smoothstep(0.70, 1.04, y) * 0.083;
		float density = smoothstep(-0.036, 0.068, shape) * smoothstep(0.055, 0.165, p.y);
		float heat = clamp(0.48 + shape * 5.4 + (0.53 - y) * 1.16 + (detail - 0.5) * 0.29, 0.0, 1.0);
		vec3 colour = mix(vec3(1.0, 0.26, 0.045), vec3(1.0, 0.76, 0.20), smoothstep(0.02, 0.57, heat));
		colour = mix(colour, vec3(1.0, 0.985, 0.84), smoothstep(0.50, 0.95, heat));
		float contribution = (1.0 - flame.a) * (1.0 - exp(-density * step_length * 21.0));
		flame += vec4(colour, 1.0) * contribution;
		p += ray * step_length;
	}
	if (flame.a < 0.012) { discard; }
	ALBEDO = flame.rgb / flame.a;
	ALPHA = flame.a;
}
