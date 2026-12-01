uniform float water_datum=-.15;
uniform float field_time=0.0;
uniform vec4 swell_a=vec4(.86,1.22,1.31,.024);
uniform vec4 swell_b=vec4(1.64,-.52,.94,.014);

float harbor_surface(vec2 p) {
	return water_datum+swell_a.w*sin(dot(p,swell_a.xy)-field_time*swell_a.z)
		+swell_b.w*sin(dot(p,swell_b.xy)-field_time*swell_b.z);
}
