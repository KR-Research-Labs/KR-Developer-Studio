#pragma once
#include <SDL3/SDL.h>
#include <SDL3/SDL_opengl.h>
#include <cstdint>
#include <cstddef>
#include <iostream>

#ifndef GL_ARRAY_BUFFER
#define GL_ARRAY_BUFFER                   0x8892
#define GL_ELEMENT_ARRAY_BUFFER           0x8893
#define GL_STATIC_DRAW                    0x88E4
#define GL_DYNAMIC_DRAW                   0x88E8
#define GL_FRAGMENT_SHADER                0x8B30
#define GL_VERTEX_SHADER                  0x8B31
#define GL_COMPILE_STATUS                 0x8B81
#define GL_LINK_STATUS                    0x8B82
#define GL_INFO_LOG_LENGTH                0x8B84
#define GL_TEXTURE0                       0x84C0
#define GL_CLAMP_TO_EDGE                  0x812F
#define GL_MULTISAMPLE                    0x809D
#define GL_MAJOR_VERSION                  0x821B
#define GL_MINOR_VERSION                  0x821C
#define GL_SHADING_LANGUAGE_VERSION       0x8B8C
#define GL_BGRA                           0x80E1
#define GL_NUM_EXTENSIONS                 0x821D
#define GL_FRAMEBUFFER                    0x8D40
#define GL_COLOR_ATTACHMENT0              0x8CE0
#endif

namespace kr3d {

struct GLProcs {
    using PFN_glGenVertexArrays = void (APIENTRY*)(GLsizei, GLuint*);
    using PFN_glBindVertexArray = void (APIENTRY*)(GLuint);
    using PFN_glDeleteVertexArrays = void (APIENTRY*)(GLsizei, const GLuint*);

    using PFN_glGenBuffers = void (APIENTRY*)(GLsizei, GLuint*);
    using PFN_glBindBuffer = void (APIENTRY*)(GLenum, GLuint);
    using PFN_glBufferData = void (APIENTRY*)(GLenum, ptrdiff_t, const void*, GLenum);
    using PFN_glBufferSubData = void (APIENTRY*)(GLenum, ptrdiff_t, ptrdiff_t, const void*);
    using PFN_glDeleteBuffers = void (APIENTRY*)(GLsizei, const GLuint*);

    using PFN_glEnableVertexAttribArray = void (APIENTRY*)(GLuint);
    using PFN_glVertexAttribPointer = void (APIENTRY*)(GLuint, GLint, GLenum, GLboolean, GLsizei, const void*);
    using PFN_glVertexAttribIPointer = void (APIENTRY*)(GLuint, GLint, GLenum, GLsizei, const void*);

    using PFN_glCreateShader = GLuint (APIENTRY*)(GLenum);
    using PFN_glShaderSource = void (APIENTRY*)(GLuint, GLsizei, const char* const*, const GLint*);
    using PFN_glCompileShader = void (APIENTRY*)(GLuint);
    using PFN_glGetShaderiv = void (APIENTRY*)(GLuint, GLenum, GLint*);
    using PFN_glGetShaderInfoLog = void (APIENTRY*)(GLuint, GLsizei, GLsizei*, char*);
    using PFN_glDeleteShader = void (APIENTRY*)(GLuint);

    using PFN_glCreateProgram = GLuint (APIENTRY*)();
    using PFN_glAttachShader = void (APIENTRY*)(GLuint, GLuint);
    using PFN_glLinkProgram = void (APIENTRY*)(GLuint);
    using PFN_glGetProgramiv = void (APIENTRY*)(GLuint, GLenum, GLint*);
    using PFN_glGetProgramInfoLog = void (APIENTRY*)(GLuint, GLsizei, GLsizei*, char*);
    using PFN_glUseProgram = void (APIENTRY*)(GLuint);
    using PFN_glDeleteProgram = void (APIENTRY*)(GLuint);

    using PFN_glGetUniformLocation = GLint (APIENTRY*)(GLuint, const char*);
    using PFN_glUniform1i = void (APIENTRY*)(GLint, GLint);
    using PFN_glUniform1f = void (APIENTRY*)(GLint, GLfloat);
    using PFN_glUniform2f = void (APIENTRY*)(GLint, GLfloat, GLfloat);
    using PFN_glUniform3f = void (APIENTRY*)(GLint, GLfloat, GLfloat, GLfloat);
    using PFN_glUniform4f = void (APIENTRY*)(GLint, GLfloat, GLfloat, GLfloat, GLfloat);
    using PFN_glUniformMatrix4fv = void (APIENTRY*)(GLint, GLsizei, GLboolean, const GLfloat*);

    using PFN_glActiveTexture = void (APIENTRY*)(GLenum);
    using PFN_glGenerateMipmap = void (APIENTRY*)(GLenum);

    PFN_glGenVertexArrays GenVertexArrays = nullptr;
    PFN_glBindVertexArray BindVertexArray = nullptr;
    PFN_glDeleteVertexArrays DeleteVertexArrays = nullptr;

