#pragma once
#include "math3d.hpp"
#include <cstdint>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>
#include <unordered_map>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <cctype>
#include <cstdlib>

namespace kr3d {

constexpr int MAX_BONES = 96;

// ============================================================================
// Compact Self-Contained JSON Parser (zero external dependencies)
// ============================================================================
struct JsonValue {
    enum Type { Null, Bool, Number, String, Array, Object };
    Type type = Null;
    bool boolVal = false;
    double numVal = 0.0;
    std::string strVal;
    std::vector<JsonValue> arrVal;
    std::unordered_map<std::string, JsonValue> objVal;

    bool isObject() const { return type == Object; }
    bool isArray() const { return type == Array; }
    bool isString() const { return type == String; }
    bool isNumber() const { return type == Number; }

    bool has(const char* key) const {
        return type == Object && objVal.find(key) != objVal.end();
    }

    const JsonValue& at(const char* key) const {
        static const JsonValue kNull;
        if (type != Object) return kNull;
        auto it = objVal.find(key);
        return (it != objVal.end()) ? it->second : kNull;
    }

    const JsonValue& at(size_t idx) const {
        static const JsonValue kNull;
        if (type != Array || idx >= arrVal.size()) return kNull;
        return arrVal[idx];
    }

    const JsonValue& at(int idx) const {
        return (idx >= 0) ? at(static_cast<size_t>(idx)) : at(static_cast<size_t>(arrVal.size()));
    }

    size_t size() const {
        if (type == Array) return arrVal.size();
        if (type == Object) return objVal.size();
        return 0;
    }

    int asInt(int def = 0) const {
        return (type == Number) ? static_cast<int>(std::llround(numVal)) : def;
    }

    float asFloat(float def = 0.0f) const {
        return (type == Number) ? static_cast<float>(numVal) : def;
    }

    double asDouble(double def = 0.0) const {
        return (type == Number) ? numVal : def;
    }

    std::string asString(const std::string& def = "") const {
        return (type == String) ? strVal : def;
    }

    bool asBool(bool def = false) const {
        return (type == Bool) ? boolVal : def;
    }
};

class JsonParser {
public:
    explicit JsonParser(const char* src, size_t len) : p_(src), end_(src + len) {}

    bool parse(JsonValue& out, std::string& err) {
        skipWs();
        if (!parseValue(out, err, 0)) return false;
        skipWs();
        return true;
    }

private:
    const char* p_;
    const char* end_;

    void skipWs() {
        while (p_ < end_ && (*p_ == ' ' || *p_ == '\t' || *p_ == '\r' || *p_ == '\n')) ++p_;
    }

    bool parseValue(JsonValue& out, std::string& err, int depth) {
        if (depth > 128) { err = "JSON nesting too deep"; return false; }
        skipWs();
        if (p_ >= end_) { err = "Unexpected EOF"; return false; }
        char c = *p_;
        if (c == '{') return parseObject(out, err, depth + 1);
        if (c == '[') return parseArray(out, err, depth + 1);
        if (c == '"') {
            out.type = JsonValue::String;
            return parseString(out.strVal, err);
        }
        if (c == 't' && end_ - p_ >= 4 && std::memcmp(p_, "true", 4) == 0) {
            p_ += 4; out.type = JsonValue::Bool; out.boolVal = true; return true;
        }
        if (c == 'f' && end_ - p_ >= 5 && std::memcmp(p_, "false", 5) == 0) {
            p_ += 5; out.type = JsonValue::Bool; out.boolVal = false; return true;
        }
        if (c == 'n' && end_ - p_ >= 4 && std::memcmp(p_, "null", 4) == 0) {
            p_ += 4; out.type = JsonValue::Null; return true;
        }
        if (c == '-' || (c >= '0' && c <= '9')) return parseNumber(out, err);
        err = std::string("Unexpected JSON token: ") + c;
        return false;
    }

    bool parseString(std::string& s, std::string& err) {
        if (*p_ != '"') { err = "Expected quote"; return false; }
        ++p_;
        s.clear();
        while (p_ < end_) {
            char c = *p_++;
            if (c == '"') return true;
            if (c == '\\') {
                if (p_ >= end_) { err = "Bad escape"; return false; }
                char e = *p_++;
                switch (e) {
                    case '"': s.push_back('"'); break;
                    case '\\': s.push_back('\\'); break;
                    case '/': s.push_back('/'); break;
                    case 'b': s.push_back('\b'); break;
                    case 'f': s.push_back('\f'); break;
                    case 'n': s.push_back('\n'); break;
                    case 'r': s.push_back('\r'); break;
                    case 't': s.push_back('\t'); break;
                    case 'u': {
                        if (end_ - p_ < 4) { err = "Short \\u escape"; return false; }
                        unsigned code = 0;
                        for (int i = 0; i < 4; ++i) {
                            char h = p_[i];
                            code <<= 4;
                            if (h >= '0' && h <= '9') code |= (h - '0');
                            else if (h >= 'a' && h <= 'f') code |= (10 + h - 'a');
                            else if (h >= 'A' && h <= 'F') code |= (10 + h - 'A');
                        }
                        p_ += 4;
                        s.push_back(code < 128 ? static_cast<char>(code) : '?');
                        break;
                    }
                    default: s.push_back(e); break;
                }
            } else {
                s.push_back(c);
            }
        }
        err = "Unterminated string";
        return false;
    }

