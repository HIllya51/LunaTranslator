from ctypes import (
    c_uint,
    c_bool,
    POINTER,
    c_char_p,
    c_wchar_p,
    pointer,
    CDLL,
    c_int,
    c_void_p,
    cast,
    create_unicode_buffer,
    create_string_buffer,
    c_size_t,
    c_float,
    c_double,
    c_char,
    c_uint64,
    c_int32,
    CFUNCTYPE,
)
from ctypes.wintypes import (
    WORD,
    HWND,
    DWORD,
    WPARAM,
    LPARAM,
    HANDLE,
    UINT,
    BOOL,
    LONG,
    LPCWSTR,
    MAX_PATH,
)
from myutils.config import _TR
from myutils.wrapper import threader
from windows import AutoHandle
from xml.sax.saxutils import escape
import gobject, os, json, subprocess
from gobject import unique_ptr
import windows, functools, re, csv
from traceback import print_exc

HRESULT = LONG

utilsdll = CDLL(gobject.GetDllpath("NativeUtils.dll"))

OpenFileEx = utilsdll.OpenFileEx
OpenFileEx.argtypes = (LPCWSTR,)
SetCurrProcessMute = utilsdll.SetCurrProcessMute
SetCurrProcessMute.argtypes = (c_bool,)
MonitorPidVolume = utilsdll.MonitorPidVolume
MonitorPidVolume.argtypes = (DWORD,)
MonitorPidVolume_callback_t = CFUNCTYPE(None, BOOL)
StartMonitorVolume = utilsdll.StartMonitorVolume
StartMonitorVolume.argtypes = (MonitorPidVolume_callback_t,)

SuspendResumeProcess = utilsdll.SuspendResumeProcess
SuspendResumeProcess.argtypes = (DWORD,)

_SAPI_List = utilsdll.SAPI_List
_SAPI_List.argtypes = (c_void_p,)

_SAPI_Speak = utilsdll.SAPI_Speak
_SAPI_Speak.argtypes = (c_wchar_p, c_wchar_p, c_int, c_int, c_int, c_void_p)
_SAPI_Speak.restype = c_bool


class SAPI:
    @staticmethod
    def List():
        ret = []

        def __(ret: list, _id, name):
            ret.append((_id, name))

        _SAPI_List(CFUNCTYPE(None, c_wchar_p, c_wchar_p)(functools.partial(__, ret)))
        return ret

    @staticmethod
    def Speak(content, voiceid, rate, pitch, volume=100):
        ret = []

        def _cb(ptr, size):
            ret.append(ptr[:size])

        fp = CFUNCTYPE(None, POINTER(c_char), c_size_t)(_cb)
        succ = _SAPI_Speak(
            escape(content), voiceid, int(rate), int(volume), int(pitch), fp
        )
        if not succ:
            return None
        return ret[0]


levenshtein_distance = utilsdll.levenshtein_distance
levenshtein_distance.argtypes = c_size_t, c_wchar_p, c_size_t, c_wchar_p
levenshtein_distance.restype = c_size_t
levenshtein_normalized_similarity = utilsdll.levenshtein_normalized_similarity
levenshtein_normalized_similarity.argtypes = c_size_t, c_wchar_p, c_size_t, c_wchar_p
levenshtein_normalized_similarity.restype = c_double
strnatcmp = utilsdll.strnatcmp
strnatcmp.argtypes = c_wchar_p, c_wchar_p
strnatcmp.restype = c_int


def distance(s1, s2):
    # 词典更适合用编辑距离，因为就一两个字符，相似度会很小，预翻译适合用相似度
    if not s1:
        s1 = ""
    if not s2:
        s2 = ""
    return levenshtein_distance(len(s1), s1, len(s2), s2)


def similarity(s1, s2):
    if not s1:
        s1 = ""
    if not s2:
        s2 = ""
    return levenshtein_normalized_similarity(len(s1), s1, len(s2), s2)


class mecab(unique_ptr):
    def __init__(self, path: str):
        super().__init__(mecab_init(path.encode("utf8")), mecab_end)

    @property
    def dictionary_codec(self):
        codec: bytes = mecab_dictionary_codec(self)
        return codec.decode("utf8")

    def __cba(self, res: list, codec: str, surface: bytes, feature: bytes):
        surface = surface.decode(codec)
        feature = feature.decode(codec)
        self.__cbw(res, surface, feature)

    def __cbw(self, res: list, surface: str, feature: str):
        res.append([surface, list(csv.reader([feature]))[0]])

    def parse(self, text: str):
        res = []
        cl = self.dictionary_codec.lower()
        isutf16 = (cl.startswith("utf-16")) or (cl.startswith("utf16"))
        fp = (
            mecab_parse_cb_w(functools.partial(self.__cbw, res))
            if isutf16
            else mecab_parse_cb_a(functools.partial(self.__cba, res, cl))
        )
        succ = mecab_parse(self, text.encode(cl), cast(fp, c_void_p))
        if not succ:
            raise Exception()
        return res


mecab_init = utilsdll.mecab_init
mecab_init.argtypes = (c_char_p,)
mecab_init.restype = c_void_p
mecab_parse_cb_a = CFUNCTYPE(None, c_char_p, c_char_p)
mecab_parse_cb_w = CFUNCTYPE(None, c_wchar_p, c_wchar_p)
mecab_parse = utilsdll.mecab_parse
mecab_parse.argtypes = (c_void_p, c_char_p, c_void_p)
mecab_parse.restype = c_bool
mecab_dictionary_codec = utilsdll.mecab_dictionary_codec
mecab_dictionary_codec.argtypes = (mecab,)
mecab_dictionary_codec.restype = c_char_p
mecab_end = utilsdll.mecab_end
mecab_end.argtypes = (mecab,)

_ClipBoardGetText = utilsdll.ClipBoardGetText
_ClipBoardGetText.argtypes = (c_void_p,)
_ClipBoardGetText.restype = c_bool
_ClipBoardGetFileNames = utilsdll.ClipBoardGetFileNames
_ClipBoardGetFileNames.argtypes = (c_void_p,)
_ClipBoardGetFileNames.restype = c_bool
_ClipBoardSetText = utilsdll.ClipBoardSetText
_ClipBoardSetText.argtypes = (c_wchar_p,)
_ClipBoardSetImage = utilsdll.ClipBoardSetImage
_ClipBoardSetImage.argtypes = (c_void_p, c_size_t)
_ClipBoardSetImage.restype = c_bool
_ClipBoardGetImage = utilsdll.ClipBoardGetImage
_ClipBoardGetImage_CB = CFUNCTYPE(None, POINTER(c_char), c_size_t)
_ClipBoardGetImage.argtypes = (_ClipBoardGetImage_CB,)
_ClipBoardGetImage.restype = c_bool


