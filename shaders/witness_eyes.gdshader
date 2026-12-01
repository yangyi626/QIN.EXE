shader_type spatial;
render_mode cull_disabled;

uniform sampler2D eye_atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec2 left_gaze;
uniform vec2 right_gaze;
uniform float iris_saturation = 0.56;
uniform vec3 sclera_grade = vec3(1.0);
uniform vec3 cornea = vec3(.028, .033, .052);
varying float side;

void vertex() {
	side = sign(VERTEX.x);
}

void fragment() {
	const vec2 atlas_center = vec2(.707, .298);
	vec2 gaze = side < 0.0 ? left_gaze : right_gaze;
	vec2 radial = UV - atlas_center;
	vec2 turned = radial - gaze;
	float radius = length(turned);
	float edge = max(fwidth(radius), .001);
	vec2 sclera_ray = radial * inversesqrt(max(dot(radial, radial), .00001));
	vec3 sclera = texture(eye_atlas, atlas_center + sclera_ray * .143).rgb;
	float corner = smoothstep(.10, .255, abs(radial.x));
	float lid_shadow = smoothstep(-.030, .125, radial.y);
	sclera *= mix(vec3(.45, .35, .27), vec3(.73, .65, .54), lid_shadow);
	sclera = mix(sclera, vec3(.112, .057, .038), corner * .56);
	sclera *= sclera_grade;
	vec3 iris = texture(eye_atlas, atlas_center + turned).rgb;
	float iris_grain = dot(iris, vec3(.62, .28, .10));
	vec3 iris_tint = mix(vec3(1.07,.73,.51), vec3(1.25,.68,.39), iris_saturation);
	iris = iris_grain * iris_tint * mix(.76,1.04,lid_shadow);
	ALBEDO = mix(iris, sclera, smoothstep(.112-edge, .120+edge, radius));
	vec2 corneal_highlight = (turned + cornea.xy + VIEW.xy * .13) * vec2(.88,1.11);
	float reflected_sky = exp(-dot(corneal_highlight, corneal_highlight) / .00023);
	EMISSION = cornea.z * vec3(1.0,.962,.885) * reflected_sky;
	ROUGHNESS = mix(.25, .55, corner);
	SPECULAR = .22;
}
