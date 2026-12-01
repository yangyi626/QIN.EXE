shader_type spatial;
render_mode cull_disabled;
uniform float field_time = 0.0;
uniform float sea_mix : hint_range(0.0,1.0) = 0.0;
uniform sampler2D stream_bed : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D ripple_texture: source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bridge_mirror : filter_linear, repeat_disable;
uniform sampler2D shoal : repeat_disable, filter_linear_mipmap;
uniform vec3 mirror_eye;
uniform bool reflect_bridge = false;
uniform bool western_stream = false;
uniform float reflection_level = -0.57;
varying vec2 water_xz;
varying float level;
varying float slope;
void vertex() {
	water_xz=VERTEX.xz;
	level=VERTEX.y;
	slope=abs(NORMAL.z);
	VERTEX.y+=sin(VERTEX.x*1.6+VERTEX.z*.9+field_time*.67)*.008;
}
void fragment() {
	float depth=smoothstep(.03,.92,COLOR.r);
	vec3 mesh_normal=NORMAL;
	vec2 p=water_xz;
	float flow=field_time*.69;
	float ridge=sin(p.y*15.6+p.x*3.6+1.36*sin(dot(p,vec2(1.8,2.4)))-flow);
	float chop=sin(dot(p,vec2(-7.1,4.9))+.94*sin(p.y*2.3+flow*.5)+flow*.38);
	float swell=sin(dot(p,vec2(1.73,2.10))+sin(p.x*.57-p.y*.35)-flow*.44);
	float fleck=smoothstep(.75,1.0,ridge)*smoothstep(.20,.93,chop)*(.45+.55*swell*swell);
	vec3 gravel=texture(stream_bed,p*.60+vec2(ridge,chop)*.008).rgb;
	vec3 river=mix(gravel*vec3(.75,.82,.78)+vec3(.044,.059,.051),vec3(.073,.100,.093),depth*.79);
	vec3 sea=mix(vec3(.13,.26,.23),vec3(.038,.100,.122),depth)*(.92+.08*swell);
	ALBEDO=mix(river,sea,sea_mix)+vec3(.081,.077,.068)*fleck;
	NORMAL=normalize(NORMAL+vec3(.092*chop+.033*swell,.055*ridge,0.0));
	ROUGHNESS=mix(.24,.44,1.0-depth);
	SPECULAR=.72;
	if(western_stream){
		vec2 shoal_uv=(p-vec2(-5.0,-13.0))/vec2(15.0,29.0);
		vec3 bank=texture(shoal,shoal_uv).rgb;
		// Water moves down the surveyed chute toward negative Z. The long
		// eddies are distorted by wakes, while fine ripples fade with distance.
		vec2 advected=p+vec2(.025*sin(p.y*.90),field_time*.42);
		vec3 ripples=texture(ripple_texture,advected*vec2(.51,1.08)).rgb;
		float broad=sin(dot(advected,vec2(2.4,7.85))+1.4*sin(p.x*3.8-p.y*.71)+3.3*ripples.g);
		float fine=sin(dot(advected,vec2(-8.8,32.0))+3.1*broad);
		float reach=length(CAMERA_POSITION_WORLD.xz-p);
		float close_detail=1.0-smoothstep(5.5,28.0,reach);
		vec2 bend=vec2(.0019*broad+.0015*fine*close_detail,.0025*broad+.0011*(ripples.g-.5))*(1.0+.43*bank.b);
		vec3 ripple_normal=vec3(.027*broad+.018*(ripples.r-.50),0.0,.024*broad+.020*fine*close_detail);
		NORMAL=normalize(mesh_normal+mat3(VIEW_MATRIX)*ripple_normal);
		vec3 stones=texture(stream_bed,p*.94+bend*4.1).rgb*vec3(.53,.53,.47);
		vec3 channel=mix(stones,vec3(.108,.144,.127),depth*.75);
		float fresnel=pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),3.1);
		vec3 reflected=mix(vec3(.322,.304,.278),vec3(.49,.507,.518),fresnel);
		if(reflect_bridge && distance(mirror_eye,CAMERA_POSITION_WORLD)<.02) {
			vec3 sky_bank=texture(bridge_mirror,clamp(vec2(SCREEN_UV.x,1.0-SCREEN_UV.y)+bend,vec2(.002),vec2(.998))).rgb;
			reflected=mix(reflected,sky_bank,1.0-smoothstep(.03,.43,abs(level-reflection_level)));
		}
		vec3 water_color=mix(channel,reflected,.15+.60*fresnel);
		water_color*=1.0-.33*bank.r;
		float crest=smoothstep(.35,.83,ripples.g+.096*fine+.14*broad);
		float wake=bank.g*(.32+.40*crest)+bank.b*.065*crest;
		float broken_water=smoothstep(.15,.63,slope)*smoothstep(.52,.82,ripples.b+.12*broad);
		float lace=clamp(wake+broken_water*.29,0.0,.66);
		water_color=mix(water_color,vec3(.74,.74,.68),lace);
		float glimmer=smoothstep(.66,.95,ripples.g+.14*fine)*close_detail*(.20+.80*fresnel);
		water_color+=vec3(.067,.064,.057)*glimmer;
		float open_reach=smoothstep(1.8,6.3,p.y);
		vec3 surface=mix(water_color,vec3(.62,.64,.65),.20*fresnel*open_reach);
		ALBEDO=channel*.28;
		EMISSION=surface*.79;
		ROUGHNESS=.25+.22*lace;
		SPECULAR=.54;
	}
}
