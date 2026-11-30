import time, uuid, json
import os, threading, re, copy
from qtsymbols import *
from traceback import print_exc
from urllib.parse import unquote
from sometypes import TranslateResult, TranslateError, WordSegResult
from myutils.config import (
    globalconfig,
    ui_settings,
    savehook_new_list,
    findgameuidofpath,
    magpie_config,
    savehook_new_data,
    static_data,
    translatorsetting,
    getlanguse,
    _TR,
    saveallconfig,
    dynamicapiname,
    dynamiclink,
    relpath,
)
from ctypes import cast, c_wchar_p
from ctypes.wintypes import UINT, WPARAM, LPARAM
from myutils.keycode import mod_map_r
from gobject import sys_le_xp
from myutils.mecab import mecab, latin, jiebapinyin, spacy_wrapper
from myutils.utils import (
    parsemayberegexreplace,
    find_or_create_uid,
    parsekeystringtomodvkcode,
    checkpostusing,
    checkmd5reloadmodule,
    stringfyerror,
    targetmod,
    translate_exits,
    cishuexits,
    useExCheck,
    safe_escape,
    getlangsrc,
)
from language import Languages
from myutils.wrapper import threader, tryprint
from gui.showword import searchwordW
from myutils.hwnd import getExeIcon
from NativeUtils import getcurrexe
from textio.textsource.copyboard import copyboard
from textio.textsource.texthook import texthook
from textio.textsource.ocrtext import ocrtext
from gui.ocrtranslationoverlay import (
    route_overlay_translation,
    overlay_source_displays,
    overlay_source_is_current,
    OCRRegionTask,
)
from textio.textsource.filetrans import filetrans
from textio.textsource.mssr import mssr
from gui.selecthook import hookselect
from gui.translatorUI import TranslatorWindow
import functools, gobject
import gui.fluent
from gui.transhist import transhist
from gui.edittext import edittext
from gui.flowsearchword import WordViewTooltip
import importlib, qtawesome
from functools import partial
from gui.attachprocessdialog import AttachProcessDialog
import windows
import NativeUtils
from gui.gamemanager.common import startgame
from myutils.post import POSTSOLVE
from myutils.utils import nowisdark
from myutils.somedatabase import somedatabase
from myutils.audioplayer import series_audioplayer
from gui.dynalang import LAction, LDialog
from gui.setting.setting import Setting
from gui.usefulwidget import PopupWidget, pixmapviewer, create_centered_rect
from gui.RichMessageBox import RichMessageBox
from gui.rendertext.texttype import TextType, SpecialColor, TranslateColor
from network.server.servicecollection import registerall
from network.server.tcpservice import TCPService
from tts.basettsclass import TTSbase
from cishu.cishubase import cishubase
from translator.basetranslator import basetrans
from textio.textoutput.outputerbase import Base as outputerbase
from myutils.updater import versioncheckthread
from gui.qevent import DarkLightChangedEvent
from gui.setting.translate import autostartllamacpp
from collections import OrderedDict
from itertools import islice


def _same_ocr_source(a, b):
    """同一 OCR 来源判同：区域+修订（ocr_overlay_context）再加块序号。
    同一选框里内容相同的两个块是不同来源，不能因文本相同被判重复；
    普通字符串（无来源）之间仍按文本去重。"""
    return (
        getattr(a, "ocr_overlay_context", None)
        == getattr(b, "ocr_overlay_context", None)
        and getattr(a, "ocr_block_index", None)
        == getattr(b, "ocr_block_index", None)
    )


class HistoryHelper:
    # 仅记录主界面中显示的内容，不要显示具有回调的内容。
    class singlehistory:
        def __init__(self, text: str):
            self.text = text
            self.trans: "OrderedDict[str, str]" = OrderedDict()

        def appendtrans(self, api, trans):
            self.trans[api] = trans

        def __repr__(self):
            return str(dict(text=self.text, trans=self.trans))

    def __init__(self):
        self.record: "OrderedDict[uuid.UUID, HistoryHelper.singlehistory]" = (
            OrderedDict()
        )
        self.viewptr = -1

    def __repr__(self):
        return str(self.record)

    def appendtext(self, uid, text):
        self.viewptr = -1
        self.record[uid] = HistoryHelper.singlehistory(text)

    def appendtrans(self, uid, api, trans):
        if uid not in self.record:
            return
        self.record[uid].appendtrans(api, trans)

    def get_offset(self, offset: int):
        to = self.viewptr + offset
        if to >= 0:
            return
        if to < -len(self.record):
            return
        self.viewptr = to
        pos = len(self.record) + to
        return next(islice(self.record.values(), pos, pos + 1))