    bool parseNumber(JsonValue& out, std::string& err) {
        const char* start = p_;
        if (*p_ == '-') ++p_;
        while (p_ < end_ && *p_ >= '0' && *p_ <= '9') ++p_;
        if (p_ < end_ && *p_ == '.') {
            ++p_;
            while (p_ < end_ && *p_ >= '0' && *p_ <= '9') ++p_;
        }
        if (p_ < end_ && (*p_ == 'e' || *p_ == 'E')) {
            ++p_;
            if (p_ < end_ && (*p_ == '+' || *p_ == '-')) ++p_;
            while (p_ < end_ && *p_ >= '0' && *p_ <= '9') ++p_;
        }
        std::string tmp(start, p_);
        char* endPtr = nullptr;
        out.numVal = std::strtod(tmp.c_str(), &endPtr);
        if (endPtr == tmp.c_str()) { err = "Invalid number"; return false; }
        out.type = JsonValue::Number;
        return true;
    }

    bool parseArray(JsonValue& out, std::string& err, int depth) {
        ++p_; // skip '['
        out.type = JsonValue::Array;
        skipWs();
        if (p_ < end_ && *p_ == ']') { ++p_; return true; }
        while (p_ < end_) {
            JsonValue elem;
            if (!parseValue(elem, err, depth)) return false;
            out.arrVal.push_back(std::move(elem));
            skipWs();
            if (p_ < end_ && *p_ == ',') { ++p_; continue; }
            if (p_ < end_ && *p_ == ']') { ++p_; return true; }
            err = "Expected ',' or ']' in array";
            return false;
        }
        err = "Unterminated array";
        return false;
    }

    bool parseObject(JsonValue& out, std::string& err, int depth) {
        ++p_; // skip '{'
        out.type = JsonValue::Object;
        skipWs();
        if (p_ < end_ && *p_ == '}') { ++p_; return true; }
        while (p_ < end_) {
            skipWs();
            std::string key;
            if (!parseString(key, err)) return false;
            skipWs();
            if (p_ >= end_ || *p_ != ':') { err = "Expected ':' in object"; return false; }
            ++p_;
            JsonValue val;
            if (!parseValue(val, err, depth)) return false;
            out.objVal.emplace(std::move(key), std::move(val));
            skipWs();
            if (p_ < end_ && *p_ == ',') { ++p_; continue; }
            if (p_ < end_ && *p_ == '}') { ++p_; return true; }
            err = "Expected ',' or '}' in object";
            return false;
        }
        err = "Unterminated object";
        return false;
    }
};

// ============================================================================
// Scene / Mesh / Material / Skin / Animation Data Structures
// ============================================================================
struct Vertex {
    float px = 0.0f, py = 0.0f, pz = 0.0f;
    float nx = 0.0f, ny = 1.0f, nz = 0.0f;
    float u = 0.0f, v = 0.0f;
    float cr = 1.0f, cg = 1.0f, cb = 1.0f;
    uint16_t j0 = 0, j1 = 0, j2 = 0, j3 = 0;
    float w0 = 0.0f, w1 = 0.0f, w2 = 0.0f, w3 = 0.0f;
};

struct Material {
    std::string name;
    Vec4 baseColor{0.8f, 0.82f, 0.86f, 1.0f};
    float metallic = 0.5f;
    float roughness = 0.4f;
    Vec3 emissive{0.0f, 0.0f, 0.0f};
    bool isEmissiveCyan = false;
    bool doubleSided = false;
};

struct Primitive {
    std::vector<Vertex> vertices;
    std::vector<uint32_t> indices;
    int materialIndex = -1;
    bool hasSkinWeights = false;
    int meshIndex = -1;
    int nodeIndex = -1;
    int skinIndex = -1;
    Mat4 nodeWorldBind;
    // GPU handles (created by renderer)
    uint32_t vao = 0;
    uint32_t vbo = 0;
    uint32_t ebo = 0;
};

struct Node {
    std::string name;
    int parent = -1;
    std::vector<int> children;
    int mesh = -1;
    int skin = -1;
    bool hasMatrix = false;
    Mat4 localMatrix;
    Vec3 restT{0.0f, 0.0f, 0.0f};
    Quat restR = Quat::identity();
    Vec3 restS{1.0f, 1.0f, 1.0f};
};

struct Skin {
    std::string name;
    std::vector<int> joints;
    std::vector<Mat4> inverseBindMatrices;
};

struct AnimSampler {
    std::vector<float> times;
    std::vector<float> values; // flat: 3 floats (T/S) or 4 floats (R) per keyframe
    std::string interpolation = "LINEAR";
};

struct AnimChannel {
    int targetNode = -1;
    int samplerIndex = -1;
    enum Path { Translation, Rotation, Scale, Unknown } path = Unknown;
};

struct AnimClipRaw {
    std::string name;
    float duration = 0.0f;
    std::vector<AnimSampler> samplers;
    std::vector<AnimChannel> channels;
};

struct NamedClip {
    std::string name;
    int rawAnimIndex = 0;
    float startTime = 0.0f;
    float endTime = 0.0f;
    float duration() const { return std::max(0.01f, endTime - startTime); }
};

struct NodePose {
    Vec3 t{0.0f, 0.0f, 0.0f};
    Quat r = Quat::identity();
    Vec3 s{1.0f, 1.0f, 1.0f};
};

struct GlbModel {
    std::string path;
    bool loaded = false;
    std::vector<Material> materials;
    std::vector<Primitive> primitives;
    std::vector<Node> nodes;
    std::vector<int> rootNodes;
    std::vector<Skin> skins;
    std::vector<AnimClipRaw> rawAnimations;
    std::vector<NamedClip> clips;

    // Runtime animation state
    int currentClip = 0;
    float currentTime = 0.0f;
    int prevClip = -1;
    float prevTime = 0.0f;
    float blendTimer = 0.0f;
    float blendDuration = 0.18f;

    std::vector<NodePose> poseA;
    std::vector<NodePose> poseB;
    std::vector<NodePose> blendedPose;
    std::vector<Mat4> globalMatrices;
    std::vector<Mat4> boneMatrices; // up to MAX_BONES

