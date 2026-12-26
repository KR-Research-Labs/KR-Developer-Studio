#pragma once
#include "gl_loader.hpp"
#include "glb_loader.hpp"
#include "math3d.hpp"
#include <string>
#include <vector>
#include <fstream>
#include <iostream>
#include <cstdint>
#include <cstring>

namespace kr3d {

struct RenderSettings {
    float lightIntensity = 1.15f;
    float emissiveBoost = 1.85f;
    bool wireframe = false;
    bool showGridFloor = true;
    bool vsync = true;
};

class Renderer3D {
public:
    bool init(std::string& err) {
        static const char* kVertSrc = R"GLSL(
#version 330 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aUV;
layout(location = 3) in vec3 aColor;
layout(location = 4) in ivec4 aJoints;
layout(location = 5) in vec4 aWeights;

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProj;
uniform int uUseSkinning;
uniform mat4 uBones[96];

out vec3 vWorldPos;
out vec3 vNormal;
out vec2 vUV;
out vec3 vVertColor;

void main() {
    vec4 localPos = vec4(aPos, 1.0);
    vec3 localNorm = aNormal;

    if (uUseSkinning == 1) {
        float wsum = aWeights.x + aWeights.y + aWeights.z + aWeights.w;
        if (wsum > 0.001) {
            mat4 skinMat =
                uBones[clamp(aJoints.x, 0, 95)] * aWeights.x +
                uBones[clamp(aJoints.y, 0, 95)] * aWeights.y +
                uBones[clamp(aJoints.z, 0, 95)] * aWeights.z +
                uBones[clamp(aJoints.w, 0, 95)] * aWeights.w;
            localPos = skinMat * localPos;
            localNorm = mat3(skinMat) * localNorm;
        }
    }

    vec4 worldPos = uModel * localPos;
    vWorldPos = worldPos.xyz;
    vNormal = normalize(mat3(uModel) * localNorm);
    vUV = aUV;
    vVertColor = aColor;
    gl_Position = uProj * uView * worldPos;
}
)GLSL";

