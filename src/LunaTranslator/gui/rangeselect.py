from qtsymbols import *
import windows, NativeUtils, gobject, threading
from myutils.config import globalconfig
from myutils.hwnd import safepixmap
from gui.dynalang import LAction, LFormLayout, LLabel
from gui.usefulwidget import (
    getspinbox,
    ColorButton,
    getsimplecombobox,
    GroupCardWidget,
    PopupWidget,
)
from gui.ocrtranslationoverlay import (
    OCRTranslationOverlay,
    OCRCaptureSnapshot,
    suspend_ocr_capture,
)
from traceback import print_exc
import weakref


class SideGrip(QWidget):
    def __init__(self, parent, edge):
        QWidget.__init__(self, parent)
        if edge == Qt.Edge.LeftEdge:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            self.resizeFunc = self.resizeLeft
        elif edge == Qt.Edge.TopEdge:
            self.setCursor(Qt.CursorShape.SizeVerCursor)
            self.resizeFunc = self.resizeTop
        elif edge == Qt.Edge.RightEdge:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            self.resizeFunc = self.resizeRight
        else:
            self.setCursor(Qt.CursorShape.SizeVerCursor)
            self.resizeFunc = self.resizeBottom
        self.mousePos = None

    def resizeLeft(self, delta):
        window = self.window()
        width = max(window.minimumWidth(), window.width() - delta.x())
        geo = window.geometry()
        geo.setLeft(geo.right() - width)
        window.setGeometry(geo)

    def resizeTop(self, delta):
        window = self.window()
        height = max(window.minimumHeight(), window.height() - delta.y())
        geo = window.geometry()
        geo.setTop(geo.bottom() - height)
        window.setGeometry(geo)

    def resizeRight(self, delta):
        window = self.window()
        width = max(window.minimumWidth(), window.width() + delta.x())
        window.resize(width, window.height())

    def resizeBottom(self, delta):
        window = self.window()
        height = max(window.minimumHeight(), window.height() + delta.y())
        window.resize(window.width(), height)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.mousePos = event.pos()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.mousePos is not None:
            delta = event.pos() - self.mousePos
            self.resizeFunc(delta)

    def mouseReleaseEvent(self, _):
        self.mousePos = None


class Mainw(QMainWindow):
    _gripSize = 8

    def __init__(self, x):
        QMainWindow.__init__(self, x)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | self.windowFlags())
        self.sideGrips = [
            SideGrip(self, Qt.Edge.LeftEdge),
            SideGrip(self, Qt.Edge.TopEdge),
            SideGrip(self, Qt.Edge.RightEdge),
            SideGrip(self, Qt.Edge.BottomEdge),
        ]
        # corner grips should be "on top" of everything, otherwise the side grips
        # will take precedence on mouse events, so we are adding them *after*;
        # alternatively, widget.raise_() can be used
        self.cornerGrips = [QSizeGrip(self) for i in range(4)]
        for s in self.cornerGrips:
            s.setStyleSheet("background-color: transparent;")

    @property
    def gripSize(self):
        return self._gripSize

    def updateGrips(self):
        self.setContentsMargins(*[self.gripSize] * 4)

        outRect = self.rect()
        # an "inner" rect used for reference to set the geometries of size grips
        inRect = outRect.adjusted(
            self.gripSize, self.gripSize, -self.gripSize, -self.gripSize
        )

        # top left
        self.cornerGrips[0].setGeometry(QRect(outRect.topLeft(), inRect.topLeft()))
        # top right
        self.cornerGrips[1].setGeometry(
            QRect(outRect.topRight(), inRect.topRight()).normalized()
        )
        # bottom right
        self.cornerGrips[2].setGeometry(
            QRect(inRect.bottomRight(), outRect.bottomRight())
        )
        # bottom left
        self.cornerGrips[3].setGeometry(
            QRect(outRect.bottomLeft(), inRect.bottomLeft()).normalized()
        )

        # left edge
        self.sideGrips[0].setGeometry(0, inRect.top(), self.gripSize, inRect.height())
        # top edge
        self.sideGrips[1].setGeometry(inRect.left(), 0, inRect.width(), self.gripSize)
        # right edge
        self.sideGrips[2].setGeometry(
            inRect.left() + inRect.width(), inRect.top(), self.gripSize, inRect.height()
        )
        # bottom edge
        self.sideGrips[3].setGeometry(
            self.gripSize, inRect.top() + inRect.height(), inRect.width(), self.gripSize
        )

    def resizeEvent(self, event):
        QMainWindow.resizeEvent(self, event)
        self.updateGrips()


