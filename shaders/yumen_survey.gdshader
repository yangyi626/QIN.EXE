shader_type spatial;
render_mode cull_disabled;
uniform sampler2D surface_color: source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D strata: source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D distance_stone : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform bool rugged=false;
uniform bool solid_stone=false;
uniform bool distant_range=false;
uniform bool hazy=false;
varying vec3 p;
varying vec3 n;
void vertex() {
	p=VERTEX;
	n=NORMAL;
}
void fragment() {
	vec3 color=texture(surface_color,UV).rgb;
	float fill=.82;
	if(rugged || solid_stone) {
		vec3 w=pow(abs(normalize(n)),vec3(3.0));
		w/=max(.0001,w.x+w.y+w.z);
		float bedding=p.y+.074*p.x-.032*p.z+.11*sin(p.z*.42);
		vec3 stone=texture(strata,vec2(p.z*.23,-bedding*.34)).rgb*w.x
			+texture(strata,p.xz*.23).rgb*w.y+texture(strata,vec2(p.x*.23,-bedding*.34)).rgb*w.z;
		vec3 source=normalize(vec3(-.8,2.58,20.15)-p);
		float incidence=smoothstep(.075,.50,abs(dot(source,normalize(n))));
		float direction_match=smoothstep(.51,.97,dot(source,normalize(CAMERA_POSITION_WORLD-p)));
		float weight=solid_stone ? 0.0 : (.28+.72*incidence)*mix(.31,1.0,direction_match);
		color=mix(stone*COLOR.rgb*vec3(1.03,.95,.87),color,weight);
		fill=mix(.30,.82,weight);
		if(hazy) {
			float haze=smoothstep(30.0,124.0,length(p.xz));
			float light=clamp(.51+.46*dot(normalize(n),normalize(vec3(-.82,.58,.33))),0.0,1.0);
			vec3 relief=texture(distance_stone,vec2(p.x*.061+p.z*.031,-p.y*.128+p.z*.022)).rgb;
			vec3 dusk=mix(vec3(.40,.335,.32),vec3(.73,.64,.595),light);
			color=mix(mix(dusk,relief,.34)*COLOR.rgb,vec3(.65,.58,.615),.28*haze);
			fill=.92;
		}
	}
	if (distant_range) {
		vec2 margin=min(UV,1.0-UV);
		float match_view=smoothstep(.66,.985,normalize(CAMERA_POSITION_WORLD-vec3(-.8,.9876,1.95)).z);
		float art=smoothstep(.0,.12,min(margin.x,margin.y))*match_view;
		float ridge=clamp(dot(normalize(n),normalize(vec3(-.78,.72,.36))),-.50,1.0);
		float grain=texture(strata,vec2(p.x*.14+p.z*.07,-p.y*.18)).r;
		vec2 cliff_uv=vec2(.057*p.x+.021*p.z,-.145*p.y+.022*p.z);
		vec3 bedding=texture(distance_stone,cliff_uv).rgb;
		vec3 hills=mix(vec3(.40,.325,.32),vec3(.76,.63,.56),clamp(.36+.54*ridge+.21*grain,0.0,1.0));
		hills=mix(hills,bedding*vec3(1.06,.99,1.01),.38)*mix(vec3(.60,.65,.71),vec3(1.0),COLOR.rgb);
		hills=mix(hills,vec3(.59,.505,.53),smoothstep(28.0,132.0,-p.z)*.41);
		color=mix(hills,color,art);
		fill=.87;
	}
	color*=rugged ? vec3(1.16,1.15,1.11) : vec3(1.10,1.11,1.10);
	ALBEDO=color*(1.0-fill);
	EMISSION=color*fill;
	SPECULAR=.04;
	ROUGHNESS=.96;
}
