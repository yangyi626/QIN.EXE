shader_type spatial;
uniform sampler2D paving : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D paving_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D sand : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 site;
void vertex() {
	site = VERTEX;
	TANGENT = normalize(vec3(0.,0.,1.) - NORMAL * NORMAL.z);
	BINORMAL = normalize(cross(TANGENT,NORMAL));
}
void fragment() {
	vec2 uv=site.zx * vec2(.36,.37);
	vec3 stone=texture(paving,uv).rgb;
	vec3 grit=texture(sand,site.xz*.43).rgb;
	float city=(1.-smoothstep(4.6,6.2,site.z))*(1.-smoothstep(5.,8.,-site.z));
	city*=1.-smoothstep(10.,13.,abs(site.x));
	float sand_drift=.075+.14*smoothstep(.30,.53,texture(sand,site.xz*.08).g);
	ALBEDO=mix(grit,stone,city*(1.-sand_drift));
	NORMAL_MAP=mix(vec3(.5,.5,1.),texture(paving_normal,uv).rgb,city);
	NORMAL_MAP_DEPTH=.48;
	ROUGHNESS=.91;
}