_all_rangeadjusts = weakref.WeakSet()


def set_global_mousetransp(b, update_switch=True):
    """全局设置 鼠标穿透范围框：写配置并应用到所有存活的范围框；
    update_switch 时同步 OCR 设置页的开关（右键菜单路径）。"""
    globalconfig["ocrrangemousetransp"] = b
    for r in list(_all_rangeadjusts):
        try:
            r._mousetransp_changed()
        except RuntimeError:
            pass
    if update_switch:
        gobject.base.ocr_mousetransp_sync.emit(b)


def _hover_fill_color():
    """悬停高亮色（含透明度，用户配置；默认黑 @10%，同原 不透明度）。"""
    color = QColor(globalconfig.get("ocrrangehovercolor", "#1a000000"))
    if not color.isValid():
        color = QColor("#1a000000")
    return color


def add_overlay_style_rows(container):
    """原地显示翻译 的样式子项（背景颜色/文字颜色/对齐，每行一个卡
    子项）——OCR 设置的原地显示翻译折叠卡与选框右键菜单的样式飞层
    共用；任一侧修改经 ocr_style_sync 信号同步另一侧的控件（弱引用，
    控件销毁后跳过）。container 须支持 addContentWidget。"""
    import weakref

    def setstyle():
        getattr(gobject.base.textsource, "setstyle", lambda: None)()

    def onchanged(key):
        def _(_val):
            setstyle()
            gobject.base.ocr_style_sync.emit(key)

        return _

    def syncfrom(key, w, default):
        ref = weakref.ref(w)

        def _(k):
            if k != key:
                return
            w = ref()
            if w is None:
                return
            w.blockSignals(True)
            try:
                if isinstance(w, ColorButton):
                    w.setSelectedColor(
                        QColor(globalconfig.get(key, default) or default)
                    )
                else:
                    w.setCurrentData(globalconfig.get(key, default))
            finally:
                w.blockSignals(False)

        gobject.base.ocr_style_sync.connect(_)

    def row(label, w):
        r = QWidget()
        lay = QHBoxLayout(r)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(LLabel(label))
        lay.addStretch(1)
        lay.addWidget(w)
        container.addContentWidget(r)

    bgbtn = ColorButton(
        None,
        globalconfig,
        "ocr_translation_overlay_background",
        callback=onchanged("ocr_translation_overlay_background"),
        alpha=True,
        tips="背景颜色",
        default="#ffffffff",
    )
    syncfrom("ocr_translation_overlay_background", bgbtn, "#ffffffff")
    row("背景颜色", bgbtn)
    textbtn = ColorButton(
        None,
        globalconfig,
        "ocr_translation_overlay_textcolor",
        callback=onchanged("ocr_translation_overlay_textcolor"),
        tips="文字颜色",
        default="#000000",
    )
    syncfrom("ocr_translation_overlay_textcolor", textbtn, "#000000")
    row("文字颜色", textbtn)
    aligncombo = getsimplecombobox(
        ["左上", "右上", "中上", "居中"],
        globalconfig,
        "ocr_translation_overlay_alignment",
        internal=["topleft", "topright", "topcenter", "center"],
        callback=onchanged("ocr_translation_overlay_alignment"),
        default="topleft",
    )
    syncfrom("ocr_translation_overlay_alignment", aligncombo, "topleft")
    row("对齐", aligncombo)


