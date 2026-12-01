shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D reflected : filter_linear, repeat_disable;
uniform sampler2D wind_waves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D foam_cells : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float water_time = 0.0;
uniform vec2 quay_origin;
uniform vec2 quay_axis;
uniform vec4 swell_a;
uniform vec4 swell_b;
uniform vec4 berth_a;
uniform vec4 berth_b;
uniform vec4 horizon : source_color = vec4(0.882, 0.863, 0.878, 1.0);
varying vec3 world;

float wave_phase(vec2 p, vec4 wave) {
	return dot(p, wave.xy) - water_time * wave.z;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float lift = swell_a.w * sin(wave_phase(world.xz, swell_a))
		+ swell_b.w * sin(wave_phase(world.xz, swell_b));
	VERTEX.y += lift;
	world.y += lift;
}

float hull_wash(vec2 quay, vec4 berth, float swell) {
	vec2 displacement = quay - berth.xy;
	vec2 axis = vec2(cos(berth.w), sin(berth.w));
	vec2 local = vec2(dot(displacement, axis), dot(displacement, vec2(-axis.y, axis.x)));
	// The anchored hull squeezes short wavelets out along its sides.
	float lengthwise = abs(local.x) / (1.90 * berth.z);
	float breadth = (.59 - .35 * lengthwise * lengthwise) * berth.z;
	float gap = max(abs(local.y) - max(.19, breadth), 0.);
	float slip = sin(20. * gap - water_time * 1.55 + .49 * sin(local.x * 5.) + swell * .67);
	return (1. - smoothstep(.03, .43, gap))
		* (1. - smoothstep(.69, 1.18, lengthwise)) * smoothstep(.40, .94, slip);
}

void fragment() {
	vec2 p = world.xz;
	vec2 relative = p - quay_origin;
	vec2 quay = vec2(dot(relative, quay_axis), dot(relative, vec2(quay_axis.y, -quay_axis.x)));
	float phase_a = wave_phase(p, swell_a);
	float phase_b = wave_phase(p, swell_b);
	float surge = sin(phase_a);
	float range = distance(CAMERA_POSITION_WORLD, world);
	vec3 view = normalize(CAMERA_POSITION_WORLD - world);
	vec3 wind = texture(wind_waves, quay * vec2(.086,.205) + vec2(-.016,.026) * water_time).rgb;
	vec3 ripple = texture(wind_waves, vec2(quay.y,-quay.x) * .343 + vec2(.019,-.017) * water_time).rgb;
	float close = 1. - smoothstep(6., 23., range);
	float middle = 1. - smoothstep(17., 64., range);
	vec2 slope = -swell_a.xy * swell_a.w * cos(phase_a) - swell_b.xy * swell_b.w * cos(phase_b);
	slope = slope * (.45 + .55 * middle) + (wind.rg - .5) * .23 * middle + (ripple.rg - .5) * .13 * close;
	vec3 normal = normalize(vec3(slope.x, 1., slope.y));
	float fresnel = pow(1. - clamp(dot(normal, view), 0., 1.), 3.4);
	vec2 mirror_wave = slope * vec2(.025,.043);
	vec2 mirror_uv = vec2(SCREEN_UV.x, 1. - SCREEN_UV.y) + mirror_wave;
	vec3 reflection = texture(reflected, clamp(mirror_uv, .003, .997)).rgb;
	float outer = smoothstep(2.36, 8.6, quay.y);
	float inlets = smoothstep(-16.0, -14.9, quay.x) * (1. - smoothstep(4.38, 4.82, quay.x));
	float under_walk = (1. - smoothstep(2.58, 3.52, quay.y)) * inlets;
	vec3 basin = mix(vec3(.024,.103,.108), vec3(.041,.141,.162), outer);
	basin *= (1. + .08 * surge * middle + .11 * (ripple.b - .5) * close) * (1. - .43 * under_walk);
	vec3 water = mix(basin, reflection, .13 + .57 * fresnel);

	// Broken, narrow lines mark the waterline rather than white bands across the basin.
	vec3 foam = texture(foam_cells, quay * vec2(1.55,1.14) + vec2(.02,-.08) * water_time).rgb;
	float cells = smoothstep(.25,.71,foam.b + .11 * surge);
	float pile_u = (fract((quay.x + 15.15) / 1.61 + .5) - .5) * 1.61;
	float piling = length(vec2(pile_u, quay.y - 2.49));
	float edge = (1. - smoothstep(.045,.19,abs(piling - .23 - .065 * surge))) * inlets;
	float wakes = max(hull_wash(quay, berth_a, surge), hull_wash(quay, berth_b, surge));
	float flecks = close * cells * (.19 * wakes + .14 * edge);
	water = mix(water, vec3(.52,.64,.61), flecks);
	vec3 half_light = normalize(view + normalize(vec3(.52,.64,-.48)));
	float sheen = pow(max(0., dot(normal, half_light)), 60.);
	water += vec3(.47,.44,.34) * sheen * (.12 + .33 * close);
	ALBEDO = mix(water, horizon.rgb, smoothstep(22., 116., range) * .965);
}
