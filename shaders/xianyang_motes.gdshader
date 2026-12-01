shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;

uniform float clock = 0.0;
uniform bool rising = false;
varying float fade;

void vertex() {
	float cycle = fract(INSTANCE_CUSTOM.r + clock * mix(0.66, 1.13, INSTANCE_CUSTOM.g));
	float lateral = INSTANCE_CUSTOM.b - 0.5;
	if (rising) {
		VERTEX.y += cycle * (0.62 + INSTANCE_CUSTOM.g * 0.84);
		VERTEX.x += cycle * lateral * 0.35 + 0.055 * sin(9.0 * cycle + 6.28 * INSTANCE_CUSTOM.r);
	} else {
		VERTEX.y += (1.0 - cycle) * 5.0;
		VERTEX.x -= cycle * 0.47;
	}
	fade = smoothstep(0.0, 0.1, cycle) * (1.0 - smoothstep(0.72, 1.0, cycle));
}

void fragment() {
	float edge = 1.0 - smoothstep(0.15, 0.52, abs(UV.x - 0.5));
	ALBEDO = rising ? vec3(1.0, 0.51, 0.15) : vec3(0.60, 0.74, 0.80);
	ALPHA = edge * fade * (rising ? 0.86 : 0.23);
}
