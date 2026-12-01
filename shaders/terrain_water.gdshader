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
		float small=sin(dot(p,vec2(8.1,32.8))+.91*sin(p.x*13.2)-flow*2.5);
		float crossing=sin(dot(p,vec2(12.7,42.0))+.7*chop+flow*2.8);
		vec2 bend=vec2(.0032*chop+.0015*small,.0031*ridge+.0021*swell)*(1.0+.80*bank.b);
		vec3 stones=texture(stream_bed,p*.93+bend*3.2).rgb*vec3(.51,.52,.48);
		vec3 channel=mix(stones,vec3(.122,.160,.145),depth*.67);
		float grazing=pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),2.1);
		vec3 reflected=vec3(.43,.43,.42)+.13*swell;
		if(reflect_bridge && distance(mirror_eye,CAMERA_POSITION_WORLD)<.02) {
			vec3 sky_bank=texture(bridge_mirror,clamp(vec2(SCREEN_UV.x,1.0-SCREEN_UV.y)+bend,vec2(.002),vec2(.998))).rgb;
			reflected=mix(reflected,sky_bank,1.0-smoothstep(.05,.45,abs(level-reflection_level)));
		}
		vec3 distant=texture(ripple_texture,p*vec2(.80,1.47)+bend).rgb;
		float far_weight=smoothstep(9.0,25.0,length(CAMERA_POSITION_WORLD.xz-p));
		float glint=smoothstep(.82,1.0,ridge)*smoothstep(.35,.91,chop)*(.40+.60*small*small);
		vec3 water_color=mix(channel,reflected,.22+.50*grazing);
		water_color*=1.0-.31*bank.r;
		float lacing=bank.g*(.46+.29*small+.19*crossing);
		float churn=smoothstep(.12,.56,slope);
		lacing+=churn*.34*smoothstep(.45,.89,chop+ridge*.32)*smoothstep(-.1,.8,small);
		float riffle=texture(ripple_texture,p*vec2(.46,.91)+vec2(.0,flow*.032)+bend).g;
		float crest=smoothstep(.53,.73,riffle+.13*small)*(.35+.65*grazing);
		water_color=mix(water_color,distant,.26*far_weight)+vec3(.15,.15,.14)*glint+vec3(.11,.12,.11)*crest;
		water_color=mix(water_color,vec3(.79,.79,.72),clamp(lacing,0.0,.72));
		// The reflected canyon has already been lit. Light the submerged gravel
		// separately, with an overcast sky contribution in the open upper reach.
		float open_reach=smoothstep(1.8,6.3,p.y);
		float sky_fill=(.22+.18*far_weight)*grazing*open_reach;
		vec3 surface=mix(water_color,vec3(.71,.71,.68),sky_fill);
		ALBEDO=channel*.22;
		vec3 eye_ray=normalize(CAMERA_POSITION_WORLD-vec3(p.x,level,p.y));
		float valley_light=pow(max(dot(eye_ray,normalize(vec3(-.18,.13,1.0))),0.0),13.0);
		float broken_glare=.73+.18*chop+.09*small+.22*glint;
		float sky_path=open_reach*(1.0-.78*smoothstep(8.0,14.0,p.y));
		EMISSION=surface*.89+vec3(.24,.25,.245)*valley_light*broken_glare*sky_path;
		ROUGHNESS=.32;SPECULAR=.46;
	}
}
