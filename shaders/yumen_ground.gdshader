shader_type spatial;
uniform sampler2D ground_survey : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D gravel_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D bedrock : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 ground;
varying vec3 top_normal;
void vertex(){
	ground = VERTEX;
	top_normal = NORMAL;
	TANGENT = normalize(vec3(1.0,0.0,0.0)-NORMAL*NORMAL.x);
	BINORMAL = normalize(cross(TANGENT,NORMAL));
}
void fragment(){
	vec2 uv=(ground.xz-vec2(-14.0,-12.0))/31.0;
	vec2 margin=min(uv,1.0-uv);
	float surveyed=smoothstep(0.0,0.03,min(margin.x,margin.y));
	vec3 soil=texture(gravel,ground.xz*.29).rgb*vec3(.66,.58,.52);
	float ref_view=smoothstep(.25,.96,normalize(CAMERA_POSITION_WORLD-vec3(-.8,.9876,1.95)).z);
	vec3 color=mix(soil,texture(ground_survey,uv).rgb,surveyed*(.18+.82*ref_view));
	vec3 n=abs(normalize(top_normal));
	vec2 slope_uv=vec2(mix(ground.x,ground.z,n.x/(n.x+n.z+.001))*.42,-ground.y*.56);
	color=mix(color,texture(bedrock,slope_uv).rgb*.82,smoothstep(.16,.65,1.0-n.y));
	// Packed earth and hoof-worn edges follow the raised western bank.
	float zone=smoothstep(2.0,3.3,ground.z)*(1.0-smoothstep(10.8,12.65,ground.z));
	float center=-2.68-.57*(ground.z-2.0)+.13*sin(ground.z*1.10);
	float lateral=abs(ground.x-center);
	float path=zone*(1.0-smoothstep(.10,.31,lateral+.035*sin(ground.z*7.3)));
	color=mix(color,color*.73+soil*vec3(.37,.36,.34),path);
	color*=vec3(1.17,1.17,1.15);
	ALBEDO=color*.48;
	EMISSION=color*.48;
	NORMAL_MAP=texture(gravel_normal,ground.xz*1.13).rgb;
	NORMAL_MAP_DEPTH=.24;
	ROUGHNESS=.93;
}
