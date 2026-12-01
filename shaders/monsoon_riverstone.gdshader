shader_type spatial;

uniform sampler2D basalt : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D loam : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float water_level = -0.30;
varying vec3 world;
varying float upward;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	upward = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
}

void fragment() {
	vec2 uv = world.xz * 1.15 + world.y * vec2(.49, -.71);
	vec3 stone = texture(basalt, uv).rgb;
	vec3 mud = texture(loam, world.xz * 1.79).rgb;
	float level = world.y - water_level;
	float stain = .036 * sin(world.z * 4.2 + .63 * sin(world.x * 4.6));
	float dry = smoothstep(.014, .19, level + stain);
	float lichen = smoothstep(.36, .89, upward) * smoothstep(.07, .29, level);
	float grain = dot(stone, vec3(.28,.54,.18));
	vec3 face = stone * mix(vec3(.40,.47,.43), vec3(.81,.80,.70), dry);
	ALBEDO = mix(face, mud * vec3(.65,.73,.43), lichen * smoothstep(.15,.49,grain) * .68);
	ROUGHNESS = mix(.27, .83, dry);
	SPECULAR = mix(.57, .25, dry);
	NORMAL_MAP = texture(relief, uv * 1.76).rgb;
	NORMAL_MAP_DEPTH = .26;
}
