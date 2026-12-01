shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D ice_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D deep_ice : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform float snow_cap=0.;
varying vec3 world_normal;
varying vec3 p;

void vertex(){
	world_normal=normalize(MODEL_NORMAL_MATRIX*NORMAL);
	p=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
}

void fragment(){
	vec3 n=normalize(world_normal);
	vec3 weights=pow(abs(n),vec3(3.));
	weights/=max(.001,weights.x+weights.y+weights.z);
	vec3 grains=texture(ice_albedo,p.yz*.74).rgb*weights.x+texture(ice_albedo,p.xz*.74).rgb*weights.y+texture(ice_albedo,p.xy*.74).rgb*weights.z;
	float grain=dot(grains,vec3(.21,.65,.14));
	vec3 strata=texture(deep_ice,(p.yz+vec2(.23,.17*p.y))*.61).rgb*weights.x+texture(deep_ice,p.xz*.61).rgb*weights.y+texture(deep_ice,p.xy*.61).rgb*weights.z;
	float light=dot(n,normalize(vec3(-.38,.80,.46)));
	float sky=clamp(n.y*.38+.54,0.,1.);
	float crust=max(snow_cap,smoothstep(.54,1.0,n.y+.34*(grain-.50)));
	float diffuse=.52+.22*sky+.22*smoothstep(-.65,.92,light);
	// Transmitted light lifts the thin lips. The sheltered cuts retain the deeper
	// blue and entrained air of the fracture texture.
	vec3 body=mix(strata,grains,.40+.40*sky);
	vec3 interior=mix(body,vec3(dot(body,vec3(.21,.65,.14))),.33);
	vec3 surface=mix(interior,vec3(.81,.85,.87)*(.70+.31*grain),crust*.74);
	float recess=mix(.79,1.,smoothstep(-.15,1.5,p.y));
	float axis=.13-.33*(p.z-1.64);
	float passage=1.-.48*smoothstep(1.52,3.7,p.z)*(1.-smoothstep(6.2,10.2,p.z))*(1.-smoothstep(1.7,3.0,abs(p.x-axis)));
	ALBEDO=(surface*diffuse+.045*sky)*COLOR.r*recess*passage;
}
