#pragma once
#include "math3d.hpp"
#include "gl_loader.hpp"
#include "glb_loader.hpp"
#include "renderer.hpp"
#include "hud_ui.hpp"

#include <SDL3/SDL.h>
#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>
#include <cmath>
#include <algorithm>
#include <chrono>
#include <filesystem>

#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <psapi.h>
#endif

// Polyglot KR Unified Language hooks (implemented in Rust/Go in main.kr, or C++ shim in standalone mode)
extern "C" {
    float rust_clamp_f32(float v, float lo, float hi);
    uint32_t rust_hash_telemetry(int32_t frame, int32_t anim_id);
    int32_t go_eval_perf_tier(float fps);
}

namespace kr3d {

enum class CameraMode {
    ThirdPerson,
    FreeInspect
};

struct CliOptions {
    bool headlessSmoke = false;
    std::string screenshotPath;
    int targetFrames = 0;
    double soakSeconds = 0.0;
    std::string logPath;
    std::string initialAnim;
    std::string initialCam;
    float initialAngleDeg = 28.0f;
    bool angleProvided = false;
    std::string characterPath;
    std::string envPath;
    bool noMenu = false;
    bool useGdiPresent = true; // Bypass AMD Radeon Win11 WGL/MPO top-band live flicker
    int width = 1280;
    int height = 720;
};

inline float getProcessMemoryMB() {
#ifdef _WIN32
    PROCESS_MEMORY_COUNTERS pmc{};
    if (GetProcessMemoryInfo(GetCurrentProcess(), &pmc, sizeof(pmc))) {
        return static_cast<float>(pmc.WorkingSetSize) / (1024.0f * 1024.0f);
    }
#endif
    return 0.0f;
}

inline std::string resolveAssetPath(const std::string& explicitPath, const std::vector<std::string>& candidates) {
    namespace fs = std::filesystem;
    if (!explicitPath.empty() && fs::exists(explicitPath)) return explicitPath;
    for (const auto& c : candidates) {
        if (fs::exists(c)) return c;
    }
    return explicitPath.empty() ? (candidates.empty() ? "" : candidates[0]) : explicitPath;
}

inline float computeFloorHeight(float x, float z) {
    float r = std::sqrt(x * x + z * z);
    if (r <= 2.05f) return 0.08f;
    if (r >= 2.35f) return 0.0f;
    float t = (r - 2.05f) / 0.30f;
    return 0.08f * (1.0f - t);
}

inline void resolveLabCollisions(Vec3& pos, float charRadius = 0.38f) {
    // Boundary walls X, Z in [-6.1, 6.1]
    const float bound = 6.1f - charRadius;
    pos.x = rust_clamp_f32(pos.x, -bound, bound);
    pos.z = rust_clamp_f32(pos.z, -bound, bound);

    // Pillar circle collisions at (+-4.4, +-4.4), radius 0.62m
    const float pillarR = 0.62f + charRadius;
    const float px[2] = {-4.4f, 4.4f};
    const float pz[2] = {-4.4f, 4.4f};
    for (int i = 0; i < 2; ++i) {
        for (int j = 0; j < 2; ++j) {
            float dx = pos.x - px[i];
            float dz = pos.z - pz[j];
            float d2 = dx * dx + dz * dz;
            if (d2 < pillarR * pillarR && d2 > 1e-6f) {
                float d = std::sqrt(d2);
                float push = (pillarR - d) / d;
                pos.x += dx * push;
                pos.z += dz * push;
            }
        }
    }

    // Side Console AABBs along X = +-5.6
    auto pushOutBox = [&](float minX, float maxX, float minZ, float maxZ) {
        float exMinX = minX - charRadius, exMaxX = maxX + charRadius;
        float exMinZ = minZ - charRadius, exMaxZ = maxZ + charRadius;
        if (pos.x > exMinX && pos.x < exMaxX && pos.z > exMinZ && pos.z < exMaxZ) {
            float dLeft = std::fabs(pos.x - exMinX);
            float dRight = std::fabs(exMaxX - pos.x);
            float dBack = std::fabs(pos.z - exMinZ);
            float dFront = std::fabs(exMaxZ - pos.z);
            float m = std::min({dLeft, dRight, dBack, dFront});
            if (m == dLeft) pos.x = exMinX;
            else if (m == dRight) pos.x = exMaxX;
            else if (m == dBack) pos.z = exMinZ;
            else pos.z = exMaxZ;
        }
    };
    // Left and right console bays
    pushOutBox(-6.1f, -5.0f, -2.4f, 2.4f);
    pushOutBox( 5.0f,  6.1f, -2.4f, 2.4f);

    // Clamp floor Y
    pos.y = computeFloorHeight(pos.x, pos.z);
}

inline CliOptions parseCli(int argc, char* argv[]) {
    CliOptions opt;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        auto nextStr = [&]() -> std::string {
            return (i + 1 < argc) ? std::string(argv[++i]) : "";
        };
        if (a == "--headless-smoke") opt.headlessSmoke = true;
        else if (a == "--screenshot") { opt.screenshotPath = nextStr(); }
        else if (a == "--frames") opt.targetFrames = std::max(1, std::atoi(nextStr().c_str()));
        else if (a == "--soak-seconds") { opt.soakSeconds = std::atof(nextStr().c_str()); opt.noMenu = true; }
        else if (a == "--log") opt.logPath = nextStr();
        else if (a == "--anim") opt.initialAnim = nextStr();
        else if (a == "--cam") opt.initialCam = nextStr();
        else if (a == "--angle") { opt.initialAngleDeg = static_cast<float>(std::atof(nextStr().c_str())); opt.angleProvided = true; }
        else if (a == "--character") opt.characterPath = nextStr();
        else if (a == "--env") opt.envPath = nextStr();
        else if (a == "--no-menu") opt.noMenu = true;
        else if (a == "--present") { std::string p = nextStr(); opt.useGdiPresent = (p != "gl"); }
        else if (a == "--width") opt.width = std::max(320, std::atoi(nextStr().c_str()));
        else if (a == "--height") opt.height = std::max(240, std::atoi(nextStr().c_str()));
    }
    return opt;
}

