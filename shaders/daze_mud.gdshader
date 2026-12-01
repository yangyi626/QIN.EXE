shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D clay : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D reflected : filter_linear, repeat_disable;
uniform vec3 wicks[5];
uniform vec3 envoy;
uniform float rain_time=0.;
varying vec3 land;
void vertex(){land=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;}
float hash(vec2 p){
	vec3 q=fract(p.xyx*vec3(.1031,.11369,.13787));
	q+=dot(q,q.yzx+19.19);
	return fract((q.x+q.y)*q.z);
}
float loam(vec2 p){
	vec2 i=floor(p),f=fract(p);
	f=f*f*(3.-2.*f);
	return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
}
// Slopes on wet aggregate scatter a grazing light along its reflection direction.
float sheen(vec3 source,vec3 eye,vec3 n,float breadth){
	vec3 delta=source-land;
	vec3 l=normalize(delta);
	vec3 h=normalize(l+eye);
	float nh=max(dot(h,n),.0);
	float c=1.-nh*nh;
	float d=breadth/(breadth+c*c*13.);
	return pow(d,2.)*max(l.y,.03)/(1.+.13*dot(delta,delta));
}
void fragment(){
	vec2 co=land.xz;
	float large=loam(co*vec2(1.34,1.95));
	float gravel=loam(co*vec2(6.2,11.8)+large*2.);
	float grit=loam(co*vec2(18.,27.));
	float rut=abs(abs(co.x+1.44-.13*sin(co.y*.88))-.59);
	float depression=.52*large+.31*gravel+.17*grit-land.y*6.5+.19*exp(-rut*rut*46.);
	float water=smoothstep(.42,.70,depression);
	float film=smoothstep(.27,.78,depression);
	vec2 cell=floor(co*3.25);
	vec2 q=fract(co*3.25)-mix(vec2(.22),vec2(.78),vec2(hash(cell),hash(cell+.31)));
	float wave=fract(rain_time*1.32+hash(cell+.79));
	float radius=length(q);
	float ripple=sin((radius-wave*.58)*82.)*exp(-abs(radius-wave*.58)*24.)*(1.-wave);
	vec3 map=texture(relief,co*.72).rgb;
	vec2 slope=(map.rg-.5)*1.65+vec2(gravel-.5,grit-.5)*.13+q*ripple*.27;
	vec3 up=normalize(vec3(slope.x*.60,1.,slope.y*.60));
	NORMAL_MAP=vec3(.5+slope*.55,map.b);
	NORMAL_MAP_DEPTH=mix(.94,.31,water);
	vec3 pigment=texture(clay,co*.73).rgb;
	ALBEDO=(pigment*vec3(.68,.65,.61)+vec3(.021,.017,.014))*mix(.85,.31,water)*COLOR.rgb;
	ROUGHNESS=mix(.82,.19,film);
	SPECULAR=mix(.22,.59,film);
	vec3 eye=normalize(INV_VIEW_MATRIX[3].xyz-land);
	float grazing=pow(1.-max(dot(eye,up),0.),1.37);
	vec2 screen=vec2(SCREEN_UV.x,1.-SCREEN_UV.y);
	vec2 distort=slope*vec2(.034,.05);
	vec2 blur=vec2(.0032,.0042)*(1.5-water*.8);
	vec3 sky=texture(reflected,screen+distort).rgb*.50;
	sky+=(texture(reflected,screen+distort+blur).rgb+texture(reflected,screen+distort-blur).rgb)*.25;
	float warm=0.;
	for(int i=0;i<5;i++){
		warm+=sheen(wicks[i],eye,up,.39);
	}
	vec3 foot=envoy+vec3(0.,.49,0.);
	vec2 shell_offset=land.xz-envoy.xz;
	vec2 ring=normalize(shell_offset+vec2(.0001))*vec2(1.16,.82);
	vec3 gold=envoy+vec3(ring.x,.22,ring.y);
	float runnels=loam(co*vec2(8.,36.)+vec2(gravel,large)*2.1);
	float breaks=smoothstep(.27,.73,runnels*.74+grit*.26);
	vec3 glints=vec3(.96,.16,.047)*warm*.84+vec3(.04,.71,.85)*sheen(foot,eye,up,.72)*1.62;
	glints+=vec3(.97,.55,.098)*sheen(gold,eye,up,.43)*1.28*exp(-.75*dot(shell_offset,shell_offset));
	EMISSION=sky*water*(.21+.76*grazing)+glints*film*(.08+.85*water)*(.14+.74*breaks)*(.25+.87*gravel);
}