class yangshisetting(PopupWidget):
    """样式飞层（右键菜单-样式）：鼠标悬停/边框/原地显示翻译 三张卡，
    在光标处弹出，点外部关闭。"""

    def __init__(self, p):
        super().__init__(p)
        self.setMinimumWidth(340)
        vlay = QVBoxLayout(self)
        # 上下对称（PopupWidget.showEvent 默认改边距为 16/16/16/12，
        # 底部会少 4px；置属性阻止其再改）
        vlay.setContentsMargins(16, 16, 16, 16)
        self.setProperty("_fluent_flyout_padded", True)
        vlay.setSpacing(8)
        setstyle = gobject.base.textsource.setstyle
        # ---- 鼠标悬停 ----
        hover = GroupCardWidget("鼠标悬停")
        hoverform = LFormLayout(hover.contentWidget())
        hoverform.addRow(
            "背景颜色",
            ColorButton(
                self,
                globalconfig,
                "ocrrangehovercolor",
                callback=setstyle,
                alpha=True,
                default="#1a000000",
            ),
        )
        vlay.addWidget(hover)
        # ---- 边框（选框框线） ----
        border = GroupCardWidget("边框")
        borderform = LFormLayout(border.contentWidget())
        borderform.addRow(
            "宽度",
            getspinbox(
                1,
                20,
                globalconfig,
                "ocrrangewidth",
                default=1,
                callback=setstyle,
            ),
        )
        borderform.addRow(
            "颜色",
            ColorButton(
                self,
                globalconfig,
                "ocrrangecolor",
                callback=setstyle,
                alpha=True,
                default="#000000",
            ),
        )
        vlay.addWidget(border)
        # ---- 原地显示翻译（样式子项与 OCR 设置共用，双向同步） ----
        overlay = GroupCardWidget("原地显示翻译")
        add_overlay_style_rows(overlay)
        vlay.addWidget(overlay)
        vlay.addStretch(1)
        self.display()


