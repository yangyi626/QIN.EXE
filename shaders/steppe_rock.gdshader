shader_type spatial;
render_mode cull_disabled;
uniform sampler2D face : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D bedrock : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform bool distant=false;
varying vec3 p;
varying vec3 n;
void vertex(){p=VERTEX;n=NORMAL;}
void fragment(){
	vec3 w=pow(abs(normalize(n)),vec3(4.));
	w/=max(.001,w.x+w.y+w.z);
	vec3 local=texture(bedrock,vec2(p.z*.32,-p.y*.87)).rgb*w.x
		+texture(bedrock,p.xz*vec2(.29,.75)).rgb*w.y
		+texture(bedrock,vec2(p.x*.32,-p.y*.87)).rgb*w.z;
	vec3 surveyed = normalize(vec3(-2.1, 2.65, 19.8) - p);
	vec3 reference_direction = normalize(mat3(MODEL_MATRIX) * surveyed);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - (MODEL_MATRIX * vec4(p, 1.0)).xyz);
	float registered = smoothstep(.57, .98, dot(reference_direction, eye));
	float facing=abs(dot(surveyed,normalize(n)));
	float weight=smoothstep(.13,.86,COLOR.r)*smoothstep(.05,.49,facing) * registered;
	ALBEDO=distant ? texture(face,UV).rgb : mix(local,texture(face,UV).rgb,weight);
	ROUGHNESS=.93;
	SPECULAR=.11;
}
