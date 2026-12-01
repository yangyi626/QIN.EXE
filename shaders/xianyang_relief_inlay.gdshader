shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D terrain : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D inlay : filter_linear_mipmap_anisotropic, repeat_disable;
void fragment(){
	vec3 tex=texture(terrain,UV).rgb;
	float line=texture(inlay,UV).r;
	ALBEDO=mix(tex.rgb*.89,vec3(.92,.74,.40),line*.72);
	ROUGHNESS=mix(.57,.26,line);
	METALLIC=mix(.16,.58,line);
	EMISSION=vec3(.77,.55,.26)*line*.94;
}