class rangeadjust(Mainw):
    closesignal = pyqtSignal()
    traceoffsetsignal = pyqtSignal(QPoint)
    overlaytranslationsignal = pyqtSignal(object)
    overlaylayoutsignal = pyqtSignal(object)

    @property
    def isfocus(self):
        return self.__isfocus

    @isfocus.setter
    def isfocus(self, f):
        def cleanother():
            for r in self.ranges:
                range_ui: "rangeadjust" = r.range_ui
                if range_ui != self:
                    if range_ui.__isfocus:
                        range_ui.__isfocus = False
                        range_ui.setstyle()

        if sum(r.range_ui._rect.isValid() for r in self.ranges) > 1:
            if f:
                cleanother()
                self.__isfocus = True
            else:
                self.__isfocus = False
        else:
            cleanother()
            self.__isfocus = False
        self.setstyle()

    def mouseDoubleClickEvent(self, a0):
        self.isfocus = not self.isfocus
        gobject.base.translation_ui.startTranslater()
        return super().mouseDoubleClickEvent(a0)

    def starttrace(self, pos):
        self.tracepos = self.geometry().topLeft()
        self.traceposstart = pos

    def traceoffset(self, curr: QPoint):
        hwnd = gobject.base.hwnd
        if not hwnd:
            self.tracepos = QPoint()
            return
        if windows.MonitorFromWindow(hwnd) != windows.MonitorFromWindow(
            int(self.winId())
        ):
            self.tracepos = QPoint()
            return
        keystate = windows.GetKeyState(windows.VK_LBUTTON)
        if keystate < 0 and windows.GetForegroundWindow() == int(self.winId()):
            self.tracepos = QPoint()
            return
        if self._isTracking:
            self.tracepos = QPoint()
            return
        _geo = self.geometry()
        if self.tracepos.isNull():
            self.tracepos = _geo.topLeft()
            self.traceposstart = curr
        target = self.tracepos + (curr - self.traceposstart) * self.devicePixelRatioF()
        self.setGeometry(QRect(target.x(), target.y(), _geo.width(), _geo.height()))

    def rect(self):
        geo = self.geometry()
        return QRectF(
            0,
            0,
            geo.width() / self.devicePixelRatioF(),
            geo.height() / self.devicePixelRatioF(),
        ).toRect()

    def __init__(self, parent, ranges):
        super().__init__(parent)
        self._ready = False
        self.ocr_source_lock = threading.RLock()
        self._ocr_overlay_revision = 0
        self._ocr_overlay_original = None
        self.translation_overlay = None
        _all_rangeadjusts.add(self)
        self.__isfocus = False
        self._borderhidden = False
        self.ranges: list = ranges
        self.traceoffsetsignal.connect(self.traceoffset)
        self.label = QLabel(self)
        self.setstyle()
        self.closesignal.connect(self.close)
        self.tracepos = QPoint()
        self.drag_label = QLabel(self)
        self.drag_label.setGeometry(0, 0, 4000, 2000)
        self._isTracking = False
        self._rect = QRect()
        self._styledlg = None
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.showmenu)
        for s in self.cornerGrips:
            s.raise_()
        windows.WindowFocus.giveup(self.winId())
        # 默认不设置截图排除（WDA_EXCLUDEFROMCAPTURE 会连录屏一起排除，
        # 用户可能需要录制翻译结果）；OCR 截到自己的界面时由截图路径
        # （CaptureGuard）临时排除、失败才隐藏
        self.capture_excluded = False
        self.translation_overlay = OCRTranslationOverlay(self)
        self.overlaytranslationsignal.connect(self.translation_overlay.receive)
        self.overlaylayoutsignal.connect(self.translation_overlay.receive_layout)
        self._ready = True
        self._updateWindowRgn()

    def showmenu(self, _):
        menu = QMenu(self)
        menu.setWindowFlags(
            menu.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        # 多重 / 原地 / 鼠标 | 样式 | 关闭（聚焦保留双击切换）
        multiregion = LAction("多重区域模式", menu)
        multiregion.setCheckable(True)
        multiregion.setChecked(globalconfig.get("multiregion", False))
        menu.addAction(multiregion)
        overlay = LAction("原地显示翻译", menu)
        overlay.setCheckable(True)
        overlay.setChecked(globalconfig.get("ocr_translation_overlay", False))
        menu.addAction(overlay)
        mousetransp = LAction("鼠标穿透范围框", menu)
        mousetransp.setCheckable(True)
        mousetransp.setChecked(self._mousetransp)
        menu.addAction(mousetransp)
        menu.addSeparator()
        style = LAction("样式", menu)
        menu.addAction(style)
        menu.addSeparator()
        close = LAction("关闭", menu)
        menu.addAction(close)
        with suspend_ocr_capture():
            action = menu.exec(QCursor.pos())
        if action == multiregion:
            checked = multiregion.isChecked()
            globalconfig["multiregion"] = checked
            if not checked:
                gobject.base.textsource.leaveone()
        elif action == overlay:
            globalconfig["ocr_translation_overlay"] = overlay.isChecked()
            # 同步 OCR 设置页里的开关
            gobject.base.ocr_inplace_switch.emit(overlay.isChecked())
            gobject.base.textsource.setstyle()
        elif action == style:
            yangshisetting(self)
        elif action == mousetransp:
            set_global_mousetransp(mousetransp.isChecked())
        elif action == close:
            self._set_ocr_rect(QRect())
            self.isfocus = False
            self.close()

    def _updateWindowRgn(self):
        hwnd = int(self.winId())
        if not hwnd:
            return
        # 鼠标穿透或悬停高亮全透明时，仅保留四条边框可响应鼠标，内部鼠标穿透。
        if self._mousetransp or _hover_fill_color().alpha() == 0:
            geo = self.geometry()
            if geo.width() > 0 and geo.height() > 0:
                border = round(
                    max(
                        globalconfig.get("ocrrangewidth", 1),
                        self.gripSize,
                    )
                    * self.devicePixelRatioF()
                )
                NativeUtils.SetWindowFrameRgn(
                    int(hwnd), geo.width(), geo.height(), border
                )
        else:
            NativeUtils.ClearWindowRgn(int(hwnd))

    @property
    def _mousetransp(self):
        # 全局设置（右键菜单 / OCR 设置页共用），跨范围框恒定生效
        return globalconfig.get("ocrrangemousetransp", False)

    def _mousetransp_changed(self):
        if self._mousetransp:
            # 穿透模式下不显示悬停半透明高亮，避免边框内侧出现额外半透明带
            self.drag_label.setStyleSheet("background-color:none")
        if getattr(self, "_ready", False):
            self._updateWindowRgn()

    def set_border_hidden(self, hidden: bool):
        """仅藏边框（原地显示翻译模式的 隐藏范围框）：边框宽度视为 0，
        框与原地译文保持可见；不影响选区（截图矩形不变）。"""
        if self._borderhidden == hidden:
            return
        self._borderhidden = hidden
        self.setstyle()

    def setstyle(self):
        if self.translation_overlay is not None:
            self.translation_overlay.sync()
        self.label.setStyleSheet(
            " border:%spx solid %s; background-color: rgba(0,0,0, %s); border-radius:0;"
            % (
                0 if self._borderhidden else globalconfig.get("ocrrangewidth", 1),
                "red" if self.isfocus else globalconfig.get("ocrrangecolor", "#000000"),
                1 / 255,
            )
        )
        if getattr(self, "_ready", False):
            self._updateWindowRgn()

    def capture_snapshot(self):
        # Called by workers; no native/Qt widget access under this lock.
        with self.ocr_source_lock:
            return OCRCaptureSnapshot(self._ocr_overlay_revision, self._rect.getRect())

    def remember_overlay_source(self, text, snapshot=None):
        # Validation and revision assignment must be atomic with selection edits.
        with self.ocr_source_lock:
            if snapshot is not None and snapshot != self.capture_snapshot():
                return None
            if text != self._ocr_overlay_original:
                self._ocr_overlay_original = text
                self._ocr_overlay_revision += 1
                self.overlaytranslationsignal.emit(
                    (self._ocr_overlay_revision, None, "", None))
            return self._ocr_overlay_revision

    def publish_overlay_layout(self, revision, rects):
        """发布本轮识别的块区域布局（OCR 工作线程调用，经信号排队回
        GUI 线程；rects 为各块 box4，None = 无坐标退回整框绘制）。"""
        self.overlaylayoutsignal.emit((revision, rects))

    def clear_overlay_keep_source(self):
        with self.ocr_source_lock:
            self._ocr_overlay_revision += 1
            self.overlaytranslationsignal.emit(
                (self._ocr_overlay_revision, None, "", None))

    def invalidate_overlay(self):
        with self.ocr_source_lock:
            self._ocr_overlay_original = None
            self.clear_overlay_keep_source()

    def _set_ocr_rect(self, rect):
        with self.ocr_source_lock:
            if rect != self._rect:
                self._rect = QRect(rect)
                self.invalidate_overlay()

    def showEvent(self, event):
        super().showEvent(event)
        if self.translation_overlay is not None:
            self.translation_overlay.sync()

    def hideEvent(self, event):
        if self.translation_overlay is not None:
            self.translation_overlay.hide()
        super().hideEvent(event)

    def closeEvent(self, event):
        self.invalidate_overlay()
        if self.translation_overlay is not None:
            self.translation_overlay.hide()
        super().closeEvent(event)

    def mouseMoveEvent(self, e: QMouseEvent):
        if self._isTracking:
            self._endPos = e.pos() - self._startPos
            _geo = self.geometry()
            _geo.translate(self._endPos)
            self.setGeometry(_geo)

    def mousePressEvent(self, e: QMouseEvent):
        if e.button() == Qt.MouseButton.LeftButton:
            self._isTracking = True
            self._startPos = QPoint(e.pos().x(), e.pos().y())

    def mouseReleaseEvent(self, e: QMouseEvent):
        if e.button() == Qt.MouseButton.LeftButton:
            self._isTracking = False
            self._startPos = None
            self._endPos = None

    def rectoffset(self, rect: QRect):
        r = round(globalconfig.get("ocrrangewidth", 1) * self.devicePixelRatioF())
        return rect.adjusted(r, r, -r, -r)

    def setGeometry(self, r: QRect):
        if r == self.geometry():
            return
        windows.MoveWindow(
            int(self.winId()), r.left(), r.top(), r.width(), r.height(), True
        )

    def geometry(self):
        rect = windows.GetWindowRect(int(self.winId()))
        return QRect(rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1])

    def moveEvent(self, _):
        if self._rect.isValid():
            self._set_ocr_rect(self.rectoffset(self.geometry()))
        if self.translation_overlay is not None:
            self.translation_overlay.sync()

    def enterEvent(self, _):
        if self._mousetransp:
            return
        self.drag_label.setStyleSheet(
            "background-color: %s;" % _hover_fill_color().name(
                QColor.NameFormat.HexArgb)
        )

    def leaveEvent(self, _):
        if self._mousetransp:
            return
        self.drag_label.setStyleSheet("background-color:none")

    def resizeEvent(self, a0):
        self.label.setGeometry(self.rect())
        if self._rect.isValid():
            self._set_ocr_rect(self.rectoffset(self.geometry()))
        if getattr(self, "_ready", False):
            self._updateWindowRgn()
        if self.translation_overlay is not None:
            self.translation_overlay.sync()
        super().resizeEvent(a0)

    def getrect(self):
        with self.ocr_source_lock:
            return QRect(self._rect)

    def setrect(self, rect: QRect, show=True):
        if rect != self._rect:
            self.invalidate_overlay()
        self.tracepos = QPoint()
        if rect.isValid():
            if show:
                self.show()
            r = round(globalconfig.get("ocrrangewidth", 1) * self.devicePixelRatioF())
            self.setGeometry(rect.adjusted(-r, -r, r, r))
        self._set_ocr_rect(rect)
        if self.translation_overlay is not None:
            self.translation_overlay.sync()
        # 由于使用movewindow而非qt函数，导致内部执行绪有问题。


