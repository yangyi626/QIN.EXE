shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D plate : source_color, repeat_disable, filter_linear_mipmap;
void fragment(){
	vec3 pigment=texture(plate,UV).rgb;
	float glint=pow(1.-abs(dot(normalize(NORMAL),normalize(VIEW))),3.);
	ALBEDO=pigment*vec3(.94,1.09,1.07)+vec3(.018,.083,.091)*glint;
}
