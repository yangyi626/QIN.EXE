shader_type spatial;
uniform sampler2D portrait : source_color, filter_linear_mipmap_anisotropic;
uniform float gaze = 1.0;
void fragment(){
	vec2 st=UV;
	float center=st.x<.5 ? .425 : .572;
	float x=(st.x-center)/.033;
	float arch=sqrt(max(0.0,1.0-x*x));
	float lid=.428-.008*arch;
	float lower=.432+.009*arch;
	float eye=(1.0-smoothstep(.81,1.0,abs(x)))*smoothstep(lid-.002,lid+.005,st.y)*(1.0-smoothstep(lower,lower+.003,st.y));
	vec3 pigment=texture(portrait,st-vec2(-.0013,.006)*eye*gaze).rgb;
	float edge=lid+gaze*.009*arch;
	float cover=eye*(1.0-smoothstep(edge-.002,edge+.002,st.y));
	vec3 skin=texture(portrait,vec2(st.x,lid-.009)).rgb;
	ALBEDO=mix(pigment,skin,cover*.88);
	ROUGHNESS=.82;
	SPECULAR=.24;
}
