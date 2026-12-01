shader_type spatial;
render_mode unshaded, cull_disabled;
uniform float fire_time=0.;
varying float height;
varying float turn;
void vertex(){
	height=UV.y;
	turn=UV.x*6.283185;
	float phase=MODEL_MATRIX[3].x*2.1+MODEL_MATRIX[3].z*.76+COLOR.g*8.;
	VERTEX.x+=height*height*(.012*sin(fire_time*4.1+phase)+.006*cos(fire_time*7.6+height*4.+phase));
	VERTEX.z+=height*height*.011*sin(fire_time*5.3+phase*.87+height*3.);
	VERTEX.y+=height*height*.023*sin(fire_time*5.8+phase);
}
void fragment(){
	float strand=.5+.5*sin(turn*2.+height*6.-fire_time*3.);
	vec3 base=mix(vec3(.23,.036,.010),vec3(.98,.23,.015),smoothstep(0.,.25,height));
	vec3 tongue=mix(base,vec3(1.,.79,.29),smoothstep(.04,.39,height)*(1.-smoothstep(.43,.97,height))*(.53+.46*strand));
	ALBEDO=mix(tongue,vec3(.98,.25,.022),smoothstep(.59,1.,height));
}