class BASEOBJECT(QObject):
    setstylesheetsignal = pyqtSignal()
    safeinvokefunction = pyqtSignal(object)
    setimage = pyqtSignal(QImage)
    setresult = pyqtSignal(object)
    voicelistsignal = pyqtSignal(object)
    portconflict = pyqtSignal(str)
    thresholdsett2 = pyqtSignal(str)
    thresholdsett1 = pyqtSignal(str)
    progresssignal2 = pyqtSignal(str, int)
    progresssignal3 = pyqtSignal(int)
    progresssignal4 = pyqtSignal(str, int)
    versiontextsignal = pyqtSignal(str)
    clipboardcallback = pyqtSignal(bool, str)
    hover_search_word = pyqtSignal(dict)
    settin_ui_showsignal = pyqtSignal()
    showandsolvesig = pyqtSignal(str, str)
    selecthookbuttonstatus = pyqtSignal(bool)
    backtransparentstatus = pyqtSignal(bool)
    backtransparentstatus_2 = pyqtSignal(bool)
    show_fany_switch = pyqtSignal(bool)
    show_original_switch = pyqtSignal(bool)
    sourceswitchs = pyqtSignal(str, bool)
    fenyinsettings = pyqtSignal(bool)
    fencisettings = pyqtSignal(bool)
    dispatch_translate = pyqtSignal(str, str)
    createimageviewsig = pyqtSignal(QWidget)
    switchtotspage = pyqtSignal()
    RichMessageBox = pyqtSignal(object)
    starttranslatefiles = pyqtSignal(list)
    ocr_search_word_save_image = pyqtSignal(QImage)
    llamacppstatus = pyqtSignal(int)
    llamacppstdout = pyqtSignal(str)
    llamacppstdoutstatus = pyqtSignal(dict)
    llamacppcurrversion = pyqtSignal(object)
    llamacpparchcheck = pyqtSignal(object)
    llamacppdownloadprogress = pyqtSignal(str, str, object, object)
    llamacppdownloadcheck = pyqtSignal(int)
    llamacppposttask = pyqtSignal(str, object)
    wheelhistory = pyqtSignal(int)
    switchdisplayengine = pyqtSignal(str)
    # OCR 选框右键菜单切换 原地显示翻译 -> 同步设置页开关（btn.setChecked）
    ocr_inplace_switch = pyqtSignal(bool)
    # 原地显示翻译 样式（背景色/文字色/对齐）任一侧修改 -> 同步另一侧控件
    ocr_style_sync = pyqtSignal(str)
    # 范围框右键菜单切换 鼠标穿透 -> 同步设置页开关（btn.setChecked）
    ocr_mousetransp_sync = pyqtSignal(bool)
    # 主窗口右键菜单切换 附加浏览器插件 -> 同步设置页引擎卡里的开关
    webview_loadext_sync = pyqtSignal(bool)

    def connectsignal(self, signal: pyqtBoundSignal, callback):
        if signal in self.__cachesignal:
            signal.disconnect()
            callback(*self.__cachesignal[signal])
        elif signal in self.__cachesignal2:
            signal.disconnect()
            for arg in self.__cachesignal2[signal]:
                callback(*arg)
        signal.connect(callback)

    def __connect_internal_all(self, signal: pyqtBoundSignal):
        self.__cachesignal2[signal] = []
        signal.connect(functools.partial(self.__connect_internal_2, signal))

    def __connect_internal_2(self, signal, *arg):
        self.__cachesignal2[signal].append(arg)

    def __connect_internal(self, signal: pyqtBoundSignal):
        signal.connect(functools.partial(self.__connect_internal_1, signal))

    def __connect_internal_1(self, signal, *arg):
        self.__cachesignal[signal] = arg

    def __safeinvoke(self, fobj):
        try:
            fobj()
        except:
            print_exc()

    def initsignals(self):
        self.__cachesignal: "dict[pyqtBoundSignal, tuple]" = {}
        self.__cachesignal2: "dict[pyqtBoundSignal, list]" = {}
        self.__connect_internal(self.switchdisplayengine)
        self.__connect_internal_all(self.llamacppstdout)
        self.__connect_internal(self.llamacppdownloadprogress)
        self.__connect_internal(self.llamacppdownloadcheck)
        self.__connect_internal(self.llamacpparchcheck)
        self.__connect_internal(self.llamacppstdoutstatus)
        self.__connect_internal(self.llamacppcurrversion)
        self.__connect_internal(self.dispatch_translate)
        self.__connect_internal(self.llamacppstatus)
        self.__connect_internal(self.ocr_search_word_save_image)
        self.__connect_internal(self.portconflict)
        self.__connect_internal(self.thresholdsett1)
        self.__connect_internal(self.thresholdsett2)
        self.__connect_internal(self.voicelistsignal)
        self.__connect_internal(self.setresult)
        self.__connect_internal(self.setimage)
        self.safeinvokefunction.connect(self.__safeinvoke)
        self.setstylesheetsignal.connect(self.setcommonstylesheet)
        self.__connect_internal(self.progresssignal2)
        self.__connect_internal(self.progresssignal3)
        self.__connect_internal(self.progresssignal4)
        self.__connect_internal(self.versiontextsignal)
        self.__connect_internal(self.showandsolvesig)
        self.createimageviewsig.connect(self.createimageview)
        self.RichMessageBox.connect(
            lambda _: RichMessageBox(gobject.base.focusWindow, *_)
        )
        self.wheelhistory.connect(self.__wheelhistory)

    @property
    def currentread(self):
        context = (
            globalconfig.get("read_raw", True),
            globalconfig.get("read_trans", False),
        )
        if context == (False, False):
            return None
        elif context == (True, False):
            return self.currenttext
        elif context == (False, True):
            return self.currenttranslate_1
        elif context == (True, True):
            return (self.currenttranslate_1, self.currenttext)[self.latest_is_origin]

    def __wheelhistory(self, offset: int):
        if not globalconfig.get("enable_wheel_history", True):
            return
        hist = self.history.get_offset(offset)
        if not hist:
            return
        self.currenttext = self.currenttext_raw = hist.text
        self.translation_ui.displayraw1.emit(hist.text, False, False)
        first = True
        for classname, trans in hist.trans.items():
            try:
                displayreskwargs = dict(
                    name=_TR(dynamicapiname(classname)),
                    color=TranslateColor(classname),
                    res=trans,
                    klass=classname,
                )
                self.translation_ui.displayres.emit(displayreskwargs)
                if first:
                    first = False
                    self.currenttranslate = self.currenttranslate_1 = ""
                if len(self.currenttranslate):
                    self.currenttranslate += "\n"
                self.currenttranslate += trans
                self.currenttranslate_1 = trans
            except:
                print_exc()

    def __init__(self) -> None:
        super().__init__()
        self.initsignals()
        self.willshutdown = False
        self.history = HistoryHelper()
        self.currentisdark = None
        self.update_avalable = False
        self.translators: "dict[str, basetrans]" = {}
        self.cishus: "dict[str, cishubase]" = {}
        self.specialreaders: "dict[object, TTSbase]" = {}
        self.textsource_p: "copyboard|texthook|ocrtext|filetrans|mssr" = None
        self.currenttext = ""
        self.currenttext_raw = ""
        self.statusok = True
        self.currenttranslate = ""
        self.currenttranslate_1 = ""
        self.latest_is_origin = True
        self.refresh_on_get_trans_signature = 0
        self.currentsignature = None
        self.text_clear_generation = 0
        self.isrunning = True
        self.solvegottextlock = threading.Lock()
        self.gettranslatelock = threading.Lock()
        self.outputers: "dict[str, outputerbase]" = {}
        self.processmethods = []
        self.AttachProcessDialog = None
        self.edittextui = None
        self.edittextui_cached = None
        self.notifyonce = set()
        self.audioplayer = series_audioplayer(playovercallback=self.ttsautoforward)
        self._internal_reader = None
        self.reader_uid = None
        self.__hwnd = None
        self.gameuid = 0
        self.autoswitchgameuid = True
        self.istriggertoupdate = False
        self.service = TCPService()
        registerall(self.service)

    def createimageview(self, parent):
        m = LDialog(parent, Qt.WindowType.WindowCloseButtonHint)
        m.setWindowTitle("微信赞赏码")
        lb = pixmapviewer()
        l = QHBoxLayout(m)
        l.addWidget(lb)
        img = QPixmap.fromImage(QImage("files/static/zan.jpg"))
        lb.showpixmap(img)
        m.resize(350, 350)
        m.exec()

    @threader
    def serviceinit(self):
        gobject.base.portconflict.emit("")
        self.service.stop()
        if globalconfig.get("networktcpenable", False):
            try:
                self.service.init(globalconfig.get("networktcpport", 2333))
            except OSError:
                gobject.base.portconflict.emit("端口冲突")

    @threader
    def ttsautoforward(self, isforce):
        if isforce:
            return
        if not globalconfig.get("ttsautoforward", False):
            return
        if not globalconfig.get("autorun", True):
            return
        windows.SetForegroundWindow(self.hwnd)
        time.sleep(0.001)
        windows.keybd_event(windows.VK_RETURN, 0, 0, 0)
        time.sleep(0.001)
        windows.keybd_event(windows.VK_RETURN, 0, windows.KEYEVENTF_KEYUP, 0)

    @property
    def reader(self) -> TTSbase:
        return self._internal_reader

    @reader.setter
    def reader(self, _: TTSbase):
        if _ is None:
            self._internal_reader = None
            self.reader_uid = None
            gobject.base.voicelistsignal.emit(None)
        else:
            if self.reader_uid != _.uid:
                return
            self._internal_reader = _
            gobject.base.voicelistsignal.emit(_)

    @property
    def textsource(self):
        return self.textsource_p

    @property
    def hwnd(self):
        return self.__hwnd

    @hwnd.setter
    def hwnd(self, __hwnd):
        self.__hwnd = __hwnd
        if not __hwnd:
            self.translation_ui.processismuteed = False
            self.translation_ui.isbindedwindow = False
            self.translation_ui.refreshtooliconsignal.emit()
            if self.autoswitchgameuid:
                self.gameuid = 0
        else:
            _pid = windows.GetWindowThreadProcessId(__hwnd)
            if _pid:
                try:
                    NativeUtils.MonitorPidVolume(_pid)
                except:
                    print_exc()
                self.translation_ui.isbindedwindow = True
                self.translation_ui.refreshtooliconsignal.emit()
                try:
                    if self.autoswitchgameuid:
                        gameuid, _ = findgameuidofpath(NativeUtils.GetProcessFileName(_pid))
                        if gameuid:
                            self.gameuid = gameuid
                except:
                    print_exc()
            else:
                if self.autoswitchgameuid:
                    self.gameuid = 0
        if self.textsource:
            self.textsource.hwndChanged(__hwnd)
        if globalconfig.get("keepontop", True):
            self.translation_ui.settop()

    @textsource.setter
    def textsource(self, _):
        if _ is None:
            if self.textsource_p:
                try:
                    self.textsource_p.endX()
                except:
                    print_exc()
            self.autoswitchgameuid = True
            self.hwnd = None
            self.gameuid = 0
        self.textsource_p = _

    @threader
    def safeloadprocessmodels(self):
        for item in static_data["transoptimi"]:
            name = item["name"]
            try:
                checkpath = "LunaTranslator/transoptimi/" + name + ".py"
                if os.path.exists(checkpath) == False:
                    continue
                mm = "transoptimi." + name

                Process = importlib.import_module(mm).Process

                def __(kls, _name):
                    class klass(kls):
                        @property
                        def using(self):
                            if "using_X" in dir(self):
                                try:
                                    return self.using_X
                                except:
                                    return False
                            return checkpostusing(_name)

                    return klass()

                object = __(Process, name)
                self.processmethods.append({"name": name, "object": object})
            except:
                print_exc()

    def solvebeforetrans(self, content):
        contexts = []
        for method in self.processmethods:
            context = None
            try:
                if method["object"].using:
                    if "process_before" in dir(method["object"]):
                        _ = method["object"].process_before(content)
                        if isinstance(_, tuple):
                            content, context = _
                        else:
                            content = _
            except:
                print_exc()
            contexts.append(context)
        return content, contexts

    def solveaftertrans(self, res, mp):
        if not res:
            return res
        for i, method in enumerate(self.processmethods):

            context = mp[i]
            try:
                if method["object"].using:
                    if "process_after" in dir(method["object"]):
                        res = method["object"].process_after(res, context)
            except:
                print_exc()
        return res

    def parsehira(self, text: str):
        need = (
            globalconfig.get("isshowhira", True)
            or globalconfig.get("show_fenci", True)
            or self.translation_ui.translate_text.textbrowser._clickhovershow
        )
        if not need:
            return []

        if text.isascii():
            if getlangsrc() in (Languages.English,):
                try:
                    if "spacy_wrapper" not in dir(self):
                        self.spacy_wrapper = spacy_wrapper()
                except:
                    self.spacy_wrapper = None
                try:
                    if self.spacy_wrapper:
                        return self.spacy_wrapper.safeparse(text)
                except:
                    pass
            return latin().safeparse(text)
        if getlangsrc() in (Languages.Chinese, Languages.TradChinese):
            return jiebapinyin().safeparse(text)
        elif (getlangsrc() in (Languages.Auto, Languages.Japanese)) and self.mecab_:
            return self.mecab_.safeparse(text)
        else:
            return latin().safeparse(text)

    def displayinfomessage(self, text, infotype):
        if infotype == "<notrans>":
            if hasattr(text, "ocr_overlay_context") and not overlay_source_is_current(text):
                return
            overlay_live = overlay_source_displays(text)
            route_overlay_translation(text, "ocr", text)
            if not overlay_live:  # 原地显示时主窗口不显示
                self._display_before_clear(
                    self.text_clear_generation, self.translation_ui.displayres,
                    dict(
                        color=SpecialColor.RawTextColor,
                        res=text,
                        clear=True,
                        klass=str(uuid.uuid4()),
                    )
                )
            self.currenttext_raw = text
            self.currenttext = text
            self.statusok = True
            self.currenttranslate = text
            self.latest_is_origin = False
            return
        else:
            msgs = [
                ("<msg_info_refresh>", TextType.Info),
                ("<msg_error_Translator>", TextType.Error_translator),
                ("<msg_error_Origin>", TextType.Error_origin),
            ]
            for msg, t in msgs:
                if infotype == msg:
                    self.translation_ui.displaystatus.emit(text, t)
                    return

    def maybeneedtranslateshowhidetranslate(self):
        if globalconfig.get("showfanyi", True):
            self.textgetmethod(
                self.currenttext,
                is_auto_run=False,
                isRefresh=True,
                skippreprocess=True,
            )
            self.translation_ui.translate_text.showhidetranslate(True)
        else:
            self.translation_ui.translate_text.showhidetranslate(False)

    def updaterawtext(self, text):
        self.currenttext = text
        self.currenttext_raw = text
        self.statusok = False
        self.latest_is_origin = True
        self.translation_ui.displayraw2.emit(text)

    def textgetmethod(
        self,
        text,
        is_auto_run=True,
        waitforresultcallback=None,
        waitforresultcallbackengine=None,
        waitforresultcallbackengine_force=False,
        erroroutput=None,
        updateTranslate=False,
        isFromHook=False,
        statusok=True,
        isRefresh=False,
        skippreprocess=False,
    ):
        with self.solvegottextlock:
            sources = getattr(text, "ocr_region_sources", None)
            requests = sources if sources and waitforresultcallback is None else (text,)
            for region_text in requests:
                if (waitforresultcallback is None and hasattr(region_text, "ocr_overlay_context")
                        and not overlay_source_is_current(region_text)):
                    continue
                if getattr(region_text, "ocr_direct_translation", False):
                    self.displayinfomessage(region_text, "<notrans>")
                    continue
                succ = self.textgetmethod_1(
                    region_text,
                    is_auto_run=is_auto_run,
                    waitforresultcallback=waitforresultcallback,
                    waitforresultcallbackengine=waitforresultcallbackengine,
                    waitforresultcallbackengine_force=waitforresultcallbackengine_force,
                    erroroutput=erroroutput,
                    updateTranslate=updateTranslate,
                    isFromHook=isFromHook,
                    statusok=statusok,
                    isRefresh=isRefresh,
                    skippreprocess=skippreprocess,
                )
                if waitforresultcallback and not succ:
                    waitforresultcallback(TranslateResult())

    def _display_before_clear(self, generation, signal, *args):
        # Recheck on the GUI thread: a streaming fragment can already be in
        # Qt's event queue when the user clicks Clear.
        def display():
            if generation == self.text_clear_generation:
                signal.emit(*args)

        self.safeinvokefunction.emit(display)

    def __erroroutput(self, generation, klass, erroroutput, _showrawfunction, e, t):

        if erroroutput:
            return erroroutput(TranslateError(klass, e))
        if klass:
            e = _TR(dynamicapiname(klass)) + ": " + e
        self._delayshowraw(_showrawfunction)
        self._display_before_clear(generation, self.translation_ui.displaystatusklass, e, t, klass)

    def textgetmethod_1(
        self,
        text: str,
        is_auto_run=True,
        waitforresultcallback=None,
        waitforresultcallbackengine=None,
        waitforresultcallbackengine_force=False,
        erroroutput=None,
        updateTranslate=False,
        isFromHook=False,
        statusok=True,
        isRefresh=False,
        skippreprocess=False,
    ):
        if not text:
            return
        if not text.strip():
            return
        if (
            is_auto_run
            and text == self.currenttext_raw
            and statusok == self.statusok
            and _same_ocr_source(text, self.currenttext_raw)
        ):
            return
        generation = self.text_clear_generation
        origin = text
        # 原地显示翻译：本条文本的译文走 OCR 覆盖层，主窗口不再显示
        # 原文/译文（TTS、输出、历史、翻译记录不受影响）。全局开关或
        # 来源容器强制原地显示（单次OCR常驻容器）均算
        ocr_overlay_source = None
        if not waitforresultcallback:
            candidate = self.currenttext_raw if isRefresh else origin
            if overlay_source_displays(candidate):
                ocr_overlay_source = candidate
        __erroroutput = functools.partial(self.__erroroutput, generation, None, erroroutput, None)
        currentsignature = uuid.uuid4() if not isRefresh else self.currentsignature
        try:
            text = POSTSOLVE(
                text,
                isEx=waitforresultcallback,
                isFromHook=isFromHook,
                skippreprocess=skippreprocess,
            )
            gobject.base.showandsolvesig.emit(origin, text)
            if not text:
                return
            if not text.strip():
                return
        except Exception as e:
            __erroroutput(stringfyerror(e), TextType.Error_origin)
            return

        if waitforresultcallback is None and generation != self.text_clear_generation:
            return
        if (
            is_auto_run
            and text == self.currenttext
            and statusok == self.statusok
            and _same_ocr_source(origin, self.currenttext_raw)
        ):
            return
        self.currentsignature = currentsignature
        if is_auto_run and (
            len(text) < globalconfig["minlength"]
            or len(text) > globalconfig["maxlength"]
        ):

            if len(text) > globalconfig["maxlength"]:
                text = text[: globalconfig["maxlength"]] + "……"

            if ocr_overlay_source is None:
                self._display_before_clear(
                    generation, self.translation_ui.displayraw1,
                    text, updateTranslate, is_auto_run
                )
            if statusok and not isRefresh:
                self.transhis.getnewsentencesignal.emit(text)
            self.maybesetedittext(text)
            return

        _showrawfunction_unsafe = None
        if not waitforresultcallback:
            if not isRefresh:
                self.currenttext = text
                self.currenttext_raw = origin
                self.statusok = statusok
                self.currenttranslate = ""
                self.currenttranslate_1 = ""
                self.latest_is_origin = True
                if globalconfig.get("read_raw", True):
                    self.readcurrent()
                self.dispatchoutputer(text, True)

            if ocr_overlay_source is None:
                _showrawfunction_unsafe = functools.partial(
                    self._display_before_clear, generation, self.translation_ui.displayraw1,
                    text,
                    updateTranslate,
                    is_auto_run,
                )

        def __(_, uid, text):
            if _:
                _()
            self.history.appendtext(uid, text)

        _showrawfunction = functools.partial(
            __, _showrawfunction_unsafe, currentsignature, text
        )
        if statusok and not isRefresh:
            self.transhis.getnewsentencesignal.emit(text)
            try:
                self.textsource.sqlqueueput((text, origin))
            except:
                pass
        self.maybesetedittext(text)

        if (
            not waitforresultcallback
            and not globalconfig.get("showfanyi", True)
            # 显示翻译 关闭时不翻译——但走覆盖层（原地显示）的文本除外
            and ocr_overlay_source is None
        ):
            return _showrawfunction()

        text_solved, optimization_params = self.solvebeforetrans(text)
        if not text_solved:
            return _showrawfunction()

        maybehaspremt = {}
        skip_other_on_success = False
        fix_rank = globalconfig["fix_translate_rank_rank"].copy()
        if ("rengong" in self.translators) and (
            not (is_auto_run and globalconfig["fanyi"]["rengong"].get("manual", False))
        ):
            contentraw = self.analyzecontent(text_solved, optimization_params)
            try:
                res = self.translators["rengong"].translate(contentraw)
                res = self.solveaftertrans(res, optimization_params)
            except:
                print_exc()
                res = None
            maybehaspremt["rengong"] = res
            skip_other_on_success = (
                res and self.translators["rengong"].config["skip_other_on_success"]
            )

        if (
            (not skip_other_on_success)
            and ("premt" in self.translators)
            and (
                not (
                    is_auto_run and globalconfig["fanyi"]["premt"].get("manual", False)
                )
            )
        ):
            contentraw = self.analyzecontent(text_solved, optimization_params)
            try:
                maybehaspremt = self.translators["premt"].translate(contentraw)
                for k in maybehaspremt:
                    maybehaspremt[k] = self.solveaftertrans(
                        maybehaspremt[k], optimization_params
                    )
            except:
                print_exc()
            other = list(set(maybehaspremt.keys()) - set(fix_rank))
            idx = fix_rank.index("premt")
            fix_rank = fix_rank[:idx] + other + fix_rank[idx + 1 :]

        real_fix_rank = []
        if skip_other_on_success:
            real_fix_rank.append("rengong")
        else:
            for engine in fix_rank:
                if (engine not in self.translators) and (engine not in maybehaspremt):
                    continue
                real_fix_rank.append(engine)

        if len(real_fix_rank) == 0:
            return _showrawfunction()

        if waitforresultcallbackengine:
            if waitforresultcallbackengine in real_fix_rank:
                real_fix_rank = [waitforresultcallbackengine]
            elif waitforresultcallbackengine_force:
                return

        usefultranslators = set(real_fix_rank)
        if (
            globalconfig.get("fix_translate_rank", False)
            and (not waitforresultcallback)
            and ocr_overlay_source is None  # 原地显示时主窗口不显示
        ):
            _showrawfunction = functools.partial(
                self._delaypreparefixrank, generation, _showrawfunction, real_fix_rank, is_auto_run
            )
        if not (updateTranslate or globalconfig.get("refresh_on_get_trans", False)):
            _showrawfunction()
            _showrawfunction = None
        # ocr_overlay_source 已在函数开头计算（原地显示时主窗口不显示）
        read_trans_once_check = []
        for engine in real_fix_rank:
            if engine in globalconfig["fanyi"]:
                _colork = engine
            else:
                _colork = "premt"
            self.create_translate_task(
                generation,
                currentsignature,
                usefultranslators,
                _colork,
                optimization_params,
                _showrawfunction,
                text,
                text_solved,
                waitforresultcallback,
                is_auto_run,
                result=maybehaspremt.get(engine),
                read_trans_once_check=read_trans_once_check,
                erroroutput=erroroutput,
                statusok=statusok,
                ocr_overlay_source=ocr_overlay_source,
            )
        return True

    def analyzecontent(self, text_solved, optimization_params):
        for _ in optimization_params:
            if isinstance(_, dict):
                _gpt_dict = _.get("gpt_dict", None)
                if _gpt_dict is None:
                    continue
                return _.get("gpt_dict_origin")
        return text_solved

    def _delaypreparefixrank(self, generation, _showrawfunction, real_fix_rank, is_auto_run):
        _showrawfunction()
        for engine in real_fix_rank:
            if engine not in globalconfig["fanyi"]:
                engine = "premt"
            displayreskwargs = dict(
                name="",
                color=TranslateColor(engine),
                res="",
                iter_context=(1, engine),
                klass=engine,
                is_auto_run=is_auto_run,
            )
            self._display_before_clear(generation, self.translation_ui.displayres, displayreskwargs)

    def create_translate_task(
        self,
        generation,
        currentsignature,
        usefultranslators,
        engine,
        optimization_params,
        _showrawfunction,
        text,
        text_solved,
        waitforresultcallback,
        is_auto_run,
        result,
        read_trans_once_check: list,
        erroroutput,
        statusok=True,
        ocr_overlay_source=None,
    ):
        callback = partial(
            self.GetTranslationCallback,
            generation,
            usefultranslators,
            waitforresultcallback,
            engine,
            currentsignature,
            optimization_params,
            _showrawfunction,
            text,
            read_trans_once_check,
            erroroutput,
            statusok=statusok,
            is_auto_run=is_auto_run,
            ocr_overlay_source=ocr_overlay_source,
        )
        # The legacy queue's third slot also protects synchronous API requests.
        # OCRRegionTask uses that slot only when no external callback exists;
        # the worker distinguishes it by ocr_overlay_task, never calls it, and
        # cancels it by this region's provenance rather than the shared queue.
        task = (
            callback,
            text_solved,
            (
                OCRRegionTask(ocr_overlay_source)
                if waitforresultcallback is None and ocr_overlay_source is not None
                else waitforresultcallback
            ),
            is_auto_run,
            optimization_params,
        )
        if result:
            # 预翻译
            callback(result, 1)
            callback(result, 2)
        else:

            self.translators[engine].gettask(task)

    def __safecallback(self, waitforresultcallback, klass, result=None):
        if not waitforresultcallback:
            return
        waitforresultcallback(TranslateResult(klass, result))

    def _delayshowraw(self, _showrawfunction):
        needshowraw = (
            _showrawfunction and self.refresh_on_get_trans_signature != _showrawfunction
        )
        if needshowraw:
            self.refresh_on_get_trans_signature = _showrawfunction
            _showrawfunction()

    def GetTranslationCallback(
        self,
        generation,
        usefultranslators: set,
        waitforresultcallback,
        classname,
        currentsignature,
        optimization_params,
        _showrawfunction,
        contentraw,
        read_trans_once_check: list,
        erroroutput,
        res: str,
        iter_res_status,
        iserror=False,
        statusok=True,
        is_auto_run=True,
        ocr_overlay_source=None,
    ):
        with self.gettranslatelock:
            usefultranslators.discard(classname)
            if (waitforresultcallback is None and ocr_overlay_source is None
                    and generation != self.text_clear_generation):
                return
            if ocr_overlay_source is not None and not overlay_source_is_current(
                ocr_overlay_source
            ):
                return
            if (
                waitforresultcallback is None
                and currentsignature != self.currentsignature
            ):
                # Other OCR regions remain current when the main window advances.
                if ocr_overlay_source is None:
                    return
                if iserror:
                    # 原地显示（多块派发时非末块的迟到错误）也要在
                    # 主窗口报出来，不能静默丢弃
                    self.__erroroutput(
                        generation, classname, erroroutput, _showrawfunction,
                        res, TextType.Error_translator,
                    )
                    return
                res = self.solveaftertrans(res, optimization_params)
                if res:
                    route_overlay_translation(ocr_overlay_source, classname, res)
                    if iter_res_status in (0, 2) and statusok:
                        self.history.appendtrans(currentsignature, classname, res)
                        try:
                            self.textsource.sqlqueueput((contentraw, classname, res))
                        except:
                            pass
                return

            safe_callback = functools.partial(
                self.__safecallback, waitforresultcallback, classname
            )
            __erroroutput = functools.partial(
                self.__erroroutput, generation, classname, erroroutput, _showrawfunction
            )
            if iserror:
                if erroroutput or (currentsignature == self.currentsignature):
                    __erroroutput(res, TextType.Error_translator)
                if len(usefultranslators) == 0:
                    safe_callback()
                return

            res = self.solveaftertrans(res, optimization_params)
            if not res:
                if len(usefultranslators) == 0:
                    safe_callback()
                return
            self._delayshowraw(_showrawfunction)
            if ocr_overlay_source is not None and not waitforresultcallback:
                route_overlay_translation(ocr_overlay_source, classname, res)
            elif (
                currentsignature == self.currentsignature
                and not waitforresultcallback
                and self.history.viewptr == -1
            ):
                route_overlay_translation(self.currenttext_raw, classname, res)
            if (
                (currentsignature == self.currentsignature)
                and (iter_res_status in (0, 1))
                and (not waitforresultcallback)
                and (self.history.viewptr == -1)
                and ocr_overlay_source is None  # 原地显示时主窗口不显示译文
            ):
                displayreskwargs = dict(
                    name=_TR(dynamicapiname(classname)),
                    color=TranslateColor(classname),
                    res=res,
                    iter_context=(iter_res_status, classname),
                    klass=classname,
                    is_auto_run=is_auto_run,
                )
                self._display_before_clear(generation, self.translation_ui.displayres, displayreskwargs)
            if iter_res_status in (0, 2):  # 0为普通，1为iter，2为iter终止

                if statusok:
                    if not waitforresultcallback:
                        self.history.appendtrans(currentsignature, classname, res)
                    self.transhis.getnewtranssignal.emit(
                        _TR(dynamicapiname(classname)), res
                    )
                    try:
                        self.textsource.sqlqueueput((contentraw, classname, res))
                    except:
                        pass
                gobject.base.dispatch_translate.emit(classname, res)
                if len(self.currenttranslate):
                    self.currenttranslate += "\n"
                self.currenttranslate += res
                self.currenttranslate_1 = res
                safe_callback(res)
                self.latest_is_origin = False
                if not waitforresultcallback:
                    if (
                        globalconfig.get("read_trans", False)
                        and (not read_trans_once_check)
                        and (
                            (globalconfig.get("toppest_translator") == classname)
                            or ((not globalconfig.get("toppest_translator")))
                        )
                    ):
                        self.readcurrent()
                        read_trans_once_check.append(classname)

                    self.dispatchoutputer(res, False)

    def __usewhich(self):

        try:
            for _ in (0,):
                gameuid = self.gameuid
                if not gameuid:
                    break
                if savehook_new_data[gameuid].get("tts_follow_default", True):
                    break
                tts_repair_merge = savehook_new_data[gameuid].get(
                    "tts_repair_merge", False
                )
                tts_skip_merge = savehook_new_data[gameuid].get("tts_skip_merge", False)
                if tts_skip_merge or tts_repair_merge:
                    _this = {"tts_repair_regex": [], "tts_skip_regex": []}
                    _this.update(copy.deepcopy(savehook_new_data[gameuid]))
                    if tts_repair_merge:
                        _ = copy.deepcopy(globalconfig["ttscommon"]["tts_repair_regex"])
                        _this["tts_repair_regex"] += _
                    if tts_skip_merge:
                        _ = copy.deepcopy(globalconfig["ttscommon"]["tts_skip_regex"])
                        _this["tts_skip_regex"] += _
                    return _this
                return savehook_new_data[gameuid]
        except:
            pass
        return globalconfig["ttscommon"]

    def ttsprocess(self, path, text):
        path1 = gobject.getconfig("posts/{}.py".format(path))
        if not os.path.exists(path1):
            return text
        return checkmd5reloadmodule(path1, "posts." + path).POSTSOLVE(text)

    def ttsrepair(self, text, usedict: dict):
        if usedict.get(
            "tts_repair", globalconfig["ttscommon"].get("tts_repair", False)
        ):
            if usedict.get("ttsprocess_use", False):
                try:
                    text = self.ttsprocess(usedict.get("ttsprocess_path"), text)
                except:
                    print_exc()
            text = parsemayberegexreplace(usedict.get("tts_repair_regex", []), text)
        return text

    def matchwhich(self, dic: "list[dict[str, str]]", res: str, isorigin: bool):
        for item in dic:
            range_ = item.get("range", 0)
            if range_ and ((range_ == 1) ^ isorigin):
                continue
            if item["regex"]:
                retext = safe_escape(item["key"])
                if item["condition"] == 1:
                    if re.search(retext, res):
                        return item
                elif item["condition"] == 0:
                    if re.match(retext, res) or re.search(retext + "[\n\r]*$", res):
                        # 用^xxx|xxx$有可能有点危险
                        return item
            else:
                if item["condition"] == 1:
                    if (
                        res.isascii()
                        and item["key"].isascii()
                        and (" " not in item["key"])
                    ):  # 目标可能有空格
                        resx = res.split(" ")
                        for i in range(len(resx)):
                            if resx[i] == item["key"]:
                                return item
                    else:
                        if item["key"] in res:
                            return item
                elif item["condition"] == 0:
                    if res.startswith(item["key"]) or res.rstrip("\n\r").endswith(
                        item["key"]
                    ):
                        return item
        return None

    def ttsskip(self, text, usedict: dict, isorigin) -> dict:
        if usedict.get("tts_skip", globalconfig["ttscommon"].get("tts_skip", False)):
            return self.matchwhich(usedict.get("tts_skip_regex", []), text, isorigin)
        return None

    @threader
    def readcurrent(self, force=False):
        if (not force) and (not globalconfig.get("autoread", False)):
            return
        text1 = self.currentread
        if not text1:
            return
        matchitme = self.ttsskip(text1, self.__usewhich(), self.latest_is_origin)
        reader = None
        if matchitme is None:
            reader = self.reader
        else:
            target = matchitme.get("target", "default")
            if target == "default":
                reader = self.reader
            elif target == "skip":
                if not force:
                    return
                reader = self.reader
            else:
                engine, voice, _ = target
                key = str((engine, voice))  # voice可能是list，无法hash
                reader = self.specialreaders.get(key, None)
                if reader == -1:
                    reader = self.reader
                elif reader is None:
                    try:
                        reader = self.loadreader(engine, privateconfig={"voice": voice})
                        self.specialreaders[key] = reader
                    except:
                        reader = self.reader
                        self.specialreaders[key] = -1
        if reader is None:
            return
        text2 = self.ttsrepair(text1, self.__usewhich())
        self.audioplayer.timestamp = uuid.uuid4()
        reader.read(text2, force, self.audioplayer.timestamp)

    @tryprint
    def read_text(self, text):
        if not self.reader:
            return
        self.audioplayer.timestamp = uuid.uuid4()
        self.reader.read(text, True, self.audioplayer.timestamp)

    def loadreader(self, use, privateconfig=None, init=True, uid=None) -> TTSbase:
        aclass = importlib.import_module("tts." + use).TTS
        if uid is None:
            uid = uuid.uuid4()
        obj = aclass(use, self.audioplayer.play, privateconfig, init, uid)
        return obj

    def __reader_usewhich(self):

        for key in globalconfig["reader"]:
            if (
                globalconfig["reader"][key]["use"]
                and os.path.exists(("LunaTranslator/tts/" + key + ".py"))
                and useExCheck(key, "tts." + key, "reader")
            ):
                return key
        return None

    @threader
    def startreader(self, use=None, checked=True, setting=False):
        if setting:
            if use != self.__reader_usewhich():
                return
            self.reader = None
            self.reader_uid = uuid.uuid4()
            self.reader = self.loadreader(use, uid=self.reader_uid)
            return
        if not checked:
            self.reader = None
            return
        if use is None:
            use = self.__reader_usewhich()
        if not use:
            self.reader = None
            return
        self.reader = None
        self.reader_uid = uuid.uuid4()
        self.reader = self.loadreader(use, uid=self.reader_uid)

    @tryprint
    def selectprocess(self, selectedp, title):
        pids, pexe, hwnd = selectedp
        if len(NativeUtils.collect_running_pids(pids)) == 0:
            return
        if not title:
            title = windows.GetWindowText(hwnd)

        if not globalconfig["sourcestatus2"]["texthook"]["use"]:
            return
        gameuid, reflist = findgameuidofpath(pexe)
        if gameuid:
            if not globalconfig.get("startgamenototop", True):
                idx = reflist.index(gameuid)
                reflist.insert(0, reflist.pop(idx))
        else:
            gameuid = find_or_create_uid(savehook_new_list, pexe, title)
            savehook_new_list.insert(0, gameuid)
        self.textsource.start(hwnd, pids, pexe, gameuid, autostart=False)

    def starttextsource(self, use=None, checked=True):
        self.translation_ui.showhidestate = False
        self.translation_ui.refreshtooliconsignal.emit()

        self.translation_ui.set_color_transparency()
        self.translation_ui.adjustbuttons()
        gobject.base.selecthookbuttonstatus.emit(
            globalconfig["sourcestatus2"]["texthook"]["use"]
        )
        self.textsource = None
        if checked:
            classes = {
                "ocr": ocrtext,
                "copy": copyboard,
                "texthook": texthook,
                "filetrans": filetrans,
                "mssr": mssr,
            }
            if use is None:
                use = list(
                    filter(
                        lambda _: globalconfig["sourcestatus2"][_]["use"],
                        classes.keys(),
                    )
                )
                use = None if len(use) == 0 else use[0]
            if use is None:
                return
            else:
                self.textsource = classes[use]()

    @threader
    def startmecab(self):
        self.mecab_ = None
        try:
            self.mecab_ = mecab()
        except:
            pass

    @threader
    def startoutputer(self):
        for classname in globalconfig["textoutputer"]:
            if not os.path.exists(
                "LunaTranslator/textio/textoutput/" + classname + ".py"
            ):
                continue
            aclass = importlib.import_module("textio.textoutput." + classname).Outputer
            self.outputers[classname] = aclass(classname)

    def dispatchoutputer(self, text, isorigin):
        for kls in self.outputers.values():
            kls.puttask(text, isorigin)

    def fanyiinitmethod(self, classname):
        try:
            p = translate_exits(classname)
            if not p:
                return None
            if not useExCheck(classname, p):
                return None
            aclass = importlib.import_module(p).TS
            return aclass(classname)
        except Exception as e:
            self.displayinfomessage(
                _TR(dynamicapiname(classname))
                + " import failed : "
                + str(stringfyerror(e)),
                "<msg_error_Translator>",
            )
            raise e

    def prepare(self, now=None, remove=False, _=None, sync=False):
        ff = self.commonloader if sync else threader(self.commonloader)
        ff("fanyi", self.translators, self.fanyiinitmethod, now, remove)

    def commonloader(
        self, fanyiorcishu, dictobject, initmethod, _type=None, remove=False
    ):
        if _type:
            self.commonloader_warp(fanyiorcishu, dictobject, initmethod, _type)
        else:
            if remove:
                __ = []
                for key in globalconfig[fanyiorcishu]:
                    if translate_exits(key):
                        continue
                    __.append(key)
                for key in __:
                    try:
                        globalconfig[fanyiorcishu].pop(key)
                        translatorsetting.pop(key)
                    except:
                        pass
            # 清理 rank 中已不存在的引擎项（如被删除的多实例 uuid）：它们
            # 不会被 commonloader_warp 移除（只遍历存在的引擎），却一直占着
            # 优先级序号，使自动切换条件 thisp==max(thisps) 永不成立
            rankkey = {
                "cishu": "cishuvisrank",
                "fanyi": "fix_translate_rank_rank",
            }.get(fanyiorcishu)
            if rankkey:
                for key in list(globalconfig[rankkey]):
                    if key not in globalconfig[fanyiorcishu]:
                        globalconfig[rankkey].remove(key)
            for key in globalconfig[fanyiorcishu]:
                self.commonloader_warp(fanyiorcishu, dictobject, initmethod, key)

    @threader
    def commonloader_warp(self, fanyiorcishu, dictobject, initmethod, _type):
        try:
            if _type in dictobject:
                dictobject.pop(_type)
            use = globalconfig[fanyiorcishu][_type]["use"]
            rankkeys = {"cishu": "cishuvisrank", "fanyi": "fix_translate_rank_rank"}
            rankkey = rankkeys.get(fanyiorcishu)
            if use:
                if _type not in globalconfig[rankkey]:
                    # 对于首选的翻译，如果关闭后重新激活，则置顶而非置底
                    # 若手动调整到非指定位置，则保持不变
                    if fanyiorcishu == "fanyi" and _type == globalconfig.get(
                        "toppest_translator"
                    ):
                        globalconfig[rankkey].insert(0, _type)
                    else:
                        globalconfig[rankkey].append(_type)
            else:
                if _type in globalconfig[rankkey]:
                    globalconfig[rankkey].remove(_type)
                return
            item = initmethod(_type)
            if item:
                dictobject[_type] = item
        except:
            print_exc()
            if _type in globalconfig[rankkey]:
                globalconfig[rankkey].remove(_type)

    @threader
    def startxiaoxueguan(self, type_=None, _=None):
        self.commonloader("cishu", self.cishus, self.cishuinitmethod, type_)

    def cishuinitmethod(self, type_):

        p = cishuexits(type_)
        if not p:
            raise Exception()
        amodel = importlib.import_module(p)
        if hasattr(amodel, "Cishu"):
            aclass = getattr(amodel, "Cishu")
        elif hasattr(amodel, type_):
            aclass = getattr(amodel, type_)
        elif hasattr(amodel, "MyCishu"):
            aclass = getattr(amodel, "MyCishu")
        else:
            raise Exception()
        return aclass(type_)

    def maybesetedittext(self, text):
        if self.edittextui:
            try:
                self.edittextui.getnewsentencesignal.emit(text)
            except:
                print_exc()
        self.edittextui_cached = text

    def createedittextui(self):
        try:
            self.edittextui = edittext(self.commonstylebase, self.edittextui_cached)
            if self.edittextui:
                self.edittextui.show()
        except:
            print_exc()

    def safecloseattachprocess(self):

        if self.AttachProcessDialog:
            try:
                self.AttachProcessDialog.close()
            except:
                pass

    def createattachprocess(self):
        try:
            self.AttachProcessDialog = AttachProcessDialog(
                self.commonstylebase, self.selectprocess, self.hookselectdialog
            )
            if self.AttachProcessDialog:
                self.AttachProcessDialog.show()
        except:
            print_exc()

    def setdarkandbackdrop(self, widget, dark):
        ismenulist = isinstance(widget, (QMenu, PopupWidget)) or (
            type(widget) == QFrame
        )
        if ((not ismenulist)) and self.__dontshowintaborsetbackdrop(widget):
            return
        if ismenulist:
            pass
        else:
            # 原"窗口特效"设置（其他界面）已删除，固定 MicaAlt（TABBEDWINDOW）
            NativeUtils.SetTheme(int(widget.winId()), dark, 3)

    def checkkeypresssatisfy(self, key, df=False):
        if not globalconfig["wordclickkbtriggerneed"].get(key, df):
            return -1
        keystring = globalconfig["wordclickkbtrigger"].get(key)
        if not keystring:
            return -1
        try:
            modes, vkcode = parsekeystringtomodvkcode(
                keystring, modes=True, canonlymod=True
            )
        except:
            print_exc()
            return -1
        allvk = [mod_map_r[mod] for mod in modes] + ([vkcode] if vkcode else [])
        return all(windows.GetAsyncKeyState(vk) & 0x8000 for vk in allvk)

    def aboutlinkclicked(self, link, parent):
        if link == "SCREENSHOTSETTING":

            def __():
                res = QFileDialog.getExistingDirectory(
                    self.translation_ui,
                    directory=globalconfig.get("screenshot_savepath", "")
                    .replace("{exename}", "")
                    .replace("{}", ""),
                )
                if res:
                    globalconfig["screenshot_savepath"] = relpath(
                        os.path.join(res, "{exename}")
                    )

            self.safeinvokefunction.emit(__)
        if link.startswith("OPEN-"):
            return os.startfile(unquote(link[5:]))
        if link == "WEIXIN":
            return self.createimageviewsig.emit(parent)
        if link == "WDADDEXCEPTION":
            return windows.ShellExecute(
                0,
                "runas",
                "powershell",
                r'Add-MpPreference -ExclusionPath "{}"'.format(
                    os.path.normpath(os.getcwd()),
                ),
                None,
                windows.SW_HIDE,
            )
        if link == "/":
            link = dynamiclink("", docs=True)
        os.startfile(link)

    @threader
    def clickwordcallback(self, wordd: dict, which: str):
        if isinstance(wordd, WordSegResult):
            word = wordd
        elif isinstance(wordd, dict):
            word = WordSegResult.from_dict(wordd)
        if word.specialinfo:
            self.aboutlinkclicked(word.specialinfo, self.translation_ui)
            return
        wordwhich = lambda k: (word.word, word.prototype)[
            globalconfig["usewordoriginfor"].get(k, False)
        ]
        sentence = self.currenttext

        funcs = {
            "searchword": (
                "usesearchword",
                True,
                "searchword_mousetrigger",
                lambda word1, append: self.searchwordW.search_word.emit(
                    dict(
                        word=word1,
                        sentence=sentence,
                        append=append,
                        checklangs=True,
                    )
                ),
            ),
            "searchword_S": (
                "usesearchword_S",
                False,
                "searchword_S_mousetrigger",
                lambda word1, append: threader(gobject.base.hover_search_word.emit)(
                    dict(
                        word=word1,
                        sentence=sentence,
                        append=append,
                        fromhover=which == "hover",
                        checklangs=True,
                    )
                ),
            ),
            "copyword": (
                "usecopyword",
                False,
                "copyword_S_mousetrigger",
                lambda word1, append: NativeUtils.ClipBoard.setText(
                    (NativeUtils.ClipBoard.text + word1) if append else word1
                ),
            ),
        }
        noneedkeys = []
        keytriggered = []
        append = False
        for k in funcs:
            if not globalconfig.get(funcs[k][0], funcs[k][1]):
                continue
            if which != globalconfig.get(funcs[k][2], "left"):
                if globalconfig.get(funcs[k][2], "left") == "left" and which == "right":
                    append = True
                else:
                    continue
            result = self.checkkeypresssatisfy(k)
            if result == -1:
                noneedkeys.append(k)
            elif result:
                keytriggered.append(k)
        useks = keytriggered if keytriggered else noneedkeys
        for k in useks:
            funcs[k][3](wordwhich(k), append)

    def __dontshowintaborsetbackdrop(self, widget: QWidget):
        window_flags = widget.windowFlags()
        if (
            Qt.WindowType.FramelessWindowHint & window_flags
            == Qt.WindowType.FramelessWindowHint
        ):
            return True
        return False

    def setshowintab_checked(self, widget):
        try:
            self.translation_ui
        except:
            return
        if widget == self.translation_ui:
            NativeUtils.SetWindowInTaskbar(
                int(widget.winId()), globalconfig.get("showintab", False), True
            )
            return
        if self.__dontshowintaborsetbackdrop(widget):
            return
        if isinstance(widget, (QMenu, QFrame)):
            return
        if (
            isinstance(widget, QWidget)
            and widget.parent() is None
            and len(widget.children()) == 0
        ):
            # combobox的下拉框，然后这个widget会迅速销毁，会导致任务栏闪一下。没别的办法了姑且这样过滤一下
            return
        NativeUtils.SetWindowInTaskbar(
            int(widget.winId()), globalconfig.get("showintab_sub", True), False
        )

    def giveupfocus_checked(self, widget: QWidget):
        try:
            self.translation_ui
        except:
            return
        func = lambda: (
            windows.WindowFocus.giveup(widget.winId())
            if gobject.tempconfig.get("giveupfocus", False)
            else windows.WindowFocus.retrieve(widget.winId())
        )
        if widget == self.translation_ui:
            func()
            return
        if self.__dontshowintaborsetbackdrop(widget):
            return
        if isinstance(widget, (QMenu, QFrame)):
            return
        if (
            isinstance(widget, QWidget)
            and widget.parent() is None
            and len(widget.children()) == 0
        ):
            # combobox的下拉框，然后这个widget会迅速销毁，会导致任务栏闪一下。没别的办法了姑且这样过滤一下
            return
        func()

    def createmenu1(self):
        trayMenu = QMenu(self.commonstylebase)
        showAction = LAction("显示", trayMenu)
        showAction.triggered.connect(self.translation_ui.show_)
        showcenter = LAction("屏幕中间显示__", trayMenu)

        def showatcenter():
            self.translation_ui.setGeometry(
                create_centered_rect(
                    self.translation_ui.width(), self.translation_ui.height()
                )
            )
            self.translation_ui.show_()

        showcenter.triggered.connect(showatcenter)
        settingAction = LAction(qtawesome.icon("fa.gear"), "设置", trayMenu)
        settingAction.triggered.connect(gobject.base.settin_ui_showsignal)
        quitAction = LAction(qtawesome.icon("fa.times"), "退出", trayMenu)
        quitAction.triggered.connect(self.translation_ui.close)
        trayMenu.addAction(showAction)
        trayMenu.addAction(settingAction)
        trayMenu.addAction(showcenter)
        trayMenu.addSeparator()
        trayMenu.addAction(quitAction)
        return trayMenu

    def inittray(self):
        self.tray = QSystemTrayIcon()
        self.tray.setToolTip("LunaTranslator")
        self.tray.setIcon(getExeIcon(getcurrexe()))
        self.tray.setContextMenu(self.createmenu1())
        self.tray.activated.connect(self.leftclicktray)
        self.tray.messageClicked.connect(self.__trayclicked)
        self.trayclicked = print
        self.tray.show()
        if gobject.sys_le_xp:
            return
        version = NativeUtils.QueryVersion(getcurrexe())
        if "load_doc_or_log" not in globalconfig:
            os.startfile(dynamiclink(docs=True))

        globalconfig["load_doc_or_log"] = version

    def __trayclicked(self):
        self.trayclicked()

    def triggertoupdate(self):
        self.istriggertoupdate = True
        NativeUtils.dispatchcloseevent()

    def leftclicktray(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.translation_ui.showhideui()

    def showtraymessage(self, title, message, callback):
        self.trayclicked = callback
        try:
            self.tray.showMessage(title, message, getExeIcon(getcurrexe()))
        except:
            # xp版自定义icon不支持
            self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.NoIcon)

    def destroytray(self):
        self.tray.hide()
        self.tray = None

    def setshowintab(self):
        for widget in QApplication.topLevelWidgets():
            self.setshowintab_checked(widget)

    def giveupfocus(self):
        isgiveupfocus = gobject.tempconfig.get("giveupfocus", False)
        isgiveupfocus = not isgiveupfocus
        gobject.tempconfig["giveupfocus"] = isgiveupfocus
        for widget in QApplication.topLevelWidgets():
            self.giveupfocus_checked(widget)

    def setcommonstylesheet(self):
        # 只负责明暗切换：qtawesome 图标翻转 + 广播 DarkLightChangedEvent
        # + FluentUI3 明暗重扫。UI 字体在 loadui 设置、语言切换时由
        # changeUIlanguage 重设，与此无关。
        dark = nowisdark()
        qtawesome.isdark = dark
        if self.currentisdark != dark:
            self.currentisdark = dark
            for widget in QApplication.allWidgets():
                QApplication.postEvent(widget, DarkLightChangedEvent(dark))
            for widget in QApplication.topLevelWidgets():
                self.setdarkandbackdrop(widget, dark)
        gui.fluent.apply_fluent_style(dark)

    def get_font_default(self, lang: Languages, issetting: bool) -> str:

        t = "setting_font_type_default" if issetting else "font_type_default"
        l = lang if lang in static_data[t].keys() else "default"

        font_default = None
        fontlist = []
        if isinstance(static_data[t][l], list):
            fontlist = static_data[t][l]
        elif isinstance(static_data[t][l], dict):
            fontlist = static_data[t][l].get(("normal", "xp")[sys_le_xp], [])
        is_font_installed = lambda font: QFont(font).exactMatch()
        for font in fontlist:
            if is_font_installed(font):
                font_default = font
                break
        if not font_default:
            font_default = QFontDatabase.systemFont(
                QFontDatabase.SystemFont.GeneralFont
            ).family()

        return font_default

    def parsedefaultfont(self):
        for k in ["fonttype", "fonttype2"]:
            if not ui_settings.get(k, ""):
                l = Languages.Japanese if k == "fonttype" else getlanguse()
                gobject.tempconfig[k] = self.get_font_default(l, False)

    def loadui(self, startwithgameuid):
        QApplication.instance().installEventFilter(self)
        self.parsedefaultfont()
        self.loadmetadatas()

        self.translation_ui = TranslatorWindow()
        NativeUtils.SetWindowInTaskbar(
            int(self.translation_ui.winId()), globalconfig.get("showintab", False), True
        )
        if not globalconfig.get("startupautohide", False):
            self.translation_ui.show()
        self.translation_ui.aftershowdosomething()
        self.mainuiloadafter()
        startgame(startwithgameuid)

    def mainuiloadafter(self):
        self.WindowMessageCallback_ptr = NativeUtils.WindowMessageCallback_t(
            self.WindowMessageCallback
        )
        self.WinEventHookCALLBACK_ptr = NativeUtils.WinEventHookCALLBACK_t(
            self.WinEventHookCALLBACK
        )
        NativeUtils.globalmessagelistener(
            self.WinEventHookCALLBACK_ptr, self.WindowMessageCallback_ptr
        )
        self.MonitorPidVolume_callback = NativeUtils.MonitorPidVolume_callback_t(
            self.MonitorPidVolume_callback_f
        )
        NativeUtils.StartMonitorVolume(self.MonitorPidVolume_callback)
        self.safeloadprocessmodels()
        self.prepare(remove=True)
        self.startxiaoxueguan()
        self.startmecab()
        self.startoutputer()

        class commonstylebase(QWidget):
            pass

        self.commonstylebase = commonstylebase(self.translation_ui)
        self.setcommonstylesheet()
        self.settin_ui = Setting(self.commonstylebase)
        self.transhis = transhist(self.commonstylebase)
        self.startreader()
        self.searchwordW = searchwordW(self.commonstylebase)
        self.hookselectdialog = hookselect(self.commonstylebase)
        self.WordViewTooltip = WordViewTooltip(self.commonstylebase)
        self.starttextsource()
        self.inittray()
        self.somedatabase = somedatabase()
        NativeUtils.CreateUrlProtocol(getcurrexe())
        self.serviceinit()
        versioncheckthread()
        autostartllamacpp()

        font = QFont()
        font.setFamily(self.get_font_default(getlanguse(), True))
        font.setPixelSize(13)
        QApplication.instance().setFont(font)

    @property
    def focusWindow(self):
        _ = QApplication.activeWindow()
        return _ if _ else self.commonstylebase

    def WinEventHookCALLBACK(self, event, hwnd, idObject):
        try:
            if event == windows.EVENT_SYSTEM_FOREGROUND:
                self.translation_ui.checksettop()
            myhwnd = self.hwnd
            if not myhwnd:
                return
            if (
                event == windows.EVENT_OBJECT_DESTROY
                and idObject == windows.OBJID_WINDOW
            ):
                if hwnd == myhwnd:
                    self.hwnd = None
        except:
            print_exc()

    def MonitorPidVolume_callback_f(self, mute):
        self.translation_ui.processismuteed = mute
        self.translation_ui.refreshtooliconsignal.emit()

    def WindowMessageCallback(self, msg: UINT, value1: WPARAM, value2: LPARAM):
        if msg == 0:
            if ui_settings.get("darklight2", 0) == 0:
                self.setstylesheetsignal.emit()
        elif msg == 1:
            running = value1 or value2
            self.translation_ui.checksettop()
            self.translation_ui.magpiecallback.emit(running)
        elif msg == 2:
            self.translation_ui.closesignal.emit()
        elif msg == 3:
            gobject.base.clipboardcallback.emit(
                bool(value1), cast(value2, c_wchar_p).value
            )
        elif msg == 4:
            self.showtraymessage("Magpie", cast(value2, c_wchar_p).value, lambda: 1)
        elif msg == 5:
            magpie_config.update(json.loads(cast(value2, c_wchar_p).value))
        elif msg == -1:
            self.willshutdown = True
            _ = NativeUtils.SimpleCreateMutex("LUNASAVECONFIGUPDATE")
            if windows.GetLastError() != windows.ERROR_ALREADY_EXISTS:
                saveallconfig()
        elif msg == 6:
            strings = {
                "Message_ScalingFailed": "缩放失败",
                "Message_CreateFenceFailed": "当前显卡不支持 ID3D11Device5::CreateFence，请尝试切换显卡或更新驱动。",
                "Message_CaptureFailed": "无法捕获这个窗口，请尝试切换捕获方式。",
                "Message_ScalingFailedGeneral": "详情请参阅日志。",
                "Message_BannedInWindowedMode": "不支持窗口模式缩放这个窗口。",
                "Message_InvalidCropping": "无法应用自定义裁剪。",
                "Message_LowIntegrityLevel": "Magpie 需要以管理员身份运行才能缩放这个窗口。",
                "Message_Maximized": "已禁止缩放最大化或全屏的窗口。你可以在主页里更改这个行为。",
                "Message_InvalidSourceWindow": "不支持缩放这个窗口。",
                "Message_WindowedDesktopDuplication": "Desktop Duplication 捕获不支持窗口模式缩放。",
                "Message_Windowed3DGameMode": "3D 游戏模式下不支持窗口模式缩放。",
                "Message_TouchSupport": "启用触控支持失败。",
                "Message_InvalidScalingMode": "缩放模式无效。",
            }
            title = strings.get(cast(value1, c_wchar_p).value, "")
            msg = strings.get(cast(value2, c_wchar_p).value, "")
            self.RichMessageBox.emit((_TR(title if title else "错误"), _TR(msg)))

    def _dowhenwndcreate(self, obj):
        # 同 Gallery：FluentUI3 插件全权接管窗口外观，不做任何 DWM
        # 窗口处理（旧的 SetWindowExtendFrame/SetTheme/SetCornerNotRound
        # 是旧 QSS 主题的遗留，会给菜单/窗口制造系统边框与灰底）。
        # 只保留功能性处理：Magpie 标记、任务栏显示、焦点让渡。
        if not isinstance(obj, QWidget):
            return
        hwnd = obj.winId()
        if not hwnd:  # window create/destroy,when destroy winId is None
            return
        windows.SetProp(int(obj.winId()), "Magpie.ToolWindow", windows.HANDLE(1))
        self.setshowintab_checked(obj)
        self.giveupfocus_checked(obj)
        if self.currentisdark is not None:
            self.setdarkandbackdrop(obj, self.currentisdark)

    def eventFilter(self, obj: QObject, event: QEvent):
        if event.type() == QEvent.Type.LanguageChange:
            if "updatelangtext" in dir(obj):
                obj.updatelangtext()
        elif event.type() == QEvent.Type.WinIdChange:
            self._dowhenwndcreate(obj)

        return False

    def loadmetadatas(self):

        for k in globalconfig["metadata"]:
            try:
                targetmod[k] = importlib.import_module("metadata." + k).searcher(k)
            except:
                print_exc()
