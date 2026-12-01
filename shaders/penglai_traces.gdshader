shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, fog_disabled;
varying float reach;
void vertex(){
	reach=distance(CAMERA_POSITION_WORLD,(MODEL_MATRIX*vec4(VERTEX,1.)).xyz);
}
void fragment(){
	float rim=abs(2.*UV.y-1.);
	float core=exp(-rim*rim*22.);
	ALBEDO=mix(vec3(.09,.34,.33),vec3(.37,.84,.79),core);
	ALPHA=smoothstep(6.5,13.,reach)*(.28*exp(-rim*rim*3.6)+.57*core);
}