    PFN_glGenBuffers GenBuffers = nullptr;
    PFN_glBindBuffer BindBuffer = nullptr;
    PFN_glBufferData BufferData = nullptr;
    PFN_glBufferSubData BufferSubData = nullptr;
    PFN_glDeleteBuffers DeleteBuffers = nullptr;

    PFN_glEnableVertexAttribArray EnableVertexAttribArray = nullptr;
    PFN_glVertexAttribPointer VertexAttribPointer = nullptr;
    PFN_glVertexAttribIPointer VertexAttribIPointer = nullptr;

    PFN_glCreateShader CreateShader = nullptr;
    PFN_glShaderSource ShaderSource = nullptr;
    PFN_glCompileShader CompileShader = nullptr;
    PFN_glGetShaderiv GetShaderiv = nullptr;
    PFN_glGetShaderInfoLog GetShaderInfoLog = nullptr;
    PFN_glDeleteShader DeleteShader = nullptr;

    PFN_glCreateProgram CreateProgram = nullptr;
    PFN_glAttachShader AttachShader = nullptr;
    PFN_glLinkProgram LinkProgram = nullptr;
    PFN_glGetProgramiv GetProgramiv = nullptr;
    PFN_glGetProgramInfoLog GetProgramInfoLog = nullptr;
    PFN_glUseProgram UseProgram = nullptr;
    PFN_glDeleteProgram DeleteProgram = nullptr;

    PFN_glGetUniformLocation GetUniformLocation = nullptr;
    PFN_glUniform1i Uniform1i = nullptr;
    PFN_glUniform1f Uniform1f = nullptr;
    PFN_glUniform2f Uniform2f = nullptr;
    PFN_glUniform3f Uniform3f = nullptr;
    PFN_glUniform4f Uniform4f = nullptr;
    PFN_glUniformMatrix4fv UniformMatrix4fv = nullptr;

    PFN_glActiveTexture ActiveTexture = nullptr;
    PFN_glGenerateMipmap GenerateMipmap = nullptr;

    template <typename T>
    bool loadOne(T& fn, const char* name) {
        fn = reinterpret_cast<T>(SDL_GL_GetProcAddress(name));
        if (!fn) {
            std::cerr << "[GL] Missing proc: " << name << std::endl;
            return false;
        }
        return true;
    }

    bool loadAll() {
        bool ok = true;
        ok &= loadOne(GenVertexArrays, "glGenVertexArrays");
        ok &= loadOne(BindVertexArray, "glBindVertexArray");
        ok &= loadOne(DeleteVertexArrays, "glDeleteVertexArrays");

        ok &= loadOne(GenBuffers, "glGenBuffers");
        ok &= loadOne(BindBuffer, "glBindBuffer");
        ok &= loadOne(BufferData, "glBufferData");
        ok &= loadOne(BufferSubData, "glBufferSubData");
        ok &= loadOne(DeleteBuffers, "glDeleteBuffers");

        ok &= loadOne(EnableVertexAttribArray, "glEnableVertexAttribArray");
        ok &= loadOne(VertexAttribPointer, "glVertexAttribPointer");
        ok &= loadOne(VertexAttribIPointer, "glVertexAttribIPointer");

        ok &= loadOne(CreateShader, "glCreateShader");
        ok &= loadOne(ShaderSource, "glShaderSource");
        ok &= loadOne(CompileShader, "glCompileShader");
        ok &= loadOne(GetShaderiv, "glGetShaderiv");
        ok &= loadOne(GetShaderInfoLog, "glGetShaderInfoLog");
        ok &= loadOne(DeleteShader, "glDeleteShader");

        ok &= loadOne(CreateProgram, "glCreateProgram");
        ok &= loadOne(AttachShader, "glAttachShader");
        ok &= loadOne(LinkProgram, "glLinkProgram");
        ok &= loadOne(GetProgramiv, "glGetProgramiv");
        ok &= loadOne(GetProgramInfoLog, "glGetProgramInfoLog");
        ok &= loadOne(UseProgram, "glUseProgram");
        ok &= loadOne(DeleteProgram, "glDeleteProgram");

        ok &= loadOne(GetUniformLocation, "glGetUniformLocation");
        ok &= loadOne(Uniform1i, "glUniform1i");
        ok &= loadOne(Uniform1f, "glUniform1f");
        ok &= loadOne(Uniform2f, "glUniform2f");
        ok &= loadOne(Uniform3f, "glUniform3f");
        ok &= loadOne(Uniform4f, "glUniform4f");
        ok &= loadOne(UniformMatrix4fv, "glUniformMatrix4fv");

        ok &= loadOne(ActiveTexture, "glActiveTexture");
        loadOne(GenerateMipmap, "glGenerateMipmap");
        return ok;
    }
};

inline GLProcs g_gl;

} // namespace kr3d
