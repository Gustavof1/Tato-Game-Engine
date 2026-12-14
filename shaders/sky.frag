#version 330 core

// Gradient sky inspired by Scratchapixel, "Simulating the Color of the Sky".
// The same direction drives the sun disk and lighting on scene geometry.
in vec2 screenUV;
uniform mat4 uInverseViewProjection;
uniform bool uOrthographic;
uniform vec3 uHorizon;
uniform vec3 uZenith;
uniform vec3 uSunDirection;
uniform vec3 uSunRadiance;
out vec4 fragment;

void main()
{
    // All orthographic rays are parallel. A screen-space gradient keeps a
    // backdrop visible without projecting a sun disk onto the entire screen.
    if (uOrthographic)
    {
        fragment = vec4(mix(uHorizon, uZenith, smoothstep(0.0, 1.0, screenUV.y)), 1.0);
        return;
    }

    // Unproject points at the near plane and mid-clip depth. This avoids
    // dividing by a near-zero w when the camera has a very large far plane.
    vec2 ndc = screenUV * 2.0 - 1.0;
    vec4 start = uInverseViewProjection * vec4(ndc, -1.0, 1.0);
    vec4 next = uInverseViewProjection * vec4(ndc, 0.0, 1.0);
    vec3 ray = normalize(next.xyz / next.w - start.xyz / start.w);
    vec3 sky = mix(uHorizon, uZenith, sqrt(clamp(ray.y, 0.0, 1.0)));
    float alignment = max(dot(ray, uSunDirection), 0.0);
    float disk = smoothstep(0.99975, 0.99992, alignment);
    float halo = 0.25 * pow(alignment, 96.0);
    fragment = vec4(sky + (disk + halo) * uSunRadiance, 1.0);
}
