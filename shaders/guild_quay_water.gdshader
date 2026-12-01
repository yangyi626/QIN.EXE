shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D reflected : filter_linear, repeat_disable;
uniform float water_time = 0.0;
uniform vec4 horizon : source_color = vec4(0.882, 0.863, 0.878, 1.0);
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = world.xz;
	float swell = sin(p.x * 1.9 + p.y * 1.2 + water_time * .76);
	float cross_wave = sin(p.y * 4.8 - p.x * 2.4 - water_time * .94 + .83 * swell);
	float ripples = sin(p.x * 10.6 + p.y * 13.3 + .87 * sin(p.y * 3.3 + water_time) + water_time * 1.35);
	float range = distance(CAMERA_POSITION_WORLD, world);
	float fine = (1.0 - smoothstep(8.0, 38.0, range)) * ripples;
	vec3 view = normalize(CAMERA_POSITION_WORLD - world);
	float grazing = 1.0 - abs(view.y);
	vec2 distortion = vec2(cross_wave + .37 * fine, swell + .55 * fine);
	vec2 uv = vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + distortion * vec2(.0037, .0061);
	vec3 reflection = texture(reflected, clamp(uv, .002, .998)).rgb;
	float crest = .49 + .21 * cross_wave + .15 * swell + .13 * fine;
	vec3 body = mix(vec3(.040, .092, .097), vec3(.159, .205, .216), crest);
	vec3 water = mix(body, reflection, .23 + .50 * pow(grazing, 3.0));
	water += vec3(.080, .079, .076) * pow(max(crest, 0.0), 7.0);
	ALBEDO = mix(water, horizon.rgb, smoothstep(12.0, 93.0, range) * .94);
}
