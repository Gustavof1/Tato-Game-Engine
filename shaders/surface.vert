#version 330 core

layout(location = 0) in vec3 position;
layout(location = 1) in vec3 normal;
layout(location = 2) in vec2 uv;
layout(location = 3) in ivec4 joints;
layout(location = 4) in vec4 weights;

#ifdef GL_ES
uniform highp sampler2D uPalette;
#else
uniform samplerBuffer uPalette;
#endif
uniform mat4 uMeshNode;
uniform vec4 uUVRect;
uniform mat4 uWorldTransform;
uniform mat4 uViewProj;
uniform bool uOverlay;
out vec3 worldNormal;
out vec3 worldPosition;
out vec2 imageUV;

mat4 bone(int index)
{
#ifdef GL_ES
    return mat4(texelFetch(uPalette, ivec2(0, index), 0), texelFetch(uPalette, ivec2(1, index), 0),
                texelFetch(uPalette, ivec2(2, index), 0), texelFetch(uPalette, ivec2(3, index), 0));
#else
    int i = index * 4;
    return mat4(texelFetch(uPalette, i), texelFetch(uPalette, i + 1),
                texelFetch(uPalette, i + 2), texelFetch(uPalette, i + 3));
#endif
}

void main()
{
    // A weighted skin matrix already contains the mesh-to-model transform.
    // Multiplying by the mesh node again would double-transform the skin.
    mat4 local = uMeshNode;
    if (weights.x > 0.0)
        local = weights.x * bone(joints.x) + weights.y * bone(joints.y)
              + weights.z * bone(joints.z) + weights.w * bone(joints.w);
    mat4 world = uWorldTransform * local;
    worldPosition = (world * vec4(position, 1.0)).xyz;
    gl_Position = uViewProj * vec4(worldPosition, 1.0);
    imageUV = uUVRect.xy + uv * uUVRect.zw;
    if (uOverlay)
    {
        // Overlay order comes from the scene. Ignore world-space depth.
        gl_Position.z = 0.0;
        worldNormal = vec3(0.0, 0.0, 1.0);
    }
    else
    {
        // Inverse transpose preserves lighting under nonuniform scaling.
        mat3 basis = mat3(world);
        worldNormal = determinant(basis) != 0.0 ? transpose(inverse(basis)) * normal : normal;
    }
}
