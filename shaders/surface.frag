#version 330 core

in vec3 worldNormal;
in vec3 worldPosition;
in vec2 imageUV;
uniform vec4 uTint;
uniform sampler2D uImage;
uniform bool uTextured;
uniform bool uNearest;
uniform int uShading; // 0 smooth, 1 flat, 2 cel, 3 unlit
uniform bool uOverlay;
uniform bool uShadowPass;
uniform bool uShadows;
uniform sampler2DShadow uShadowMap;
uniform mat4 uLightMatrix;
uniform vec3 uEye;
uniform vec3 uSunDirection;
uniform vec3 uSunRadiance;
uniform vec3 uAmbient;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform int uLightCount;
// Keep this array length in sync with Environment::MaxLights.
uniform vec4 uPointPositionRadius[8];
uniform vec4 uPointRadiance[8];
out vec4 fragment;

float sunlight()
{
    if (!uShadows) return 1.0;
    // The sun uses an orthographic projection, so homogeneous w is one.
    vec3 uvz = (uLightMatrix * vec4(worldPosition, 1.0)).xyz * 0.5 + 0.5;
    if (any(lessThan(uvz, vec3(0.0))) || any(greaterThan(uvz, vec3(1.0)))) return 1.0;
    return texture(uShadowMap, uvz);
}

vec3 lighting(vec3 normal)
{
    vec3 light = uAmbient + uSunRadiance * max(dot(normal, uSunDirection), 0.0) * sunlight();
    for (int i = 0; i < uLightCount; ++i)
    {
        vec3 delta = uPointPositionRadius[i].xyz - worldPosition;
        float radius = uPointPositionRadius[i].w;
        float distanceSquared = dot(delta, delta);
        // The finite falloff reaches zero with zero slope, so crossing the
        // radius leaves no hard boundary. Skip distant lamps before sqrt.
        if (distanceSquared >= radius * radius) continue;
        vec3 direction = delta * inversesqrt(max(distanceSquared, 1e-10));
        float weight = 1.0 - distanceSquared / (radius * radius);
        light += uPointRadiance[i].rgb * max(dot(normal, direction), 0.0) * weight * weight;
    }
    return light;
}

void main()
{
    vec4 color = uTint;
    if (uTextured)
    {
        // Filtering belongs to each draw, not to the shared texture object.
        // Keep repeat wrapping for negative coordinates and imported meshes.
        if (uNearest)
        {
            ivec2 size = textureSize(uImage, 0);
            ivec2 pixel = min(ivec2(fract(imageUV) * vec2(size)), size - 1);
            color *= texelFetch(uImage, pixel, 0);
        }
        else color *= texture(uImage, imageUV);
    }
    // Evaluate derivatives before the alpha discard. Keep the orientation
    // of the original normal even on mirrored or double-sided geometry.
    vec3 face = vec3(0.0);
    if (uShading == 1) face = cross(dFdx(worldPosition), dFdy(worldPosition));
    // Fully transparent texels must leave the depth buffer untouched.
    if (color.a <= 0.001) discard;
    if (uShadowPass)
    {
        // Only depth is attached. Keep the same alpha cutout as the color pass.
        fragment = vec4(1.0);
        return;
    }
    if (!uOverlay)
    {
        if (uShading != 3)
        {
            vec3 n = worldNormal;
            if (uShading == 1 && dot(face, face) > 1e-16)
                n = dot(face, n) < 0.0 ? -face : face;
            vec3 light = lighting(n * inversesqrt(max(dot(n, n), 1e-16)));
            if (uShading == 2)
            {
                // Quantize brightness together so colored lights retain hue.
                float peak = max(max(light.r, light.g), light.b);
                light *= floor(peak * 4.0 + 0.5) / max(peak * 4.0, 1e-5);
            }
            color.rgb *= light;
        }
        if (uFogDensity > 0.0)
        {
            float visibility = exp(-uFogDensity * distance(worldPosition, uEye));
            color.rgb = mix(uFogColor, color.rgb, visibility);
        }
    }
    fragment = color;
}