class _ClipBoard:
    @property
    def files(self):
        ret: "list[str]" = []
        if not _ClipBoardGetFileNames(CFUNCTYPE(None, c_wchar_p)(ret.append)):
            return []
        return ret

    @property
    def text(self):
        ret = []
        if not _ClipBoardGetText(CFUNCTYPE(None, c_wchar_p)(ret.append)):
            return ""
        return ret[0]

    @text.setter
    def text(self, t: str):
        _ClipBoardSetText(t)

    @property
    def image(self):
        ret: "list[bytes]" = []

        def _cb(ptr, size):
            ret.append(ptr[:size])

        if not _ClipBoardGetImage(_ClipBoardGetImage_CB(_cb)):
            return None
        if ret:
            return ret[0]
        return None

    @image.setter
    def image(self, bytes_: bytes):
        _ClipBoardSetImage(bytes_, len(bytes_))

    def setText(self, t: str):
        self.text = t


ClipBoard = _ClipBoard()

_GetLnkTargetPath = utilsdll.GetLnkTargetPath
_GetLnkTargetPath.argtypes = c_wchar_p, c_wchar_p, c_wchar_p, c_wchar_p


def GetLnkTargetPath(lnk):
    exe = create_unicode_buffer(MAX_PATH + 1)
    arg = create_unicode_buffer(MAX_PATH + 1)
    icon = create_unicode_buffer(MAX_PATH + 1)
    dirp = create_unicode_buffer(MAX_PATH + 1)
    _GetLnkTargetPath(lnk, exe, arg, icon, dirp)
    return exe.value, arg.value, icon.value, dirp.value


_ExtractExeIconData = utilsdll.ExtractExeIconData
_ExtractExeIconDataCB = CFUNCTYPE(None, POINTER(c_char), c_size_t)
_ExtractExeIconData.argtypes = c_bool, c_wchar_p, _ExtractExeIconDataCB
_ExtractExeIconData.restype = c_bool


def ExtractExeIconData(file, large=False):

    file = CheckMaybeUNCFile(file)
    if not file:
        return False
    ret = []

    def cb(ptr, size):
        ret.append(ptr[:size])

    cb = _ExtractExeIconDataCB(cb)
    succ = _ExtractExeIconData(large, file, cb)
    if not succ:
        return None
    return ret[0]


_queryversion = utilsdll.QueryVersion
_queryversion.restype = c_bool
_queryversion.argtypes = (
    c_wchar_p,
    POINTER(WORD),
    POINTER(WORD),
    POINTER(WORD),
    POINTER(WORD),
)


def QueryVersion(exe):
    _1 = WORD()
    _2 = WORD()
    _3 = WORD()
    _4 = WORD()
    succ = _queryversion(exe, pointer(_1), pointer(_2), pointer(_3), pointer(_4))
    if succ:
        return _1.value, _2.value, _3.value, _4.value
    return None


ClipBoardListenerStart = utilsdll.ClipBoardListenerStart
ClipBoardListenerStop = utilsdll.ClipBoardListenerStop
WindowMessageCallback_t = CFUNCTYPE(None, UINT, WPARAM, LPARAM)
WinEventHookCALLBACK_t = CFUNCTYPE(None, DWORD, HWND, LONG)
globalmessagelistener = utilsdll.globalmessagelistener
globalmessagelistener.argtypes = (
    WinEventHookCALLBACK_t,
    WindowMessageCallback_t,
)
dispatchcloseevent = utilsdll.dispatchcloseevent

SetWindowExtendFrame = utilsdll.SetWindowExtendFrame
SetWindowExtendFrame.argtypes = (HWND,)

SetTheme = utilsdll.SetTheme
SetTheme.argtypes = HWND, c_bool, c_int
SetCornerNotRound = utilsdll.SetCornerNotRound
SetCornerNotRound.argtypes = HWND, c_bool, c_bool

_ListProcess = utilsdll.ListProcess
_ListProcess.argtypes = (LPCWSTR, c_void_p)


def ListProcess(exe=None):
    """进程按可执行文件完整路径分组（原 myutils/hwnd.py 的 C++ 版，
    见 NativeUtils/hwnd.cpp）。exe=None → {完整路径: [pid, ...]}
    （Windows/Microsoft/WindowsApps 目录下的已过滤）；exe 给定 →
    该完整路径对应的 pid 列表（无则空）。"""
    groups = []
    _ListProcess(
        exe,
        CFUNCTYPE(None, c_wchar_p, POINTER(DWORD), DWORD)(
            lambda name, pids, cnt: groups.append(
                (name, [pids[i] for i in range(cnt)]))
        ),
    )
    if exe is None:
        return dict(groups)
    return groups[0][1] if groups else []


_MouseSelectWindow = utilsdll.MouseSelectWindow
_MouseSelectWindow.argtypes = (c_void_p,)


def mouseselectwindow(callback):
    """鼠标点击选窗口：轮询左键按下（GetKeyState 才能检测到高权限
    应用上的点击）后，取光标处顶层窗口回调 callback(pid, hwnd)；
    右键点击取消，回调 callback(0, None)。阻塞直至点击，threader
    丢工作线程。"""
    @threader
    def _():
        _MouseSelectWindow(CFUNCTYPE(None, DWORD, HWND)(callback))

    _()


GetProcessListenPort = utilsdll.GetProcessListenPort
GetProcessListenPort.argtypes = (LPCWSTR,)
GetProcessListenPort.restype = c_int


SetWindowInTaskbar = utilsdll.SetWindowInTaskbar
SetWindowInTaskbar.argtypes = HWND, c_bool, c_bool


IsProcessRunning = utilsdll.IsProcessRunning
IsProcessRunning.argtypes = (DWORD,)
IsProcessRunning.restype = c_bool


def collect_running_pids(pids):
    _ = []
    for __ in pids:
        if not IsProcessRunning(__):
            continue
        _.append(__)
    return _


GetProcessFirstWindow = utilsdll.GetProcessFirstWindow
GetProcessFirstWindow.argtypes = (DWORD,)
GetProcessFirstWindow.restype = HWND

Is64bit = utilsdll.Is64bit
Is64bit.argtypes = (DWORD,)
Is64bit.restype = c_bool

IsDark = utilsdll.IsDark
IsDark.restype = c_bool


_GdiGrabWindow = utilsdll.GdiGrabWindow
_GdiGrabWindow.argtypes = HWND, c_void_p

_GdiCropImage = utilsdll.GdiCropImage
_GdiCropImage.argtypes = HWND, c_int, c_int, c_int, c_int, c_void_p, c_int
_GdiCropImage.restype = c_bool


def GdiGrabWindow(hwnd):
    if windows.GetClassName(hwnd) == "UnityWndClass":
        return None
    ret = []

    def cb(ptr, size):
        ret.append(ptr[:size])

    _GdiGrabWindow(hwnd, CFUNCTYPE(None, POINTER(c_char), c_size_t)(cb))
    if not ret:
        return None
    return ret[0]