def rangeselct_function(callback, parent: QWidget = None, hideshow=False):
    p = gobject.base.translation_ui
    if hideshow:
        currpos = p.pos()
        _save = {}
        # hide会有隐藏动画残影
        if parent:
            currpos2 = parent.pos()
            parent.move(-9999, -9999)
        p.move(-9999, -9999)
        try:
            gobject.base.textsource.pause_recognition()
            for _ in gobject.base.textsource.ranges:
                _save[_] = _.range_ui.getrect()
                _.range_ui.setrect(QRect(-9999, -9999, 1, 1), show=False)
        except:
            print_exc()

    def reset():
        if not hideshow:
            return
        gobject.base.translation_ui.move(currpos)
        if parent:
            parent.move(currpos2)
        try:
            for _ in gobject.base.textsource.ranges:
                _.range_ui.setrect(_save[_], show=False)
            gobject.base.textsource.resume_recognition()
        except:
            print_exc()

    p = p.winid if p.isVisible() else None
    color = QColor(globalconfig.get("ocrrangecolor", "#000000"))

    called = []

    def __cb(x1, y1, x2, y2, xoff, yoff, ptr, size):
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        pix = safepixmap(ptr[:size]).copy(x1, y1, x2 - x1, y2 - y1).toImage()
        reset()
        rect = QRect(x1 + xoff, y1 + yoff, x2 - x1, y2 - y1)
        callback(rect, pix)
        called.append(0)

    cb = NativeUtils.CreateSelectRangeWindow_CB(__cb)
    NativeUtils.CreateSelectRangeWindow(
        p,
        globalconfig.get("ocrselectalpha", 0.3),
        color.red(),
        color.green(),
        color.blue(),
        globalconfig.get("ocrrangewidth", 1),
        cb,
    )
    if not called:
        reset()
        callback(QRect(), None)
