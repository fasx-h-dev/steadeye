// Steadeye Camera - shared frame layout between the Steadeye app (writer) and this media source (reader).
// Copyright (C) 2026 Faisal Alfatehi. Part of Steadeye (GPL-2.0-or-later; see the repository LICENSE).
//
// The media source creates a named file mapping in the Global namespace (it runs inside the Windows Frame
// Server service, which may create global objects). The Steadeye app opens it and writes each finished
// 1280x720 BGRA frame after the 64-byte header, then increments `seq`.
#pragma once

#define STEADEYE_FRAME_NAME L"Global\\SteadeyeCameraFrame"
#define STEADEYE_FRAME_MAGIC 0x59455453u   // 'STEY' little endian
#define STEADEYE_FRAME_W 1280
#define STEADEYE_FRAME_H 720
#define STEADEYE_FRAME_HEADER 64
#define STEADEYE_FRAME_BYTES (STEADEYE_FRAME_HEADER + STEADEYE_FRAME_W * STEADEYE_FRAME_H * 4)

#pragma pack(push, 1)
struct SteadeyeFrameHeader
{
	UINT32 magic;           // STEADEYE_FRAME_MAGIC once the writer has written at least one frame
	UINT32 width;           // 1280
	UINT32 height;          // 720
	UINT32 stride;          // bytes per row (width * 4)
	volatile LONG64 seq;    // incremented by the writer after every frame
	UINT64 writerTick;      // GetTickCount64() of the writer at the last frame (informational)
	BYTE reserved[32];
};
#pragma pack(pop)
static_assert(sizeof(SteadeyeFrameHeader) == STEADEYE_FRAME_HEADER, "header must be 64 bytes");
