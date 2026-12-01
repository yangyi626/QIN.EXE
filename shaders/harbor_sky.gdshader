shader_type sky;
uniform sampler2D clouds : source_color,repeat_disable,filter_linear_mipmap;
uniform sampler2D sky_360 : source_color,repeat_enable,filter_linear_mipmap;
void sky(){
	vec3 dir=normalize(EYEDIR);
	float depth=-dir.x*.99958-dir.y*.028996;
	vec2 uv=vec2(.5-.632*dir.z/max(.01,depth),.5-1.123*(dir.y*.99958-dir.x*.028996)/max(.01,depth));
	vec3 skywide=texture(sky_360,vec2(fract(atan(dir.z,dir.x)/6.2831853+.17),clamp(SKY_COORDS.y*1.09,.001,.548))).rgb;
	float blend=smoothstep(-.30,-.025,uv.x)*(1.-smoothstep(1.025,1.30,uv.x))*smoothstep(-.27,-.024,uv.y)*(1.-smoothstep(.43,.55,uv.y))*step(.0,depth);
	COLOR=mix(skywide,texture(clouds,1.-abs(mod(uv,2.)-1.)).rgb,blend);
}
