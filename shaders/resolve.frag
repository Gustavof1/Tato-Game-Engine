#version 330 core

// Resolve the world before sprites, text and developer UI so those elements
// keep the authored colors and pixel edges at every exposure.
in vec2 screenUV;
uniform sampler2D uScene;
uniform float uExposure;
uniform float uInverseGamma;
uniform float uVignette;
uniform bool uToneMapping;
uniform bool uFxaa;
out vec4 fragment;

vec3 displayColor(vec2 uv)
{
    vec3 hdr = max(textureLod(uScene, uv, 0.0).rgb, vec3(0.0)) * uExposure;
    vec3 value = uToneMapping ? vec3(1.0) - exp(-hdr) : min(hdr, vec3(1.0));
    return uInverseGamma == 1.0 ? value : pow(value, vec3(uInverseGamma));
}

float luma(vec3 rgb)
{
    return dot(rgb, vec3(0.299, 0.587, 0.114));
}

// Adapted from the original renderer's directional filter.
// Algorithm reference: Timothy Lottes, NVIDIA, "FXAA" (2011).
// https://developer.download.nvidia.com/assets/gamedev/files/sdk/11/FXAA_WhitePaper.pdf
vec3 filterEdges(vec3 center)
{
    // Measure visible contrast after the display transform. Using HDR luma
    // here could trigger the filter even inside an already white highlight.
    vec2 pixel = 1.0 / vec2(textureSize(uScene, 0));
    float nw = luma(displayColor(screenUV + vec2(-1.0, -1.0) * pixel));
    float ne = luma(displayColor(screenUV + vec2( 1.0, -1.0) * pixel));
    float sw = luma(displayColor(screenUV + vec2(-1.0,  1.0) * pixel));
    float se = luma(displayColor(screenUV + vec2( 1.0,  1.0) * pixel));
    float low = min(luma(center), min(min(nw, ne), min(sw, se)));
    float high = max(luma(center), max(max(nw, ne), max(sw, se)));
    if (high - low < max(0.0312, high * 0.125)) return center;

    // Follow the local edge with a bounded sample footprint. Reject the wide
    // sample if it brings in brightness beyond the neighborhood's range.
    vec2 direction = vec2(-((nw + ne) - (sw + se)), (nw + sw) - (ne + se));
    float reduction = max((nw + ne + sw + se) / 32.0, 1.0 / 128.0);
    direction /= min(abs(direction.x), abs(direction.y)) + reduction;
    direction = clamp(direction, vec2(-8.0), vec2(8.0)) * pixel;
    vec3 narrow = 0.5 * (displayColor(screenUV - direction / 6.0) +
                         displayColor(screenUV + direction / 6.0));
    vec3 wide = narrow * 0.5 + 0.25 * (displayColor(screenUV - direction * 0.5) +
                                      displayColor(screenUV + direction * 0.5));
    float brightness = luma(wide);
    return brightness < low || brightness > high ? narrow : wide;
}

void main()
{
    vec3 color = displayColor(screenUV);
    if (uFxaa) color = filterEdges(color);
    vec2 p = screenUV * 2.0 - 1.0;
    float edge = smoothstep(0.18, 1.85, dot(p, p));
    fragment = vec4(color * (1.0 - uVignette * edge), 1.0);
}
