shader_type spatial;
uniform sampler2D earth : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D meadow : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap;
varying vec2 lane_pos;
float hash(vec2 p) { return fract(sin(dot(p, vec2(67.13, 141.57))) * 27138.31); }
float noise2(vec2 p) {
	vec2 cell = floor(p);
	vec2 t = fract(p);
	t = t * t * (3.0 - 2.0 * t);
	return mix(mix(hash(cell), hash(cell + vec2(1,0)), t.x), mix(hash(cell + vec2(0,1)), hash(cell + vec2(1)), t.x), t.y);
}
void vertex() {
	lane_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	float distant = smoothstep(9.0, 28.0, length(lane_pos));
	VERTEX.y += distant * (noise2(lane_pos * .093) * 2.6 + noise2(lane_pos * .16) * .48 - .70);
}
void fragment() {
	vec2 uv = lane_pos * .64;
	float drift = .57 * noise2(lane_pos * .33) + .24 * noise2(lane_pos * .94) + .19 * noise2(lane_pos * 2.8);
	float path = abs(lane_pos.x + .48 + .39 * sin(lane_pos.y * .66));
	float snow = smoothstep(.22, .75, drift + smoothstep(.41, 1.7, path) * .43 - .24);
	vec3 soil = texture(earth, uv).rgb;
	vec3 grass = texture(meadow, uv * .87).rgb;
	vec3 frost = vec3(.65,.72,.79) * (.72 + .26 * texture(earth, uv * .63).r);
	ALBEDO = mix(mix(soil * vec3(.68,.57,.49), grass * vec3(.55,.51,.41), smoothstep(.55,.83,drift) * .60), frost, snow);
	NORMAL_MAP = texture(relief, uv).rgb;
	NORMAL_MAP_DEPTH = mix(.59, .29, snow);
	ROUGHNESS = mix(.77, .95, snow);
}
