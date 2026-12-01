shader_type sky;
uniform sampler2D clouds : source_color, filter_linear_mipmap, repeat_enable;

vec2 mirrored(vec2 uv) {
	return 1.0 - abs(fract(uv * .5) * 2.0 - 1.0);
}

void sky() {
	vec3 dir = EYEDIR;
	float altitude = max(dir.y, 0.0);
	// Sample the overcast layer above the valley. Its broad swatch has a 4.27:1 aspect.
	vec2 ceiling = dir.xz / (.26 + altitude);
	vec2 uv = vec2(.27, .59) + ceiling * vec2(.23, .98);
	vec3 low = texture(clouds, mirrored(uv)).rgb;
	vec3 high = texture(clouds, mirrored(uv * .53 + vec2(.41, .26))).rgb;
	vec3 cloud = mix(low, high, .27);
	vec3 horizon = vec3(.64, .69, .72);
	COLOR = mix(horizon, cloud, .18 + .69 * smoothstep(-.03,.64,dir.y));
}
