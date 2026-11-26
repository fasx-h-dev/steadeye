// Based on VCamSample by Simon Mourier (MIT, see camera/LICENSE-VCamSample.txt).
// Modified for Steadeye by Faisal Alfatehi, 2026: headless host for "Steadeye Camera".
#include "framework.h"
#include <shellapi.h>
#include "tools.h"
#include "VCamSample.h"

#define MAX_LOADSTRING 100

// Steadeye Camera: 1dbc040b-018c-4929-b0b1-9000e41d94d5
static GUID CLSID_VCam = { 0x1dbc040b,0x018c,0x4929,{0xb0,0xb1,0x90,0x00,0xe4,0x1d,0x94,0xd5} };

HINSTANCE _instance;
WCHAR _title[MAX_LOADSTRING];
WCHAR _windowClass[MAX_LOADSTRING];
wil::com_ptr_nothrow<IMFVirtualCamera> _vcam;
DWORD _vcamCookie;

ATOM MyRegisterClass(HINSTANCE hInstance);
HWND InitInstance(HINSTANCE, int);
LRESULT CALLBACK WndProc(HWND, UINT, WPARAM, LPARAM);
INT_PTR CALLBACK About(HWND, UINT, WPARAM, LPARAM);
HRESULT RegisterVirtualCamera();
HRESULT UnregisterVirtualCamera();

int APIENTRY wWinMain(_In_ HINSTANCE hInstance, _In_opt_ HINSTANCE hPrevInstance, _In_ LPWSTR lpCmdLine, _In_ int nCmdShow)
{
	// Steadeye Camera host (no window). Registers the "Steadeye Camera" virtual camera for as long as it runs.
	// Started by the Steadeye app with:  SteadeyeCamera.exe --parent <pid>
	// Stops (and removes the camera) when the Steadeye app exits/crashes, or when the named event
	// Local\SteadeyeCameraQuit is signalled.
	UNREFERENCED_PARAMETER(hPrevInstance);
	UNREFERENCED_PARAMETER(nCmdShow);
	_instance = hInstance;
	WinTraceRegister();
	WINTRACE(L"SteadeyeCamera starting '%s'", GetCommandLineW());

	DWORD parentPid = 0;
	int argc = 0;
	auto argv = CommandLineToArgvW(GetCommandLineW(), &argc);
	for (int i = 1; argv && i + 1 < argc; i++)
	{
		if (!lstrcmpiW(argv[i], L"--parent"))
		{
			parentPid = (DWORD)_wtoi(argv[i + 1]);
		}
	}
	if (argv)
	{
		LocalFree(argv);
	}
	UNREFERENCED_PARAMETER(lpCmdLine);

	int exitCode = 0;
	winrt::init_apartment();
	if (SUCCEEDED(MFStartup(MF_VERSION)))
	{
		auto hr = RegisterVirtualCamera();
		if (SUCCEEDED(hr))
		{
			HANDLE waits[2]{};
			DWORD count = 0;
			waits[count++] = CreateEventW(nullptr, TRUE, FALSE, L"Local\\SteadeyeCameraQuit");
			if (parentPid)
			{
				auto parent = OpenProcess(SYNCHRONIZE, FALSE, parentPid);
				if (parent)
				{
					waits[count++] = parent;
				}
			}
			WaitForMultipleObjects(count, waits, FALSE, INFINITE);
			for (DWORD i = 0; i < count; i++)
			{
				if (waits[i])
				{
					CloseHandle(waits[i]);
				}
			}
			UnregisterVirtualCamera();
		}
		else
		{
			WINTRACE(L"SteadeyeCamera could not start: 0x%08X", hr);
			exitCode = 2;          // not registered (regsvr32 missing) or Windows older than 11
		}
		_vcam.reset();
		MFShutdown();
	}
	else
	{
		exitCode = 3;
	}
	WINTRACE(L"SteadeyeCamera exiting %d", exitCode);
	WinTraceUnregister();
	return exitCode;
}

