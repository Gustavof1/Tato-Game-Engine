#version 330 core

in vec3 worldNormal;
in vec2 imageUV;
uniform vec4 uTint;
uniform sampler2D uImage;
uniform bool uTextured;
uniform bool uOverlay;
out vec4 fragment;

void main()
{
    vec4 color = uTint;
    if (uTextured) color *= texture(uImage, imageUV);
    // Fully transparent texels must leave the depth buffer untouched.
    if (color.a <= 0.001) discard;
    if (!uOverlay)
    {
        vec3 light = normalize(vec3(-0.45, 0.80, -0.55));
        float diffuse = max(dot(normalize(worldNormal), light), 0.0);
        color.rgb *= 0.38 + 0.62 * diffuse;
    }
    fragment = color;
}