def GdiCropImage(x1, y1, x2, y2, hwnd=None, curr=-1):
    """curr：GdiCropImage 的尝试序号——0 仅 HWND、1 仅桌面、-1 自动
    兜底（HWND 失败落桌面）。指定序号后不再内部兜底，由调用方决定
    何时落桌面（落桌面前先隐藏自己的窗口）。"""
    ret: "list[bytes]" = []

    def cb(ptr, size):
        ret.append(ptr[:size])

    if windows.GetClassName(hwnd) == "UnityWndClass":
        hwnd = None
    succ: bool = _GdiCropImage(
        hwnd, x1, y1, x2, y2, CFUNCTYPE(None, POINTER(c_char), c_size_t)(cb), curr
    )
    if not ret:
        return False, None
    return succ, ret[0]


_FindSoleOpaqueWindow = utilsdll.FindSoleOpaqueWindow
_FindSoleOpaqueWindow.argtypes = c_int, c_int, c_int, c_int, DWORD
_FindSoleOpaqueWindow.restype = HWND


def find_sole_opaque_window(x1, y1, x2, y2, exclude_pid):
    """选区 (x1,y1,x2,y2)（屏幕坐标）可见内容所属的唯一窗口（C++
    实现，见 NativeUtils/screenshot.cpp 的 FindSoleOpaqueWindow）：按
    Z 序自顶向下第一个与选区相交的未过滤窗口完全盖住选区则返回它
    （其下窗口都被挡住，单窗口截图不失真）；部分覆盖（合成画面）或
    无相交返回 0。"""
    return int(_FindSoleOpaqueWindow(x1, y1, x2, y2, exclude_pid) or 0)


class HRESULT_ERROR(Exception):
    pass


def CHECK_FAILURE(hr, module=None):
    if windows.FAILED(hr):
        raise HRESULT_ERROR(WinErrorMessage(hr, module))


IsRunningOnWine = utilsdll.IsRunningOnWine
IsRunningOnWine.restype = c_bool



# ---- winutils.cpp（原 windows.py 里的多步组合逻辑，C++ 实现） ----

_CheckMaybeUNCFile = utilsdll.CheckMaybeUNCFile
_CheckMaybeUNCFile.argtypes = c_wchar_p, c_void_p
_CheckMaybeUNCFile.restype = None


def CheckMaybeUNCFile(v):
    """NT/UNC 设备路径 → 盘符路径（失败返回原值）。"""
    ret = []
    _CheckMaybeUNCFile(v, CFUNCTYPE(None, c_wchar_p)(ret.append))
    return ret[0] if ret else v


_GetProcessFileName = utilsdll.GetProcessFileName
_GetProcessFileName.argtypes = DWORD, c_void_p
_GetProcessFileName.restype = None


def GetProcessFileName(pid):
    """进程可执行文件路径：递减权限打开进程 + 三级 API 回退 + NT/UNC
    设备路径换算 + 短路径修补（见 NativeUtils/winutils.cpp）。失败 None。"""
    ret = []
    _GetProcessFileName(pid, CFUNCTYPE(None, c_wchar_p)(ret.append))
    return ret[0] if ret else None


_GetCurrentExe = utilsdll.GetCurrentExe
_GetCurrentExe.argtypes = (c_void_p,)


def getcurrexe():
    """当前进程可执行文件路径（原 myutils/hwnd.py 的 C++ 版）：PyStand
    打包时优先 LUNA_EXE_NAME 环境变量，否则 GetCurrentProcess 伪句柄
    直接取路径（免 OpenProcess，见 NativeUtils/winutils.cpp）。失败
    None。"""
    ret = []
    _GetCurrentExe(CFUNCTYPE(None, c_wchar_p)(ret.append))
    return ret[0] if ret else None


_TestInjectable = utilsdll.TestInjectable
_TestInjectable.restype = c_bool
# 变参（count 后跟 count 个 pid）：不设 argtypes，ctypes 按 cdecl 变参
# 逐个直传


def test_injectable(*pids):
    """一组进程是否都能以注入所需权限打开（变参直传 C 侧的
    TestInjectable，全部 OpenProcess 成功才 True；空组为 True）。"""
    return _TestInjectable(len(pids), *(c_uint(_) for _ in pids))


_WinErrorMessage = utilsdll.WinErrorMessage
_WinErrorMessage.argtypes = DWORD, c_void_p, c_void_p
_WinErrorMessage.restype = None


def WinErrorMessage(code, module=None):
    """系统错误码 → 文本（FormatMessageW）。失败返回空串。"""
    ret = []
    _WinErrorMessage(code, module, CFUNCTYPE(None, c_wchar_p)(ret.append))
    return ret[0] if ret else ""


ExcludeFromCapture = utilsdll.ExcludeFromCapture
ExcludeFromCapture.argtypes = (HWND,)
ExcludeFromCapture.restype = c_bool


ClearFromCapture = utilsdll.ClearFromCapture
ClearFromCapture.argtypes = (HWND,)
ClearFromCapture.restype = c_bool


SetWindowFrameRgn = utilsdll.SetWindowFrameRgn
SetWindowFrameRgn.argtypes = HWND, c_int, c_int, c_int
SetWindowFrameRgn.restype = None
ClearWindowRgn = utilsdll.ClearWindowRgn
ClearWindowRgn.argtypes = (HWND,)


_LCIDToLocaleNameEx = utilsdll.LCIDToLocaleNameEx
_LCIDToLocaleNameEx.argtypes = DWORD, c_void_p
_LCIDToLocaleNameEx.restype = c_bool


def LCIDToLocaleNameEx(lcid):
    """失败抛异常（同原 windows.LCIDToLocaleName）。"""
    ret = []
    if not _LCIDToLocaleNameEx(lcid, CFUNCTYPE(None, c_wchar_p)(ret.append)):
        raise Exception(windows.GetLastError())
    return ret[0]


setAeroEffect = utilsdll.setAeroEffect
setAeroEffect.argtypes = (HWND, c_bool)
setAcrylicEffect = utilsdll.setAcrylicEffect
setAcrylicEffect.argtypes = (HWND, c_bool, DWORD)
clearEffect = utilsdll.clearEffect
clearEffect.argtypes = (HWND,)


# Abastract Webview

webview_destroy = utilsdll.webview_destroy
webview_destroy.argtypes = (c_void_p,)
webview_resize = utilsdll.webview_resize
webview_resize.argtypes = c_void_p, c_int, c_int

webview_contextmenu_clicked_t = CFUNCTYPE(None)

webview_menu_create = utilsdll.webview_menu_create
webview_menu_create.restype = c_void_p
webview_menu_delete = utilsdll.webview_menu_delete
webview_menu_delete.argtypes = (c_void_p,)
webview_menu_append = utilsdll.webview_menu_append
webview_menu_append.argtypes = c_void_p, c_void_p


class webview_menu(unique_ptr):
    def __init__(self):
        super().__init__(webview_menu_create(), webview_menu_delete)

    def append(self, item: "webview_menu_item"):
        webview_menu_append(self, item)


