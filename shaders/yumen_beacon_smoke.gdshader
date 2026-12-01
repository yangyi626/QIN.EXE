shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform float drift_time;
float hash(vec2 p){return fract(sin(dot(p,vec2(37.19,113.67)))*40375.31);}
float noise(vec2 p){
	vec2 i=floor(p), f=fract(p);f=f*f*(3.0-2.0*f);
	return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}
void vertex(){
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],MODEL_MATRIX[3]);
}
void fragment(){
	float h=1.0-UV.y;
	float t=drift_time*.24;
	float eddy=noise(vec2(h*5.4-t,t*.29))-.5;
	float centre=.125+.64*h*h+eddy*(.045+.25*h);
	float radius=.018+.235*h;
	float x=abs(UV.x-centre)/radius;
	float n=noise(UV*vec2(22,14)-vec2(t*.49,t));
	ALPHA=(1.0-smoothstep(.35,1.25,x+(n-.5)*.88))*(1.0-smoothstep(.68,1.0,h))*(.21+.17*n)*smoothstep(0.0,.06,h);
	ALBEDO=mix(vec3(.35,.31,.29),vec3(.48,.45,.43),n);
}
