shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_add, shadows_disabled, fog_disabled;
uniform vec3 tint;
uniform float strength=.24;
void vertex(){
	vec3 c=MODEL_MATRIX[3].xyz;
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(INV_VIEW_MATRIX[0].xyz,0.),vec4(INV_VIEW_MATRIX[1].xyz,0.),vec4(INV_VIEW_MATRIX[2].xyz,0.),vec4(c,1.));
}
void fragment(){
	vec2 p=UV*2.-1.;
	float edge=dot(p,p);
	float veil=exp(-3.5*edge)*(1.-smoothstep(.52,1.,edge));
	ALBEDO=tint;
	ALPHA=veil*strength;
}
