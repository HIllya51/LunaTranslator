from qtsymbols import *
import functools
import gobject, NativeUtils
from myutils.config import globalconfig, ui_settings
from gui.usefulwidget import (
    ColorButton,
    getspinbox,
    getsimpleswitch,
    getsmalllabel,
    getIconButton,
    resizableframeless,
    SplitLine,
    getsimplecombobox,
    getboxlayout,
    limitpos,
)
from gui.showword import WordViewer
from gui.dynalang import LDialog, LFormLayout


class DraggableQWidget(QWidget):
    def __init__(self):
        QWidget.__init__(self)
        self.setMouseTracking(True)
        self.mouse_press_pos = None
        self.window_pos_at_press = None

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.mouse_press_pos = eventglobalpos(event)
            self.window_pos_at_press = self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.mouse_press_pos:
            move_pos = eventglobalpos(event) - self.mouse_press_pos
            new_window_pos = self.window_pos_at_press + move_pos
            self.move(new_window_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.mouse_press_pos = None
        super().mouseReleaseEvent(event)


def createsomecontrols(
    callbackR,
    callbackDWM,
    kR,
    kRsys,
    kRsysDf,
    kDWM,
    kshadow,
    needcheck=True,
    dic=None,
    kRdf=0,
):
    if dic is None:
        dic = globalconfig

    def ___(callbackX, _):
        callbackX()

    spin1 = getspinbox(
        0, 50, dic, kR, callback=functools.partial(___, callbackR), default=kRdf
    )
    sw = None
    effectlayout = None
    if needcheck:

        def __vRsys(kRsys, kRsysDf):
            return gobject.sys_ge_win_11 and dic.get(kRsys, kRsysDf)

        vRsys = functools.partial(__vRsys, kRsys, kRsysDf)

        def __vR(kDWM, vRsys):
            return dic.get(kDWM, 0) == 0 and not vRsys()

        def __yinyinguse(kDWM, vRsys):
            return dic.get(kDWM, 0) != 0 and not vRsys()

        vR = functools.partial(__vR, kDWM, vRsys)
        spin1.setEnabled(vR())
        yinyinguse = functools.partial(__yinyinguse, kDWM, vRsys)
        __shadowxx = getsmalllabel("阴影")()
        __shadowxx2 = getsimpleswitch(
            dic,
            kshadow,
            callback=functools.partial(___, callbackDWM),
            default=True,
        )

        def __cb2(
            spin1: QSpinBox,
            vR,
            __shadowxx: QLabel,
            yinyinguse,
            __shadowxx2: QLabel,
            callbackR,
            _,
        ):
            spin1.setEnabled(vR()),
            __shadowxx.setEnabled(yinyinguse()),
            __shadowxx2.setEnabled(yinyinguse()),
            callbackR()

        if gobject.sys_ge_win_11:
            sw = getsimpleswitch(
                dic,
                kRsys,
                default=kRsysDf,
                callback=functools.partial(
                    __cb2, spin1, vR, __shadowxx, yinyinguse, __shadowxx2, callbackR
                ),
            )

        __shadowxx.setEnabled(yinyinguse())
        __shadowxx2.setEnabled(yinyinguse())

        def __cb(
            yinyinguse,
            __shadowxx: QLabel,
            __shadowxx2: QLabel,
            spin1: QSpinBox,
            callbackR,
            callbackDWM,
            _,
        ):
            __shadowxx.setEnabled(yinyinguse())
            __shadowxx2.setEnabled(yinyinguse())
            spin1.setEnabled(vR())
            callbackR()
            callbackDWM()

        effectlayout = getboxlayout(
            [
                getsimplecombobox(
                    ["Disable", "Acrylic", "Aero"],
                    dic,
                    kDWM,
                    callback=functools.partial(
                        __cb,
                        yinyinguse,
                        __shadowxx,
                        __shadowxx2,
                        spin1,
                        callbackR,
                        callbackDWM,
                    ),
                    default=0,
                ),
                __shadowxx,
                __shadowxx2,
            ],
        )
    return (
        getboxlayout(
            [
                getsmalllabel("使用系统圆角"),
                sw,
                getsmalllabel(""),
                spin1,
            ]
        )
        if sw
        else spin1
    ), effectlayout


class dialog_syssetting(LDialog):
    def __init__(self, parent: "WordViewTooltip") -> None:
        super().__init__(parent, Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle("设置")
        formLayout = LFormLayout(self)

        formLayout.addRow(
            "自动朗读",
            getsimpleswitch(globalconfig, "is_search_word_auto_tts_2", default=False),
        )
        focus = getsimpleswitch(
            ui_settings,
            "WordViewTooltipHideFocus",
            callback=lambda x: parent.closebutton.setVisible(
                not (
                    ui_settings.get("WordViewTooltipHideFocus", True)
                    or ui_settings.get("WordViewTooltipHideLeave", False)
                )
            ),
            default=True,
        )
        focus.setEnabled(not ui_settings.get("WordViewTooltipHideLeave", False))
        formLayout.addRow(
            "鼠标离开时关闭",
            getsimpleswitch(
                ui_settings,
                "WordViewTooltipHideLeave",
                callback=lambda x: (
                    focus.setEnabled(not x),
                    parent.closebutton.setVisible(
                        not (
                            ui_settings.get("WordViewTooltipHideFocus", True)
                            or ui_settings.get("WordViewTooltipHideLeave", False)
                        )
                    ),
                ),
                default=False,
            ),
        )
        formLayout.addRow("失去焦点时关闭", focus)
        formLayout.addRow(SplitLine())
        spin = getspinbox(
            0,
            50,
            ui_settings,
            "WordViewTooltipBorder",
            callback=lambda _: parent.doResize(),
            default=5,
        )
        formLayout.addRow("边距", spin)

        spin1, lay = createsomecontrols(
            lambda: parent.setbgcolor(),
            lambda: parent.seteffect(),
            "WordViewTooltipRadius",
            "WordViewTooltipRadiusSys",
            gobject.sys_ge_win_11,
            "WordViewTooltipDWM",
            "WordViewTooltipDWM_1",
            kRdf=4,
            dic=ui_settings,
        )
        formLayout.addRow("圆角", spin1)

        formLayout.addRow("窗口特效", lay)
        color11 = ColorButton(
            self,
            ui_settings,
            "WordViewTooltipColor",
            callback=lambda _: parent.setbgcolor(),
            alpha=True,
            tips="背景颜色",
            cantzeroalpha=True,
            default="#c0ffc0ff",
        )
        formLayout.addRow("背景颜色", color11)
        color1 = ColorButton(
            self,
            ui_settings,
            "WordViewTooltipContentColor",
            callback=lambda _: parent.setbgcolor(),
            alpha=True,
            tips="内容背景颜色",
            default="#c0ffffff",
        )
        formLayout.addRow("内容背景颜色", color1)

        self.exec()


class WordViewTooltip(resizableframeless, DraggableQWidget):

    def close(self):
        self.hide()
        self.lastword = None

    @property
    def gripSize(self):
        return ui_settings.get("WordViewTooltipBorder", 5)

    def leaveEvent(self, a0: QEvent):
        if ui_settings.get("WordViewTooltipHideLeave", False):
            if not self.geometry().contains(QCursor.pos()):
                self.close()
        return super().leaveEvent(a0)

    def focusOutEvent(self, a0):
        if ui_settings.get("WordViewTooltipHideFocus", True):
            focused_widget = QApplication.focusWidget()
            if (
                focused_widget
                and focused_widget.window()
                and (
                    self in (focused_widget.window(), focused_widget.window().parent())
                )
            ):
                pass
            else:
                self.close()
        return super().focusOutEvent(a0)

    def doResize(self):
        self.wbutton.setGeometry(
            self.gripSize,
            self.gripSize,
            self.width() - 2 * self.gripSize,
            self.wbutton.height(),
        )
        self.view.setGeometry(
            self.gripSize,
            self.gripSize + self.wbutton.height(),
            self.width() - 2 * self.gripSize,
            self.height() - 2 * self.gripSize - self.wbutton.height(),
        )

    def resizeEvent(self, a0: QResizeEvent):
        if self.__state == 2:
            # Qt模式下，谜之resize
            self.doResize()
            globalconfig["WordViewTooltip2"] = a0.size().width(), a0.size().height()
        return super().resizeEvent(a0)

    def setbgcolor(self):

        NativeUtils.SetCornerNotRound(
            int(self.winId()),
            False,
            ui_settings.get("WordViewTooltipRadiusSys", gobject.sys_ge_win_11),
        )
        radiu_valid = ui_settings.get("WordViewTooltipDWM", 0) == 0 and not (
            gobject.sys_ge_win_11
            and ui_settings.get("WordViewTooltipRadiusSys", gobject.sys_ge_win_11)
        )
        color = ui_settings.get("WordViewTooltipColor", "#c0ffc0ff")
        r = ui_settings.get("WordViewTooltipRadius", 4)
        self.w.setStyleSheet(r""" 
        QLabel{background: %s; 
        border-radius: %spx}
 """ % (color, r * radiu_valid))
        self.w2.setStyleSheet(r""" 
        QLabel{background: %s;border-radius: 0px; }
 """ % (ui_settings.get("WordViewTooltipContentColor", "#c0ffffff")))

    def seteffect(self):
        if ui_settings.get("WordViewTooltipDWM", 0) == 0:
            NativeUtils.clearEffect(int(self.winId()))
        elif ui_settings.get("WordViewTooltipDWM", 0) == 1:
            NativeUtils.setAcrylicEffect(
                int(self.winId()),
                ui_settings.get("WordViewTooltipDWM_1", True),
                0x00FFFFFF,
            )
        elif ui_settings.get("WordViewTooltipDWM", 0) == 2:
            NativeUtils.setAeroEffect(
                int(self.winId()), ui_settings.get("WordViewTooltipDWM_1", True)
            )

    def __load(self):
        if self.__state != 0:
            return
        self.__state = 1
        self.setupUi()
        self.__state = 2

    def __init__(self, parent):
        DraggableQWidget.__init__(self)
        resizableframeless.__init__(
            self,
            parent,
            flags=Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint,
        )
        self.__state = 0
        gobject.base.hover_search_word.connect(self.__hover_search_word)
        self.__f = QTimer(self)
        self.__f.setInterval(50)
        self.__f.timeout.connect(self.__detectkey)
        self.__savestatus = None

    def __hover_search_word(self, object: "dict[str, object]"):
        self.searchword(
            word=object["word"],
            sentence=object.get("sentence", None),
            append=object.get("append", False),
            fromhover=object.get("fromhover", False),
            show=object.get("show", False),
            force=object.get("force", False),
            checklangs=object.get("checklangs", False),
        )

    def Leave(self):
        self.__f.stop()
        self.lastword = None

    def setupUi(self):
        self.lastword = None
        self.setMouseTracking(True)

        self.setMinimumHeight(300)
        self.setMinimumWidth(300)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        w = QLabel(self)
        w.setMouseTracking(True)
        self.w = w
        w2 = QLabel(self)
        self.w2 = w2
        self.setbgcolor()
        self.seteffect()
        self.wbutton = QWidget(self)
        self.wbutton.setMouseTracking(True)
        self.wbutton.setObjectName("fuck")
        self.wbutton.setStyleSheet("QWidget#fuck{background:transparent}")
        buttons = QHBoxLayout(self.wbutton)
        buttons.setContentsMargins(0, 0, 0, 0)
        self.closebutton = getIconButton(
            icon="fa.times", callback=self.close, tips="关闭"
        )
        if ui_settings.get("WordViewTooltipHideFocus", True) or ui_settings.get(
            "WordViewTooltipHideLeave", False
        ):
            self.closebutton.hide()
        buttons.addWidget(self.closebutton)
        buttons.addWidget(
            getIconButton(
                icon="fa.music",
                callback=lambda: gobject.base.read_text(self.view.currWord),
                tips="语音合成",
            )
        )
        self.wordlabel = QLabel()
        self.wordlabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        buttons.addWidget(self.wordlabel)
        searchword = lambda anki: (
            self.close(),
            gobject.base.searchwordW.move(self.pos()),
            gobject.base.searchwordW._click_word_search_function(
                self.view.currWord, self.view.save_sentence, False, self.view.readyData
            ),
            (
                gobject.base.searchwordW.ankiconnect.click()
                if ((anki ^ gobject.base.searchwordW.ankiconnect.isChecked()))
                else ""
            ),
        )
        buttons.addWidget(
            getIconButton(
                icon="fa.search",
                callback=lambda: (searchword(False)),
                tips="查词",
            )
        )
        buttons.addWidget(
            getIconButton(
                icon="fa.adn",
                callback=lambda: (searchword(True)),
                tips="Anki",
            )
        )
        buttons.addWidget(
            getIconButton(
                callback=functools.partial(dialog_syssetting, self), tips="设置"
            )
        )
        self.view = WordViewer(self, tabonehide=True, transp=True)
        self.view.use_bg_color_parser = True
        self.setCentralWidget(w)
        self.view.first_result_shown.connect(self.showresult)
        self.view.from_webview_search_word.connect(
            lambda t: (self.view.searchword(t), self.wordlabel.setText(t))
        )
        self.view.from_webview_search_word_in_new_window.connect(
            lambda w: gobject.base.searchwordW.searchwinnewwindow(w)
        )
        self.view.tab.setStyleSheet("background:transparent")
        self.view.internalsizechanged.connect(self.w2.resize)
        self.view.internalmoved.connect(
            lambda pos: self.w2.move(self.view.mapToParent(pos))
        )

    def __detectkey(self):
        if not (
            globalconfig.get("usesearchword_S", False)
            and (globalconfig.get("searchword_S_mousetrigger", "left") == "hover")
        ):
            self.__f.stop()
            return
        result = gobject.base.checkkeypresssatisfy("searchword_S", False)
        result = result == -1 or result == True
        if result:
            self.__f.stop()
            self.searchword(*self.__savestatus)

    def closeEvent(self, event):
        self.lastword = None
        return super().closeEvent(event)

    def searchword(
        self,
        word: str,
        sentence=None,
        append=False,
        fromhover=False,
        show=False,
        force=False,
        checklangs=False,
    ):
        self.__load()
        if self.__state != 2:
            return
        if fromhover and not force:
            # 注意不能只看 lastword：Leave()/close() 会把它清掉，但窗口
            # 可能还开着且正显示同一个词——此时同词 hover 再来（阅读中
            # 鼠标晃出去又回来）会触发完整重查，整页刷新丢滚动位置。
            # 窗口可见且正在显示该词时只追踪不重查；隐藏时才完整重查。
            if word == self.lastword or (
                not append and self.isVisible() and word == self.view.currWord
            ):
                return self.moveresult_1()
            self.lastword = word
            if not show:
                self.__savestatus = word, sentence, append, fromhover, True, True
                self.__f.start()
                return
        self.savepos = QCursor.pos()
        if globalconfig.get("is_search_word_auto_tts_2", False):
            gobject.base.read_text(word)
        if append:
            word = self.view.currWord + word
        unuse = globalconfig[("ignoredict_S_click", "ignoredict_S_hover")[fromhover]]
        self.wordlabel.setText(word)
        self.view.searchword(word, sentence, unuse=unuse, checklangs=checklangs)

    def showresult(self):
        size = globalconfig.get("WordViewTooltip2")
        if size:
            self.resize(size[0], size[1])
        # 1 系统圆角时会谜之遮挡鼠标
        self.move(limitpos(self.savepos, self, QPoint(1, 10)))
        self.show()
        self.setFocus()
        from gui.rendertext.tooltipswidget import tooltipswidget

        tooltipswidget.hidetooltipwindow()

    def moveresult_1(self):
        if not self.isVisible():
            return
        result = gobject.base.checkkeypresssatisfy("searchword_S", False)
        # 仅按着键盘时，才追踪，否则不要动。
        if result == True:
            self.move(limitpos(QCursor.pos(), self, QPoint(1, 10)))