class StudioApp {
public:
    int run(int argc, char* argv[]) {
        opt_ = parseCli(argc, argv);

        std::string charFile = resolveAssetPath(opt_.characterPath, {
            "assets/kr_nexus.glb",
            "../assets/kr_nexus.glb",
            "../../assets/kr_nexus.glb"
        });
        std::string envFile = resolveAssetPath(opt_.envPath, {
            "assets/kr_research_lab.glb",
            "../assets/kr_research_lab.glb",
            "../../assets/kr_research_lab.glb"
        });

        std::string err;
        if (!loadGlb(charFile, character_, err, true)) {
            std::cerr << "[ERROR] Character GLB failed: " << err << std::endl;
            if (opt_.headlessSmoke) return 2;
        }
        if (!loadGlb(envFile, labEnv_, err, false)) {
            std::cerr << "[WARN] Environment GLB failed: " << err << std::endl;
            if (opt_.headlessSmoke) return 3;
        }

        if (opt_.headlessSmoke) {
            return runHeadlessSmoke();
        }

        // Apply initial CLI options
        if (!opt_.initialAnim.empty()) character_.playClipByName(opt_.initialAnim, true);
        if (opt_.initialCam == "inspect") camMode_ = CameraMode::FreeInspect;
        if (opt_.angleProvided) {
            camYawDeg_ = opt_.initialAngleDeg;
            smoothCamYaw_ = camYawDeg_;
        }
        showMenu_ = !opt_.noMenu;

        // Initialize SDL3 + OpenGL 3.3 Core
        if (!SDL_Init(SDL_INIT_VIDEO)) {
            std::cerr << "[ERROR] SDL_Init failed: " << SDL_GetError() << std::endl;
            return 1;
        }

        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 3);
        SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE);
        SDL_GL_SetAttribute(SDL_GL_ACCELERATED_VISUAL, 1);
        SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1);
        SDL_GL_SetAttribute(SDL_GL_RED_SIZE, 8);
        SDL_GL_SetAttribute(SDL_GL_GREEN_SIZE, 8);
        SDL_GL_SetAttribute(SDL_GL_BLUE_SIZE, 8);
        SDL_GL_SetAttribute(SDL_GL_ALPHA_SIZE, 0);
        SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE, 24);
        SDL_GL_SetAttribute(SDL_GL_STENCIL_SIZE, 0);

        window_ = SDL_CreateWindow("KR 3D Character Studio v1.0.0", opt_.width, opt_.height,
                                   SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE);
        if (!window_) {
            std::cerr << "[ERROR] SDL_CreateWindow failed: " << SDL_GetError() << std::endl;
            SDL_Quit();
            return 1;
        }

        glCtx_ = SDL_GL_CreateContext(window_);
        if (!glCtx_) {
            std::cerr << "[ERROR] SDL_GL_CreateContext failed: " << SDL_GetError() << std::endl;
            SDL_DestroyWindow(window_);
            SDL_Quit();
            return 1;
        }

        if (!g_gl.loadAll()) {
            std::cerr << "[ERROR] OpenGL 3.3 Core proc loading failed." << std::endl;
            cleanup();
            return 1;
        }

        std::cout << "[GL] Renderer: " << reinterpret_cast<const char*>(glGetString(GL_RENDERER)) << std::endl;
        std::cout << "[GL] Version:  " << reinterpret_cast<const char*>(glGetString(GL_VERSION)) << std::endl;

        if (!renderer_.init(err)) {
            std::cerr << "[ERROR] Renderer3D init failed: " << err << std::endl;
            cleanup();
            return 1;
        }
        if (!hud_.init(err)) {
            std::cerr << "[ERROR] HudUI init failed: " << err << std::endl;
            cleanup();
            return 1;
        }

        if (character_.loaded) renderer_.uploadModel(character_);
        if (labEnv_.loaded) renderer_.uploadModel(labEnv_);

        SDL_GL_SetSwapInterval(opt_.useGdiPresent ? 0 : (renderSettings_.vsync ? 1 : 0));

        // Optional soak log file
        std::ofstream logFile;
        if (!opt_.logPath.empty()) {
            logFile.open(opt_.logPath, std::ios::out | std::ios::trunc);
        }

        auto startTime = std::chrono::steady_clock::now();
        auto lastFrame = startTime;
        auto lastSoakReport = startTime;

        bool running = true;
        int frameCount = 0;
        double totalFrameMs = 0.0;
        double minFrameMs = 1e9, maxFrameMs = 0.0;
        int soakWindowFrames = 0;
        double soakWindowMs = 0.0;
        double soakMinMs = 1e9, soakMaxMs = 0.0;

        charPos_ = {0.0f, computeFloorHeight(0.0f, 0.0f), 0.0f};
        float waveLockTimer = 0.0f;

        while (running) {
            auto now = std::chrono::steady_clock::now();
            float dt = std::chrono::duration<float>(now - lastFrame).count();
            lastFrame = now;
            dt = rust_clamp_f32(dt, 0.0005f, 0.05f);
            double frameMs = dt * 1000.0;
            double elapsedSec = std::chrono::duration<double>(now - startTime).count();

            totalFrameMs += frameMs;
            minFrameMs = std::min(minFrameMs, frameMs);
            maxFrameMs = std::max(maxFrameMs, frameMs);
            soakWindowMs += frameMs;
            soakMinMs = std::min(soakMinMs, frameMs);
            soakMaxMs = std::max(soakMaxMs, frameMs);
            ++frameCount;
            ++soakWindowFrames;

            float instFps = dt > 1e-5f ? (1.0f / dt) : 60.0f;
            fpsSmooth_ = (frameCount == 1) ? instFps : (fpsSmooth_ * 0.92f + instFps * 0.08f);

            // Handle SDL events
            SDL_Event ev;
            while (SDL_PollEvent(&ev)) {
                if (ev.type == SDL_EVENT_QUIT) {
                    running = false;
                } else if (ev.type == SDL_EVENT_MOUSE_MOTION) {
                    mouseX_ = ev.motion.x;
                    mouseY_ = ev.motion.y;
                    if (dragging_ && !showMenu_) {
                        camYawDeg_ -= ev.motion.xrel * 0.28f;
                        camPitchDeg_ = rust_clamp_f32(camPitchDeg_ + ev.motion.yrel * 0.22f, -35.0f, 65.0f);
                    }
                } else if (ev.type == SDL_EVENT_MOUSE_BUTTON_DOWN) {
                    if (ev.button.button == SDL_BUTTON_LEFT) {
                        UiAction act = hud_.handleClick(ev.button.x, ev.button.y);
                        if (act != UiAction::None) {
                            applyUiAction(act, running);
                        } else if (!showMenu_) {
                            dragging_ = true;
                        }
                    } else if (ev.button.button == SDL_BUTTON_RIGHT && !showMenu_) {
                        dragging_ = true;
                    }
                } else if (ev.type == SDL_EVENT_MOUSE_BUTTON_UP) {
                    dragging_ = false;
                } else if (ev.type == SDL_EVENT_MOUSE_WHEEL) {
                    camDist_ = rust_clamp_f32(camDist_ - ev.wheel.y * 0.45f, 1.8f, 11.5f);
                } else if (ev.type == SDL_EVENT_KEY_DOWN && !ev.key.repeat) {
                    switch (ev.key.key) {
                        case SDLK_ESCAPE: showMenu_ = !showMenu_; break;
                        case SDLK_F11: toggleFullscreen(); break;
                        case SDLK_TAB: showInspector_ = !showInspector_; break;
                        case SDLK_C:
                            camMode_ = (camMode_ == CameraMode::ThirdPerson) ? CameraMode::FreeInspect : CameraMode::ThirdPerson;
                            break;
                        case SDLK_1: character_.playClipByName("Idle"); waveLockTimer = 0.0f; manualPreview_ = false; break;
                        case SDLK_2: character_.playClipByName("Walk"); waveLockTimer = 0.0f; manualPreview_ = true;  break;
                        case SDLK_3: character_.playClipByName("Run");  waveLockTimer = 0.0f; manualPreview_ = true;  break;
                        case SDLK_4: character_.playClipByName("Turn"); waveLockTimer = 0.0f; manualPreview_ = true;  break;
                        case SDLK_5:
                            character_.playClipByName("Wave");
                            waveLockTimer = 0.0f;
                            manualPreview_ = true;
                            break;
                        case SDLK_F:
                            character_.playClipByName("Wave");
                            waveLockTimer = 1.95f;
                            manualPreview_ = false;
                            break;
                        default: break;
                    }
                }
            }

            // Continuous keyboard state
            const bool* keys = SDL_GetKeyboardState(nullptr);
            if (!showMenu_ && opt_.screenshotPath.empty() && opt_.soakSeconds <= 0.0) {
                bool moveF = keys[SDL_SCANCODE_W];
                bool moveB = keys[SDL_SCANCODE_S];
                bool moveL = keys[SDL_SCANCODE_A];
                bool moveR = keys[SDL_SCANCODE_D];
                bool runKey = keys[SDL_SCANCODE_LSHIFT] || keys[SDL_SCANCODE_RSHIFT];
                bool turnL = keys[SDL_SCANCODE_Q];
                bool turnR = keys[SDL_SCANCODE_E];

                if (camMode_ == CameraMode::ThirdPerson) {
                    float yawRad = camYawDeg_ * DEG2RAD;
                    Vec3 fwd{ -std::sin(yawRad), 0.0f, -std::cos(yawRad) };
                    Vec3 right{ std::cos(yawRad), 0.0f, -std::sin(yawRad) };
                    Vec3 moveDir{0, 0, 0};
                    if (moveF) moveDir += fwd;
                    if (moveB) moveDir -= fwd;
                    if (moveR) moveDir += right;
                    if (moveL) moveDir -= right;

                    bool moving = lengthSq(moveDir) > 0.01f;
                    if (moving) {
                        moveDir = normalize(moveDir);
                        float speed = runKey ? 3.8f : 1.75f;
                        charPos_ += moveDir * (speed * dt);
                        resolveLabCollisions(charPos_);
                        float targetYaw = std::atan2(moveDir.x, moveDir.z) * RAD2DEG;
                        float diff = std::fmod(targetYaw - charYawDeg_ + 540.0f, 360.0f) - 180.0f;
                        charYawDeg_ += diff * std::min(1.0f, dt * 10.0f);
                        character_.playClipByName(runKey ? "Run" : "Walk");
                        waveLockTimer = 0.0f;
                        manualPreview_ = false;
                    } else if (turnL || turnR) {
                        float turnSpeed = 95.0f;
                        charYawDeg_ += (turnL ? turnSpeed : -turnSpeed) * dt;
                        character_.playClipByName("Turn");
                        waveLockTimer = 0.0f;
                        manualPreview_ = false;
                    } else if (waveLockTimer > 0.0f) {
                        waveLockTimer -= dt;
                        if (waveLockTimer <= 0.0f && !manualPreview_) {
                            character_.playClipByName("Idle");
                        }
                    } else if (!manualPreview_) {
                        character_.playClipByName("Idle");
                    }
                } else {
                    // Free inspection fly camera
                    float yawRad = camYawDeg_ * DEG2RAD;
                    Vec3 fwd{ -std::sin(yawRad), 0.0f, -std::cos(yawRad) };
                    Vec3 right{ std::cos(yawRad), 0.0f, -std::sin(yawRad) };
                    float speed = runKey ? 6.0f : 3.0f;
                    if (moveF) freeTarget_ += fwd * (speed * dt);
                    if (moveB) freeTarget_ -= fwd * (speed * dt);
                    if (moveR) freeTarget_ += right * (speed * dt);
                    if (moveL) freeTarget_ -= right * (speed * dt);
                    freeTarget_.x = rust_clamp_f32(freeTarget_.x, -5.8f, 5.8f);
                    freeTarget_.z = rust_clamp_f32(freeTarget_.z, -5.8f, 5.8f);
                    if (turnL) camYawDeg_ += 75.0f * dt;
                    if (turnR) camYawDeg_ -= 75.0f * dt;
                }
            }

            // Gentle orbit during soak test to stress rendering & camera transforms
            if (opt_.soakSeconds > 0.0) {
                camYawDeg_ = static_cast<float>(std::fmod(elapsedSec * 18.0, 360.0));
                if (frameCount % 240 == 0 && !character_.clips.empty()) {
                    character_.playClip((character_.currentClip + 1) % static_cast<int>(character_.clips.size()));
                }
            }

            // Smooth camera damping
            float damp = std::min(1.0f, dt * 8.0f);
            smoothCamYaw_ += (camYawDeg_ - smoothCamYaw_) * damp;
            smoothCamPitch_ += (camPitchDeg_ - smoothCamPitch_) * damp;
            smoothCamDist_ += (camDist_ - smoothCamDist_) * damp;

            Vec3 target = (camMode_ == CameraMode::ThirdPerson)
                              ? (charPos_ + Vec3(0.0f, 1.05f, 0.0f))
                              : freeTarget_;
            float yawR = smoothCamYaw_ * DEG2RAD;
            float pitchR = smoothCamPitch_ * DEG2RAD;
            Vec3 camPos{
                target.x + std::sin(yawR) * std::cos(pitchR) * smoothCamDist_,
                target.y + std::sin(pitchR) * smoothCamDist_,
                target.z + std::cos(yawR) * std::cos(pitchR) * smoothCamDist_
            };
            camPos.y = std::max(0.28f, camPos.y);

            // Update skeletal animation
            if (character_.loaded) character_.updateAnimation(dt);

            // Get drawable pixel size
            int winW = opt_.width, winH = opt_.height;
            SDL_GetWindowSizeInPixels(window_, &winW, &winH);
            winW = std::max(1, winW);
            winH = std::max(1, winH);

            Mat4 proj = Mat4::perspective(fov_, static_cast<float>(winW) / static_cast<float>(winH), 0.1f, 80.0f);
            Mat4 view = Mat4::lookAt(camPos, target, {0.0f, 1.0f, 0.0f});
            Mat4 viewProj = proj * view;

            // Render 3D scene
            renderer_.beginFrame(winW, winH, renderSettings_);
            if (labEnv_.loaded) {
                renderer_.drawModel(labEnv_, Mat4::identity(), view, proj, camPos, renderSettings_, static_cast<float>(elapsedSec));
            }
            if (character_.loaded) {
                Mat4 charWorld = Mat4::translation(charPos_) * Mat4::rotateY(charYawDeg_ * DEG2RAD);
                renderer_.drawModel(character_, charWorld, view, proj, camPos, renderSettings_, static_cast<float>(elapsedSec));
                renderer_.drawShadowDisc(charPos_, 0.92f, viewProj, static_cast<float>(elapsedSec));
            }

            // Polyglot telemetry tier & hash
            int32_t tier = go_eval_perf_tier(fpsSmooth_);
            (void)rust_hash_telemetry(frameCount, character_.currentClip);

            UiTelemetry ui;
            ui.fps = fpsSmooth_;
            ui.frameMs = 1000.0f / std::max(fpsSmooth_, 1.0f);
            ui.cameraMode = (camMode_ == CameraMode::ThirdPerson) ? "Third-Person" : "Free Inspect";
            ui.activeAnim = character_.activeClipName();
            ui.perfTier = (tier == 2) ? "OPTIMAL" : (tier == 1 ? "STABLE" : "LOW");
            ui.verts = character_.totalVertices;
            ui.tris = character_.totalTriangles;
            ui.meshes = character_.meshCount;
            ui.materials = character_.materialCount;
            ui.bones = character_.boneCount;
            ui.animDur = character_.totalAnimDuration;
            ui.fov = fov_;
            ui.camDist = camDist_;
            ui.lightIntensity = renderSettings_.lightIntensity;
            ui.emissiveBoost = renderSettings_.emissiveBoost;
            ui.vsync = renderSettings_.vsync;
            ui.wireframe = renderSettings_.wireframe;
            ui.showInspector = showInspector_;
            ui.showMenu = showMenu_;
            ui.activeClipIndex = character_.currentClip;
            ui.memMB = getProcessMemoryMB();

            hud_.render(winW, winH, ui, mouseX_, mouseY_);

            // Optional screenshot capture BEFORE swap
            if (!opt_.screenshotPath.empty() && frameCount >= std::max(1, opt_.targetFrames)) {
                bool saved = Renderer3D::saveScreenshotBmp(opt_.screenshotPath, winW, winH);
                std::cout << "[SCREENSHOT] " << (saved ? "SAVED " : "FAILED ") << opt_.screenshotPath
                          << " (" << winW << "x" << winH << ", frame=" << frameCount
                          << ", anim=" << character_.activeClipName()
                          << ", fps=" << fpsSmooth_
                          << ", memMB=" << ui.memMB << ")" << std::endl;
                running = false;
            }

            if (opt_.useGdiPresent) {
                presentViaGdi(winW, winH);
                if (renderSettings_.vsync) {
                    auto afterPresent = std::chrono::steady_clock::now();
                    double spentMs = std::chrono::duration<double, std::milli>(afterPresent - now).count();
                    if (spentMs < 15.8) {
                        SDL_Delay(static_cast<Uint32>(15.8 - spentMs));
                    }
                }
            } else {
                glFinish();
                SDL_GL_SwapWindow(window_);
            }

            // Soak test periodic telemetry (every 30s)
            if (opt_.soakSeconds > 0.0) {
                double sinceReport = std::chrono::duration<double>(now - lastSoakReport).count();
                if (sinceReport >= 30.0 || elapsedSec >= opt_.soakSeconds) {
                    double avgMs = soakWindowFrames > 0 ? (soakWindowMs / soakWindowFrames) : 0.0;
                    double avgFps = avgMs > 0.001 ? (1000.0 / avgMs) : 0.0;
                    float memMB = getProcessMemoryMB();
                    std::ostringstream oss;
                    oss << "[SOAK] t=" << static_cast<int>(elapsedSec) << "s"
                        << " frames=" << frameCount
                        << " fps=" << avgFps
                        << " avgMs=" << avgMs
                        << " minMs=" << soakMinMs
                        << " maxMs=" << soakMaxMs
                        << " memMB=" << memMB
                        << " anim=" << character_.activeClipName();
                    std::cout << oss.str() << std::endl;
                    if (logFile.is_open()) {
                        logFile << oss.str() << "\n";
                        logFile.flush();
                    }
                    lastSoakReport = now;
                    soakWindowFrames = 0;
                    soakWindowMs = 0.0;
                    soakMinMs = 1e9;
                    soakMaxMs = 0.0;
                }
                if (elapsedSec >= opt_.soakSeconds) {
                    running = false;
                }
            } else if (opt_.targetFrames > 0 && opt_.screenshotPath.empty() && frameCount >= opt_.targetFrames) {
                running = false;
            }
        }

        double avgFrameMs = frameCount > 0 ? (totalFrameMs / frameCount) : 0.0;
        std::cout << "[EXIT] frames=" << frameCount
                  << " avgMs=" << avgFrameMs
                  << " minMs=" << minFrameMs
                  << " maxMs=" << maxFrameMs
                  << " memMB=" << getProcessMemoryMB() << std::endl;

        cleanup();
        return 0;
    }

