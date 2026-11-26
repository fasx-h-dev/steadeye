// Based on VCamSample by Simon Mourier (MIT, see camera/LICENSE-VCamSample.txt).
// Modified for Steadeye by Faisal Alfatehi, 2026: frames come from the Steadeye app via shared memory.
#pragma once

class FrameGenerator
{
	UINT _width;
	UINT _height;
	ULONGLONG _frame;
	MFTIME _prevTime;
	UINT _fps;
	HANDLE _deviceHandle;
	wil::com_ptr_nothrow<ID3D11Texture2D> _texture;
	wil::com_ptr_nothrow<ID2D1RenderTarget> _renderTarget;
	wil::com_ptr_nothrow<ID2D1SolidColorBrush> _whiteBrush;
	wil::com_ptr_nothrow<IDWriteTextFormat> _textFormat;
	wil::com_ptr_nothrow<IDWriteFactory> _dwrite;
	wil::com_ptr_nothrow<IMFTransform> _converter;
	wil::com_ptr_nothrow<IWICBitmap> _bitmap;
	wil::com_ptr_nothrow<IMFDXGIDeviceManager> _dxgiManager;

	// Steadeye: frames come from the Steadeye app through shared memory (see SharedFrame.h)
	HANDLE _map;
	const BYTE* _view;
	wil::com_ptr_nothrow<ID2D1Bitmap> _frameBitmap;
	LONG64 _lastSeq;
	ULONGLONG _lastSeqTick;
	ULONGLONG _lastOpenTry;
	void EnsureSharedFrame();
	bool DrawSharedFrame();

	HRESULT CreateRenderTargetResources(UINT width, UINT height);

public:
	FrameGenerator() :
		_width(0),
		_height(0),
		_frame(0),
		_fps(0),
		_deviceHandle(nullptr),
		_prevTime(MFGetSystemTime()),
		_map(nullptr),
		_view(nullptr),
		_lastSeq(-1),
		_lastSeqTick(0),
		_lastOpenTry(0)
	{

	}

	~FrameGenerator()
	{
		if (_view)
		{
			UnmapViewOfFile(_view);
		}
		if (_map)
		{
			CloseHandle(_map);
		}
		if (_dxgiManager && _deviceHandle)
		{
			auto hr = _dxgiManager->CloseDeviceHandle(_deviceHandle); // don't report error at that point
			if (FAILED(hr))
			{
				WINTRACE(L"FrameGenerator CloseDeviceHandle: 0x%08X", hr);
			}
		}
	}

	HRESULT SetD3DManager(IUnknown* manager, UINT width, UINT height);
	const bool HasD3DManager() const;
	HRESULT EnsureRenderTarget(UINT width, UINT height);
	HRESULT Generate(IMFSample* sample, REFGUID format, IMFSample** outSample);
};
