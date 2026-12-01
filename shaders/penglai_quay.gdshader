shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D basalt : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 place;
varying vec3 face;
void vertex(){
	place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	face=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment(){
	vec2 coords=place.xz;
	if(abs(face.y)<.60){coords=abs(face.x)>abs(face.z)?place.zy:place.xy;}
	vec3 rock=texture(basalt,coords*.57).rgb;
	vec3 coarse=texture(basalt,coords*.17+vec2(.27,.43)).rgb;
	float wet=smoothstep(.22,.51,coarse.g+.12*rock.r)*(.31+.69*max(face.y,0.));
	ALBEDO=mix(rock*vec3(.49,.54,.57),rock*vec3(.245,.29,.32),wet)*COLOR.rgb;
	NORMAL_MAP=texture(relief,coords*.68).xyz;
	NORMAL_MAP_DEPTH=mix(.46,.14,wet);
	ROUGHNESS=mix(.66,.15,wet);
	SPECULAR=mix(.38,.78,wet);
}