webview_menuitem_create = utilsdll.webview_menuitem_create
webview_menuitem_create.argtypes = (
    LPCWSTR,
    c_bool,
    c_bool,
    c_bool,
    c_void_p,
)
webview_menuitem_create.restype = c_void_p
webview_menuitem_append_submenu = utilsdll.webview_menuitem_append_submenu
webview_menuitem_append_submenu.argtypes = c_void_p, c_void_p
webview_menuitem_delete = utilsdll.webview_menuitem_delete
webview_menuitem_delete.argtypes = (c_void_p,)


class webview_menu_item(unique_ptr):
    def __init__(self, text, issep, checkable, checked, clicked):
        super().__init__(
            webview_menuitem_create(text, issep, checkable, checked, clicked),
            webview_menuitem_delete,
        )

    def appendSub(self, item: "webview_menu_item"):
        webview_menuitem_append_submenu(self, item)


class MenuItem:
    def __init__(
        self,
        issep=False,
        checkable=False,
        checked=False,
        clicked=None,
        text="",
        translate=True,
    ):
        self.clicked = webview_contextmenu_clicked_t(clicked) if clicked else None
        self.sub = []
        self.item = webview_menu_item(
            _TR(text) if translate else text,
            issep,
            checkable,
            checked,
            clicked=self.clicked,
        )

    def appendSub(self, sub: "MenuItem"):
        self.item.appendSub(sub.item)
        self.sub.append(sub)


webview_menu_handler_t = CFUNCTYPE(c_void_p, LPCWSTR)
webview_set_menu_handler = utilsdll.webview_set_menu_handler
webview_set_menu_handler.argtypes = (c_void_p, webview_menu_handler_t)
webview_set_menu_handler.restype = c_bool
webview_allocate_buffer = utilsdll.webview_allocate_buffer
webview_allocate_buffer.argtypes = (c_size_t,)
webview_allocate_buffer.restype = c_void_p
webview_setfocus = utilsdll.webview_setfocus
webview_setfocus.argtypes = (c_void_p,)
webview_evaljs = utilsdll.webview_evaljs
webview_evaljs.argtypes = c_void_p, c_wchar_p, c_void_p
webview_evaljs_CALLBACK = CFUNCTYPE(None, c_wchar_p)

webview_bind = utilsdll.webview_bind
webview_bind.argtypes = c_void_p, c_wchar_p, c_void_p
webview_navigate = utilsdll.webview_navigate
webview_navigate.argtypes = c_void_p, c_wchar_p
webview_sethtml = utilsdll.webview_sethtml
webview_sethtml.argtypes = c_void_p, c_wchar_p
webview_put_PreferredColorScheme = utilsdll.webview_put_PreferredColorScheme
webview_put_PreferredColorScheme.argtypes = c_void_p, c_int
webview_put_ZoomFactor = utilsdll.webview_put_ZoomFactor
webview_put_ZoomFactor.argtypes = c_void_p, c_double
webview_get_ZoomFactor = utilsdll.webview_get_ZoomFactor
webview_get_ZoomFactor.argtypes = (c_void_p,)
webview_get_ZoomFactor.restype = c_double


class AbstractWebView:
    def setfocus(self):
        webview_setfocus(self.ptr)

    def bind(self, fname: str, fp):
        raise Exception()

    def destroy(self):
        ptr = self.ptr.release()
        if ptr:
            webview_destroy(ptr)

    def __init__(self):
        self.html_limit = 2 * 1024 * 1024
        self.callbacks = []
        self.ptr = unique_ptr(None, webview_destroy)

    def _init(self):
        ptr = webview_menu_handler_t(self.__menu_handler)
        self.callbacks.append(ptr)
        webview_set_menu_handler(self.ptr, ptr)

    def eval(self, js: str, callback=None):
        cb = webview_evaljs_CALLBACK(callback) if callback else None
        webview_evaljs(self.ptr, js, cb)

    def _bind(self, fname: str, fp=None):
        self.callbacks.append(fp)
        webview_bind(self.ptr, fname, fp)

    def put_PreferredColorScheme(self, darklight: int):
        webview_put_PreferredColorScheme(self.ptr, darklight)

    def get_zoom(self) -> float:
        return webview_get_ZoomFactor(self.ptr)

    def set_zoom(self, zoom: float):
        webview_put_ZoomFactor(self.ptr, zoom)

    def navigate(self, url: str):
        webview_navigate(self.ptr, url)

    def resize(self, w: int, h: int):
        if not self.ptr:
            return
        webview_resize(self.ptr, int(w), int(h))

    def setHtml(self, html: str):
        webview_sethtml(self.ptr, html)

    def on_menu(self, selecttext) -> "list[MenuItem]":
        return []

    def __menu_handler(self, selecttext):
        self.___menu = unique_ptr(webview_menu_create(), webview_menu_delete)
        self.___menu_items = []
        menuitens = self.on_menu(selecttext)
        if not menuitens:
            return
        for item in menuitens:
            if not item:
                continue
            webview_menu_append(self.___menu, item.item)
            self.___menu_items.append(item)
        return self.___menu.value


# Abastract Webview end

# WebView2
webview2_create = utilsdll.webview2_create
webview2_create.argtypes = (
    POINTER(c_void_p),
    HWND,
    c_bool,
    c_bool,
)
webview2_create.restype = HRESULT
webview2_set_callbacks = utilsdll.webview2_set_callbacks
webview2_zoomchange_callback_t = CFUNCTYPE(None, c_double)
webview2_navigating_callback_t = CFUNCTYPE(None, c_wchar_p, c_bool)
webview2_webmessage_callback_t = CFUNCTYPE(None, c_wchar_p)
webview2_FilesDropped_callback_t = CFUNCTYPE(None, c_wchar_p)
webview2_titlechange_callback_t = CFUNCTYPE(None, c_wchar_p)
webview2_IconChanged_callback_t = CFUNCTYPE(None, POINTER(c_char), c_size_t)
webview2_Crashed_Callback_t = CFUNCTYPE(None, c_char_p)
webview2_set_callbacks.argtypes = (
    c_void_p,
    webview2_zoomchange_callback_t,
    webview2_navigating_callback_t,
    webview2_webmessage_callback_t,
    webview2_FilesDropped_callback_t,
    webview2_titlechange_callback_t,
    webview2_IconChanged_callback_t,
    webview2_Crashed_Callback_t,
)
_webview2_detect_version = utilsdll.webview2_detect_version
_webview2_detect_version.argtypes = c_wchar_p, c_void_p

