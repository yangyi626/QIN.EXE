shader_type spatial;
render_mode shadows_disabled;

uniform sampler2D surveyed_face : source_color, repeat_disable, filter_linear_mipmap_anisotropic;

void fragment() {
	ALBEDO = texture(surveyed_face, UV).rgb;
	ROUGHNESS = 0.98;
	SPECULAR = 0.08;
}

// The surveys include overcast illumination. Keep broad relief legible as the
// camp changes from sun to moon without doubling its painted rock shadows.
void light() {
	if (LIGHT_IS_DIRECTIONAL) {
		float incidence = max(dot(NORMAL, LIGHT), 0.0);
		DIFFUSE_LIGHT += LIGHT_COLOR * (.28 + .28 * incidence) / PI;
	}
}
