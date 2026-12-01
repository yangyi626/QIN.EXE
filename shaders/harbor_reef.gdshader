shader_type spatial;
render_mode cull_disabled;
#include "res://shaders/harbor_tide.gdshaderinc"
uniform sampler2D survey : source_color,repeat_disable,filter_linear_mipmap_anisotropic;
uniform sampler2D basalt_normal : hint_normal,repeat_enable,filter_linear_mipmap_anisotropic;
uniform sampler2D basalt : source_color,repeat_enable,filter_linear_mipmap_anisotropic;
varying vec3 ledge;
varying vec3 outward;
void vertex(){
	ledge=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
	outward=normalize(MODEL_NORMAL_MATRIX*NORMAL);
}
void fragment(){
	vec3 n=normalize(outward);
	vec3 w=pow(abs(n),vec3(4.0));
	w/=max(dot(w,vec3(1.0)),.001);
	vec3 p=ledge*.9;
	vec2 top=mat2(vec2(.9,-.435),vec2(.435,.9))*p.xz;
	vec3 stone=texture(basalt,p.zy).rgb*w.x+texture(basalt,top).rgb*w.y+texture(basalt,p.xy).rgb*w.z;
	vec3 ray=ledge-vec3(16.48,1.11,1.18);
	float depth=-ray.x*.99958-ray.y*.028996;
	vec2 uv=vec2(.5-.632*ray.z/max(.01,depth),.5-1.123*(ray.y*.99958-ray.x*.028996)/max(.01,depth));
	float frame=step(.01,depth)*smoothstep(.001,.03,uv.x)*(1.-smoothstep(.966,.999,uv.x))*smoothstep(.32,.48,uv.y)*(1.-smoothstep(.97,1.,uv.y));
	vec3 original=texture(survey,clamp(uv,.001,.999)).rgb;
	float recorded=frame*smoothstep(.08,.5,dot(n,normalize(-ray)))*(1.-smoothstep(1.2,5.7,distance(CAMERA_POSITION_WORLD,vec3(16.48,1.11,1.18))));
	float tide=harbor_surface(ledge.xz);
	float cool=1.-smoothstep(.015,.26,ledge.y-tide+.027*sin(8.1*ledge.z+3.*ledge.x));
	float wet=1.-smoothstep(.018,.10,ledge.y-tide);
	vec3 dry=mix(stone*vec3(.81,.82,.81)*COLOR.rgb,original*.89,recorded*.88);
	ALBEDO=dry*mix(vec3(1.),vec3(.51,.57,.53),cool);
	vec3 slope=texture(basalt_normal,top).xyz*2.-1.;
	vec3 normal_detail=normalize(n+(vec3(slope.x,0.,slope.y)-n*dot(n,vec3(slope.x,0.,slope.y)))*(.25-.14*recorded));
	NORMAL=normalize(mat3(VIEW_MATRIX)*normal_detail);
	ROUGHNESS=mix(.85,.36,wet);
	SPECULAR=mix(.24,.55,wet);
}
