// The items screen's glass: faint scanlines, a soft vignette and a little moving grain, over everything under it.
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform float scan = 0.10;
uniform float vignette = 0.55;
uniform float grain = 0.035;
uniform float lines = 360.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	float sl = 0.5 + 0.5 * sin(SCREEN_UV.y * lines * 3.14159);
	c *= 1.0 - scan * sl;
	vec2 q = SCREEN_UV - 0.5;
	c *= 1.0 - vignette * dot(q, q) * 1.6;
	c += (hash(floor(SCREEN_UV * vec2(480.0, 360.0)) + floor(TIME * 24.0)) - 0.5) * grain;
	COLOR = vec4(c, 1.0);
}
