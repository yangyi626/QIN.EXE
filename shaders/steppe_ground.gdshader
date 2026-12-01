shader_type spatial;
uniform sampler2D soil : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 place;
varying vec3 n;
void vertex(){place=VERTEX;n=NORMAL;}
void fragment(){
	vec2 t=place.xz;
	vec3 first=texture(soil,t*vec2(.23,.71)).rgb;
	vec3 second=texture(soil,mat2(vec2(.72,.69),vec2(-.69,.72))*t*vec2(.17,.55)+vec2(.28,.61)).rgb;
	float patch=.5+.28*sin(t.x*.49+t.y*.15)+.17*cos(t.y*.62-t.x*.26);
	vec3 earth=mix(first,second,smoothstep(.24,.74,patch));
	float bank=1.-smoothstep(-.19,.22,place.y);
	float face=smoothstep(.10,.31,1.-n.y);
	vec3 weights = pow(abs(normalize(n)), vec3(3.0));
	weights /= max(.001, dot(weights, vec3(1.0)));
	float course = .37 * t.x - .23 * t.y - place.y;
	vec3 rock = texture(stone, vec2(t.y * .49, course * 1.26)).rgb * weights.x
		+ texture(stone, vec2(t.x * .48 + t.y * .21, t.y * 1.13)).rgb * weights.y
		+ texture(stone, vec2(t.x * .53, course * 1.26)).rgb * weights.z;
	float dust=smoothstep(.45,.81,patch)*.13+bank*.16;
	ALBEDO=mix(mix(earth,rock,max(face,bank*.58)),vec3(.58,.59,.58),dust);
	ROUGHNESS=.91;
	SPECULAR=.20;
}
