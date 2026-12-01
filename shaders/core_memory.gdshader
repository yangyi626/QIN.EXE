shader_type spatial;
render_mode unshaded;
uniform float memory_time=0.;
uniform float response=0.;
varying vec3 point;
varying vec3 eye;
void vertex(){
	point=VERTEX;
	eye=(inverse(MODEL_MATRIX)*vec4(CAMERA_POSITION_WORLD,1.)).xyz;
}
float hash(vec3 p){
	p=fract(p*.1031);
	p+=dot(p,p.yzx+33.33);
	return fract((p.x+p.y)*p.z);
}
float grain(vec3 p){
	vec3 i=floor(p),f=fract(p);
	f=f*f*(3.-2.*f);
	return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
		mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z);
}
void fragment(){
	vec3 dir=normalize(point-eye);
	vec3 p=point;
	float smoke=0., filament=0.;
	for(int i=0;i<10;i++){
		p+=dir*.022;
		float core=(1.-smoothstep(.065,.124,length(p.xz)))*(1.-smoothstep(.232,.261,abs(p.y)));
		vec3 flow=p*vec3(32.,11.,31.)+vec3(0.,-memory_time*.31,0.);
		flow.xz+=vec2(sin(flow.y*1.44+flow.z*.26),cos(flow.y*1.29+flow.x*.34))*.83;
		float field=grain(flow)*.66+grain(flow*2.17+4.3)*.34;
		float curl=1.-smoothstep(.015,.18,abs(field-.50));
		smoke+=core*smoothstep(.19,.71,field)*.16;
		filament+=core*curl*curl*.092;
	}
	float rim=pow(1.-abs(dot(normalize(NORMAL),normalize(VIEW))),2.7);
	ALBEDO=vec3(.011,.058,.041)+vec3(.028,.43,.16)*smoke+
		vec3(.68,.87,.65)*smoothstep(.16,.62,filament)*(.88+.12*response)+rim*vec3(.19,.32,.23);
}
