shader_type spatial;
render_mode unshaded, cull_disabled;
// Heartbeat trace for the plate on the backpack: a sweeping line whose speed and colour follow her condition.

uniform vec4 trace_color : source_color = vec4(0.88, 0.65, 0.23, 1.0);
uniform float beat_seconds = 1.6;

float wave(float x) {
	float p = fract(x * 3.0);
	float y = 0.0;
	y += smoothstep(0.30, 0.34, p) * (1.0 - smoothstep(0.34, 0.38, p)) * 0.55;
	y -= smoothstep(0.38, 0.42, p) * (1.0 - smoothstep(0.42, 0.46, p)) * 0.35;
	return 0.5 + y;
}

void fragment() {
	float x = UV.x;
	float head = fract(TIME / beat_seconds);
	float d = abs((1.0 - UV.y) - wave(x));
	float line = 1.0 - smoothstep(0.02, 0.06, d);
	float behind = fract(head - x);
	float fade = 1.0 - smoothstep(0.0, 0.85, behind);
	vec3 col = trace_color.rgb * line * fade + trace_color.rgb * 0.08 * fade;
	ALBEDO = col;
}
