shader_type spatial;
render_mode unshaded, cull_disabled;
uniform sampler2D wind_waves : repeat_enable,filter_linear_mipmap_anisotropic;
#include "res://shaders/harbor_tide.gdshaderinc"
uniform sampler2D seabed : repeat_disable,filter_linear;
uniform sampler2D shore_distance : repeat_disable,filter_linear;
uniform sampler2D foam_cells : repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D submerged : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D sea_study : source_color,repeat_disable,filter_linear_mipmap_anisotropic;
uniform sampler2D mirror : filter_linear,repeat_disable;
uniform bool reflect_shore=false;

// Signed metres to the exposed rock, interpolated between three surveyed tides.
float distance_to_shore(vec2 uv, float level) {
	vec3 bands=(texture(shore_distance,uv).rgb-.5)*2.56;
	float stage=clamp((level+.23)/.08,0.,2.);
	return mix(mix(bands.r,bands.g,min(stage,1.)),bands.b,max(stage-1.,0.));
}

varying vec3 pos;
void vertex(){
	VERTEX.y=harbor_surface(VERTEX.xz);
	pos=VERTEX;
}
void fragment(){
	vec2 p=pos.xz;float t=field_time;
	vec3 wind=texture(wind_waves,p*.097+vec2(-.013,.019)*t).rgb;
	vec3 chop=texture(wind_waves,vec2(p.y,-p.x)*.31+vec2(.022,-.014)*t).rgb;
	vec2 slope=(wind.rg-.5)*.62+(chop.rg-.5)*.24;
	vec3 normal=normalize(vec3(slope.x,1.,slope.y));
	vec3 sight=normalize(CAMERA_POSITION_WORLD-pos);
	float fresnel=pow(1.-clamp(dot(normal,sight),0.,1.),3.4);
	float shine=pow(max(0.,dot(normal,normalize(sight+normalize(vec3(-.43,.55,.72))))),86.);
	vec3 deep=mix(vec3(.022,.116,.133),vec3(.16,.31,.40),fresnel)+wind.b*.024;
	vec2 chart_extent=vec2(46.0,28.0);
	vec2 uv=(p+vec2(13.0,13.0))/chart_extent;
	float surveyed=step(0.,uv.x)*step(0.,uv.y)*step(uv.x,1.)*step(uv.y,1.);
	float floor_y=texture(seabed,clamp(uv,0.,1.)).r*1.60-.95;
	float column=pos.y-floor_y;
	float shallow=(1.-smoothstep(.03,.54,column))*surveyed;
	float shore=distance_to_shore(uv,pos.y);
	vec2 reach=vec2(.094)/chart_extent;
	vec2 gradient=vec2(distance_to_shore(uv+vec2(reach.x,0.),pos.y)-shore,
		distance_to_shore(uv+vec2(0.,reach.y),pos.y)-shore);
	vec2 seaward=gradient/max(length(gradient),.038);
	float phase=dot(p,vec2(.89,1.27))-t*1.31+.32*sin(p.y*2.25-p.x*.68);
	float surging=.5+.5*sin(phase);
	float retreat=.5+.5*sin(phase+1.57);
	float fringe=.13+.26*surging;
	float ribbon=1.-smoothstep(.025,.16,abs(shore-fringe));
	float swash=(1.-smoothstep(.04,.70,shore))*surveyed;
	vec2 film_uv=p*1.36-seaward*(.22*retreat+.027*sin(phase+p.y*3.))+slope*.055;
	vec3 film=texture(foam_cells,film_uv).rgb;
	float line=1.-smoothstep(.055,.32,film.r);
	float bubbles=1.-smoothstep(.04,.24,film.g);
	float flecks=smoothstep(.18,.65,film.b+.17*surging);
	float wash=swash*flecks*((.31+.51*line+.18*bubbles)*ribbon
		+(.08+.47*line+.12*bubbles)*(.32+.68*retreat));
	vec3 relative=pos-vec3(16.48,1.11,1.18);
	float depth=-relative.x*.99958-relative.y*.028996;
	vec2 ref=vec2(.5-.632*relative.z/max(.01,depth),(.5-1.123*(relative.y*.99958-relative.x*.028996)/max(.01,depth)-.4655)/.5345);
	ref+=slope*vec2(.012,.019)+vec2(sin(t*.96+p.x),cos(t*.72+p.y))*.0019;
	vec3 painted=texture(sea_study,clamp(ref,.003,.997)).rgb;
	float inside=smoothstep(-.01,.06,ref.x)*(1.-smoothstep(.96,1.04,ref.x))*smoothstep(-.008,.03,ref.y)*(1.-smoothstep(.94,1.04,ref.y))*step(.05,depth);
	vec3 ocean=mix(deep,painted,.65*inside);
	float range_to_eye=distance(CAMERA_POSITION_WORLD,vec3(16.48,1.11,1.18));
	ocean=mix(deep,ocean,(1.-smoothstep(3.,13.,range_to_eye))*(1.-.83*shallow));
	vec3 bottom=texture(submerged,clamp(SCREEN_UV+slope*.004*shallow,.002,.998)).rgb;
	float transmission=exp(-1.85*max(column,0.)/max(.22,sight.y))*(1.-.72*fresnel);
	ocean=mix(ocean,bottom*vec3(.80,.95,.77)+vec3(.012,.044,.030),shallow*transmission);
	if(reflect_shore){
		vec2 distort=slope*vec2(.037,.052)+.004*vec2(sin(p.x*3.+p.y*6.+t),sin(t*1.9+p.y*9.));
		vec3 reflected=texture(mirror,clamp(vec2(SCREEN_UV.x,1.-SCREEN_UV.y)+distort,.002,.998)).rgb;
		ocean=mix(ocean,reflected,.13+.43*fresnel);
	}
	ocean=mix(ocean,vec3(.48,.61,.67),smoothstep(27.,175.,distance(CAMERA_POSITION_WORLD,pos))*.48);
	float whitecap=smoothstep(.86,.965,wind.b*.75+chop.b*.25)*(.23+.77*line);
	// Offshore crests travel across the mouth, breaking into short patches in the wind.
	float front=p.x+.23*(p.y-9.4)+.48*sin(.33*p.y)+.21*sin(.73*p.y+.31*p.x);
	float crest_phase=fract(front*.328+t*.39+.075*(wind.b-.5));
	float crest_width=max(fwidth(front*.328),.008);
	float crest=smoothstep(.67,.89,crest_phase)*(1.-smoothstep(.94,1.01+crest_width,crest_phase));
	float open_water=smoothstep(21.4,27.2,p.x)*(1.-smoothstep(49.,71.,p.x))
		*smoothstep(-3.4,2.5,p.y)*(1.-smoothstep(19.,26.,p.y))*(1.-shallow);
	float spread=smoothstep(.13,.56,wind.b*.54+film.b*.20+.21*sin(p.y*2.13+p.x*.49)+.11);
	float breakers=open_water*crest*spread*(.44+.56*line);
	ocean*=1.-.13*open_water*spread*smoothstep(.29,.71,crest_phase)*(1.-crest);
	ALBEDO=mix(ocean,vec3(.76,.85,.84),clamp(wash*1.05+whitecap*.52+breakers,0.,.93))+vec3(.69,.68,.53)*shine;
}
