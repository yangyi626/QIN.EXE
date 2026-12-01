shader_type sky;
uniform sampler2D storm : source_color, repeat_enable, filter_linear_mipmap;
uniform float brightness=1.;
void sky(){
	vec3 ray=normalize(EYEDIR);
	float longitude=atan(ray.x,-ray.z)/6.2831853;
	vec2 uv=vec2(1.-abs(fract(longitude*2.+.12)*2.-1.),clamp(.448-.64*asin(ray.y),.012,.48));
	vec3 cloud=texture(storm,uv).rgb;
	COLOR=(cloud*vec3(.59,.67,.74)+vec3(.013,.020,.024))*brightness;
}
