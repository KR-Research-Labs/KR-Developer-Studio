#pragma once
#include "gl_loader.hpp"
#include "math3d.hpp"
#include <string>
#include <vector>
#include <cstdint>
#include <cstdio>
#include <cctype>
#include <algorithm>

namespace kr3d {

struct Rect2D {
    float x = 0, y = 0, w = 0, h = 0;
    bool contains(float px, float py) const {
        return px >= x && px <= (x + w) && py >= y && py <= (y + h);
    }
};

struct UiTelemetry {
    float fps = 0.0f;
    float frameMs = 0.0f;
    std::string cameraMode = "Third-Person";
    std::string activeAnim = "Idle";
    std::string perfTier = "OPTIMAL";
    size_t verts = 0;
    size_t tris = 0;
    size_t meshes = 0;
    size_t materials = 0;
    size_t bones = 0;
    float animDur = 0.0f;
    float fov = 50.0f;
    float camDist = 4.2f;
    float lightIntensity = 1.15f;
    float emissiveBoost = 1.85f;
    bool vsync = true;
    bool wireframe = false;
    bool showInspector = true;
    bool showMenu = false;
    int activeClipIndex = 0;
    float memMB = 0.0f;
};

enum class UiAction {
    None,
    ResumeOrStart,
    ToggleCamera,
    ToggleFullscreen,
    Quit,
    SelectAnimIdle,
    SelectAnimWalk,
    SelectAnimRun,
    SelectAnimTurn,
    SelectAnimWave,
    FovMinus, FovPlus,
    DistMinus, DistPlus,
    LightMinus, LightPlus,
    EmissiveMinus, EmissivePlus,
    ToggleVSync,
    ToggleWireframe
};

struct UiButton {
    Rect2D rect;
    std::string label;
    UiAction action;
    bool active = false;
};

class HudUI {
public:
    bool init(std::string& err) {
        static const char* kVert = R"GLSL(
#version 330 core
layout(location = 0) in vec2 aPos;
layout(location = 1) in vec4 aColor;
uniform vec2 uScreenSize;
out vec4 vColor;
void main() {
    vec2 ndc = (aPos / uScreenSize) * 2.0 - 1.0;
    ndc.y = -ndc.y;
    gl_Position = vec4(ndc, 0.0, 1.0);
    vColor = aColor;
}
)GLSL";
        static const char* kFrag = R"GLSL(
#version 330 core
in vec4 vColor;
out vec4 FragColor;
void main() {
    FragColor = vColor;
}
)GLSL";

        GLuint vs = compileShader(GL_VERTEX_SHADER, kVert, err);
        if (!vs) return false;
        GLuint fs = compileShader(GL_FRAGMENT_SHADER, kFrag, err);
        if (!fs) { g_gl.DeleteShader(vs); return false; }

        prog_ = g_gl.CreateProgram();
        g_gl.AttachShader(prog_, vs);
        g_gl.AttachShader(prog_, fs);
        g_gl.LinkProgram(prog_);
        GLint linked = 0;
        g_gl.GetProgramiv(prog_, GL_LINK_STATUS, &linked);
        g_gl.DeleteShader(vs);
        g_gl.DeleteShader(fs);
        if (!linked) {
            err = "HUD shader link failed";
            return false;
        }
        locScreen_ = g_gl.GetUniformLocation(prog_, "uScreenSize");

