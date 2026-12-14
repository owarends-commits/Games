shader_type spatial;
render_mode cull_back;
// Canvas for the backpack. The mesh's vertex colour carries wear baked in by BackpackMesh:
// rgb = tint (dirt darkens and browns it), a = how caked the dirt is (1 = clean, 0 = caked mud).
// Caked areas lose most of the weave's bump and go fully matte.
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform sampler2D ntex : hint_normal, filter_nearest_mipmap, repeat_enable;
uniform float uv_scale = 3.0;
uniform float normal_strength = 0.8;

void fragment() {
	vec2 uv = UV * uv_scale;
	float caked = 1.0 - COLOR.a;
	ALBEDO = albedo.rgb * texture(tex, uv).rgb * COLOR.rgb;
	NORMAL_MAP = texture(ntex, uv).rgb;
	NORMAL_MAP_DEPTH = normal_strength * (1.0 - 0.75 * caked);
	ROUGHNESS = mix(0.93, 1.0, caked);
	SPECULAR = mix(0.4, 0.15, caked);
}
