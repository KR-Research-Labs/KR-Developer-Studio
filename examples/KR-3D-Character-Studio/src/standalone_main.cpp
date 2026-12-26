#include <SDL3/SDL.h>
#include <SDL3/SDL_main.h>
#include <cstdint>
#include "src/studio_app.hpp"

extern "C" {
    float rust_clamp_f32(float v, float lo, float hi) {
        return (v < lo) ? lo : ((v > hi) ? hi : v);
    }
    uint32_t rust_hash_telemetry(int32_t frame, int32_t anim_id) {
        uint32_t f = static_cast<uint32_t>(frame);
        uint32_t a = static_cast<uint32_t>(anim_id) * 2654435761u;
        return (f * 2246822519u) ^ a;
    }
    int32_t go_eval_perf_tier(float fps) {
        if (fps >= 55.0f) return 2;
        if (fps >= 28.0f) return 1;
        return 0;
    }
}

int main(int argc, char* argv[]) {
    kr3d::StudioApp app;
    return app.run(argc, argv);
}