        g_gl.GenVertexArrays(1, &vao_);
        g_gl.GenBuffers(1, &vbo_);
        g_gl.BindVertexArray(vao_);
        g_gl.BindBuffer(GL_ARRAY_BUFFER, vbo_);
        g_gl.BufferData(GL_ARRAY_BUFFER, 0, nullptr, GL_DYNAMIC_DRAW);
        g_gl.EnableVertexAttribArray(0);
        g_gl.VertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 6 * sizeof(float), nullptr);
        g_gl.EnableVertexAttribArray(1);
        g_gl.VertexAttribPointer(1, 4, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<const void*>(2 * sizeof(float)));
        g_gl.BindVertexArray(0);
        return true;
    }

    void shutdown() {
        if (vbo_) { g_gl.DeleteBuffers(1, &vbo_); vbo_ = 0; }
        if (vao_) { g_gl.DeleteVertexArrays(1, &vao_); vao_ = 0; }
        if (prog_) { g_gl.DeleteProgram(prog_); prog_ = 0; }
    }

    UiAction handleClick(float mx, float my) const {
        for (const auto& b : buttons_) {
            if (b.rect.contains(mx, my)) return b.action;
        }
        return UiAction::None;
    }

    void render(int screenW, int screenH, const UiTelemetry& t, float mouseX, float mouseY) {
        verts_.clear();
        buttons_.clear();

        // Colors (futuristic KR Research Labs slate + cyan)
        const Vec4 colPanelBg  {0.03f, 0.06f, 0.11f, 0.78f};
        const Vec4 colPanelHdr {0.05f, 0.13f, 0.22f, 0.88f};
        const Vec4 colCyan     {0.05f, 0.86f, 1.00f, 1.00f};
        const Vec4 colCyanDim  {0.05f, 0.56f, 0.72f, 0.55f};
        const Vec4 colBtnBg    {0.06f, 0.12f, 0.20f, 0.88f};
        const Vec4 colBtnHover {0.10f, 0.24f, 0.36f, 0.95f};
        const Vec4 colBtnActive{0.04f, 0.42f, 0.56f, 0.95f};
        const Vec4 colText     {0.88f, 0.95f, 1.00f, 1.00f};
        const Vec4 colTextDim  {0.58f, 0.72f, 0.84f, 1.00f};

        auto drawBtn = [&](const Rect2D& r, const std::string& label, UiAction action, bool active, float scale = 1.6f) {
            bool hover = r.contains(mouseX, mouseY);
            Vec4 bg = active ? colBtnActive : (hover ? colBtnHover : colBtnBg);
            Vec4 brd = (active || hover) ? colCyan : colCyanDim;
            addRect(r.x, r.y, r.w, r.h, bg);
            addBorder(r.x, r.y, r.w, r.h, 1.0f, brd);
            float tw = textWidth(label, scale);
            float tx = r.x + (r.w - tw) * 0.5f;
            float ty = r.y + (r.h - 7.0f * scale) * 0.5f;
            addText(tx, ty, label, scale, active ? Vec4(1.f, 1.f, 1.f, 1.f) : colText);
            buttons_.push_back({r, label, action, active});
        };

        // 1. Compact Top-Left Telemetry Bar
        {
            float px = 14.0f, py = 14.0f, pw = 504.0f, ph = 52.0f;
            addRect(px, py, pw, ph, colPanelBg);
            addBorder(px, py, pw, ph, 1.0f, colCyanDim);
            addRect(px, py, 3.0f, ph, colCyan);
            char line1[128], line2[128];
            std::snprintf(line1, sizeof(line1), "FPS %5.1f  |  %.2f MS  |  MEM %.0f MB  |  %s",
                          t.fps, t.frameMs, t.memMB, t.perfTier.c_str());
            std::snprintf(line2, sizeof(line2), "MODE: %s  |  ANIM: %s",
                          t.cameraMode.c_str(), t.activeAnim.c_str());
            addText(px + 12.0f, py + 10.0f, line1, 1.6f, colCyan);
            addText(px + 12.0f, py + 29.0f, line2, 1.5f, colText);
        }

        // 2. Bottom-Left Keybind Hint Strip
        if (!t.showMenu) {
            float bh = 28.0f;
            float bw = 780.0f;
            float bx = 14.0f, by = static_cast<float>(screenH) - bh - 12.0f;
            addRect(bx, by, bw, bh, colPanelBg);
            addBorder(bx, by, bw, bh, 1.0f, colCyanDim);
            addText(bx + 10.0f, by + 9.0f,
                    "WASD:MOVE  SHIFT:RUN  Q/E:TURN  F:WAVE  1-5:ANIM  C:CAM  TAB:HUD  F11:FULL  ESC:MENU",
                    1.45f, colTextDim);
        }

        // 3. Right-Side Collapsible Character Inspector Panel
        if (t.showInspector && !t.showMenu) {
            float pw = 290.0f;
            float px = static_cast<float>(screenW) - pw - 14.0f;
            float py = 14.0f;
            float ph = 496.0f;

            addRect(px, py, pw, ph, colPanelBg);
            addRect(px, py, pw, 30.0f, colPanelHdr);
            addBorder(px, py, pw, ph, 1.0f, colCyanDim);
            addText(px + 12.0f, py + 9.0f, "KR-NEXUS INSPECTOR", 1.75f, colCyan);

            float y = py + 42.0f;
            char buf[96];
            addText(px + 12.0f, y, "MODEL / SKELETON", 1.45f, colCyan); y += 18.0f;
            std::snprintf(buf, sizeof(buf), "VERTS: %zu   TRIS: %zu", t.verts, t.tris);
            addText(px + 12.0f, y, buf, 1.4f, colText); y += 16.0f;
            std::snprintf(buf, sizeof(buf), "MESH: %zu  MAT: %zu  BONES: %zu", t.meshes, t.materials, t.bones);
            addText(px + 12.0f, y, buf, 1.4f, colText); y += 16.0f;
            std::snprintf(buf, sizeof(buf), "ANIM LEN: %.2f S", t.animDur);
            addText(px + 12.0f, y, buf, 1.4f, colTextDim); y += 26.0f;

            addRect(px + 10.0f, y - 6.0f, pw - 20.0f, 1.0f, colCyanDim);
            addText(px + 12.0f, y, "ANIMATIONS (1-5)", 1.45f, colCyan); y += 20.0f;

            const char* animNames[5] = {"1:IDLE", "2:WALK", "3:RUN", "4:TURN", "5:WAVE"};
            const UiAction animActs[5] = {
                UiAction::SelectAnimIdle, UiAction::SelectAnimWalk,
                UiAction::SelectAnimRun, UiAction::SelectAnimTurn, UiAction::SelectAnimWave
            };
            for (int i = 0; i < 5; ++i) {
                float col = (i % 2) * 136.0f;
                float row = (i / 2) * 32.0f;
                drawBtn({px + 12.0f + col, y + row, 128.0f, 26.0f}, animNames[i], animActs[i], t.activeClipIndex == i, 1.5f);
            }
            y += 108.0f;

            addRect(px + 10.0f, y - 6.0f, pw - 20.0f, 1.0f, colCyanDim);
            addText(px + 12.0f, y, "CAMERA", 1.45f, colCyan); y += 20.0f;
            drawBtn({px + 12.0f, y, pw - 24.0f, 25.0f}, "MODE: " + t.cameraMode, UiAction::ToggleCamera, false, 1.45f);
            y += 32.0f;

            std::snprintf(buf, sizeof(buf), "FOV: %.0f", t.fov);
            addText(px + 12.0f, y + 6.0f, buf, 1.45f, colText);
            drawBtn({px + 178.0f, y, 46.0f, 24.0f}, "-", UiAction::FovMinus, false, 1.6f);
            drawBtn({px + 230.0f, y, 46.0f, 24.0f}, "+", UiAction::FovPlus, false, 1.6f);
            y += 30.0f;

            std::snprintf(buf, sizeof(buf), "DIST: %.1fM", t.camDist);
            addText(px + 12.0f, y + 6.0f, buf, 1.45f, colText);
            drawBtn({px + 178.0f, y, 46.0f, 24.0f}, "-", UiAction::DistMinus, false, 1.6f);
            drawBtn({px + 230.0f, y, 46.0f, 24.0f}, "+", UiAction::DistPlus, false, 1.6f);
            y += 38.0f;

            addRect(px + 10.0f, y - 6.0f, pw - 20.0f, 1.0f, colCyanDim);
            addText(px + 12.0f, y, "GRAPHICS", 1.45f, colCyan); y += 20.0f;

            std::snprintf(buf, sizeof(buf), "LIGHT: %.2f", t.lightIntensity);
            addText(px + 12.0f, y + 6.0f, buf, 1.45f, colText);
            drawBtn({px + 178.0f, y, 46.0f, 24.0f}, "-", UiAction::LightMinus, false, 1.6f);
            drawBtn({px + 230.0f, y, 46.0f, 24.0f}, "+", UiAction::LightPlus, false, 1.6f);
            y += 30.0f;

            std::snprintf(buf, sizeof(buf), "GLOW: %.2f", t.emissiveBoost);
            addText(px + 12.0f, y + 6.0f, buf, 1.45f, colText);
            drawBtn({px + 178.0f, y, 46.0f, 24.0f}, "-", UiAction::EmissiveMinus, false, 1.6f);
            drawBtn({px + 230.0f, y, 46.0f, 24.0f}, "+", UiAction::EmissivePlus, false, 1.6f);
            y += 32.0f;

            drawBtn({px + 12.0f, y, 128.0f, 26.0f}, t.vsync ? "VSYNC: ON" : "VSYNC: OFF", UiAction::ToggleVSync, t.vsync, 1.45f);
            drawBtn({px + 148.0f, y, 128.0f, 26.0f}, t.wireframe ? "WIRE: ON" : "WIRE: OFF", UiAction::ToggleWireframe, t.wireframe, 1.45f);
        }

        // 4. Start / Pause Menu Overlay
        if (t.showMenu) {
            addRect(0.0f, 0.0f, static_cast<float>(screenW), static_cast<float>(screenH), {0.01f, 0.03f, 0.06f, 0.62f});
            float mw = 460.0f, mh = 340.0f;
            float mx = (screenW - mw) * 0.5f;
            float my = (screenH - mh) * 0.5f;
            addRect(mx, my, mw, mh, {0.03f, 0.07f, 0.13f, 0.92f});
            addBorder(mx, my, mw, mh, 2.0f, colCyan);

            std::string title = "KR 3D CHARACTER STUDIO";
            float tw = textWidth(title, 2.4f);
            addText(mx + (mw - tw) * 0.5f, my + 26.0f, title, 2.4f, colCyan);
            std::string sub = "V1.0.0  //  KR RESEARCH LABS";
            float sw = textWidth(sub, 1.55f);
            addText(mx + (mw - sw) * 0.5f, my + 56.0f, sub, 1.55f, colTextDim);

            drawBtn({mx + 60.0f, my + 100.0f, mw - 120.0f, 44.0f}, "STARTEN", UiAction::ResumeOrStart, true, 2.0f);
            drawBtn({mx + 60.0f, my + 156.0f, mw - 120.0f, 42.0f}, "KAMERAMODUS: " + t.cameraMode, UiAction::ToggleCamera, false, 1.7f);
            drawBtn({mx + 60.0f, my + 210.0f, mw - 120.0f, 42.0f}, "VOLLBILD (F11)", UiAction::ToggleFullscreen, false, 1.7f);
            drawBtn({mx + 60.0f, my + 264.0f, mw - 120.0f, 42.0f}, "BEENDEN", UiAction::Quit, false, 1.7f);
        }

        // Flush geometry to GPU (orphan VBO first to prevent AMD OpenGL streaming corruption,
        // and preserve framebuffer alpha = 1.0 for clean Windows 11 DWM compositing).
        if (verts_.empty()) return;
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL);
        glDisable(GL_DEPTH_TEST);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_FALSE);

        g_gl.UseProgram(prog_);
        g_gl.Uniform2f(locScreen_, static_cast<float>(screenW), static_cast<float>(screenH));
        g_gl.BindVertexArray(vao_);
        g_gl.BindBuffer(GL_ARRAY_BUFFER, vbo_);
        size_t bytes = verts_.size() * sizeof(float);
        g_gl.BufferData(GL_ARRAY_BUFFER, bytes, nullptr, GL_STREAM_DRAW);
        g_gl.BufferData(GL_ARRAY_BUFFER, bytes, verts_.data(), GL_STREAM_DRAW);
        glDrawArrays(GL_TRIANGLES, 0, static_cast<GLsizei>(verts_.size() / 6));
        g_gl.BindVertexArray(0);

        glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
        glDisable(GL_BLEND);
        glEnable(GL_DEPTH_TEST);
    }

