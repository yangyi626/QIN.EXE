shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform sampler2D vapor : repeat_enable, filter_linear;
uniform float pulse=0.;
varying float seed;
void vertex(){
	vec3 center=MODEL_MATRIX[3].xyz;
	center.y+=.46;
	seed=center.z*1.47;
	vec3 right=normalize(vec3(INV_VIEW_MATRIX[0].x,0.,INV_VIEW_MATRIX[0].z));
	vec3 up=vec3(0.,1.,0.);
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(right,0.),vec4(up,0.),vec4(cross(right,up),0.),vec4(center,1.));
}
void fragment(){
	float h=1.-UV.y;
	float wind=.045*sin(8.*h-seed-pulse*.9)-.14*h;
	vec2 flow=vec2(UV.x-wind+seed,UV.y+pulse*.19);
	float soft=texture(vapor,flow*.89).r;
	float detail=texture(vapor,flow*2.73+vec2(seed,pulse*.11)).r;
	float distance_from_core=(UV.x-.52-wind-.056*(soft-.5))/(.14+.23*h);
	float mist=exp(-distance_from_core*distance_from_core*2.9)*smoothstep(.01,.20,h)*(1.-smoothstep(.54,.99,h));
	float soot=mist*(.32+soft*.50+detail*.29);
	vec2 core=(UV-vec2(.51,.708))*vec2(5.8,7.);
	float halo=exp(-dot(core,core)*1.23);
	float light=clamp(halo*.83+.29*(1.-h),0.,1.);
	ALBEDO=mix(vec3(.12,.115,.124),vec3(.89,.18,.073),light);
	ALPHA=clamp(soot*.70+halo*.35,0.,.69);
}
