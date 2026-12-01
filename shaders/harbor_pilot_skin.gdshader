shader_type spatial;
render_mode cull_disabled;
uniform sampler2D skin : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform float articulation=0.;
void vertex(){
	// Local coordinates are measured from the neck joint. Keep the bridge, upper lip
	// and temples stationary as the lower lip parts and the chin drops.
	float front=smoothstep(.062,.103,VERTEX.z);
	float jaw=(1.-smoothstep(.067,.082,VERTEX.y))*(1.-smoothstep(.043,.086,abs(VERTEX.x)));
	float lip=exp(-pow((VERTEX.y-.073)/.007,2.))*(1.-smoothstep(.021,.037,abs(VERTEX.x)));
	float weight=front*articulation;
	VERTEX.y-=weight*(.0035*jaw+.0023*lip);
	VERTEX.z+=weight*(.0010*lip-.0009*jaw);
}
void fragment(){
	ALBEDO=texture(skin,UV).rgb*vec3(.99,.95,.91);
	ROUGHNESS=.78;
	SPECULAR=.32;
}
