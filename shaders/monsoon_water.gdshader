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
	float ripple = sin(dot(p, vec2(3.1, 18.2)) + 1.24 * sin(p.x * 3.3 + p.y * 4.5) - t * 1.8);
	float crossflow = sin(dot(p, vec2(-6.6, 11.6)) + 1.8 * sin(p.y * 2.5 + t * 0.4) - t * 1.1);
	float long_wave = sin(dot(p, vec2(0.87, 3.15)) + sin(p.y * 0.92) - t * 0.39);
	vec4 bank_wake = hull_current(p,berth,skiff_scale,t);
	vec4 upper_wake = hull_current(p,upstream_berth,upstream_scale,t);
	vec4 wake = bank_wake + upper_wake;
	vec2 waviness = vec2(0.0018 * (crossflow + long_wave), 0.0028 * ripple + 0.0036 * long_wave);
	vec3 view_wave = mat3(VIEW_MATRIX)*vec3(wake.x,0.0,wake.y);
	waviness += view_wave.xy*.0020;
	float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	vec3 reflection = vec3(0.32, 0.40, 0.39);
	if (reflect_bank) {
		reflection = texture(mirror, clamp(vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y) + waviness, vec2(0.002), vec2(0.998))).rgb;
	}
	float depth = smoothstep(0.0, 0.91, COLOR.r);
	vec3 gravel = texture(bed, p * 0.70 + waviness * 3.1).rgb;
	vec3 water = mix(gravel * vec3(0.59, 0.64, 0.54), vec3(0.185, 0.237, 0.198), depth);
	float glint = smoothstep(0.82, 1.0, ripple) * smoothstep(0.43, 1.0, crossflow) * (0.65 + 0.35 * long_wave);
	ALBEDO = mix(water, reflection, (0.17 + grazing * 0.64) * mix(.61,1.0,depth)) + vec3(0.065,0.072,0.067) * glint;
	ALBEDO *= 1.0-.22*wake.w;
	ALBEDO += vec3(.070,.077,.072)*wake.z;
}
