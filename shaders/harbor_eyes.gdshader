shader_type spatial;
uniform sampler2D pigment : source_color,repeat_disable,filter_linear_mipmap_anisotropic;
uniform float reading=0.;
void fragment(){
	vec2 at=UV-vec2(.005,.038)*reading;
	ALBEDO=texture(pigment,at).rgb*vec3(.90,.89,.85);
	ROUGHNESS=.32;
	SPECULAR=.40;
}
