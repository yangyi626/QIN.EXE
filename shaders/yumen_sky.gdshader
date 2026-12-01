shader_type sky;
uniform sampler2D sky_360: source_color, repeat_enable, filter_linear;
uniform sampler2D western_clouds: source_color, repeat_disable, filter_linear;
uniform bool canyon_day=false;
void sky(){
	vec3 d=EYEDIR;
	float pitch=radians(5.0);
	float depth=max(.001,-d.y*sin(pitch)-d.z*cos(pitch));
	vec2 image=vec2(.5,.5)+vec2(d.x/1.777778,(-d.y*cos(pitch)+d.z*sin(pitch)))*.5/(tan(radians(21.0))*depth);
	vec3 base=texture(sky_360,SKY_COORDS).rgb;
	vec2 uv=image*vec2(1.0,864.0/400.0);
	vec2 fringe=min(uv,1.0-uv);
	float amount=smoothstep(-.24,.02,min(fringe.x,fringe.y))*smoothstep(.05,.48,depth);
	vec3 sky_color=mix(base,texture(western_clouds,clamp(uv,vec2(0.0),vec2(1.0))).rgb,amount);
	if(canyon_day) {
		float grey=dot(sky_color,vec3(.29,.58,.13));
		vec3 air=mix(vec3(.85,.815,.787),vec3(.45,.61,.79),smoothstep(.035,.53,d.y));
		sky_color=mix(mix(vec3(grey),sky_color,.45),air,.50);
	}
	COLOR=sky_color;
}
