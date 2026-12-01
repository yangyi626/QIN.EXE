shader_type spatial;
render_mode cull_disabled;

uniform sampler2D iris : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 left_offset;
uniform vec2 right_offset;
varying vec2 eye_surface;
varying float side;

void vertex() {
	side = sign(VERTEX.x);
	eye_surface = VERTEX.xy - vec2(.036 * side, .1472);
}

void fragment() {
	vec2 p = (eye_surface - (side < 0.0 ? left_offset : right_offset)) / .0064;
	float r = length(p);
	vec3 pigment = texture(iris, clamp(p * vec2(.19,-.19) + .5, vec2(.002), vec2(.998))).rgb;
	vec3 sclera = mix(vec3(.62,.53,.47), vec3(.37,.24,.21), smoothstep(.008,.016,abs(eye_surface.x)));
	float aa = max(.02, fwidth(r));
	ALBEDO = mix(pigment, sclera, smoothstep(1.0-aa,1.0+aa,r));
	SPECULAR = .53;
	ROUGHNESS = .22;
}
