shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
uniform sampler2D turbulence : repeat_enable, filter_linear;
uniform float fire_time=0.;
uniform float wick_lift=0.;
varying float phase;
void vertex(){
	vec3 center=MODEL_MATRIX[3].xyz;
	center.y+=wick_lift;
	phase=center.x*.47+center.z*.29;
	vec3 right=normalize(vec3(INV_VIEW_MATRIX[0].x,0.,INV_VIEW_MATRIX[0].z));
	vec3 up=vec3(0.,1.,0.);
	MODELVIEW_MATRIX=VIEW_MATRIX*mat4(vec4(right,0.),vec4(up,0.),vec4(cross(right,up),0.),vec4(center,1.));
}
void fragment(){
	float h=1.-UV.y;
	vec2 flow=vec2(UV.x*.87+phase,UV.y*.72+fire_time*.49);
	float coarse=texture(turbulence,flow).r;
	float fine=texture(turbulence,flow*2.88+vec2(.31,fire_time*.19)).r;
	float bend=h*(.052*sin(fire_time*3.1+phase+h*6.)+.17*(coarse-.5));
	float taper=pow(1.-h,.78)*.37;
	float d=taper-abs(UV.x-.5-bend)+(.42*coarse+.18*fine-.30)*(.46+.75*h);
	float flame=smoothstep(-.02,.045,d)*smoothstep(.0,.09,h)*(1.-smoothstep(.86,1.,h));
	float core=smoothstep(.025,.23,d)*(1.-.57*h);
	ALBEDO=mix(vec3(.98,.23,.036),vec3(1.,.88,.45),core);
	ALPHA=flame*(.74+.26*core);
}
