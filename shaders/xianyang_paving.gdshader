shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D stone : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grain_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D visibility : filter_linear, repeat_disable;
uniform sampler2D reflected : filter_linear, repeat_disable;
uniform bool mirror_ready = false;

varying vec2 flag_position;

void vertex() {
	flag_position = VERTEX.xz;
}

void fragment() {
	vec3 grain = texture(stone, UV, 0.9).rgb;
	vec3 tangent_normal = texture(grain_normal, UV, 1.1).rgb;
	float patches = texture(stone, UV * 0.19 + vec2(0.13, 0.31)).g;
	float limestone = dot(grain, vec3(0.29, 0.58, 0.13));
	ALBEDO = mix(grain, vec3(limestone), 0.61) * COLOR.rgb * vec3(1.32, 1.33, 1.34);
	NORMAL_MAP = tangent_normal;
	NORMAL_MAP_DEPTH = 0.12;
	ROUGHNESS = 0.67 - patches * 0.23;
	SPECULAR = 0.22;
	AO = texture(visibility, UV2).r;
	AO_LIGHT_AFFECT = 0.29;
	// Diffuse bounce from the two high openings falls off across the stone bays.
	vec2 aisle = (flag_position - vec2(0.0, -2.1)) / vec2(3.7, 6.9);
	vec2 dais = (flag_position - vec2(0.0, -11.0)) / vec2(2.9, 3.8);
	float skylight = exp(-dot(aisle, aisle)) * 0.61 + exp(-dot(dais, dais)) * 0.86;
	EMISSION = ALBEDO * vec3(0.88, 0.84, 0.72) * skylight * AO;
	if (mirror_ready) {
		vec2 uv = vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + (tangent_normal.rg - 0.5) * 0.023;
		vec2 spread = vec2(0.008, 0.006) * (1.0 - patches);
		vec3 reflected_light = texture(reflected, uv).rgb * 0.24;
		reflected_light += (texture(reflected, uv + spread).rgb + texture(reflected, uv - spread).rgb) * 0.19;
		reflected_light += (texture(reflected, uv + vec2(-spread.x,spread.y)).rgb + texture(reflected, uv + vec2(spread.x,-spread.y)).rgb) * 0.19;
		float grazing = 1.0 - max(dot(normalize(NORMAL), normalize(VIEW)), 0.0);
		EMISSION += reflected_light * (0.045 + 0.30 * pow(grazing, 2.1)) * AO;
	}
}