webview2_ext_add = utilsdll.webview2_ext_add
webview2_ext_add.argtypes = (c_wchar_p,)
webview2_ext_add.restype = HRESULT
webview2_list_ext_CALLBACK_T = CFUNCTYPE(None, c_wchar_p, c_wchar_p, BOOL)
webview2_ext_list = utilsdll.webview2_ext_list
webview2_ext_list.argtypes = (webview2_list_ext_CALLBACK_T,)
webview2_ext_list.restype = HRESULT
webview2_ext_enable = utilsdll.webview2_ext_enable
webview2_ext_enable.argtypes = (c_wchar_p, BOOL)
webview2_ext_enable.restype = HRESULT
webview2_ext_rm = utilsdll.webview2_ext_rm
webview2_ext_rm.argtypes = (c_wchar_p,)
webview2_ext_rm.restype = HRESULT
webview2_get_userdir = utilsdll.webview2_get_userdir
webview2_get_userdir_callback = CFUNCTYPE(None, c_wchar_p)
webview2_get_userdir.argtypes = (webview2_get_userdir_callback,)


_WebViewExtensionMessagesEnter = utilsdll.WebViewExtensionMessagesEnter
_WebViewExtensionMessagesEnter.restype = c_bool
_WebViewExtensionMessagesExit = utilsdll.WebViewExtensionMessagesExit


class _WebViewExtensionMessages:
    """Wine 11 ignores COWAIT_DISPATCH_WINDOW_MESSAGES used by extension APIs.

    Service only Chromium's internal task windows on the owning STA; pumping
    Qt events or moving the existing WebView objects to a worker is unsafe.
    （C++ 实现：NativeUtils/winutils.cpp 的 WebViewExtensionMessagesEnter/Exit，
    非 Wine 上 Enter 返回 false，本上下文管理器即无操作）"""

    def __enter__(self):
        self.active = _WebViewExtensionMessagesEnter()
        return self

    def __exit__(self, *_):
        if self.active:
            _WebViewExtensionMessagesExit()


class WebView2(AbstractWebView):

    @staticmethod
    def DetectVersion(directory=None):

        def safe_int(s):
            match = re.search(r"\d+", s)
            if match:
                return int(match.group())
            else:
                return 0

        _ = []
        _f = CFUNCTYPE(c_void_p, c_wchar_p)(_.append)
        _webview2_detect_version(directory, _f)
        if _:
            # X.X.X.X beta
            return tuple(safe_int(_) for _ in _[0].split("."))

    @staticmethod
    def FindFixedRuntime():
        hasset = os.environ.get("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER")
        if hasset:
            # 已设置的环境变量会影响检测。直接返回就行了
            return hasset
        maxversion = (0, 0, 0, 0)
        maxvf = None

        for f in os.listdir("."):
            f = os.path.abspath(f)
            version = WebView2.DetectVersion(f)
            # 这个API似乎可以检测runtime是否是有效的，比自己查询版本更好
            if not version:
                continue
            if (version[0] > 109) and gobject.sys_le_win81:
                continue
            if version > maxversion:
                maxversion = version
                maxvf = f
                print(maxversion, f)
        return maxvf

    def __init__(self, parent: HWND = None, transp=False, loadext=False, darklight=0):
        super().__init__()
        self.html_limit = 1572834
        self.binds = {}
        FixedRuntime = self.FindFixedRuntime()
        if FixedRuntime:
            os.environ["WEBVIEW2_BROWSER_EXECUTABLE_FOLDER"] = FixedRuntime
            # 在共享路径上无法运行
            os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = "--no-sandbox"
        _ = windows.CO_INIT()
        CHECK_FAILURE(
            webview2_create(windows.pointer(self.ptr), parent, transp, loadext)
        )
        self.put_PreferredColorScheme(darklight)
        self._init()

    def bind(self, fname, func):
        self.binds[fname] = func
        self._bind(fname)

    def __webmessage_callback_f(self, js: str):
        # 其实不应该在这里处理回调，否则例如如果在这里用getHTML，会卡死。
        # 应该用PostMessageW(m_message_window, WM_APP, 0, (LPARAM) func)传出去再处理才对。
        # 但是暂时没问题，就先这样吧。
        try:
            js: dict = json.loads(js)
            method = js.get("method")
            args = js.get("args")
            self.binds[method](*args)
        except:
            print_exc()

    def set_callbacks(
        self,
        zoomchange_callback,
        navigating_callback,
        FilesDropped_callback,
        titlechange_callback,
        IconChanged_callback,
        Crashed_Callback,
    ):
        callbacks = []
        callbacks.append(webview2_zoomchange_callback_t(zoomchange_callback))
        callbacks.append(webview2_navigating_callback_t(navigating_callback))
        callbacks.append(webview2_webmessage_callback_t(self.__webmessage_callback_f))
        callbacks.append(webview2_FilesDropped_callback_t(FilesDropped_callback))
        callbacks.append(webview2_titlechange_callback_t(titlechange_callback))
        callbacks.append(webview2_IconChanged_callback_t(IconChanged_callback))
        callbacks.append(webview2_Crashed_Callback_t(Crashed_Callback))
        self.callbacks.extend(callbacks)
        webview2_set_callbacks(self.ptr, *callbacks)

    class Extensions:

        @staticmethod
        def List():
            collect = []

            def __(_, _1, _2):
                collect.append((_, _1, _2))

            _ = webview2_list_ext_CALLBACK_T(__)
            with _WebViewExtensionMessages():
                CHECK_FAILURE(webview2_ext_list(_))
            return collect

        @staticmethod
        def Enable(_id, enable):
            with _WebViewExtensionMessages():
                CHECK_FAILURE(webview2_ext_enable(_id, enable))

        @staticmethod
        def Remove(_id):
            with _WebViewExtensionMessages():
                CHECK_FAILURE(webview2_ext_rm(_id))

        @staticmethod
        def Add(path):
            with _WebViewExtensionMessages():
                CHECK_FAILURE(webview2_ext_add(path))

        @staticmethod
        def Manifest_Info(extid: str):

            def __ExtensionDir(extid: str):

                def __getuserdir():
                    _ = []
                    __ = webview2_get_userdir_callback(_.append)
                    webview2_get_userdir(__)
                    if _:
                        return _[0]

                path = __getuserdir()
                if not path:
                    return
                path = os.path.join(path, "EBWebView/Default/Secure Preferences")
                try:
                    with open(path, "r", encoding="utf8") as ff:
                        js = json.load(ff)
                    path = js["extensions"]["settings"][extid]["path"]
                    return path
                except:
                    pass

            path = __ExtensionDir(extid)
            if not path:
                return
            path1 = os.path.join(path, "manifest.json")
            try:
                with open(path1, "r", encoding="utf8") as ff:
                    manifest = json.load(ff)
                data = {}
                data["path"] = path
                try:
                    icons = manifest["icons"]
                    icon = icons[str(max((int(_) for _ in icons)))]
                    data["icon"] = os.path.join(path, icon)
                except:
                    pass
                try:
                    path = manifest["options_ui"]["page"]
                    url = "chrome-extension://{}/{}".format(extid, path)
                    data["url"] = url
                except:
                    pass
                return data
            except:
                return


