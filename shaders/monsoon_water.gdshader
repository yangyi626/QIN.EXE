shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D mirror : filter_linear, repeat_disable;
uniform sampler2D bed : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform bool reflect_bank = false;
uniform float field_time = 0.0;
uniform vec4 berth; // Skiff centre (xz), longitudinal unit vector (xz).
uniform vec4 upstream_berth;
uniform float upstream_scale = 1.12;
uniform float skiff_scale = .70;
varying vec2 ground;
void vertex() {
	ground = VERTEX.xz;
}
vec4 hull_current(vec2 p, vec4 pose, float size_m, float t) {
	// The anchored hull breaks the river current where the actual bilge meets water.
	vec2 axis = pose.zw;
	vec2 rel = p - pose.xy;
	float along = dot(rel, axis) / size_m;
	vec2 lateral = vec2(axis.y,-axis.x);
	float side = sign(dot(rel,lateral));
	float across = abs(dot(rel,lateral)) / size_m;
	if (abs(along) >= 1.34 || across >= .35+.16/size_m) { return vec4(0.0); }
	float form = pow(max(0.0, cos(clamp(along / 1.43,-1.0,1.0)*1.5707963)),.70);
	float keel = -.152 + .245 * pow(1.0-form,2.0);
	float sheer = .243 + .145 * pow(1.0-form,1.4);
	float wet_fraction = clamp(-keel / (sheer-keel),0.0,1.0);
	float half_width = .006 + form*(.025+.318*pow(sin(wet_fraction*1.5707963),.79));
	float gap = (across-half_width)*size_m;
	float contact = (1.0-smoothstep(.0,.16,abs(gap))) * (1.0-smoothstep(1.07,1.34,abs(along)));
	float hull_wave = sin(gap*95.0 + along*3.7 + sin(along*5.6) - t*1.36);
	float meniscus = (1.0-smoothstep(.004,.030,abs(gap)))*contact;
	return vec4(lateral*side*contact*hull_wave,contact*smoothstep(.51,.99,hull_wave),meniscus);
}
void fragment() {
	vec2 p = ground;
	float t = field_time;
	vec2 flow = p - vec2(.06,.29) * t;
	float eddy = sin(p.x * 1.15 + p.y * .64 + .22 * sin(t*.76));
	float ripple = sin(dot(flow,vec2(3.1,18.2)) + 1.48*sin(p.x*3.3+p.y*4.5) + 1.57*eddy);
	float crossflow = sin(dot(flow,vec2(-6.6,11.6)) + 1.8*sin(p.y*2.5+t*.4));
	float long_wave = sin(dot(flow,vec2(.87,3.15)) + sin(p.y*.92) + .55*eddy);
	vec4 bank_wake = hull_current(p,berth,skiff_scale,t);
	vec4 upper_wake = hull_current(p,upstream_berth,upstream_scale,t);
	vec4 wake = bank_wake + upper_wake;
	vec2 waviness = vec2(.0014 * (crossflow + long_wave),.00235 * ripple + .0029 * long_wave);
	vec3 view_wave = mat3(VIEW_MATRIX)*vec3(wake.x,0.0,wake.y);
	waviness += view_wave.xy*.0020;
	float grazing = pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),2.65);
	vec3 reflection = vec3(.40,.49,.47);
	if (reflect_bank) {
		reflection = texture(mirror, clamp(vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + waviness, vec2(0.002), vec2(0.998))).rgb;
	}
	float depth = smoothstep(0.0, 0.91, COLOR.r);
	vec3 gravel = texture(bed,p*.89+waviness*4.2).rgb;
	vec3 water = mix(gravel*vec3(.66,.73,.61)+vec3(.018,.027,.022),vec3(.162,.237,.205),depth);
	float glint = smoothstep(.74,.99,ripple) * smoothstep(.51,.99,crossflow+.29*eddy);
	float patch = smoothstep(-.32,.89,eddy + .30*long_wave);
	vec3 broken_sky=vec3(.087,.109,.105)*glint*patch*(.33+.67*grazing);
	ALBEDO = mix(water,reflection,(.23+.58*grazing)*mix(.50,1.0,depth)) + broken_sky;
	ALBEDO *= 1.0-.22*wake.w;
	ALBEDO += vec3(.070,.077,.072)*wake.z;
}