private:
    void presentViaGdi(int width, int height) {
#ifdef _WIN32
        if (width <= 0 || height <= 0 || !window_) return;
        const size_t needed = static_cast<size_t>(width) * static_cast<size_t>(height) * 4;
        if (gdiPixels_.size() != needed) gdiPixels_.resize(needed);

        glPixelStorei(GL_PACK_ALIGNMENT, 4);
        // GL_BGRA = 0x80E1 matches Win32 32-bit BI_RGB DIB directly (zero CPU channel swap).
        glReadPixels(0, 0, width, height, 0x80E1, GL_UNSIGNED_BYTE, gdiPixels_.data());

        HWND hwnd = static_cast<HWND>(SDL_GetPointerProperty(
            SDL_GetWindowProperties(window_), SDL_PROP_WINDOW_WIN32_HWND_POINTER, nullptr));
        if (!hwnd) {
            SDL_GL_SwapWindow(window_);
            return;
        }
        HDC hdc = GetDC(hwnd);
        if (!hdc) return;

        BITMAPINFO bmi{};
        bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
        bmi.bmiHeader.biWidth = width;
        bmi.bmiHeader.biHeight = height; // positive = bottom-up, matches glReadPixels origin directly!
        bmi.bmiHeader.biPlanes = 1;
        bmi.bmiHeader.biBitCount = 32;
        bmi.bmiHeader.biCompression = BI_RGB;

        SetDIBitsToDevice(hdc, 0, 0, width, height, 0, 0, 0, height,
                          gdiPixels_.data(), &bmi, DIB_RGB_COLORS);
        ReleaseDC(hwnd, hdc);
#else
        (void)width; (void)height;
        SDL_GL_SwapWindow(window_);
#endif
    }

    int runHeadlessSmoke() {
        // Test simulation logic (controls, camera, collisions)
        Vec3 testPos{0.0f, 0.0f, 0.0f};
        resolveLabCollisions(testPos);
        float centerY = testPos.y;

        Vec3 wallPos{20.0f, 0.0f, -20.0f};
        resolveLabCollisions(wallPos);

        Vec3 pillarPos{4.4f, 0.0f, 4.45f};
        resolveLabCollisions(pillarPos);

        float clampedTest = rust_clamp_f32(15.0f, 0.0f, 10.0f);
        uint32_t hashTest = rust_hash_telemetry(1, 0);
        int32_t tierTest = go_eval_perf_tier(60.0f);

        std::cout << "{" << std::endl;
        std::cout << "  \"status\": \"OK\"," << std::endl;
        std::cout << "  \"character\": {" << std::endl;
        std::cout << "    \"loaded\": " << (character_.loaded ? "true" : "false") << "," << std::endl;
        std::cout << "    \"path\": \"" << character_.path << "\"," << std::endl;
        std::cout << "    \"meshes\": " << character_.meshCount << "," << std::endl;
        std::cout << "    \"primitives\": " << character_.primitives.size() << "," << std::endl;
        std::cout << "    \"vertices\": " << character_.totalVertices << "," << std::endl;
        std::cout << "    \"triangles\": " << character_.totalTriangles << "," << std::endl;
        std::cout << "    \"materials\": " << character_.materialCount << "," << std::endl;
        std::cout << "    \"bones\": " << character_.boneCount << "," << std::endl;
        std::cout << "    \"animDuration\": " << character_.totalAnimDuration << "," << std::endl;
        std::cout << "    \"clips\": [";
        for (size_t i = 0; i < character_.clips.size(); ++i) {
            if (i > 0) std::cout << ", ";
            std::cout << "\"" << character_.clips[i].name << "\"";
        }
        std::cout << "]" << std::endl;
        std::cout << "  }," << std::endl;
        std::cout << "  \"environment\": {" << std::endl;
        std::cout << "    \"loaded\": " << (labEnv_.loaded ? "true" : "false") << "," << std::endl;
        std::cout << "    \"path\": \"" << labEnv_.path << "\"," << std::endl;
        std::cout << "    \"meshes\": " << labEnv_.meshCount << "," << std::endl;
        std::cout << "    \"vertices\": " << labEnv_.totalVertices << "," << std::endl;
        std::cout << "    \"triangles\": " << labEnv_.totalTriangles << "," << std::endl;
        std::cout << "    \"materials\": " << labEnv_.materialCount << std::endl;
        std::cout << "  }," << std::endl;
        std::cout << "  \"collisionCheck\": {\"centerY\": " << centerY << ", \"wallClampedX\": " << wallPos.x << ", \"pillarPushedDist\": " << length(Vec3(pillarPos.x - 4.4f, 0, pillarPos.z - 4.4f)) << "}," << std::endl;
        std::cout << "  \"polyglotCheck\": {\"rustClamp\": " << clampedTest << ", \"rustHash\": " << hashTest << ", \"goPerfTier\": " << tierTest << "}," << std::endl;
        std::cout << "  \"memoryMB\": " << getProcessMemoryMB() << std::endl;
        std::cout << "}" << std::endl;

        return (character_.loaded && labEnv_.loaded && clampedTest == 10.0f) ? 0 : 1;
    }

    void toggleFullscreen() {
        fullscreen_ = !fullscreen_;
        SDL_SetWindowFullscreen(window_, fullscreen_);
    }

    void applyUiAction(UiAction act, bool& running) {
        switch (act) {
            case UiAction::ResumeOrStart: showMenu_ = false; break;
            case UiAction::ToggleCamera:
                camMode_ = (camMode_ == CameraMode::ThirdPerson) ? CameraMode::FreeInspect : CameraMode::ThirdPerson;
                break;
            case UiAction::ToggleFullscreen: toggleFullscreen(); break;
            case UiAction::Quit: running = false; break;
            case UiAction::SelectAnimIdle: character_.playClipByName("Idle"); manualPreview_ = false; break;
            case UiAction::SelectAnimWalk: character_.playClipByName("Walk"); manualPreview_ = true;  break;
            case UiAction::SelectAnimRun:  character_.playClipByName("Run");  manualPreview_ = true;  break;
            case UiAction::SelectAnimTurn: character_.playClipByName("Turn"); manualPreview_ = true;  break;
            case UiAction::SelectAnimWave: character_.playClipByName("Wave"); manualPreview_ = true;  break;
            case UiAction::FovMinus: fov_ = rust_clamp_f32(fov_ - 4.0f, 30.0f, 85.0f); break;
            case UiAction::FovPlus:  fov_ = rust_clamp_f32(fov_ + 4.0f, 30.0f, 85.0f); break;
            case UiAction::DistMinus: camDist_ = rust_clamp_f32(camDist_ - 0.5f, 1.8f, 11.5f); break;
            case UiAction::DistPlus:  camDist_ = rust_clamp_f32(camDist_ + 0.5f, 1.8f, 11.5f); break;
            case UiAction::LightMinus: renderSettings_.lightIntensity = rust_clamp_f32(renderSettings_.lightIntensity - 0.15f, 0.4f, 2.5f); break;
            case UiAction::LightPlus:  renderSettings_.lightIntensity = rust_clamp_f32(renderSettings_.lightIntensity + 0.15f, 0.4f, 2.5f); break;
            case UiAction::EmissiveMinus: renderSettings_.emissiveBoost = rust_clamp_f32(renderSettings_.emissiveBoost - 0.25f, 0.4f, 4.0f); break;
            case UiAction::EmissivePlus:  renderSettings_.emissiveBoost = rust_clamp_f32(renderSettings_.emissiveBoost + 0.25f, 0.4f, 4.0f); break;
            case UiAction::ToggleVSync:
                renderSettings_.vsync = !renderSettings_.vsync;
                SDL_GL_SetSwapInterval(opt_.useGdiPresent ? 0 : (renderSettings_.vsync ? 1 : 0));
                break;
            case UiAction::ToggleWireframe:
                renderSettings_.wireframe = !renderSettings_.wireframe;
                break;
            default: break;
        }
    }

    void cleanup() {
        if (character_.loaded) renderer_.destroyModel(character_);
        if (labEnv_.loaded) renderer_.destroyModel(labEnv_);
        hud_.shutdown();
        renderer_.shutdown();
        if (glCtx_) { SDL_GL_DestroyContext(glCtx_); glCtx_ = nullptr; }
        if (window_) { SDL_DestroyWindow(window_); window_ = nullptr; }
        SDL_Quit();
    }

    CliOptions opt_;
    SDL_Window* window_ = nullptr;
    SDL_GLContext glCtx_ = nullptr;
    Renderer3D renderer_;
    HudUI hud_;
    RenderSettings renderSettings_;
    GlbModel character_;
    GlbModel labEnv_;

    CameraMode camMode_ = CameraMode::ThirdPerson;
    Vec3 charPos_{0.0f, 0.08f, 0.0f};
    float charYawDeg_ = 0.0f;
    Vec3 freeTarget_{0.0f, 1.05f, 0.0f};

    float camYawDeg_ = 28.0f;
    float camPitchDeg_ = 14.0f;
    float camDist_ = 4.2f;
    float smoothCamYaw_ = 28.0f;
    float smoothCamPitch_ = 14.0f;
    float smoothCamDist_ = 4.2f;
    float fov_ = 50.0f;

    bool showMenu_ = true;
    bool showInspector_ = true;
    bool fullscreen_ = false;
    bool dragging_ = false;
    bool manualPreview_ = false;
    float mouseX_ = 0.0f, mouseY_ = 0.0f;
    float fpsSmooth_ = 60.0f;
    std::vector<uint8_t> gdiPixels_;
};

} // namespace kr3d
