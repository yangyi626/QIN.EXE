shader_type spatial;
render_mode unshaded,cull_disabled;
uniform sampler2D bed : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D current : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D water_survey : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform float field_time=0.0;
varying vec2 at;
void vertex(){at=VERTEX.xz;}
void fragment(){
	vec2 p=at;
	float a=sin(dot(p,vec2(4.8,17.6))+1.47*sin(p.x*2.13+p.y*1.8)-field_time*2.1);
	float b=sin(dot(p,vec2(-5.2,11.0))+.85*cos(p.x*1.92-field_time*.31)-field_time*1.3);
	float d=smoothstep(.02,.82,COLOR.r);
	vec3 gravel=texture(bed,p*.84+vec2(a,b)*.011).rgb;
	vec2 uv=p*vec2(.36,.63)+vec2(b*.016,a*.016-field_time*.047);
	vec3 ripples=texture(current,abs(fract(uv*.5)*2.0-1.0)).rgb;
	float grazing=pow(1.0-clamp(dot(NORMAL,VIEW),.0,1.),2.);
	vec3 shallow=gravel*vec3(.61,.63,.55);
	vec3 water=mix(shallow,ripples*.82+vec3(.018,.029,.034),.21+d*.45+grazing*.24);
	float sun=smoothstep(.72,.99,a)*smoothstep(.39,.96,b);
	vec3 relative=vec3(p.x+2.15,-1.03,p.y+6.8);
	float depth=-relative.z*.99666+relative.y*.08161;
	vec2 uv_bank=vec2(.5+.696*relative.x/max(.001,depth),(.5-1.238*(relative.y*.99666+relative.z*.08161)/max(depth,.001)-.59)/.41);
	uv_bank+=vec2(a*.0019,b*.0037);
	vec4 survey=texture(water_survey,clamp(uv_bank,0.,1.));
	float valid=step(.01,depth)*step(0.,uv_bank.x)*step(uv_bank.x,1.)*step(0.,uv_bank.y)*step(uv_bank.y,1.);
	water=mix(water,survey.rgb,survey.a*valid*.80);
	ALBEDO=water+vec3(.095,.093,.082)*sun*(.42+.58*d);
}