# WebView2
# EdgeHtml

edgehtml_new = utilsdll.edgehtml_new
edgehtml_new.argtypes = (POINTER(c_void_p), HWND, c_bool)
edgehtml_new.restype = HRESULT
edgehtml_set_notify_callback = utilsdll.edgehtml_set_notify_callback
web_notify_callback_t = CFUNCTYPE(None, LPCWSTR)
edgehtml_set_notify_callback.argtypes = c_void_p, web_notify_callback_t


class EdgeHtml(AbstractWebView):

    def bind(self, fname, func):
        self.binds[fname] = func
        self._bind(fname)

    def __init__(self, parent: HWND = None, transp=False):
        super().__init__()
        self.binds = {}
        self.html_limit = 1572834
        _ = windows.CO_INIT()
        CHECK_FAILURE(edgehtml_new(windows.pointer(self.ptr), parent, transp))
        self._keepref = web_notify_callback_t(self.__web_notify_callback)
        edgehtml_set_notify_callback(self.ptr, self._keepref)
        self._init()

    def __web_notify_callback(self, js):
        try:
            js: dict = json.loads(js)
            method = js.get("method")
            args = js.get("args")
            self.binds[method](*args)
        except:
            print_exc()


# EdgeHtml
# MSHTML
html_version = utilsdll.html_version
html_version.restype = DWORD
html_new = utilsdll.html_new
html_new.argtypes = (HWND, POINTER(c_void_p))
html_get_current_url = utilsdll.html_get_current_url
html_get_current_url.argtypes = (c_void_p, c_void_p)
html_get_select_text = utilsdll.html_get_select_text
html_get_select_text_cb = CFUNCTYPE(None, c_wchar_p)
html_get_select_text.argtypes = (c_void_p, c_void_p)
html_get_html = utilsdll.html_get_html
html_get_html.argtypes = (c_void_p, c_void_p, c_wchar_p)
html_bind_function_FT = CFUNCTYPE(None, POINTER(c_wchar_p), c_int)
html_check_ctrlc = utilsdll.html_check_ctrlc
html_check_ctrlc.argtypes = (c_void_p,)
html_check_ctrlc.restype = c_bool


class MSHTML(AbstractWebView):
    @property
    def ptr(self) -> c_void_p:
        return self.browser

    @ptr.setter
    def ptr(self, _):
        self.browser = _

    def __bindhelper(self, func, ppwc, argc):
        argv = []
        for i in range(argc):
            argv.append(ppwc[argc - 1 - i])
        func(*argv)

    def bind(self, fname, func):
        __f = html_bind_function_FT(functools.partial(self.__bindhelper, func))
        self._bind(fname, __f)

    def __init__(self, parent: HWND = None):
        super().__init__()
        self.html_limit = 1
        self.browser = unique_ptr(None, webview_destroy)
        html_new(int(parent), pointer(self.browser))
        if IsRunningOnWine() or (
            html_version() < 10001
        ):  # ie10之前，sethtml会乱码
            self.html_limit = 0
        self._init()

    def get_current_url(self) -> str:
        _ = []
        cb = html_get_select_text_cb(_.append)
        html_get_current_url(self.browser, cb)
        return _[0] if _ else ""

    def is_ctrl_c_callback(self, callback):
        if html_check_ctrlc(self.browser):
            cb = html_get_select_text_cb(callback)
            html_get_select_text(self.browser, cb)


# MSHTML

# LoopBack
StartCaptureAsync_cb = CFUNCTYPE(None, POINTER(c_char), c_size_t)
StartCaptureAsync = utilsdll.StartCaptureAsync
StartCaptureAsync.argtypes = (POINTER(c_void_p),)
StartCaptureAsync.restype = HRESULT
StopCapture = utilsdll.StopCapture
StopCapture.argtypes = (c_void_p, StartCaptureAsync_cb)


class loopbackrecorder:
    def __datacollect(self, ptr, size):
        self.data = ptr[:size]

    def stop(self):
        __ = StartCaptureAsync_cb(self.__datacollect)
        StopCapture(self.ptr, __)
        self.ptr = None

    def __del__(self):
        self.stop()

    def __init__(self) -> None:
        self.data = None
        self.ptr = c_void_p()
        CHECK_FAILURE(StartCaptureAsync(pointer(self.ptr)))


# LoopBack

IsWindowViewable = utilsdll.IsWindowViewable
IsWindowViewable.argtypes = (HWND,)
IsWindowViewable.restype = c_bool
_GetSelectedText = utilsdll.GetSelectedText
_GetSelectedText.argtypes = (c_void_p,)
_GetSelectedText.restype = c_bool


def GetSelectedText():
    ret = []
    support = _GetSelectedText(CFUNCTYPE(None, c_wchar_p)(ret.append))
    if not support:
        return None
    if len(ret):
        return ret[0]
    return ""


GetSecurityAttributes = utilsdll.GetSecurityAttributes
GetSecurityAttributes.restype = c_void_p


def SimpleCreateEvent(name):
    return windows.CreateEventW(GetSecurityAttributes(), False, False, name)


def SimpleCreateMutex(name):
    return windows.CreateMutexW(GetSecurityAttributes(), False, name)


CreateProcessWithJob = utilsdll.CreateProcessWithJob
CreateProcessWithJob.argtypes = c_wchar_p, c_wchar_p, POINTER(DWORD), c_bool, c_bool
CreateProcessWithJob.restype = AutoHandle
SetJobAutoKill = utilsdll.SetJobAutoKill
SetJobAutoKill.argtypes = HANDLE, c_bool
CreateJobForProcess = utilsdll.CreateJobForProcess
CreateJobForProcess.argtypes = DWORD, c_bool
CreateJobForProcess.restype = AutoHandle


class AutoKillProcess:
    def setkill(self, kill):
        SetJobAutoKill(self._refkep, kill)

    def __init__(
        self, commandorpid: "str|int|list[str]", path=None, hide=True, kill=True
    ):
        if isinstance(commandorpid, int):
            self.pid = commandorpid
            self._refkep = CreateJobForProcess(commandorpid, kill)
        else:
            pid = DWORD()
            if isinstance(commandorpid, list):
                commandorpid = subprocess.list2cmdline(commandorpid)
            self._refkep = CreateProcessWithJob(
                commandorpid, path, pointer(pid), hide, kill
            )
            self.pid = pid.value


_SysRegisterHotKey = utilsdll.SysRegisterHotKey
hotkeycallback_t = CFUNCTYPE(None)
_SysRegisterHotKey.argtypes = UINT, UINT, hotkeycallback_t
_SysRegisterHotKey.restype = c_int
_SysUnRegisterHotKey = utilsdll.SysUnRegisterHotKey
_SysUnRegisterHotKey.argtypes = (c_int,)
__hotkeycallback_s = {}


