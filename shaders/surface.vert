#version 330 core

layout(location = 0) in vec3 position;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec2 uv;

uniform mat4 uWorldTransform;
uniform mat4 uViewProj;
uniform bool uOverlay;
out vec3 worldNormal;
out vec2 imageUV;

void main()
{
    gl_Position = uViewProj * uWorldTransform * vec4(position, 1.0);
    imageUV = uv;
    if (uOverlay)
    {
        // Overlay order comes from the scene. Ignore world-space depth.
        gl_Position.z = 0.0;
        worldNormal = vec3(0.0, 0.0, 1.0);
    }
    else
    {
        // Inverse transpose preserves lighting under nonuniform scaling.
        mat3 basis = mat3(uWorldTransform);
        worldNormal = determinant(basis) != 0.0 ? transpose(inverse(basis)) * normal : normal;
    }
}
