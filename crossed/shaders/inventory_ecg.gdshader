shader_type spatial;
render_mode unshaded, cull_disabled;
// Heartbeat trace for the plate on the backpack: a sweeping line whose speed and colour follow her condition.
// The trace is a polyline and each pixel is lit by its true distance to it, so the steep spikes stay one
// unbroken line instead of breaking into dots.

uniform vec4 trace_color : source_color = vec4(0.88, 0.65, 0.23, 1.0);
uniform float beat_seconds = 1.6;
uniform float aspect = 1.95;          // the plate's width over its height
uniform float thickness = 0.024;      // half the line's width, in plate heights

float seg(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a, ba = b - a;
	float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
	return length(pa - ba * h);
}

void fragment() {
	float beats = 3.0;                                   // beats across the plate
	float period = aspect / beats;                       // one beat's width, in plate heights
	vec2 p = vec2(fract(UV.x * beats) * period, 1.0 - UV.y);
	// one beat: flat, up-stroke, down past the line, back, flat
	vec2 k0 = vec2(0.00 * period, 0.5);
	vec2 k1 = vec2(0.30 * period, 0.5);
	vec2 k2 = vec2(0.35 * period, 0.88);
	vec2 k3 = vec2(0.41 * period, 0.2);
	vec2 k4 = vec2(0.47 * period, 0.5);
	vec2 k5 = vec2(1.00 * period, 0.5);
	float d = seg(p, k0, k1);
	d = min(d, seg(p, k1, k2));
	d = min(d, seg(p, k2, k3));
	d = min(d, seg(p, k3, k4));
	d = min(d, seg(p, k4, k5));
	float aa = max(fwidth(d), 0.004);
	float line = 1.0 - smoothstep(thickness - aa, thickness + aa, d);
	float head = fract(TIME / beat_seconds);
	float behind = fract(head - UV.x);
	float fade = 1.0 - smoothstep(0.0, 0.85, behind);
	ALBEDO = trace_color.rgb * line * fade + trace_color.rgb * 0.08 * fade;
}