    // Stats
    size_t totalVertices = 0;
    size_t totalTriangles = 0;
    size_t meshCount = 0;
    size_t materialCount = 0;
    size_t boneCount = 0;
    float totalAnimDuration = 0.0f;
    Vec3 boundsMin{1e9f, 1e9f, 1e9f};
    Vec3 boundsMax{-1e9f, -1e9f, -1e9f};

    bool hasSkin() const { return !skins.empty() && !skins[0].joints.empty(); }

    void resetStatsAndComputeBounds() {
        totalVertices = 0;
        totalTriangles = 0;
        materialCount = materials.size();
        boneCount = hasSkin() ? skins[0].joints.size() : 0;
        boundsMin = {1e9f, 1e9f, 1e9f};
        boundsMax = {-1e9f, -1e9f, -1e9f};
        for (const auto& p : primitives) {
            totalVertices += p.vertices.size();
            totalTriangles += p.indices.size() / 3;
            for (const auto& v : p.vertices) {
                Vec3 wp = p.hasSkinWeights ? Vec3(v.px, v.py, v.pz) : p.nodeWorldBind.transformPoint({v.px, v.py, v.pz});
                boundsMin = minVec(boundsMin, wp);
                boundsMax = maxVec(boundsMax, wp);
            }
        }
        if (primitives.empty()) {
            boundsMin = {0, 0, 0};
            boundsMax = {0, 0, 0};
        }
    }

    int findClip(const std::string& name) const {
        std::string low;
        low.reserve(name.size());
        for (char c : name) low.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
        for (size_t i = 0; i < clips.size(); ++i) {
            std::string cl;
            cl.reserve(clips[i].name.size());
            for (char c : clips[i].name) cl.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
            if (cl == low || cl.find(low) != std::string::npos) return static_cast<int>(i);
        }
        return -1;
    }

    void playClip(int idx, bool immediate = false) {
        if (clips.empty()) return;
        idx = std::clamp(idx, 0, static_cast<int>(clips.size()) - 1);
        if (idx == currentClip && !immediate) return;
        if (immediate) {
            prevClip = -1;
            blendTimer = blendDuration;
        } else {
            prevClip = currentClip;
            prevTime = currentTime;
            blendTimer = 0.0f;
        }
        currentClip = idx;
        currentTime = 0.0f;
    }

    bool playClipByName(const std::string& name, bool immediate = false) {
        int idx = findClip(name);
        if (idx < 0) return false;
        playClip(idx, immediate);
        return true;
    }

    std::string activeClipName() const {
        if (clips.empty() || currentClip < 0 || currentClip >= static_cast<int>(clips.size())) return "None";
        return clips[currentClip].name;
    }

    void sampleRawClip(int clipIdx, float localTime, std::vector<NodePose>& outPose) const {
        outPose.resize(nodes.size());
        for (size_t i = 0; i < nodes.size(); ++i) {
            outPose[i].t = nodes[i].restT;
            outPose[i].r = nodes[i].restR;
            outPose[i].s = nodes[i].restS;
        }
        if (clipIdx < 0 || clipIdx >= static_cast<int>(clips.size())) return;
        const NamedClip& nc = clips[clipIdx];
        if (nc.rawAnimIndex < 0 || nc.rawAnimIndex >= static_cast<int>(rawAnimations.size())) return;
        const AnimClipRaw& anim = rawAnimations[nc.rawAnimIndex];
        float dur = nc.duration();
        float wrapped = dur > 1e-4f ? std::fmod(std::max(0.0f, localTime), dur) : 0.0f;
        float t = nc.startTime + wrapped;

        for (const auto& ch : anim.channels) {
            if (ch.targetNode < 0 || ch.targetNode >= static_cast<int>(nodes.size())) continue;
            if (ch.samplerIndex < 0 || ch.samplerIndex >= static_cast<int>(anim.samplers.size())) continue;
            const AnimSampler& sp = anim.samplers[ch.samplerIndex];
            if (sp.times.empty() || sp.values.empty()) continue;

            // Find keyframe interval
            size_t k0 = 0, k1 = 0;
            float alpha = 0.0f;
            if (t <= sp.times.front()) {
                k0 = k1 = 0;
            } else if (t >= sp.times.back()) {
                k0 = k1 = sp.times.size() - 1;
            } else {
                auto it = std::upper_bound(sp.times.begin(), sp.times.end(), t);
                k1 = static_cast<size_t>(std::distance(sp.times.begin(), it));
                k0 = (k1 > 0) ? (k1 - 1) : 0;
                float dt = sp.times[k1] - sp.times[k0];
                alpha = (dt > 1e-6f && sp.interpolation != "STEP") ? ((t - sp.times[k0]) / dt) : 0.0f;
            }

            if (ch.path == AnimChannel::Translation) {
                if ((k1 * 3 + 2) < sp.values.size()) {
                    Vec3 a{sp.values[k0*3+0], sp.values[k0*3+1], sp.values[k0*3+2]};
                    Vec3 b{sp.values[k1*3+0], sp.values[k1*3+1], sp.values[k1*3+2]};
                    outPose[ch.targetNode].t = lerp(a, b, alpha);
                }
            } else if (ch.path == AnimChannel::Scale) {
                if ((k1 * 3 + 2) < sp.values.size()) {
                    Vec3 a{sp.values[k0*3+0], sp.values[k0*3+1], sp.values[k0*3+2]};
                    Vec3 b{sp.values[k1*3+0], sp.values[k1*3+1], sp.values[k1*3+2]};
                    outPose[ch.targetNode].s = lerp(a, b, alpha);
                }
            } else if (ch.path == AnimChannel::Rotation) {
                if ((k1 * 4 + 3) < sp.values.size()) {
                    Quat a{sp.values[k0*4+0], sp.values[k0*4+1], sp.values[k0*4+2], sp.values[k0*4+3]};
                    Quat b{sp.values[k1*4+0], sp.values[k1*4+1], sp.values[k1*4+2], sp.values[k1*4+3]};
                    outPose[ch.targetNode].r = slerp(a, b, alpha);
                }
            }
        }
    }

