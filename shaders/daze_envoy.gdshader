shader_type spatial;
render_mode unshaded, cull_disabled;
uniform float pulse=0.;
uniform float binding=0.;
varying vec3 form;
varying vec3 world_normal;
void vertex(){
	form=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	world_normal=MODEL_NORMAL_MATRIX*NORMAL;
}
void fragment(){
	vec3 n=normalize(world_normal);
	float rim=pow(1.-abs(dot(normalize(NORMAL),normalize(VIEW))),3.5);
	float light=.79+.21*abs(dot(n,normalize(vec3(-.63,.45,.43))));
	float line=.98+.02*cos(form.y*223.-pulse*2.);
	ALBEDO=COLOR.rgb*light*line+vec3(.14,.32,.36)*(rim+.14*binding);
}