private:
    struct Glyph { uint8_t rows[7]; };

    static const Glyph& glyphFor(char ch) {
        static const Glyph kBlank = {{0,0,0,0,0,0,0}};
        char u = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
        switch (u) {
            case 'A': { static const Glyph g={{0x0E,0x11,0x11,0x1F,0x11,0x11,0x11}}; return g; }
            case 'B': { static const Glyph g={{0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E}}; return g; }
            case 'C': { static const Glyph g={{0x0E,0x11,0x10,0x10,0x10,0x11,0x0E}}; return g; }
            case 'D': { static const Glyph g={{0x1E,0x11,0x11,0x11,0x11,0x11,0x1E}}; return g; }
            case 'E': { static const Glyph g={{0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F}}; return g; }
            case 'F': { static const Glyph g={{0x1F,0x10,0x10,0x1E,0x10,0x10,0x10}}; return g; }
            case 'G': { static const Glyph g={{0x0E,0x11,0x10,0x17,0x11,0x11,0x0F}}; return g; }
            case 'H': { static const Glyph g={{0x11,0x11,0x11,0x1F,0x11,0x11,0x11}}; return g; }
            case 'I': { static const Glyph g={{0x0E,0x04,0x04,0x04,0x04,0x04,0x0E}}; return g; }
            case 'J': { static const Glyph g={{0x07,0x02,0x02,0x02,0x12,0x12,0x0C}}; return g; }
            case 'K': { static const Glyph g={{0x11,0x12,0x14,0x18,0x14,0x12,0x11}}; return g; }
            case 'L': { static const Glyph g={{0x10,0x10,0x10,0x10,0x10,0x10,0x1F}}; return g; }
            case 'M': { static const Glyph g={{0x11,0x1B,0x15,0x15,0x11,0x11,0x11}}; return g; }
            case 'N': { static const Glyph g={{0x11,0x19,0x15,0x13,0x11,0x11,0x11}}; return g; }
            case 'O': { static const Glyph g={{0x0E,0x11,0x11,0x11,0x11,0x11,0x0E}}; return g; }
            case 'P': { static const Glyph g={{0x1E,0x11,0x11,0x1E,0x10,0x10,0x10}}; return g; }
            case 'Q': { static const Glyph g={{0x0E,0x11,0x11,0x11,0x15,0x12,0x0D}}; return g; }
            case 'R': { static const Glyph g={{0x1E,0x11,0x11,0x1E,0x14,0x12,0x11}}; return g; }
            case 'S': { static const Glyph g={{0x0F,0x10,0x10,0x0E,0x01,0x01,0x1E}}; return g; }
            case 'T': { static const Glyph g={{0x1F,0x04,0x04,0x04,0x04,0x04,0x04}}; return g; }
            case 'U': { static const Glyph g={{0x11,0x11,0x11,0x11,0x11,0x11,0x0E}}; return g; }
            case 'V': { static const Glyph g={{0x11,0x11,0x11,0x11,0x11,0x0A,0x04}}; return g; }
            case 'W': { static const Glyph g={{0x11,0x11,0x11,0x15,0x15,0x1B,0x11}}; return g; }
            case 'X': { static const Glyph g={{0x11,0x11,0x0A,0x04,0x0A,0x11,0x11}}; return g; }
            case 'Y': { static const Glyph g={{0x11,0x11,0x0A,0x04,0x04,0x04,0x04}}; return g; }
            case 'Z': { static const Glyph g={{0x1F,0x01,0x02,0x04,0x08,0x10,0x1F}}; return g; }
            case '0': { static const Glyph g={{0x0E,0x11,0x13,0x15,0x19,0x11,0x0E}}; return g; }
            case '1': { static const Glyph g={{0x04,0x0C,0x04,0x04,0x04,0x04,0x0E}}; return g; }
            case '2': { static const Glyph g={{0x0E,0x11,0x01,0x06,0x08,0x10,0x1F}}; return g; }
            case '3': { static const Glyph g={{0x1E,0x01,0x01,0x0E,0x01,0x01,0x1E}}; return g; }
            case '4': { static const Glyph g={{0x02,0x06,0x0A,0x12,0x1F,0x02,0x02}}; return g; }
            case '5': { static const Glyph g={{0x1F,0x10,0x1E,0x01,0x01,0x11,0x0E}}; return g; }
            case '6': { static const Glyph g={{0x0E,0x10,0x1E,0x11,0x11,0x11,0x0E}}; return g; }
            case '7': { static const Glyph g={{0x1F,0x01,0x02,0x04,0x08,0x08,0x08}}; return g; }
            case '8': { static const Glyph g={{0x0E,0x11,0x11,0x0E,0x11,0x11,0x0E}}; return g; }
            case '9': { static const Glyph g={{0x0E,0x11,0x11,0x0F,0x01,0x02,0x0C}}; return g; }
            case ':': { static const Glyph g={{0x00,0x04,0x04,0x00,0x04,0x04,0x00}}; return g; }
            case '.': { static const Glyph g={{0x00,0x00,0x00,0x00,0x00,0x04,0x04}}; return g; }
            case ',': { static const Glyph g={{0x00,0x00,0x00,0x00,0x04,0x04,0x08}}; return g; }
            case '-': { static const Glyph g={{0x00,0x00,0x00,0x1F,0x00,0x00,0x00}}; return g; }
            case '+': { static const Glyph g={{0x00,0x04,0x04,0x1F,0x04,0x04,0x00}}; return g; }
            case '/': { static const Glyph g={{0x01,0x01,0x02,0x04,0x08,0x10,0x10}}; return g; }
            case '|': { static const Glyph g={{0x04,0x04,0x04,0x04,0x04,0x04,0x04}}; return g; }
            case '(': { static const Glyph g={{0x02,0x04,0x08,0x08,0x08,0x04,0x02}}; return g; }
            case ')': { static const Glyph g={{0x08,0x04,0x02,0x02,0x02,0x04,0x08}}; return g; }
            default: return kBlank;
        }
    }

    static float textWidth(const std::string& s, float scale) {
        return s.empty() ? 0.0f : static_cast<float>(s.size()) * 6.0f * scale - scale;
    }

    void pushVert(float x, float y, const Vec4& c) {
        verts_.push_back(x); verts_.push_back(y);
        verts_.push_back(c.x); verts_.push_back(c.y); verts_.push_back(c.z); verts_.push_back(c.w);
    }

    void addRect(float x, float y, float w, float h, const Vec4& c) {
        pushVert(x, y, c); pushVert(x + w, y, c); pushVert(x + w, y + h, c);
        pushVert(x, y, c); pushVert(x + w, y + h, c); pushVert(x, y + h, c);
    }

    void addBorder(float x, float y, float w, float h, float t, const Vec4& c) {
        addRect(x, y, w, t, c);
        addRect(x, y + h - t, w, t, c);
        addRect(x, y, t, h, c);
        addRect(x + w - t, y, t, h, c);
    }

    void addText(float x, float y, const std::string& s, float scale, const Vec4& c) {
        float cx = x;
        for (char ch : s) {
            const Glyph& g = glyphFor(ch);
            for (int r = 0; r < 7; ++r) {
                for (int col = 0; col < 5; ++col) {
                    if (g.rows[r] & (1 << (4 - col))) {
                        addRect(cx + col * scale, y + r * scale, scale, scale, c);
                    }
                }
            }
            cx += 6.0f * scale;
        }
    }

    GLuint compileShader(GLenum type, const char* src, std::string& err) {
        GLuint sh = g_gl.CreateShader(type);
        g_gl.ShaderSource(sh, 1, &src, nullptr);
        g_gl.CompileShader(sh);
        GLint ok = 0;
        g_gl.GetShaderiv(sh, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char log[512] = {};
            g_gl.GetShaderInfoLog(sh, sizeof(log) - 1, nullptr, log);
            err = std::string("HUD shader error: ") + log;
            g_gl.DeleteShader(sh);
            return 0;
        }
        return sh;
    }

    GLuint prog_ = 0, vao_ = 0, vbo_ = 0;
    GLint locScreen_ = -1;
    std::vector<float> verts_;
    std::vector<UiButton> buttons_;
};

} // namespace kr3d
