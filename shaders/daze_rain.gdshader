shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, fog_disabled;
uniform float rain_time=0.;
void vertex(){
	vec3 center=MODEL_MATRIX[3].xyz;
	center.y=mod(center.y-rain_time*5.8,5.6);
	vec3 side=normalize(vec3(INV_VIEW_MATRIX[0].x,0.,INV_VIEW_MATRIX[0].z));
	vec3 upright=normalize(vec3(.16,1.,-.05));
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(side,0.),vec4(upright,0.),vec4(cross(side,upright),0.),vec4(center,1.));
}
void fragment(){
	float ends=1.-abs(UV.y*2.-1.);
	ALBEDO=vec3(.42,.55,.66);
	ALPHA=.36*ends*(1.-abs(UV.x*2.-1.));
}
