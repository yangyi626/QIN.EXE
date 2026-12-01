shader_type spatial;
uniform sampler2D humus : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D stones : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D loam_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D forest_floor : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform bool clip_submerged = false;
uniform vec4 triage_plot;
varying vec3 world;
void vertex(){world=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;}
void fragment(){
	if (clip_submerged && world.y < -.297) { discard; }
	vec2 p=world.xz;
	float patch = sin(p.x*1.76+p.y*0.42)*0.17 + cos(p.y*1.53-p.x*0.48)*0.12;
	float dry = smoothstep(-0.33,0.12,world.y+patch);
	vec3 rock = texture(stones,p*.79).rgb;
	vec3 soil = texture(humus,p*.62).rgb;
	vec3 detail = texture(humus,p*.88 + vec2(1.8,-4.2)).rgb;
	ALBEDO = mix(rock * vec3(.82,.88,.83), mix(soil,detail,.30)*vec3(.94,.95,.86),dry);
	float growth=smoothstep(-.31,.18,patch+.20*sin(p.x*.52+p.y*.43));
	ALBEDO=mix(ALBEDO,texture(moss,p*.56+vec2(.1,.35)).rgb*vec3(.9,1.06,.92),growth*dry*.68);
	float outer=smoothstep(8.0,18.0,max(abs(p.x)*.86,abs(p.y)*.70));
	vec2 transverse = vec2(-p.y*.34+p.x*.94,p.x*.34+p.y*.94);
	vec3 understory = mix(texture(forest_floor,p*.29+vec2(.17,.41)).rgb,
			texture(forest_floor,transverse*.19+vec2(.34,.14)).rgb,.49);
	float woodland = outer*smoothstep(-.12,.52,world.y);
	ALBEDO=mix(ALBEDO,mix(soil,understory,.68)*vec3(.68,.76,.67),woodland*.87);
	float splash = smoothstep(-.29,-.11,world.y + .018*sin(p.y*4.7+p.x*.82));
	ALBEDO *= mix(vec3(.51,.57,.54),vec3(1.),splash);
	float silt = (1.0-splash) * smoothstep(.14,.59,dot(soil,vec3(.26,.55,.19)));
	ALBEDO = mix(ALBEDO,soil*vec3(.43,.45,.37),.38*silt);
	ROUGHNESS = mix(.61,.90,dry*splash);
	SPECULAR = mix(.19,.34,dry*splash);
	float tread = smoothstep(.12,.92,COLOR.a);
	vec3 packed = mix(soil,texture(humus,p*2.45).rgb,.38)*vec3(.66,.62,.54);
	ALBEDO = mix(ALBEDO,packed,tread);
	float hollow = smoothstep(.62,.88,.5+.30*sin(p.x*10.2+p.y*8.8)+.20*cos(p.x*16.9-p.y*8.1));
	ROUGHNESS = mix(ROUGHNESS,mix(.76,.23,hollow),tread);
	ALBEDO = mix(ALBEDO,ALBEDO*.82,hollow*tread);
	vec2 offset=(p-triage_plot.xy)/triage_plot.w;
	float angle=triage_plot.z;
	vec2 local=vec2(offset.x*cos(angle)-offset.y*sin(angle),offset.x*sin(angle)+offset.y*cos(angle));
	float bare=smoothstep(-2.45,-1.82,local.x)*(1.0-smoothstep(1.81,2.39,local.x));
	bare*=smoothstep(-1.96,-1.50,local.y)*(1.0-smoothstep(2.51,3.49,local.y));
	float damp=smoothstep(.17,.91,hollow+.21*sin(local.x*4.4-local.y*.66));
	vec3 mud=mix(soil,detail,.38)*mix(vec3(.88,.78,.66),vec3(.54,.49,.44),damp);
	ALBEDO=mix(ALBEDO,mud,bare);
	ROUGHNESS=mix(ROUGHNESS,mix(.70,.34,damp),bare);
	NORMAL_MAP = texture(loam_normal,p*.83).rgb;
	NORMAL_MAP_DEPTH = mix(.45,.19,max(tread,.74*bare));
}
