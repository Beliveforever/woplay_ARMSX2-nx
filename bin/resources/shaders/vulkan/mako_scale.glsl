#version 460 core
/* SPDX-License-Identifier: GPL-3.0-or-later */
/*
 * Open MAKO Spatial Scaler compute shader for ARMSX2-nx (Vulkan).
 * Ported from MAKO's engine/mako-render/src/shaders/spatial_scaling.comp
 * (GPL-3.0-or-later): 9-tap folded sharpened cubic kernel with contrast-aware
 * anti-ringing and bounded local sharpening, extended with explicit source-rect
 * crop coordinates for PS2 display framing.
 */

layout(local_size_x = 8, local_size_y = 8, local_size_z = 1) in;

layout(set = 0, binding = 0) uniform sampler2D imgSrc;
layout(set = 0, binding = 1, rgba8) uniform writeonly image2D imgDst;

layout(push_constant) uniform PushConstants {
    ivec2 srcOffset;
    ivec2 srcSize;
    ivec2 dstSize;
    float sharpness;
    float pad0;
} pc;

float makoCubicWeight(float x, float b, float c) {
    float ax = abs(x);
    float ax2 = ax * ax;
    float ax3 = ax2 * ax;
    if (ax < 1.0) {
        return ((12.0 - 9.0 * b - 6.0 * c) * ax3 +
                (-18.0 + 12.0 * b + 6.0 * c) * ax2 +
                (6.0 - 2.0 * b)) / 6.0;
    }
    if (ax < 2.0) {
        return ((-b - 6.0 * c) * ax3 +
                (6.0 * b + 30.0 * c) * ax2 +
                (-12.0 * b - 48.0 * c) * ax +
                (8.0 * b + 24.0 * c)) / 6.0;
    }
    return 0.0;
}

vec4 makoCubicWeights(float frac, float b, float c) {
    vec4 weights = vec4(
        makoCubicWeight(1.0 + frac, b, c),
        makoCubicWeight(frac, b, c),
        makoCubicWeight(1.0 - frac, b, c),
        makoCubicWeight(2.0 - frac, b, c));
    return weights / max(dot(weights, vec4(1.0)), 1e-6);
}

vec4 makoClampOutput(vec4 color) {
    return clamp(color, vec4(0.0), vec4(1.0));
}

void main() {
    ivec2 dstCoord = ivec2(gl_GlobalInvocationID.xy);
    if (dstCoord.x >= pc.dstSize.x || dstCoord.y >= pc.dstSize.y)
        return;

    vec2 texSize = vec2(textureSize(imgSrc, 0));
    vec2 srcMin = vec2(pc.srcOffset);
    vec2 srcMax = vec2(pc.srcOffset + pc.srcSize - ivec2(1));
    vec2 uvMin = (srcMin + vec2(0.5)) / texSize;
    vec2 uvMax = (srcMax + vec2(0.5)) / texSize;

    vec2 dstSizeF = max(vec2(pc.dstSize), vec2(1.0));
    vec2 srcSizeF = max(vec2(pc.srcSize), vec2(1.0));
    vec2 srcPos = srcMin + ((vec2(dstCoord) + vec2(0.5)) * (srcSizeF / dstSizeF)) - vec2(0.5);
    vec2 base = floor(srcPos);
    vec2 frac = clamp(srcPos - base, vec2(0.0), vec2(1.0));

    float sharpness = clamp(pc.sharpness, 0.0, 1.0);
    float b = mix(0.30, 0.08, sharpness);
    float c = mix(0.45, 0.72, sharpness);
    vec4 wx = makoCubicWeights(frac.x, b, c);
    vec4 wy = makoCubicWeights(frac.y, b, c);

    // Fold the 4x4 cubic footprint into 9 bilinear samples (3x3).
    float xWeight[3];
    float xCoord[3];
    xWeight[0] = wx.x;
    xCoord[0] = base.x - 1.0;
    float xCenterWeight = wx.y + wx.z;
    xWeight[1] = xCenterWeight;
    xCoord[1] = base.x + (abs(xCenterWeight) > 1e-6 ? (wx.z / xCenterWeight) : 0.5);
    xWeight[2] = wx.w;
    xCoord[2] = base.x + 2.0;

    float yWeight[3];
    float yCoord[3];
    yWeight[0] = wy.x;
    yCoord[0] = base.y - 1.0;
    float yCenterWeight = wy.y + wy.z;
    yWeight[1] = yCenterWeight;
    yCoord[1] = base.y + (abs(yCenterWeight) > 1e-6 ? (wy.z / yCenterWeight) : 0.5);
    yWeight[2] = wy.w;
    yCoord[2] = base.y + 2.0;

    vec4 cubic = vec4(0.0);
    for (int j = 0; j < 3; ++j) {
        vec4 row = vec4(0.0);
        for (int i = 0; i < 3; ++i) {
            vec2 uv = clamp((vec2(xCoord[i], yCoord[j]) + vec2(0.5)) / texSize, uvMin, uvMax);
            row += textureLod(imgSrc, uv, 0.0) * xWeight[i];
        }
        cubic += row * yWeight[j];
    }

    // Center 2x2 texels for contrast-aware anti-ringing and bounded local sharpening.
    ivec2 c00 = clamp(ivec2(base), pc.srcOffset, pc.srcOffset + pc.srcSize - ivec2(1));
    ivec2 c10 = clamp(ivec2(base) + ivec2(1, 0), pc.srcOffset, pc.srcOffset + pc.srcSize - ivec2(1));
    ivec2 c01 = clamp(ivec2(base) + ivec2(0, 1), pc.srcOffset, pc.srcOffset + pc.srcSize - ivec2(1));
    ivec2 c11 = clamp(ivec2(base) + ivec2(1, 1), pc.srcOffset, pc.srcOffset + pc.srcSize - ivec2(1));

    vec4 s00 = texelFetch(imgSrc, c00, 0);
    vec4 s10 = texelFetch(imgSrc, c10, 0);
    vec4 s01 = texelFetch(imgSrc, c01, 0);
    vec4 s11 = texelFetch(imgSrc, c11, 0);

    vec4 localMin = min(min(s00, s10), min(s01, s11));
    vec4 localMax = max(max(s00, s10), max(s01, s11));
    vec4 bilinear = mix(mix(s00, s10, frac.x), mix(s01, s11, frac.x), frac.y);

    vec4 clampedCubic = clamp(cubic, localMin, localMax);
    vec4 contrast = max(localMax - localMin, vec4(0.0));
    vec4 overshootAllowance = contrast * mix(0.04, 0.14, sharpness);
    vec4 antiRinged = clamp(cubic, localMin - overshootAllowance, localMax + overshootAllowance);
    vec4 result = mix(clampedCubic, antiRinged, 0.65);

    float detailStrength = mix(0.06, 0.24, sharpness);
    vec4 detail = result - bilinear;
    vec4 detailLimit = contrast * mix(0.10, 0.28, sharpness) + vec4(0.01);
    result += clamp(detail * detailStrength, -detailLimit, detailLimit);

    imageStore(imgDst, dstCoord, makoClampOutput(result));
}