        static const char* kFragSrc = R"GLSL(
#version 330 core
in vec3 vWorldPos;
in vec3 vNormal;
in vec2 vUV;
in vec3 vVertColor;

out vec4 FragColor;

uniform vec3 uCamPos;
uniform vec4 uBaseColor;
uniform float uMetallic;
uniform float uRoughness;
uniform vec3 uEmissive;
uniform int uIsEmissiveCyan;
uniform float uLightIntensity;
uniform float uEmissiveBoost;
uniform float uTime;

vec3 fresnelSchlick(float cosTheta, vec3 F0) {
    return F0 + (1.0 - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}

void main() {
    vec3 N = normalize(vNormal);
    if (!gl_FrontFacing) N = -N;
    vec3 V = normalize(uCamPos - vWorldPos);

    vec3 albedo = uBaseColor.rgb * vVertColor;
    float metallic = clamp(uMetallic, 0.0, 1.0);
    float roughness = clamp(uRoughness, 0.08, 1.0);

    // Subtle procedural metallic panel micro-detail
    float gridX = abs(fract(vWorldPos.x * 2.0 + 0.5) - 0.5);
    float gridZ = abs(fract(vWorldPos.z * 2.0 + 0.5) - 0.5);
    float panelDetail = smoothstep(0.01, 0.04, min(gridX, gridZ));
    albedo *= mix(0.92, 1.0, panelDetail);

    vec3 F0 = mix(vec3(0.04), albedo, metallic);

    // Key directional light (warm-white studio overhead)
    vec3 Lkey = normalize(vec3(0.52, 0.85, 0.45));
    vec3 Hkey = normalize(V + Lkey);
    float NdotLkey = max(dot(N, Lkey), 0.0);
    float specPow = mix(96.0, 10.0, roughness * roughness);
    float specKey = pow(max(dot(N, Hkey), 0.0), specPow) * mix(0.25, 1.15, metallic);
    vec3 keyCol = vec3(1.0, 0.98, 0.95) * (1.25 * uLightIntensity);
    vec3 diffKey = (albedo * (1.0 - metallic * 0.72)) * NdotLkey * keyCol;
    vec3 Fkey = fresnelSchlick(max(dot(Hkey, V), 0.0), F0);
    vec3 directKey = diffKey + Fkey * specKey * keyCol;

    // Overhead Lab Point Light 1 (cool white center)
    vec3 p1Pos = vec3(0.0, 4.6, 0.0);
    vec3 p1Vec = p1Pos - vWorldPos;
    float p1Dist = max(length(p1Vec), 0.25);
    vec3 L1 = p1Vec / p1Dist;
    float p1Att = 1.0 / (1.0 + 0.08 * p1Dist + 0.025 * p1Dist * p1Dist);
    float NdotL1 = max(dot(N, L1), 0.0);
    vec3 H1 = normalize(V + L1);
    float spec1 = pow(max(dot(N, H1), 0.0), specPow * 0.8);
    vec3 light1 = (albedo * (1.0 - metallic * 0.65) + F0 * spec1) * NdotL1 * vec3(0.75, 0.92, 1.0) * (1.55 * uLightIntensity * p1Att);

    // Subtle Cyan Rim Light (front-back silhouette separation)
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0);
    vec3 rimCol = vec3(0.08, 0.78, 1.0) * rim * (0.42 + 0.35 * metallic) * uLightIntensity;

    // Cool hemisphere ambient
    float hemi = N.y * 0.5 + 0.5;
    vec3 ambientCol = mix(vec3(0.07, 0.10, 0.15), vec3(0.22, 0.28, 0.36), hemi);
    vec3 ambient = albedo * ambientCol * (0.85 * uLightIntensity);

    // Emissive glow (pulsing softly for cyan cores/visors/rings)
    vec3 emissive = uEmissive;
    if (uIsEmissiveCyan == 1) {
        float pulse = 0.92 + 0.14 * sin(uTime * 3.1);
        vec3 cyanBoost = max(emissive, vec3(0.05, 0.86, 1.0));
        emissive = cyanBoost * (uEmissiveBoost * pulse);
    } else {
        emissive *= 1.25;
    }

    vec3 color = ambient + directKey + light1 + rimCol + emissive;

    // Atmospheric futuristic lab fog
    float dist = length(uCamPos - vWorldPos);
    float fogFactor = clamp((dist - 10.0) / 18.0, 0.0, 0.62);
    vec3 fogColor = vec3(0.035, 0.055, 0.085);
    color = mix(color, fogColor, fogFactor);

    // Soft ACES-ish tone mapping + gamma
    color = color / (color + vec3(1.0));
    color = pow(clamp(color, 0.0, 1.0), vec3(1.0 / 2.2));

    FragColor = vec4(color, 1.0);
}
)GLSL";

        static const char* kDiscVert = R"GLSL(
#version 330 core
layout(location = 0) in vec2 aPos;
uniform mat4 uViewProj;
uniform vec3 uCenter;
uniform float uRadius;
out vec2 vLocal;
void main() {
    vLocal = aPos;
    vec3 wp = uCenter + vec3(aPos.x * uRadius, 0.008, aPos.y * uRadius);
    gl_Position = uViewProj * vec4(wp, 1.0);
}
)GLSL";

        static const char* kDiscFrag = R"GLSL(
