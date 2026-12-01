shader_type spatial;
uniform sampler2D earth_color : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D earth_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform sampler2D cliff_color : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D cliff_normal : hint_normal, repeat_enable, filter_linear_mipmap;
uniform vec3 soil_tint : source_color = vec3(0.78,0.64,0.48);
uniform float tint_strength : hint_range(0.0,1.0) = 0.30;
varying vec3 land;
varying vec3 ground_normal;
void vertex() {
	land = VERTEX; ground_normal = NORMAL;
	TANGENT = normalize(vec3(1.0,0.0,0.0) - NORMAL * NORMAL.x + vec3(0.00001,0.0,0.0));
	BINORMAL = normalize(cross(TANGENT,NORMAL));
}
void fragment() {
	vec2 uv = land.xz * 0.32 + vec2(land.y*0.14,-land.y*0.11);
	vec2 strata_uv = vec2(land.x*0.39+land.z*0.21,land.z*0.34-land.y*0.52);
	float rock = smoothstep(0.12,0.47,1.0-ground_normal.y) * 0.87;
	vec3 earth = texture(earth_color,uv).rgb;
	vec3 crag = texture(cliff_color,strata_uv).rgb;
	float grain = dot(earth,vec3(0.28,0.55,0.17));
	vec3 ground = mix(earth,soil_tint*(grain*1.42+0.07),tint_strength);
	vec3 local_tint = COLOR.rgb / max(0.15,dot(COLOR.rgb,vec3(0.28,0.55,0.17)));
	ALBEDO = mix(mix(ground,soil_tint*0.72,tint_strength*.44),crag,rock)*mix(vec3(1.0),local_tint,0.22);
	NORMAL_MAP = mix(texture(earth_normal,uv).rgb,texture(cliff_normal,strata_uv).rgb,rock);
	NORMAL_MAP_DEPTH = 0.26;
	ROUGHNESS = 0.91;
}
