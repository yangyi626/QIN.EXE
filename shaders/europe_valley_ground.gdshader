shader_type spatial;
uniform sampler2D hay : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D pasture : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D soil_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bank_survey : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
varying vec3 ground;
varying vec3 slope;
void vertex(){ground=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;slope=NORMAL;}
void fragment(){
	vec2 p=ground.xz;
	float zone=.5+.22*sin(p.x*.44+p.y*.13)+.19*sin(p.y*.29-p.x*.07)+.09*cos(p.x*.68-p.y*.74);
	vec3 meadow=texture(hay,p*.54).rgb;
	vec3 greens=texture(pasture,p*.34+vec2(.19,.43)).rgb;
	vec3 grass=mix(meadow,greens,clamp(.12+zone*.60,.0,.76));
	float steep=smoothstep(.12,.54,1.0-abs(slope.y));
	vec3 gravel=texture(rock,p*.51+vec2(ground.y*.21)).rgb;
	float bank=1.0-smoothstep(-.27,.14,ground.y+.055*sin(p.y*2.0+p.x));
	ALBEDO=mix(grass,gravel*mix(vec3(.80,.76,.68),vec3(1.08,1.02,.91),steep),max(steep,bank*.91));
	// The strip of disturbed earth follows the standing piers on the dry bank.
	vec2 axis=normalize(vec2(.497,.86774));
	vec2 from_end=p-vec2(-8.22,-62.7);
	float station=dot(from_end,axis)/3.08;
	vec2 to_pier=vec2((station-round(station))*3.08,dot(from_end,vec2(-axis.y,axis.x)));
	float toe=length(max(abs(to_pier)-vec2(.52,.68),vec2(0.0)));
	float weather=.5+.26*sin(p.x*5.1+p.y*.8)+.15*cos(p.y*7.6)+.09*sin(p.x*17.3-p.y*10.7);
	float apron=(1.0-smoothstep(.04,.43+.38*weather,toe))*step(1.5,station)*step(station,14.5);
	ALBEDO=mix(ALBEDO,mix(gravel,grass, .13)*vec3(.83,.78,.64),apron*.79);
	vec3 relative=ground-vec3(-2.15,.73,-6.8);
	float depth=-relative.z*.99666+relative.y*.08161;
	vec2 survey_uv=vec2(.5+.696*relative.x/max(depth,.01),.5-1.238*(relative.y*.99666+relative.z*.08161)/max(depth,.01));
	vec4 survey=texture(bank_survey,clamp(survey_uv,0.,1.));
	float visible=step(.01,depth)*step(0.,survey_uv.x)*step(survey_uv.x,1.)*step(0.,survey_uv.y)*step(survey_uv.y,1.);
	float survey_view=1.0-smoothstep(2.0,14.0,distance(CAMERA_POSITION_WORLD.xz,vec2(-2.15,-6.8)));
	ALBEDO=mix(ALBEDO,survey.rgb*.93,survey.a*visible*survey_view*.84);
	NORMAL_MAP=texture(soil_normal,p*.65).rgb;
	NORMAL_MAP_DEPTH=.26;
	ROUGHNESS=mix(.91,.54,bank);
}
