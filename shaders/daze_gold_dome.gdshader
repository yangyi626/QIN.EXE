shader_type spatial;
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled, fog_disabled;
uniform sampler2D cloud : repeat_enable, filter_linear;
uniform float pulse=0.;
varying vec3 place;
void vertex(){place=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
void fragment(){
	if(place.y<.004){discard;}
	vec2 flow=UV*vec2(5.,2.6);
	float wisps=texture(cloud,flow+vec2(pulse*.013,-pulse*.018)).r;
	float dust=texture(cloud,UV*vec2(50.,24.)+vec2(pulse*.016,0.)).r;
	float rim=pow(1.-abs(dot(normalize(NORMAL),normalize(VIEW))),2.1);
	float ground=1.-smoothstep(.013,.091,place.y);
	float trail=.5+.5*cos((UV.y*1.7+UV.x*.29+wisps*.16)*134.);
	vec2 grid=UV*vec2(570.,215.);
	vec2 tile=floor(grid);
	float seed=fract(sin(dot(tile,vec2(11.9,79.1)))*4183.2);
	float fleck=(1.-smoothstep(.018,.29,length(fract(grid)-vec2(.24+.52*seed,.55))))*step(.86,seed);
	float sparks=fleck*(.26+1.7*rim+.72*ground)*(.72+.28*cos(seed*37.+pulse*2.6));
	float glow=rim*(.83+.92*wisps)+ground*(.09+.55*rim)*(.26+.76*dust);
	ALBEDO=mix(vec3(.51,.21,.043),vec3(1.,.89,.51),clamp(glow+sparks+.36*trail,0.,1.));
	ALPHA=clamp(glow+sparks+.09*pow(wisps,2.)+.17*trail*wisps*rim,0.,.95);
}
