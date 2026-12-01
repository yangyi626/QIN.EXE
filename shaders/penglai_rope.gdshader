shader_type spatial;
uniform vec3 socket_offset = vec3(0.);
void vertex(){
	VERTEX += socket_offset * (1. - UV.y);
}
void fragment(){
	float ply = .5 + .5 * cos(TAU * (3. * UV.x + 34. * UV.y));
	ALBEDO = mix(vec3(.16,.105,.057), vec3(.47,.36,.23), ply);
	ROUGHNESS = .94;
}
