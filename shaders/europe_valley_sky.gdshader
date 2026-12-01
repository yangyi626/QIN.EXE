shader_type sky;
uniform sampler2D clouds : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D sky_360 : source_color, repeat_enable, filter_linear_mipmap;
void sky() {
	vec3 dir=normalize(EYEDIR);
	float half_angle=.6229;
	float az=atan(dir.x,-dir.z);
	float aa=abs(az);
	float beyond=max(0.,aa-half_angle)/(PI-half_angle)*2.5;
	float fold=abs(fract(beyond*.5)*2.-1.);
	float u=aa<=half_angle ? .5+.696*tan(az) : (az>=0. ? fold : 1.-fold);
	float pitch=.0817;
	float horizontal=max(.06,length(dir.xz)*cos(min(half_angle,aa)));
	float elev=atan(dir.y,horizontal)-pitch;
	float v=.5-1.238*tan(clamp(elev,-.75,.75));
	vec3 weather=texture(clouds,vec2(clamp(u,.003,.997),clamp(v,.002,.998))).rgb;
	vec3 dome=texture(sky_360,vec2(SKY_COORDS.x,clamp(SKY_COORDS.y*.71,.03,.37))).rgb;
	float frame=(1.-smoothstep(.49,.73,aa))*smoothstep(-.018,.09,v)*(1.-smoothstep(.27,.46,v));
	COLOR=mix(dome,weather,frame);
}