    void updateAnimation(float dt) {
        if (!loaded || nodes.empty()) return;
        currentTime += dt;
        if (prevClip >= 0) {
            prevTime += dt;
            blendTimer += dt;
            if (blendTimer >= blendDuration) {
                prevClip = -1;
            }
        }

        if (!clips.empty()) {
            sampleRawClip(currentClip, currentTime, poseA);
            if (prevClip >= 0) {
                sampleRawClip(prevClip, prevTime, poseB);
                float w = std::clamp(blendTimer / std::max(blendDuration, 0.001f), 0.0f, 1.0f);
                // Smoothstep easing for ultra-fluid transition
                w = w * w * (3.0f - 2.0f * w);
                blendedPose.resize(nodes.size());
                for (size_t i = 0; i < nodes.size(); ++i) {
                    blendedPose[i].t = lerp(poseB[i].t, poseA[i].t, w);
                    blendedPose[i].r = slerp(poseB[i].r, poseA[i].r, w);
                    blendedPose[i].s = lerp(poseB[i].s, poseA[i].s, w);
                }
            } else {
                blendedPose = poseA;
            }
        } else {
            blendedPose.resize(nodes.size());
            for (size_t i = 0; i < nodes.size(); ++i) {
                blendedPose[i].t = nodes[i].restT;
                blendedPose[i].r = nodes[i].restR;
                blendedPose[i].s = nodes[i].restS;
            }
        }

        // Compute world matrices for all nodes
        globalMatrices.assign(nodes.size(), Mat4::identity());
        std::vector<bool> visited(nodes.size(), false);
        auto computeNode = [&](auto&& self, int ni) -> void {
            if (ni < 0 || ni >= static_cast<int>(nodes.size()) || visited[ni]) return;
            visited[ni] = true;
            const Node& nd = nodes[ni];
            Mat4 local = nd.hasMatrix ? nd.localMatrix : Mat4::fromTRS(blendedPose[ni].t, blendedPose[ni].r, blendedPose[ni].s);
            if (nd.parent >= 0 && nd.parent < static_cast<int>(nodes.size())) {
                self(self, nd.parent);
                globalMatrices[ni] = globalMatrices[nd.parent] * local;
            } else {
                globalMatrices[ni] = local;
            }
        };
        for (size_t i = 0; i < nodes.size(); ++i) computeNode(computeNode, static_cast<int>(i));

        // Update GPU skinning bone matrices
        boneMatrices.assign(MAX_BONES, Mat4::identity());
        if (hasSkin()) {
            const Skin& sk = skins[0];
            size_t count = std::min(sk.joints.size(), static_cast<size_t>(MAX_BONES));
            for (size_t j = 0; j < count; ++j) {
                int jn = sk.joints[j];
                if (jn >= 0 && jn < static_cast<int>(globalMatrices.size())) {
                    boneMatrices[j] = globalMatrices[jn] * sk.inverseBindMatrices[j];
                }
            }
        }
    }
};

// ============================================================================
// GLB Binary Loader Helpers
// ============================================================================
namespace detail {

inline uint32_t readU32LE(const uint8_t* p) {
    return uint32_t(p[0]) | (uint32_t(p[1]) << 8) | (uint32_t(p[2]) << 16) | (uint32_t(p[3]) << 24);
}

inline int componentCount(const std::string& type) {
    if (type == "SCALAR") return 1;
    if (type == "VEC2") return 2;
    if (type == "VEC3") return 3;
    if (type == "VEC4") return 4;
    if (type == "MAT4") return 16;
    if (type == "MAT3") return 9;
    if (type == "MAT2") return 4;
    return 1;
}

inline int componentSize(int compType) {
    switch (compType) {
        case 5120: // BYTE
        case 5121: return 1; // UNSIGNED_BYTE
        case 5122: // SHORT
        case 5123: return 2; // UNSIGNED_SHORT
        case 5125: // UNSIGNED_INT
        case 5126: return 4; // FLOAT
        default: return 4;
    }
}

inline float readComponentAsFloat(const uint8_t* ptr, int compType, bool normalized) {
    switch (compType) {
        case 5126: { float v; std::memcpy(&v, ptr, 4); return v; }
        case 5121: { uint8_t v = *ptr; return normalized ? (v / 255.0f) : float(v); }
        case 5123: { uint16_t v; std::memcpy(&v, ptr, 2); return normalized ? (v / 65535.0f) : float(v); }
        case 5120: { int8_t v = *reinterpret_cast<const int8_t*>(ptr); return normalized ? std::max(-1.0f, v / 127.0f) : float(v); }
        case 5122: { int16_t v; std::memcpy(&v, ptr, 2); return normalized ? std::max(-1.0f, v / 32767.0f) : float(v); }
        case 5125: { uint32_t v; std::memcpy(&v, ptr, 4); return float(v); }
        default: return 0.0f;
    }
}

inline uint32_t readComponentAsUint(const uint8_t* ptr, int compType) {
    switch (compType) {
        case 5121: return *ptr;
        case 5123: { uint16_t v; std::memcpy(&v, ptr, 2); return v; }
        case 5125: { uint32_t v; std::memcpy(&v, ptr, 4); return v; }
        default: return 0;
    }
}

struct AccessorView {
    const uint8_t* data = nullptr;
    size_t count = 0;
    int compType = 5126;
    int numComps = 1;
    size_t stride = 0;
    bool normalized = false;
};

inline bool getAccessorView(const JsonValue& gltf, const std::vector<uint8_t>& bin, int accIdx, AccessorView& out) {
    if (accIdx < 0 || !gltf.has("accessors")) return false;
    const JsonValue& accs = gltf.at("accessors");
    if (static_cast<size_t>(accIdx) >= accs.size()) return false;
    const JsonValue& acc = accs.at(static_cast<size_t>(accIdx));
    if (!acc.has("bufferView")) return false;
    int bvIdx = acc.at("bufferView").asInt(-1);
    if (bvIdx < 0 || !gltf.has("bufferViews")) return false;
    const JsonValue& bvs = gltf.at("bufferViews");
    if (static_cast<size_t>(bvIdx) >= bvs.size()) return false;
    const JsonValue& bv = bvs.at(static_cast<size_t>(bvIdx));

    size_t bvOffset = static_cast<size_t>(bv.at("byteOffset").asDouble(0.0));
    size_t accOffset = static_cast<size_t>(acc.at("byteOffset").asDouble(0.0));
    size_t totalOffset = bvOffset + accOffset;
    if (totalOffset >= bin.size()) return false;

    out.data = bin.data() + totalOffset;
    out.count = static_cast<size_t>(acc.at("count").asDouble(0.0));
    out.compType = acc.at("componentType").asInt(5126);
    out.numComps = componentCount(acc.at("type").asString("SCALAR"));
    out.normalized = acc.at("normalized").asBool(false);
    size_t elemSize = static_cast<size_t>(out.numComps * componentSize(out.compType));
    size_t bvStride = static_cast<size_t>(bv.at("byteStride").asDouble(0.0));
    out.stride = bvStride > 0 ? bvStride : elemSize;
    return true;
}

inline bool nameLooksEmissiveCyan(const std::string& name) {
    std::string low;
    low.reserve(name.size());
    for (char c : name) low.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
    return low.find("emissive") != std::string::npos ||
           low.find("cyan") != std::string::npos ||
           low.find("glow") != std::string::npos ||
           low.find("visor") != std::string::npos ||
           low.find("reactor") != std::string::npos ||
           low.find("core") != std::string::npos ||
           low.find("holo") != std::string::npos ||
           low.find("neon") != std::string::npos ||
           low.find("led") != std::string::npos ||
           low.find("light_strip") != std::string::npos ||
           low.find("beacon") != std::string::npos;
}

} // namespace detail

inline bool loadGlb(const std::string& path, GlbModel& model, std::string& err, bool sliceNexusClipsIfSingle = false) {
    model = GlbModel{};
    model.path = path;

    std::ifstream ifs(path, std::ios::binary | std::ios::ate);
    if (!ifs) {
        err = "Failed to open GLB file: " + path;
        return false;
    }
    size_t fileSize = static_cast<size_t>(ifs.tellg());
    if (fileSize < 20) {
        err = "GLB file too small: " + path;
        return false;
    }
    ifs.seekg(0, std::ios::beg);
    std::vector<uint8_t> fileData(fileSize);
    ifs.read(reinterpret_cast<char*>(fileData.data()), fileSize);

    uint32_t magic = detail::readU32LE(fileData.data());
    uint32_t version = detail::readU32LE(fileData.data() + 4);
    if (magic != 0x46546C67) {
        err = "Invalid GLB magic header (expected glTF binary)";
        return false;
    }
    if (version != 2) {
        err = "Unsupported glTF version: " + std::to_string(version);
        return false;
    }

    size_t offset = 12;
    const char* jsonPtr = nullptr;
    size_t jsonLen = 0;
    std::vector<uint8_t> bin;

    while (offset + 8 <= fileSize) {
        uint32_t chunkLen = detail::readU32LE(fileData.data() + offset);
        uint32_t chunkType = detail::readU32LE(fileData.data() + offset + 4);
        offset += 8;
        if (offset + chunkLen > fileSize) break;
        if (chunkType == 0x4E4F534A) { // JSON
            jsonPtr = reinterpret_cast<const char*>(fileData.data() + offset);
            jsonLen = chunkLen;
        } else if (chunkType == 0x004E4942) { // BIN
            bin.assign(fileData.begin() + offset, fileData.begin() + offset + chunkLen);
        }
        offset += chunkLen;
    }

    if (!jsonPtr || jsonLen == 0) {
        err = "Missing JSON chunk in GLB";
        return false;
    }

    JsonValue gltf;
    JsonParser parser(jsonPtr, jsonLen);
    if (!parser.parse(gltf, err)) {
        err = "JSON parse error in GLB: " + err;
        return false;
    }

    // ---- Materials ----
    if (gltf.has("materials")) {
        const JsonValue& mats = gltf.at("materials");
        model.materials.reserve(mats.size());
        for (size_t i = 0; i < mats.size(); ++i) {
            const JsonValue& jm = mats.at(i);
            Material m;
            m.name = jm.at("name").asString("Mat_" + std::to_string(i));
            m.doubleSided = jm.at("doubleSided").asBool(false);
            if (jm.has("pbrMetallicRoughness")) {
                const JsonValue& pbr = jm.at("pbrMetallicRoughness");
                if (pbr.has("baseColorFactor") && pbr.at("baseColorFactor").size() >= 4) {
                    const auto& bc = pbr.at("baseColorFactor");
                    m.baseColor = {bc.at(0).asFloat(0.8f), bc.at(1).asFloat(0.8f), bc.at(2).asFloat(0.8f), bc.at(3).asFloat(1.0f)};
                }
                m.metallic = pbr.at("metallicFactor").asFloat(0.5f);
                m.roughness = pbr.at("roughnessFactor").asFloat(0.45f);
            }
            if (jm.has("emissiveFactor") && jm.at("emissiveFactor").size() >= 3) {
                const auto& ef = jm.at("emissiveFactor");
                m.emissive = {ef.at(0).asFloat(0.0f), ef.at(1).asFloat(0.0f), ef.at(2).asFloat(0.0f)};
            }
            float emLum = m.emissive.x + m.emissive.y + m.emissive.z;
            if (detail::nameLooksEmissiveCyan(m.name) || (emLum > 0.1f && m.emissive.z >= m.emissive.x)) {
                m.isEmissiveCyan = true;
                if (emLum < 0.05f) {
                    m.emissive = {0.0f, 0.85f, 1.0f};
                }
            }
            model.materials.push_back(std::move(m));
        }
    }

    // ---- Nodes ----
    if (gltf.has("nodes")) {
        const JsonValue& jnodes = gltf.at("nodes");
        model.nodes.resize(jnodes.size());
        for (size_t i = 0; i < jnodes.size(); ++i) {
            const JsonValue& jn = jnodes.at(i);
            Node& nd = model.nodes[i];
            nd.name = jn.at("name").asString("Node_" + std::to_string(i));
            nd.mesh = jn.at("mesh").asInt(-1);
            nd.skin = jn.at("skin").asInt(-1);
            if (jn.has("matrix") && jn.at("matrix").size() == 16) {
                nd.hasMatrix = true;
                for (int k = 0; k < 16; ++k) nd.localMatrix.m[k] = jn.at("matrix").at(k).asFloat(0.0f);
            } else {
                if (jn.has("translation") && jn.at("translation").size() >= 3) {
                    nd.restT = {jn.at("translation").at(0).asFloat(), jn.at("translation").at(1).asFloat(), jn.at("translation").at(2).asFloat()};
                }
                if (jn.has("rotation") && jn.at("rotation").size() >= 4) {
                    nd.restR = normalize({jn.at("rotation").at(0).asFloat(), jn.at("rotation").at(1).asFloat(), jn.at("rotation").at(2).asFloat(), jn.at("rotation").at(3).asFloat(1.0f)});
                }
                if (jn.has("scale") && jn.at("scale").size() >= 3) {
                    nd.restS = {jn.at("scale").at(0).asFloat(1.0f), jn.at("scale").at(1).asFloat(1.0f), jn.at("scale").at(2).asFloat(1.0f)};
                }
            }
            if (jn.has("children")) {
                const JsonValue& ch = jn.at("children");
                for (size_t c = 0; c < ch.size(); ++c) {
                    int ci = ch.at(c).asInt(-1);
                    if (ci >= 0 && ci < static_cast<int>(jnodes.size())) {
                        nd.children.push_back(ci);
                    }
                }
            }
        }
        // Assign parents
        for (size_t i = 0; i < model.nodes.size(); ++i) {
            for (int ci : model.nodes[i].children) {
                model.nodes[ci].parent = static_cast<int>(i);
            }
        }
        for (size_t i = 0; i < model.nodes.size(); ++i) {
            if (model.nodes[i].parent < 0) model.rootNodes.push_back(static_cast<int>(i));
        }
    }

    // Compute bind-pose world matrices for static nodes
    std::vector<Mat4> bindWorld(model.nodes.size(), Mat4::identity());
    std::vector<bool> visBind(model.nodes.size(), false);
    auto computeBind = [&](auto&& self, int ni) -> void {
        if (ni < 0 || ni >= static_cast<int>(model.nodes.size()) || visBind[ni]) return;
        visBind[ni] = true;
        const Node& nd = model.nodes[ni];
        Mat4 local = nd.hasMatrix ? nd.localMatrix : Mat4::fromTRS(nd.restT, nd.restR, nd.restS);
        if (nd.parent >= 0) {
            self(self, nd.parent);
            bindWorld[ni] = bindWorld[nd.parent] * local;
        } else {
            bindWorld[ni] = local;
        }
    };
    for (size_t i = 0; i < model.nodes.size(); ++i) computeBind(computeBind, static_cast<int>(i));

    // ---- Skins ----
    if (gltf.has("skins")) {
        const JsonValue& jskins = gltf.at("skins");
        for (size_t s = 0; s < jskins.size(); ++s) {
            const JsonValue& js = jskins.at(s);
            Skin sk;
            sk.name = js.at("name").asString("Skin_" + std::to_string(s));
            if (js.has("joints")) {
                const auto& jj = js.at("joints");
                for (size_t k = 0; k < jj.size(); ++k) sk.joints.push_back(jj.at(k).asInt(-1));
            }
            sk.inverseBindMatrices.assign(sk.joints.size(), Mat4::identity());
            if (js.has("inverseBindMatrices")) {
                detail::AccessorView ibmView;
                if (detail::getAccessorView(gltf, bin, js.at("inverseBindMatrices").asInt(-1), ibmView)) {
                    size_t n = std::min(ibmView.count, sk.joints.size());
                    for (size_t k = 0; k < n; ++k) {
                        const uint8_t* ptr = ibmView.data + k * ibmView.stride;
                        for (int e = 0; e < 16; ++e) {
                            sk.inverseBindMatrices[k].m[e] = detail::readComponentAsFloat(ptr + e * 4, ibmView.compType, false);
                        }
                    }
                }
            }
            model.skins.push_back(std::move(sk));
        }
    }

    // ---- Meshes & Primitives (instantiated by nodes) ----
    if (gltf.has("meshes")) {
        const JsonValue& jmeshes = gltf.at("meshes");
        model.meshCount = jmeshes.size();

        auto appendMeshForNode = [&](int meshIdx, int nodeIdx, int skinIdx) {
            if (meshIdx < 0 || static_cast<size_t>(meshIdx) >= jmeshes.size()) return;
            const JsonValue& jm = jmeshes.at(static_cast<size_t>(meshIdx));
            if (!jm.has("primitives")) return;
            const JsonValue& jprims = jm.at("primitives");

            for (size_t p = 0; p < jprims.size(); ++p) {
                const JsonValue& jp = jprims.at(p);
                if (!jp.has("attributes")) continue;
                const JsonValue& attrs = jp.at("attributes");
                if (!attrs.has("POSITION")) continue;

                detail::AccessorView posV, normV, uvV, colV, jntV, wgtV;
                if (!detail::getAccessorView(gltf, bin, attrs.at("POSITION").asInt(-1), posV)) continue;
                bool hasNorm = attrs.has("NORMAL") && detail::getAccessorView(gltf, bin, attrs.at("NORMAL").asInt(-1), normV);
                bool hasUV = attrs.has("TEXCOORD_0") && detail::getAccessorView(gltf, bin, attrs.at("TEXCOORD_0").asInt(-1), uvV);
                bool hasCol = attrs.has("COLOR_0") && detail::getAccessorView(gltf, bin, attrs.at("COLOR_0").asInt(-1), colV);
                bool hasJnt = attrs.has("JOINTS_0") && detail::getAccessorView(gltf, bin, attrs.at("JOINTS_0").asInt(-1), jntV);
                bool hasWgt = attrs.has("WEIGHTS_0") && detail::getAccessorView(gltf, bin, attrs.at("WEIGHTS_0").asInt(-1), wgtV);

                Primitive prim;
                prim.materialIndex = jp.at("material").asInt(-1);
                prim.meshIndex = meshIdx;
                prim.nodeIndex = nodeIdx;
                prim.skinIndex = skinIdx;
                prim.hasSkinWeights = (hasJnt && hasWgt && skinIdx >= 0 && model.hasSkin());
                prim.nodeWorldBind = (nodeIdx >= 0 && nodeIdx < static_cast<int>(bindWorld.size())) ? bindWorld[nodeIdx] : Mat4::identity();
                prim.vertices.resize(posV.count);

                for (size_t i = 0; i < posV.count; ++i) {
                    Vertex& v = prim.vertices[i];
                    const uint8_t* pp = posV.data + i * posV.stride;
                    v.px = detail::readComponentAsFloat(pp + 0, posV.compType, posV.normalized);
                    v.py = detail::readComponentAsFloat(pp + 4, posV.compType, posV.normalized);
                    v.pz = detail::readComponentAsFloat(pp + 8, posV.compType, posV.normalized);

                    if (hasNorm && i < normV.count) {
                        const uint8_t* np = normV.data + i * normV.stride;
                        v.nx = detail::readComponentAsFloat(np + 0, normV.compType, normV.normalized);
                        v.ny = detail::readComponentAsFloat(np + 4, normV.compType, normV.normalized);
                        v.nz = detail::readComponentAsFloat(np + 8, normV.compType, normV.normalized);
                    }
                    if (hasUV && i < uvV.count) {
                        const uint8_t* up = uvV.data + i * uvV.stride;
                        v.u = detail::readComponentAsFloat(up + 0, uvV.compType, uvV.normalized);
                        v.v = detail::readComponentAsFloat(up + 4, uvV.compType, uvV.normalized);
                    }
                    if (hasCol && i < colV.count) {
                        const uint8_t* cp = colV.data + i * colV.stride;
                        int cs = detail::componentSize(colV.compType);
                        v.cr = detail::readComponentAsFloat(cp + 0 * cs, colV.compType, colV.normalized);
                        v.cg = detail::readComponentAsFloat(cp + 1 * cs, colV.compType, colV.normalized);
                        v.cb = detail::readComponentAsFloat(cp + 2 * cs, colV.compType, colV.normalized);
                    }
                    if (prim.hasSkinWeights && i < jntV.count && i < wgtV.count) {
                        const uint8_t* jptr = jntV.data + i * jntV.stride;
                        int js = detail::componentSize(jntV.compType);
                        v.j0 = static_cast<uint16_t>(detail::readComponentAsUint(jptr + 0 * js, jntV.compType));
                        v.j1 = static_cast<uint16_t>(detail::readComponentAsUint(jptr + 1 * js, jntV.compType));
                        v.j2 = static_cast<uint16_t>(detail::readComponentAsUint(jptr + 2 * js, jntV.compType));
                        v.j3 = static_cast<uint16_t>(detail::readComponentAsUint(jptr + 3 * js, jntV.compType));

                        const uint8_t* wptr = wgtV.data + i * wgtV.stride;
                        int ws = detail::componentSize(wgtV.compType);
                        v.w0 = detail::readComponentAsFloat(wptr + 0 * ws, wgtV.compType, wgtV.normalized);
                        v.w1 = detail::readComponentAsFloat(wptr + 1 * ws, wgtV.compType, wgtV.normalized);
                        v.w2 = detail::readComponentAsFloat(wptr + 2 * ws, wgtV.compType, wgtV.normalized);
                        v.w3 = detail::readComponentAsFloat(wptr + 3 * ws, wgtV.compType, wgtV.normalized);
                        float wsum = v.w0 + v.w1 + v.w2 + v.w3;
                        if (wsum > 1e-5f) {
                            v.w0 /= wsum; v.w1 /= wsum; v.w2 /= wsum; v.w3 /= wsum;
                        } else {
                            v.w0 = 1.0f; v.w1 = v.w2 = v.w3 = 0.0f;
                        }
                    } else {
                        v.w0 = 1.0f;
                    }
                }

                // Indices
                if (jp.has("indices")) {
                    detail::AccessorView idxV;
                    if (detail::getAccessorView(gltf, bin, jp.at("indices").asInt(-1), idxV)) {
                        prim.indices.resize(idxV.count);
                        for (size_t i = 0; i < idxV.count; ++i) {
                            prim.indices[i] = detail::readComponentAsUint(idxV.data + i * idxV.stride, idxV.compType);
                        }
                    }
                } else {
                    prim.indices.resize(posV.count);
                    for (size_t i = 0; i < posV.count; ++i) prim.indices[i] = static_cast<uint32_t>(i);
                }

                // Generate flat normals if missing
                if (!hasNorm && prim.indices.size() >= 3) {
                    for (size_t i = 0; i + 2 < prim.indices.size(); i += 3) {
                        auto& a = prim.vertices[prim.indices[i + 0]];
                        auto& b = prim.vertices[prim.indices[i + 1]];
                        auto& c = prim.vertices[prim.indices[i + 2]];
                        Vec3 e1{b.px - a.px, b.py - a.py, b.pz - a.pz};
                        Vec3 e2{c.px - a.px, c.py - a.py, c.pz - a.pz};
                        Vec3 n = normalize(cross(e1, e2));
                        a.nx = b.nx = c.nx = n.x;
                        a.ny = b.ny = c.ny = n.y;
                        a.nz = b.nz = c.nz = n.z;
                    }
                }

                model.primitives.push_back(std::move(prim));
            }
        };

        bool anyNodeReferencedMesh = false;
        for (size_t ni = 0; ni < model.nodes.size(); ++ni) {
            if (model.nodes[ni].mesh >= 0) {
                anyNodeReferencedMesh = true;
                appendMeshForNode(model.nodes[ni].mesh, static_cast<int>(ni), model.nodes[ni].skin);
            }
        }
        if (!anyNodeReferencedMesh) {
            for (size_t mi = 0; mi < jmeshes.size(); ++mi) {
                appendMeshForNode(static_cast<int>(mi), -1, -1);
            }
        }
    }

    // ---- Animations ----
    if (gltf.has("animations")) {
        const JsonValue& janims = gltf.at("animations");
        for (size_t ai = 0; ai < janims.size(); ++ai) {
            const JsonValue& ja = janims.at(ai);
            AnimClipRaw raw;
            raw.name = ja.at("name").asString("Anim_" + std::to_string(ai));

            if (ja.has("samplers")) {
                const JsonValue& jsamps = ja.at("samplers");
                for (size_t si = 0; si < jsamps.size(); ++si) {
                    const JsonValue& js = jsamps.at(si);
                    AnimSampler sp;
                    sp.interpolation = js.at("interpolation").asString("LINEAR");
                    detail::AccessorView inV, outV;
                    if (detail::getAccessorView(gltf, bin, js.at("input").asInt(-1), inV)) {
                        sp.times.resize(inV.count);
                        for (size_t k = 0; k < inV.count; ++k) {
                            sp.times[k] = detail::readComponentAsFloat(inV.data + k * inV.stride, inV.compType, false);
                        }
                        if (!sp.times.empty()) {
                            raw.duration = std::max(raw.duration, sp.times.back());
                        }
                    }
                    if (detail::getAccessorView(gltf, bin, js.at("output").asInt(-1), outV)) {
                        sp.values.resize(outV.count * outV.numComps);
                        int cs = detail::componentSize(outV.compType);
                        for (size_t k = 0; k < outV.count; ++k) {
                            const uint8_t* ptr = outV.data + k * outV.stride;
                            for (int c = 0; c < outV.numComps; ++c) {
                                sp.values[k * outV.numComps + c] = detail::readComponentAsFloat(ptr + c * cs, outV.compType, outV.normalized);
                            }
                        }
                    }
                    raw.samplers.push_back(std::move(sp));
                }
            }

            if (ja.has("channels")) {
                const JsonValue& jchans = ja.at("channels");
                for (size_t ci = 0; ci < jchans.size(); ++ci) {
                    const JsonValue& jc = jchans.at(ci);
                    AnimChannel ch;
                    ch.samplerIndex = jc.at("sampler").asInt(-1);
                    if (jc.has("target")) {
                        const JsonValue& tgt = jc.at("target");
                        ch.targetNode = tgt.at("node").asInt(-1);
                        std::string p = tgt.at("path").asString("");
                        if (p == "translation") ch.path = AnimChannel::Translation;
                        else if (p == "rotation") ch.path = AnimChannel::Rotation;
                        else if (p == "scale") ch.path = AnimChannel::Scale;
                    }
                    if (ch.targetNode >= 0 && ch.samplerIndex >= 0 && ch.path != AnimChannel::Unknown) {
                        raw.channels.push_back(ch);
                    }
                }
            }

            model.totalAnimDuration = std::max(model.totalAnimDuration, raw.duration);
            model.rawAnimations.push_back(std::move(raw));
        }
    }

    // ---- Build Named Clips (Multi-Clip GLB or KR-NEXUS Single-Clip Auto-Slicing) ----
    if (model.rawAnimations.size() >= 2) {
        for (size_t i = 0; i < model.rawAnimations.size(); ++i) {
            model.clips.push_back({model.rawAnimations[i].name, static_cast<int>(i), 0.0f, model.rawAnimations[i].duration});
        }
    } else if (model.rawAnimations.size() == 1) {
        float dur = model.rawAnimations[0].duration;
        if (sliceNexusClipsIfSingle && dur >= 5.5f) {
            // Exact frame ranges exported by Blender @ 24fps
            model.clips.push_back({"Idle", 0, 0.000f, std::min(2.000f, dur)});
            model.clips.push_back({"Walk", 0, 2.125f, std::min(3.083f, dur)});
            model.clips.push_back({"Run",  0, 3.208f, std::min(3.833f, dur)});
            model.clips.push_back({"Turn", 0, 3.958f, std::min(5.250f, dur)});
            model.clips.push_back({"Wave", 0, 5.375f, std::min(7.333f, dur)});
        } else {
            model.clips.push_back({model.rawAnimations[0].name, 0, 0.0f, dur});
        }
    }

    model.loaded = true;
    model.resetStatsAndComputeBounds();
    model.updateAnimation(0.0f);
    return true;
}

} // namespace kr3d
