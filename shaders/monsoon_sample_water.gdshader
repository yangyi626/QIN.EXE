shader_type spatial;
render_mode cull_disabled;
uniform float agitation = 0.0;
uniform float phase = 0.0;
void fragment(){
	vec2 p=UV*2.0-1.0;
	float radius=length(p);
	vec2 from_drop=p-vec2(-.35,.10);
	float distance_m=length(from_drop);
	float rings=agitation*cos(34.0*distance_m-phase*16.0)*exp(-2.1*distance_m);
	vec2 slope=from_drop/max(.001,distance_m)*rings*.09;
	float edge=smoothstep(.82,1.0,radius);
	vec3 liquid=mix(vec3(.135,.125,.090),vec3(.052,.045,.034),edge);
	float daylight=smoothstep(.18,.84,p.y+.16*p.x+rings*.12);
	float grazing=1.0-clamp(dot(NORMAL,VIEW),0.0,1.0);
	ALBEDO=liquid+vec3(.06,.075,.074)*daylight*(.55+grazing);
	ALBEDO+=vec3(.034,.039,.037)*max(0.0,rings)*daylight;
	ROUGHNESS=.20+.14*edge;
	SPECULAR=.46;
	NORMAL=normalize(NORMAL+vec3(slope.x,slope.y,0.0));
}