HRESULT RegisterVirtualCamera()
{
	auto clsid = GUID_ToStringW(CLSID_VCam);
	RETURN_IF_FAILED_MSG(MFCreateVirtualCamera(
		MFVirtualCameraType_SoftwareCameraSource,
		MFVirtualCameraLifetime_Session,
		MFVirtualCameraAccess_CurrentUser,
		L"Steadeye Camera",
		clsid.c_str(),
		nullptr,
		0,
		&_vcam),
		"Failed to create virtual camera");

	WINTRACE(L"RegisterVirtualCamera '%s' ok", clsid.c_str());
	RETURN_IF_FAILED_MSG(_vcam->Start(nullptr), "Cannot start VCam");
	WINTRACE(L"VCam was started");
	return S_OK;
}

HRESULT UnregisterVirtualCamera()
{
	if (!_vcam)
		return S_OK;

	// NOTE: we don't call Shutdown or this will cause 2 Shutdown calls to the media source and will prevent proper removing
	//auto hr = _vcam->Shutdown();
	//WINTRACE(L"Shutdown VCam hr:0x%08X", hr);

	auto hr = _vcam->Remove();
	WINTRACE(L"Remove VCam hr:0x%08X", hr);
	return S_OK;
}

ATOM MyRegisterClass(HINSTANCE instance)
{
	WNDCLASSEXW wcex{};
	wcex.cbSize = sizeof(WNDCLASSEX);
	wcex.style = CS_HREDRAW | CS_VREDRAW;
	wcex.lpfnWndProc = WndProc;
	wcex.hInstance = instance;
	wcex.hIcon = LoadIcon(instance, MAKEINTRESOURCE(IDI_VCAMSAMPLE));
	wcex.hCursor = LoadCursor(nullptr, IDC_ARROW);
	wcex.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
	wcex.lpszMenuName = MAKEINTRESOURCEW(IDC_VCAMSAMPLE);
	wcex.lpszClassName = _windowClass;
	wcex.hIconSm = LoadIcon(wcex.hInstance, MAKEINTRESOURCE(IDI_SMALL));
	return RegisterClassExW(&wcex);
}

HWND InitInstance(HINSTANCE instance, int cmd)
{
	_instance = instance;
	auto hwnd = CreateWindowW(_windowClass, _title, WS_OVERLAPPEDWINDOW, 0, 0, 600, 400, nullptr, nullptr, instance, nullptr);
	if (!hwnd)
		return nullptr;

	CenterWindow(hwnd);
	ShowWindow(hwnd, cmd);
	UpdateWindow(hwnd);
	return hwnd;
}

LRESULT CALLBACK WndProc(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam)
{
	//#if _DEBUG
	//	if (message != WM_NCMOUSEMOVE && message != WM_MOUSEMOVE && message != WM_SETCURSOR && message != WM_NCHITTEST && message != WM_MOUSELEAVE &&
	//		message != WM_GETICON && message != WM_PAINT)
	//	{
	//		if (message == 147 || message == 148)
	//		{
	//			WINTRACE("msg:%u 0x%08X (%s)", message, message, WM_ToString(message).c_str());
	//		}
	//	}
	//#endif

	switch (message)
	{
	case WM_COMMAND:
	{
		auto wmId = LOWORD(wParam);
		switch (wmId)
		{
		case IDM_ABOUT:
			DialogBox(_instance, MAKEINTRESOURCE(IDD_ABOUTBOX), hwnd, About);
			break;

		case IDM_EXIT:
			DestroyWindow(hwnd);
			break;
		default:
			return DefWindowProc(hwnd, message, wParam, lParam);
		}
	}
	break;

	case WM_PAINT:
	{
		PAINTSTRUCT ps;
		auto hdc = BeginPaint(hwnd, &ps);
		// TODO: Add any drawing code that uses hdc here...
		EndPaint(hwnd, &ps);
	}
	break;

	case WM_DESTROY:
		PostQuitMessage(0);
		break;

	default:
		return DefWindowProc(hwnd, message, wParam, lParam);
	}
	return 0;
}

INT_PTR CALLBACK About(HWND hwnd, UINT message, WPARAM wParam, LPARAM lParam)
{
	UNREFERENCED_PARAMETER(lParam);
	switch (message)
	{
	case WM_INITDIALOG:
		return (INT_PTR)TRUE;

	case WM_COMMAND:
		if (LOWORD(wParam) == IDOK || LOWORD(wParam) == IDCANCEL)
		{
			EndDialog(hwnd, LOWORD(wParam));
			return (INT_PTR)TRUE;
		}
		break;
	}
	return (INT_PTR)FALSE;
}
