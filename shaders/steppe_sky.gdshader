shader_type sky;

uniform sampler2D panorama : source_color, repeat_enable, filter_linear_mipmap;
uniform float night : hint_range(0.0, 1.0) = 0.0;

void sky() {
	vec2 uv = vec2(fract(SKY_COORDS.x + 0.12), SKY_COORDS.y);
	vec3 clouds = texture(panorama, uv).rgb;
	// Ease both ends to the same sky colour at the panorama's meridian.
	float join = 0.5 * (1.0 - smoothstep(0.0, 0.022, min(uv.x, 1.0 - uv.x)));
	clouds = mix(clouds, texture(panorama, vec2(1.0 - uv.x, uv.y)).rgb, join);
	float value = dot(clouds, vec3(0.2126, 0.7152, 0.0722));
	vec3 dusk = mix(clouds, vec3(value), 0.52) * vec3(0.26, 0.49, 0.70);
	COLOR = mix(clouds, dusk, night);
}
