#version 330 core

in vec3 worldNormal;
in vec3 worldPosition;
in vec2 imageUV;
uniform vec4 uTint;
uniform sampler2D uImage;
uniform bool uTextured;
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
    if (uTextured) color *= texture(uImage, imageUV);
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
        vec3 normal = worldNormal * inversesqrt(max(dot(worldNormal, worldNormal), 1e-10));
        color.rgb *= lighting(normal);
        if (uFogDensity > 0.0)
        {
            float visibility = exp(-uFogDensity * distance(worldPosition, uEye));
            color.rgb = mix(uFogColor, color.rgb, visibility);
        }
    }
    fragment = color;
}