def RegisterHotKey(_, cb):
    mod, vk = _
    cb = hotkeycallback_t(cb)
    uid = _SysRegisterHotKey(mod, vk, cb)
    if uid:
        __hotkeycallback_s[uid] = cb
    return uid


def UnRegisterHotKey(uid):
    _SysUnRegisterHotKey(uid)
    try:
        __hotkeycallback_s.pop(uid)
    except:
        pass


# winrt
winrt_OCR = utilsdll.winrt_OCR
winrt_OCR.argtypes = c_void_p, c_size_t, c_wchar_p, c_void_p

winrt_OCR_check_language_valid = utilsdll.winrt_OCR_check_language_valid
winrt_OCR_check_language_valid.argtypes = (c_wchar_p,)
winrt_OCR_check_language_valid.restype = c_bool

winrt_OCR_get_AvailableRecognizerLanguages = (
    utilsdll.winrt_OCR_get_AvailableRecognizerLanguages
)
winrt_OCR_get_AvailableRecognizerLanguages.argtypes = (c_void_p,)

winrt_capture_window = utilsdll.winrt_capture_window
winrt_capture_window.argtypes = c_void_p, c_void_p, c_bool


class WinRT:
    @staticmethod
    def OCR_check_language_valid(lang: str) -> bool:
        return winrt_OCR_check_language_valid(lang)

    @staticmethod
    def OCR(data: bytes, lang: str):
        ret = []

        def cb(x1, y1, x2, y2, text):
            ret.append((text, x1, y1, x2, y2))

        winrt_OCR(
            data,
            len(data),
            lang,
            CFUNCTYPE(None, c_float, c_float, c_float, c_float, c_wchar_p)(cb),
        )
        return ret

    @staticmethod
    def OCR_get_AvailableRecognizerLanguages():
        ret = []
        winrt_OCR_get_AvailableRecognizerLanguages(
            CFUNCTYPE(None, c_wchar_p, c_wchar_p)(lambda t, d: ret.append((t, d)))
        )
        return ret

    @staticmethod
    def capture_window(hwnd, blackborderremove=False):
        ret = []

        def cb(ptr, size):
            ret.append(ptr[:size])

        winrt_capture_window(
            hwnd, CFUNCTYPE(None, POINTER(c_char), c_size_t)(cb), blackborderremove
        )
        if len(ret):
            return ret[0]
        return None


# winrt
_AES_decrypt = utilsdll.AES_decrypt
_AES_decrypt.argtypes = c_void_p, c_void_p, c_void_p, c_size_t


def AES_decrypt(key: bytes, iv: bytes, data: bytes) -> bytes:
    buff = create_string_buffer(data)
    _AES_decrypt(key, iv, buff, len(data))
    return bytes(buff)[:-1]


IsDLLBit64 = utilsdll.IsDLLBit64
IsDLLBit64.argtypes = (c_wchar_p,)
IsDLLBit64.restype = c_bool

CreateShortcut = utilsdll.CreateShortcut
CreateShortcut.argtypes = LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR

GetParentProcessID = utilsdll.GetParentProcessID
GetParentProcessID.argtypes = (DWORD,)
GetParentProcessID.restype = DWORD
MouseMoveWindow = utilsdll.MouseMoveWindow
MouseMoveWindow.argtypes = (HWND,)
IsMultiDifferentDPI = utilsdll.IsMultiDifferentDPI
IsMultiDifferentDPI.restype = c_bool

AdaptersServiceUninitialize = utilsdll.AdaptersServiceUninitialize
AdaptersServiceStartMonitor_Callback = CFUNCTYPE(None)
AdaptersServiceStartMonitor = utilsdll.AdaptersServiceStartMonitor
AdaptersServiceStartMonitor.argtypes = (AdaptersServiceStartMonitor_Callback,)
AdaptersServiceAdapterInfos_Callback = CFUNCTYPE(None, c_uint, c_uint, c_uint, LPCWSTR)
AdaptersServiceAdapterInfos = utilsdll.AdaptersServiceAdapterInfos
AdaptersServiceAdapterInfos.argtypes = (AdaptersServiceAdapterInfos_Callback,)


_GetPackagePathByPackageFamily = utilsdll.GetPackagePathByPackageFamily
GetPackagePathByPackageFamily_CALLBACK = CFUNCTYPE(None, LPCWSTR)
_GetPackagePathByPackageFamily.argtypes = (
    LPCWSTR,
    GetPackagePathByPackageFamily_CALLBACK,
)


def GetPackagePathByPackageFamily(packagename: str):
    ret: "list[str]" = []
    cb = GetPackagePathByPackageFamily_CALLBACK(ret.append)
    _GetPackagePathByPackageFamily(packagename, cb)
    if ret:
        return ret[0]
    return None


_FindPackages = utilsdll.FindPackages
_FindPackages_CB = CFUNCTYPE(None, LPCWSTR, LPCWSTR)
_FindPackages.argtypes = (_FindPackages_CB, LPCWSTR)


def FindPackages(checkid):
    ret: "list[tuple[str, str]]" = []

    def __cb(ret: list, name, path):
        ret.append((name, path))

    _FindPackages(_FindPackages_CB(functools.partial(__cb, ret)), checkid)
    return ret


_Markdown2Html = utilsdll.Markdown2Html
_Markdown2Html_cb = CFUNCTYPE(None, c_char_p)
_Markdown2Html.argtypes = c_char_p, _Markdown2Html_cb


def Markdown2Html(md: str):
    ret: "list[bytes]" = []
    _Markdown2Html(md.encode("utf8"), _Markdown2Html_cb(ret.append))
    if ret:
        return ret[0].decode("utf8")
    return md


_ListEndpoints = utilsdll.ListEndpoints
_ListEndpoints_CB = CFUNCTYPE(None, c_wchar_p, c_wchar_p)
_ListEndpoints.argtypes = (c_bool, _ListEndpoints_CB)


def ListEndpoints(isinput: bool):
    ret = []

    def __(name, _id):
        ret.append((name, _id))

    _ListEndpoints(isinput, _ListEndpoints_CB(__))
    return ret


GetDevicePixelRatioF = utilsdll.GetDevicePixelRatioF
GetDevicePixelRatioF.argtypes = (HWND,)
GetDevicePixelRatioF.restype = c_float

ShowLiveCaptionsWindow = utilsdll.ShowLiveCaptionsWindow
ShowLiveCaptionsWindow.argtypes = DWORD, c_bool
_GetLiveCaptionsText = utilsdll.GetLiveCaptionsText
_GetLiveCaptionsText_CB = CFUNCTYPE(None, c_wchar_p)
_GetLiveCaptionsText.argtypes = DWORD, _GetLiveCaptionsText_CB


def GetLiveCaptionsText(pid):
    ret: "list[str]" = []
    cb = _GetLiveCaptionsText_CB(ret.append)
    _GetLiveCaptionsText(pid, cb)
    if ret:
        return ret[0]
    return None


### OTHERS

