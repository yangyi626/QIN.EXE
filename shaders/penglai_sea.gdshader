shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D wind : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D swells : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D mirror : filter_linear, repeat_disable;
uniform float sea_time=0.;
varying vec3 p;
void vertex(){
	vec2 at=VERTEX.xz;
	VERTEX.y+=.055*sin(.93*at.x+.61*at.y+sea_time*.88)+.034*sin(at.y*1.81-.53*at.x-sea_time*1.48);
	p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}
void fragment(){
	vec3 a=texture(wind,p.xz*vec2(.085,.13)+sea_time*vec2(.009,-.013)).rgb;
	vec3 b=texture(wind,p.zx*vec2(.21,-.24)+sea_time*vec2(-.007,.021)).rgb;
	vec3 sight=normalize(CAMERA_POSITION_WORLD-p);
	vec2 slope=(a.rg-.5)*.81+(b.rg-.5)*.36;
	vec3 n=normalize(vec3(slope.x,1.,slope.y));
	float glancing=pow(1.-clamp(dot(n,sight),0.,1.),2.45);
	float crest=smoothstep(.63,.96,a.b*.68+b.b*.32);
	vec3 sea=mix(vec3(.037,.077,.090),vec3(.221,.295,.323),glancing)*(.72+.40*b.r);
	float lamp=0.;
	for(int i=0;i<2;i++){
		vec3 light=normalize(vec3(float(i)*5.06-2.53,4.2,-9.32)-p);
		lamp+=pow(max(0.,dot(n,normalize(sight+light))),45.)*exp(-length(p.xz-vec2(float(i)*5.06-2.53,-9.32))*.058);
	}
	vec2 reflect_uv=vec2(SCREEN_UV.x,1.-SCREEN_UV.y)+slope*vec2(.021,.042);
	vec3 mirrored=texture(mirror,clamp(reflect_uv,.001,.999)).rgb;
	vec2 detail_uv=p.xz*vec2(.085,.14)+slope*.024+vec2(sea_time*.011,0.);
	vec3 water_study=texture(swells,1.-abs(mod(detail_uv,2.)-1.)).rgb;
	sea=mix(sea,water_study,.57);
	sea=mix(sea,mirrored,.16+.33*glancing);
	ALBEDO=sea+crest*vec3(.09,.12,.12)+vec3(.77,.48,.21)*lamp*.19;
}
