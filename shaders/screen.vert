#version 330 core

// One oversized triangle covers the viewport without an internal seam.
// Drawing three vertices with an empty VAO keeps screen passes independent
// of the mesh and skeletal vertex layouts.
out vec2 screenUV;

void main()
{
    screenUV = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
    gl_Position = vec4(screenUV * 2.0 - 1.0, 0.0, 1.0);
}