glens_create_request = utilsdll.glens_create_request
glens_create_request_CB = CFUNCTYPE(None, POINTER(c_char), c_size_t)
glens_create_request.argtypes = (
    c_uint64,
    c_char_p,
    c_size_t,
    c_char_p,
    c_size_t,
    c_int32,
    c_int32,
    glens_create_request_CB,
)
glens_parse_response = utilsdll.glens_parse_response
glens_parse_response_CB = CFUNCTYPE(None, c_char_p, c_float, c_float, c_float, c_float)
glens_parse_response.argtypes = c_char_p, c_size_t, glens_parse_response_CB


wcocr_init = utilsdll.wcocr_init
wcocr_init.argtypes = (
    c_wchar_p,
    c_wchar_p,
)
wcocr_init.restype = c_void_p

wcocr_destroy = utilsdll.wcocr_destroy
wcocr_destroy.argtypes = (c_void_p,)

wcocr_ocr = utilsdll.wcocr_ocr
wcocr_ocr.argtypes = c_void_p, c_char_p, c_void_p
wcocr_ocr.restype = c_bool
wcocr_ocr_CB = CFUNCTYPE(None, c_float, c_float, c_float, c_float, c_char_p)


RunMessageLoop = utilsdll.RunMessageLoop
CreateMessageWindow = utilsdll.CreateMessageWindow
CreateMessageWindow.argtypes = (WindowMessageCallback_t,)
CreateMessageWindow.restype = HWND

CreateSelectRangeWindow = utilsdll.CreateSelectRangeWindow
CreateSelectRangeWindow_CB = CFUNCTYPE(
    None, c_int, c_int, c_int, c_int, c_int, c_int, POINTER(c_char), c_size_t
)
CreateSelectRangeWindow.argtypes = (
    HWND,
    c_float,
    c_int,
    c_int,
    c_int,
    c_float,
    CreateSelectRangeWindow_CB,
)


_bass_code_cast = utilsdll.bass_code_cast
bass_code_cast_CB = CFUNCTYPE(None, POINTER(c_char), c_size_t)
_bass_code_cast.argtypes = bass_code_cast_CB, c_char_p, c_size_t, c_char_p, c_int, c_int


def bass_code_cast(bs, to="mp3", mp3kbps=0, opusbitrate=0):
    ret = []

    def cb(ptr, size):
        ret.append(ptr[:size])

    _bass_code_cast(
        bass_code_cast_CB(cb), bs, len(bs), to.encode(), mp3kbps, opusbitrate
    )
    if ret:
        return ret[0]
    return None


HSTREAM = DWORD  # sample stream handle
bass_handle_create = utilsdll.bass_handle_create
bass_handle_create.argtypes = c_void_p, c_size_t, c_bool
bass_handle_create.restype = HSTREAM
bass_handle_free = utilsdll.bass_handle_free
bass_handle_free.argtypes = (HSTREAM,)
bass_handle_play = utilsdll.bass_handle_play
bass_handle_play.argtypes = HSTREAM, c_float
bass_handle_play.restype = c_bool
bass_handle_isplaying = utilsdll.bass_handle_isplaying
bass_handle_isplaying.argtypes = (HSTREAM,)
bass_handle_isplaying.restype = c_bool

bass_stream_handle_create = utilsdll.bass_stream_handle_create
bass_stream_handle_create.argtypes = c_void_p, c_size_t
bass_stream_handle_create.restype = HSTREAM
bass_stream_push_data = utilsdll.bass_stream_push_data
bass_stream_push_data.argtypes = HSTREAM, c_void_p, c_size_t
bass_stream_push_data.restype = c_bool
bass_pcm_create = utilsdll.bass_pcm_create
bass_pcm_create.argtypes = DWORD, DWORD
bass_pcm_create.restype = HSTREAM
bass_pcm_push = utilsdll.bass_pcm_push
bass_pcm_push.argtypes = HSTREAM, c_void_p, DWORD
bass_pcm_push.restype = c_bool

_SearchDllPath = utilsdll.SearchDllPath
SearchDllPathCB = CFUNCTYPE(None, LPCWSTR)
_SearchDllPath.argtypes = LPCWSTR, SearchDllPathCB


def SearchDllPath(filename):
    _ = []
    _SearchDllPath(filename, SearchDllPathCB(_.append))
    if _:
        return _[0]


IsDLLBitSameAsMe = utilsdll.IsDLLBitSameAsMe
IsDLLBitSameAsMe.argtypes = (LPCWSTR,)
IsDLLBitSameAsMe.restype = c_bool

_AnalysisDllImports = utilsdll.AnalysisDllImports
AnalysisDllImports_CB = CFUNCTYPE(None, c_char_p, DWORD, c_bool)
_AnalysisDllImports.argtypes = LPCWSTR, AnalysisDllImports_CB
_AnalysisDllExports = utilsdll.AnalysisDllExports
AnalysisDllExports_CB = CFUNCTYPE(None, c_char_p)
_AnalysisDllExports.argtypes = LPCWSTR, AnalysisDllExports_CB


def AnalysisDllExports(file):
    result: "list[str]" = []

    def _cb(name: bytes):
        result.append(name.decode())

    _AnalysisDllExports(file, AnalysisDllExports_CB(_cb))

    return result


def AnalysisDllImports(file, needNameOnly=True, Allimports=True):

    class Result:
        def __repr__(self):
            return str(dict(imports=self.imports, delay_imports=self.delay_imports))

        def __init__(self):
            self.imports: "list[tuple[str, int]|str]" = []
            self.delay_imports: "list[tuple[str, int]|str]" = []

    _res = Result()

    def _cb(fn: bytes, off, isimport):
        if isimport:
            _res.imports.append((fn.decode(), off))
        else:
            _res.delay_imports.append((fn.decode(), off))

    _AnalysisDllImports(file, AnalysisDllImports_CB(_cb))
    if needNameOnly:
        _res.imports = [_[0] for _ in _res.imports]
        _res.delay_imports = [_[0] for _ in _res.delay_imports]
    if Allimports:
        return _res.imports + _res.delay_imports
    return _res


GetProcessMemory = utilsdll.GetProcessMemory
GetProcessMemory.argtypes = (DWORD,)
GetProcessMemory.restype = c_uint64
GetProcessVRAM = utilsdll.GetProcessVRAM
GetProcessVRAM.argtypes = DWORD, c_bool
GetProcessVRAM.restype = c_uint64

_ListXpuVendors = utilsdll.ListXpuVendors
_ListXpuVendorscb = CFUNCTYPE(None, LPCWSTR)
_ListXpuVendors.argtypes = c_bool, _ListXpuVendorscb


def ListXpuVendors(gpu: bool = True):
    __ = set()
    _ListXpuVendors(gpu, _ListXpuVendorscb(__.add))
    return __


CreateUrlProtocol = utilsdll.CreateUrlProtocol
CreateUrlProtocol.argtypes = (LPCWSTR,)
