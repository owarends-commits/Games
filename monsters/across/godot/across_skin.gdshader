// ACROSS skin with a pants slot.
// The body's baked skin (albedo + normal) is always drawn. If pants_on, a pants texture made in the body's UV
// layout (see monsters/across/pants/) is laid over it: its colour is the cloth, its alpha is where the cloth
// covers the skin. One body, any number of pants textures, nothing to clip through.
shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_disabled;

uniform sampler2D skin_albedo : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D skin_normal : hint_normal, filter_linear_mipmap, repeat_disable;
uniform vec4 skin_tint : source_color = vec4(1.0);
uniform float skin_roughness : hint_range(0.0, 1.0) = 0.85;

uniform bool pants_on = false;
uniform sampler2D pants_texture : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 pants_tint : source_color = vec4(1.0);
uniform float pants_roughness : hint_range(0.0, 1.0) = 0.95;
// how much of the skin's relief (veins, ribs) still shows through the cloth
uniform float pants_relief : hint_range(0.0, 1.0) = 0.25;

void fragment() {
	vec3 col = texture(skin_albedo, UV).rgb * skin_tint.rgb;
	vec3 nrm = texture(skin_normal, UV).rgb;
	float rough = skin_roughness;
	if (pants_on) {
		vec4 p = texture(pants_texture, UV);
		col = mix(col, p.rgb * pants_tint.rgb, p.a);
		nrm = mix(nrm, mix(vec3(0.5, 0.5, 1.0), nrm, pants_relief), p.a);
		rough = mix(rough, pants_roughness, p.a);
	}
	ALBEDO = col;
	NORMAL_MAP = nrm;
	ROUGHNESS = rough;
}