#version 330 core
in vec2 vLocal;
out vec4 FragColor;
uniform float uTime;
void main() {
    float r = length(vLocal);
    if (r > 1.0) discard;
    float shadow = smoothstep(0.95, 0.15, r) * 0.52;
    float ring = smoothstep(0.035, 0.0, abs(r - 0.88)) * (0.45 + 0.18 * sin(uTime * 2.5));
    vec3 col = mix(vec3(0.0, 0.02, 0.04), vec3(0.0, 0.90, 1.0), ring * 1.4);
    float alpha = max(shadow, ring * 0.85);
    FragColor = vec4(col, alpha);
}
)GLSL";

        if (!buildProgram(kVertSrc, kFragSrc, shaderProg_, err)) return false;
        if (!buildProgram(kDiscVert, kDiscFrag, discProg_, err)) return false;

        locModel_ = g_gl.GetUniformLocation(shaderProg_, "uModel");
        locView_ = g_gl.GetUniformLocation(shaderProg_, "uView");
        locProj_ = g_gl.GetUniformLocation(shaderProg_, "uProj");
        locUseSkin_ = g_gl.GetUniformLocation(shaderProg_, "uUseSkinning");
        locBones_ = g_gl.GetUniformLocation(shaderProg_, "uBones[0]");
        locCamPos_ = g_gl.GetUniformLocation(shaderProg_, "uCamPos");
        locBaseColor_ = g_gl.GetUniformLocation(shaderProg_, "uBaseColor");
        locMetallic_ = g_gl.GetUniformLocation(shaderProg_, "uMetallic");
        locRoughness_ = g_gl.GetUniformLocation(shaderProg_, "uRoughness");
        locEmissive_ = g_gl.GetUniformLocation(shaderProg_, "uEmissive");
        locIsEmissiveCyan_ = g_gl.GetUniformLocation(shaderProg_, "uIsEmissiveCyan");
        locLightIntensity_ = g_gl.GetUniformLocation(shaderProg_, "uLightIntensity");
        locEmissiveBoost_ = g_gl.GetUniformLocation(shaderProg_, "uEmissiveBoost");
        locTime_ = g_gl.GetUniformLocation(shaderProg_, "uTime");

        locDiscVP_ = g_gl.GetUniformLocation(discProg_, "uViewProj");
        locDiscCenter_ = g_gl.GetUniformLocation(discProg_, "uCenter");
        locDiscRadius_ = g_gl.GetUniformLocation(discProg_, "uRadius");
        locDiscTime_ = g_gl.GetUniformLocation(discProg_, "uTime");

        // Create shadow disc quad
        float quad[] = { -1.f, -1.f,  1.f, -1.f,  1.f, 1.f,  -1.f, -1.f,  1.f, 1.f,  -1.f, 1.f };
        g_gl.GenVertexArrays(1, &discVao_);
        g_gl.GenBuffers(1, &discVbo_);
        g_gl.BindVertexArray(discVao_);
        g_gl.BindBuffer(GL_ARRAY_BUFFER, discVbo_);
        g_gl.BufferData(GL_ARRAY_BUFFER, sizeof(quad), quad, GL_STATIC_DRAW);
        g_gl.EnableVertexAttribArray(0);
        g_gl.VertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 2 * sizeof(float), nullptr);
        g_gl.BindVertexArray(0);

        return true;
    }

    void uploadModel(GlbModel& model) {
        for (auto& prim : model.primitives) {
            if (prim.vertices.empty() || prim.indices.empty()) continue;
            g_gl.GenVertexArrays(1, &prim.vao);
            g_gl.GenBuffers(1, &prim.vbo);
            g_gl.GenBuffers(1, &prim.ebo);

            g_gl.BindVertexArray(prim.vao);
            g_gl.BindBuffer(GL_ARRAY_BUFFER, prim.vbo);
            g_gl.BufferData(GL_ARRAY_BUFFER, prim.vertices.size() * sizeof(Vertex), prim.vertices.data(), GL_STATIC_DRAW);

            g_gl.BindBuffer(GL_ELEMENT_ARRAY_BUFFER, prim.ebo);
            g_gl.BufferData(GL_ELEMENT_ARRAY_BUFFER, prim.indices.size() * sizeof(uint32_t), prim.indices.data(), GL_STATIC_DRAW);

            const GLsizei stride = sizeof(Vertex);
            // 0: pos
            g_gl.EnableVertexAttribArray(0);
            g_gl.VertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<const void*>(offsetof(Vertex, px)));
            // 1: normal
            g_gl.EnableVertexAttribArray(1);
            g_gl.VertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<const void*>(offsetof(Vertex, nx)));
            // 2: uv
            g_gl.EnableVertexAttribArray(2);
            g_gl.VertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<const void*>(offsetof(Vertex, u)));
            // 3: color
            g_gl.EnableVertexAttribArray(3);
            g_gl.VertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<const void*>(offsetof(Vertex, cr)));
            // 4: joints (ivec4)
            g_gl.EnableVertexAttribArray(4);
            g_gl.VertexAttribIPointer(4, 4, GL_UNSIGNED_SHORT, stride, reinterpret_cast<const void*>(offsetof(Vertex, j0)));
            // 5: weights (vec4)
            g_gl.EnableVertexAttribArray(5);
            g_gl.VertexAttribPointer(5, 4, GL_FLOAT, GL_FALSE, stride, reinterpret_cast<const void*>(offsetof(Vertex, w0)));

            g_gl.BindVertexArray(0);
        }
    }

    void destroyModel(GlbModel& model) {
        for (auto& prim : model.primitives) {
            if (prim.ebo) { g_gl.DeleteBuffers(1, &prim.ebo); prim.ebo = 0; }
            if (prim.vbo) { g_gl.DeleteBuffers(1, &prim.vbo); prim.vbo = 0; }
            if (prim.vao) { g_gl.DeleteVertexArrays(1, &prim.vao); prim.vao = 0; }
        }
    }

    void beginFrame(int width, int height, const RenderSettings& settings) {
        glViewport(0, 0, width, height);
        glDisable(GL_SCISSOR_TEST);
        glDisable(GL_STENCIL_TEST);
        glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
        glEnable(GL_DEPTH_TEST);
        glDepthMask(GL_TRUE);
        glDisable(GL_CULL_FACE);
        glClearColor(0.032f, 0.050f, 0.080f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glPolygonMode(GL_FRONT_AND_BACK, settings.wireframe ? GL_LINE : GL_FILL);
    }

    void drawModel(const GlbModel& model, const Mat4& worldTransform, const Mat4& view, const Mat4& proj,
                   const Vec3& camPos, const RenderSettings& settings, float timeSec) {
        if (!model.loaded) return;
        g_gl.UseProgram(shaderProg_);
        g_gl.UniformMatrix4fv(locView_, 1, GL_FALSE, view.data());
        g_gl.UniformMatrix4fv(locProj_, 1, GL_FALSE, proj.data());
        g_gl.Uniform3f(locCamPos_, camPos.x, camPos.y, camPos.z);
        g_gl.Uniform1f(locLightIntensity_, settings.lightIntensity);
        g_gl.Uniform1f(locEmissiveBoost_, settings.emissiveBoost);
        g_gl.Uniform1f(locTime_, timeSec);

        // Upload skin bone matrices once per model if skinned
        if (model.hasSkin() && !model.boneMatrices.empty()) {
            size_t count = std::min(model.boneMatrices.size(), static_cast<size_t>(MAX_BONES));
            g_gl.UniformMatrix4fv(locBones_, static_cast<GLsizei>(count), GL_FALSE, model.boneMatrices[0].data());
        }

        for (const auto& prim : model.primitives) {
            if (!prim.vao || prim.indices.empty()) continue;

            Mat4 modelMat = worldTransform;
            if (!prim.hasSkinWeights) {
                if (prim.nodeIndex >= 0 && prim.nodeIndex < static_cast<int>(model.globalMatrices.size())) {
                    modelMat = worldTransform * model.globalMatrices[prim.nodeIndex];
                } else {
                    modelMat = worldTransform * prim.nodeWorldBind;
                }
            }
            g_gl.UniformMatrix4fv(locModel_, 1, GL_FALSE, modelMat.data());
            g_gl.Uniform1i(locUseSkin_, prim.hasSkinWeights ? 1 : 0);

            Material mat;
            if (prim.materialIndex >= 0 && prim.materialIndex < static_cast<int>(model.materials.size())) {
                mat = model.materials[prim.materialIndex];
            }
            // Blender glTF exporter falls back to white (1,1,1) when procedural Noise/Checker ColorRamp
            // feeds Base Color directly. Restore the authentic KR-NEXUS / Research Lab dark PBR palette.
            if (!mat.isEmissiveCyan) {
                std::string mlow = mat.name;
                std::transform(mlow.begin(), mlow.end(), mlow.begin(), [](unsigned char c){ return static_cast<char>(std::tolower(c)); });
                float lum = 0.299f * mat.baseColor.x + 0.587f * mat.baseColor.y + 0.114f * mat.baseColor.z;
                if (lum > 0.65f) {
                    if (mlow.find("titanium") != std::string::npos) {
                        mat.baseColor = Vec4(0.11f, 0.14f, 0.19f, 1.0f); mat.metallic = 0.90f; mat.roughness = 0.28f;
                    } else if (mlow.find("gunmetal") != std::string::npos) {
                        mat.baseColor = Vec4(0.24f, 0.28f, 0.34f, 1.0f); mat.metallic = 0.85f; mat.roughness = 0.36f;
                    } else if (mlow.find("carbon") != std::string::npos || mlow.find("joint") != std::string::npos) {
                        mat.baseColor = Vec4(0.06f, 0.07f, 0.09f, 1.0f); mat.metallic = 0.35f; mat.roughness = 0.62f;
                    } else if (mlow.find("floor") != std::string::npos || mlow.find("slate") != std::string::npos) {
                        mat.baseColor = Vec4(0.13f, 0.16f, 0.21f, 1.0f); mat.metallic = 0.62f; mat.roughness = 0.44f;
                    } else if (mlow.find("lab_dark") != std::string::npos || mlow.find("dark") != std::string::npos) {
                        mat.baseColor = Vec4(0.09f, 0.12f, 0.16f, 1.0f); mat.metallic = 0.78f; mat.roughness = 0.42f;
                    }
                }
            }
            g_gl.Uniform4f(locBaseColor_, mat.baseColor.x, mat.baseColor.y, mat.baseColor.z, mat.baseColor.w);
            g_gl.Uniform1f(locMetallic_, mat.metallic);
            g_gl.Uniform1f(locRoughness_, mat.roughness);
            g_gl.Uniform3f(locEmissive_, mat.emissive.x, mat.emissive.y, mat.emissive.z);
            g_gl.Uniform1i(locIsEmissiveCyan_, mat.isEmissiveCyan ? 1 : 0);

            g_gl.BindVertexArray(prim.vao);
            glDrawElements(GL_TRIANGLES, static_cast<GLsizei>(prim.indices.size()), GL_UNSIGNED_INT, nullptr);
        }
        g_gl.BindVertexArray(0);
    }

    void drawShadowDisc(const Vec3& center, float radius, const Mat4& viewProj, float timeSec) {
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glDepthMask(GL_FALSE);

        g_gl.UseProgram(discProg_);
        g_gl.UniformMatrix4fv(locDiscVP_, 1, GL_FALSE, viewProj.data());
        g_gl.Uniform3f(locDiscCenter_, center.x, center.y, center.z);
        g_gl.Uniform1f(locDiscRadius_, radius);
        g_gl.Uniform1f(locDiscTime_, timeSec);

        g_gl.BindVertexArray(discVao_);
        glDrawArrays(GL_TRIANGLES, 0, 6);
        g_gl.BindVertexArray(0);

        glDepthMask(GL_TRUE);
        glDisable(GL_BLEND);
    }

    void shutdown() {
        if (discVbo_) { g_gl.DeleteBuffers(1, &discVbo_); discVbo_ = 0; }
        if (discVao_) { g_gl.DeleteVertexArrays(1, &discVao_); discVao_ = 0; }
        if (discProg_) { g_gl.DeleteProgram(discProg_); discProg_ = 0; }
        if (shaderProg_) { g_gl.DeleteProgram(shaderProg_); shaderProg_ = 0; }
    }

    static bool saveScreenshotBmp(const std::string& path, int width, int height) {
        if (width <= 0 || height <= 0) return false;
        std::vector<uint8_t> pixels(width * height * 3);
        glPixelStorei(GL_PACK_ALIGNMENT, 1);
        glReadPixels(0, 0, width, height, GL_RGB, GL_UNSIGNED_BYTE, pixels.data());

        uint32_t rowStride = (width * 3 + 3) & ~3u;
        uint32_t imgSize = rowStride * height;
        uint32_t fileSize = 54 + imgSize;

        std::ofstream ofs(path, std::ios::binary);
        if (!ofs) return false;

        uint8_t hdr[54] = {};
        hdr[0] = 'B'; hdr[1] = 'M';
        std::memcpy(hdr + 2, &fileSize, 4);
        uint32_t dataOff = 54;
        std::memcpy(hdr + 10, &dataOff, 4);
        uint32_t dibSize = 40;
        std::memcpy(hdr + 14, &dibSize, 4);
        int32_t w = width, h = height;
        std::memcpy(hdr + 18, &w, 4);
        std::memcpy(hdr + 22, &h, 4);
        uint16_t planes = 1, bpp = 24;
        std::memcpy(hdr + 26, &planes, 2);
        std::memcpy(hdr + 28, &bpp, 2);
        std::memcpy(hdr + 34, &imgSize, 4);
        ofs.write(reinterpret_cast<const char*>(hdr), 54);

        std::vector<uint8_t> row(rowStride, 0);
        for (int y = 0; y < height; ++y) {
            for (int x = 0; x < width; ++x) {
                size_t si = (static_cast<size_t>(y) * width + x) * 3;
                row[x * 3 + 0] = pixels[si + 2]; // B
                row[x * 3 + 1] = pixels[si + 1]; // G
                row[x * 3 + 2] = pixels[si + 0]; // R
            }
            ofs.write(reinterpret_cast<const char*>(row.data()), rowStride);
        }
        return true;
    }

private:
    bool buildProgram(const char* vsrc, const char* fsrc, GLuint& outProg, std::string& err) {
        GLuint vs = compileShader(GL_VERTEX_SHADER, vsrc, err);
        if (!vs) return false;
        GLuint fs = compileShader(GL_FRAGMENT_SHADER, fsrc, err);
        if (!fs) { g_gl.DeleteShader(vs); return false; }

        outProg = g_gl.CreateProgram();
        g_gl.AttachShader(outProg, vs);
        g_gl.AttachShader(outProg, fs);
        g_gl.LinkProgram(outProg);

        GLint linked = 0;
        g_gl.GetProgramiv(outProg, GL_LINK_STATUS, &linked);
        if (!linked) {
            char log[1024] = {};
            g_gl.GetProgramInfoLog(outProg, sizeof(log) - 1, nullptr, log);
            err = std::string("Shader link error: ") + log;
            g_gl.DeleteProgram(outProg);
            outProg = 0;
        }
        g_gl.DeleteShader(vs);
        g_gl.DeleteShader(fs);
        return outProg != 0;
    }

    GLuint compileShader(GLenum type, const char* src, std::string& err) {
        GLuint sh = g_gl.CreateShader(type);
        g_gl.ShaderSource(sh, 1, &src, nullptr);
        g_gl.CompileShader(sh);
        GLint ok = 0;
        g_gl.GetShaderiv(sh, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char log[1024] = {};
            g_gl.GetShaderInfoLog(sh, sizeof(log) - 1, nullptr, log);
            err = std::string("Shader compile error: ") + log;
            g_gl.DeleteShader(sh);
            return 0;
        }
        return sh;
    }

    GLuint shaderProg_ = 0;
    GLint locModel_ = -1, locView_ = -1, locProj_ = -1;
    GLint locUseSkin_ = -1, locBones_ = -1, locCamPos_ = -1;
    GLint locBaseColor_ = -1, locMetallic_ = -1, locRoughness_ = -1;
    GLint locEmissive_ = -1, locIsEmissiveCyan_ = -1;
    GLint locLightIntensity_ = -1, locEmissiveBoost_ = -1, locTime_ = -1;

    GLuint discProg_ = 0, discVao_ = 0, discVbo_ = 0;
    GLint locDiscVP_ = -1, locDiscCenter_ = -1, locDiscRadius_ = -1, locDiscTime_ = -1;
};

} // namespace kr3d
