shader_type spatial;
render_mode unshaded, blend_add, cull_back, depth_draw_never, shadows_disabled, fog_disabled;

uniform sampler2D scene_depth : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 half_extent;
uniform vec2 grille_offset;
uniform vec4 dust_tint : source_color = vec4(1.0, .813, .625, 1.0);
uniform float shaft_strength = 1.16;
varying vec3 local_eye;
varying vec3 local_position;

void vertex() {
	local_position = VERTEX;
	local_eye = (inverse(MODELVIEW_MATRIX) * vec4(0., 0., 0., 1.)).xyz;
}

void fragment() {
	vec3 ray = normalize(local_position - local_eye);
	vec3 ray_sign = step(vec3(0.), ray) * 2. - 1.;
	vec3 far_wall = (ray_sign * half_extent - local_position) / (ray_sign * max(abs(ray), vec3(.0001)));
	float travel = min(far_wall.x, min(far_wall.y, far_wall.z));
	float depth = texture(scene_depth, SCREEN_UV).r;
	#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		depth = depth * 2. - 1.;
	#endif
	vec4 surface = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2. - 1., depth, 1.);
	float to_surface = length(local_position - local_eye) * (-surface.z / surface.w / max(-VERTEX.z, .001) - 1.);
	travel = min(travel, to_surface);
	if (travel <= .0001) { discard; }

	float interval = travel / 10.;
	float optical_path = 0.;
	for (int i = 0; i < 10; i++) {
		vec3 p = local_position + ray * ((float(i) + .5) * interval);
		float distance_from_window = half_extent.z - p.z;
		float soften = .013 + .027 * smoothstep(.08, 1.9, distance_from_window);
		// Five uprights and one transverse brace use the same spacing as the oak grille.
		vec2 grille = p.xy + grille_offset;
		float bar = abs(fract(grille.x / .0795 + .5) - .5) * .0795;
		float slats = mix(smoothstep(.010, soften + .012, bar), .70, smoothstep(.6, 2.1, distance_from_window)*.59);
		float brace = smoothstep(.020, .059 + soften, abs(grille.y));
		float rim = 1. - smoothstep(.73, 1., max(abs(p.x)/half_extent.x, abs(p.y)/half_extent.y));
		float ends = smoothstep(.005,.09,distance_from_window) * smoothstep(.04,.59,p.z + half_extent.z);
		optical_path += rim * ends * slats * brace * interval;
	}
	ALBEDO = dust_tint.rgb * min(.18, optical_path * shaft_strength);
	ALPHA = 1.;
}
