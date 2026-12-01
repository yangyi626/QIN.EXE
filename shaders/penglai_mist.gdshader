shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D cloud : repeat_enable, filter_linear_mipmap;
uniform float mist_time=0.;
varying float phase;
varying float visibility;
void vertex(){
	vec3 center=MODEL_MATRIX[3].xyz;
	phase=center.x*.137+center.z*.079;
	vec3 side=normalize(vec3(INV_VIEW_MATRIX[0].x,0.,INV_VIEW_MATRIX[0].z));
	float width=length(MODEL_MATRIX[0].xyz);
	float height=length(MODEL_MATRIX[1].xyz);
	vec3 up=vec3(0.,1.,0.);
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(side*width,0.),vec4(up*height,0.),vec4(cross(side,up),0.),vec4(center,1.));
	float depth=-(VIEW_MATRIX*vec4(center,1.)).z;
	visibility=smoothstep(4.5,10.,depth);
}
void fragment(){
	vec2 co=UV*vec2(.74,.29)+vec2(phase+mist_time*.006,phase*.41);
	float puff=texture(cloud,co).g*.63+texture(cloud,co*2.81+vec2(-mist_time*.002,.34)).b*.37;
	float edge=max(0.,1.-dot((UV-.5)*2.,(UV-.5)*2.));
	if(edge*visibility<.0005){discard;}
	ALBEDO=mix(vec3(.16,.23,.25),vec3(.48,.55,.55),puff);
	ALPHA=smoothstep(.22,.79,puff)*edge*edge*.60*visibility;
}
