shader_type spatial;

uniform sampler2D stone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 tint : source_color = vec4(.54,.52,.48,1.0);
varying vec3 place;
varying vec3 face;

void vertex() {
	place=VERTEX;
	face=NORMAL;
}
void fragment() {
	vec3 w=pow(abs(normalize(face)),vec3(3.0));
	w/=max(.001,dot(w,vec3(1.0)));
	vec3 base=texture(stone,place.zy*.67).rgb*w.x+
			  texture(stone,place.xz*.67).rgb*w.y+
			  texture(stone,place.xy*.67).rgb*w.z;
	float pits=texture(grain,place.zy*1.8).r*w.x+
			   texture(grain,place.xz*1.8).r*w.y+
			   texture(grain,place.xy*1.8).r*w.z;
	float foot=smoothstep(-.04,.42,place.y+.048*sin(place.x*2.9+place.z));
	ALBEDO=base*tint.rgb*(.82+.18*foot)*(.91+.26*pits);
	ROUGHNESS=.90;
	SPECULAR=.23;
}
