try:
    # from traceback import print_exc
    # print_exc()
    # fmt:off
    from PyQt5.QtSvg import QSvgWidget,QSvgRenderer
    from PyQt5.QtWidgets import QFrame,QListView,QCheckBox,QAbstractItemView,QTextEdit,QTableView,QHeaderView,QColorDialog,QSpinBox,QDoubleSpinBox,QComboBox,QDialogButtonBox,QMainWindow,QMessageBox,QDialog,QGridLayout,QTextBrowser,QGraphicsDropShadowEffect,QWidget,QScrollArea,QApplication,QPushButton,QSystemTrayIcon,QPlainTextEdit,QAction,QMenu,QFileDialog,QKeySequenceEdit,QLabel,QSpacerItem,QWidgetItem,QLayout,QTextBrowser,QLineEdit,QFormLayout,QSizePolicy,QTabWidget,QTabBar,QSplitter,QListWidget,QListWidgetItem,QHBoxLayout,QVBoxLayout,QSizeGrip,QFontComboBox,QProgressBar,QRadioButton,QButtonGroup,QSlider,QToolTip,QGroupBox,QGraphicsOpacityEffect,QStackedWidget,QStyledItemDelegate,QStyleOptionViewItem,QFontDialog,QTreeView,QToolButton,QAbstractSpinBox,QStylePainter,QStyleOptionComboBox,QStyleOptionFrame,QStyleOptionFocusRect,QStyle,QAbstractButton,QBoxLayout,QShortcut,QAbstractScrollArea,QInputDialog,QStyleOptionGroupBox,QInputDialog,QDateTimeEdit,QTreeWidget,QTreeWidgetItem,QSplitterHandle
    from PyQt5.QtGui import QIconEngine,QIntValidator,QStandardItem,QStandardItemModel,QImageWriter,QIcon,QTextCharFormat,QTextBlockFormat,QResizeEvent,QTextCursor,QFontMetricsF,QFontInfo,QMouseEvent,QImage,QPainter,QRegion,QCloseEvent,QFontDatabase,QKeySequence,QPixmap,QCursor,QColor,QFont,QPen,QPainterPath,QBrush,QFontMetrics,QShowEvent,QWheelEvent,QPaintEvent,QTextLayout, QTextOption,QDragEnterEvent, QDropEvent,QTransform,QKeyEvent,QInputMethodEvent,QValidator,QRegularExpressionValidator,QPalette,QDoubleValidator,QSyntaxHighlighter,QContextMenuEvent,QScreen,QImageReader,QRadialGradient,QGuiApplication,QDrag
    from PyQt5.QtCore import QObject,pyqtSignal,Qt,QSize,QByteArray,QBuffer,QPointF,QPoint,QRect,QEvent,QModelIndex,QTimer,QRectF,QVariantAnimation,QUrl,QPropertyAnimation,QParallelAnimationGroup,QLocale,QSignalBlocker,QMargins,QRegularExpression,QSizeF,QEasingCurve,QMimeData,pyqtBoundSignal,QDateTime,QDate,qVersion,QStringListModel,QSortFilterProxyModel,QThread
    # fmt:on
    isqt5 = True


except:
    # fmt:off
    from PyQt6.QtSvg import QSvgRenderer
    from PyQt6.QtSvgWidgets import QSvgWidget
    from PyQt6.QtWidgets import QFrame,QListView,QCheckBox,QAbstractItemView,QTextEdit,QTableView,QHeaderView,QColorDialog,QSpinBox,QDoubleSpinBox,QComboBox,QDialogButtonBox,QMainWindow,QMessageBox,QDialog,QGridLayout,QTextBrowser,QGraphicsDropShadowEffect,QWidget,QScrollArea,QApplication,QPushButton,QSystemTrayIcon,QPlainTextEdit,QMenu,QFileDialog,QKeySequenceEdit,QLabel,QSpacerItem,QWidgetItem,QLayout,QTextBrowser,QLineEdit,QFormLayout,QSizePolicy,QTabWidget,QTabBar,QSplitter,QListWidget,QListWidgetItem,QHBoxLayout,QVBoxLayout,QSizeGrip,QFontComboBox,QProgressBar,QRadioButton,QButtonGroup,QSlider,QToolTip,QGroupBox,QGraphicsOpacityEffect,QStackedWidget,QTreeView,QToolButton,QAbstractSpinBox,QStyledItemDelegate,QStyleOptionViewItem,QFontDialog,QStylePainter,QStyleOptionComboBox,QStyleOptionFrame,QStyleOptionFocusRect,QStyle,QAbstractButton,QBoxLayout,QAbstractScrollArea,QInputDialog,QStyleOptionGroupBox,QInputDialog,QDateTimeEdit,QTreeWidget,QTreeWidgetItem,QSplitterHandle
    from PyQt6.QtGui import QIconEngine,QIntValidator,QAction,QStandardItem,QStandardItemModel,QImageWriter,QIcon,QTextCharFormat,QTextBlockFormat,QResizeEvent,QTextCursor,QFontMetricsF,QFontInfo,QMouseEvent,QImage,QPainter,QRegion,QCloseEvent,QFontDatabase,QKeySequence,QPixmap,QCursor,QColor,QFont,QPen,QPainterPath,QBrush,QFontMetrics,QShowEvent,QWheelEvent,QPaintEvent,QTextLayout, QTextOption,QKeyEvent,QInputMethodEvent,QValidator,QDragEnterEvent,QDropEvent,QTransform,QRegularExpressionValidator,QPalette,QDoubleValidator,QSyntaxHighlighter,QContextMenuEvent,QShortcut,QScreen,QImageReader,QRadialGradient,QGuiApplication,QDrag
    from PyQt6.QtCore import QObject,pyqtSignal,Qt,QSize,QByteArray,QBuffer,QPointF,QPoint,QRect,QEvent,QModelIndex,QTimer,QRectF,QVariantAnimation,QUrl,QPropertyAnimation,QParallelAnimationGroup,QLocale,QMargins,QSignalBlocker,QRegularExpression,QSizeF,QEasingCurve,QMimeData,pyqtBoundSignal,QDateTime,QDate,qVersion,QStringListModel,QSortFilterProxyModel,QThread
    # fmt:on
    isqt5 = False

qVersionX = tuple((int(_) for _ in qVersion().split('.')))


# Qt6 removed the integer pos()/globalPos() accessors from mouse/drop events in favour of position()/globalPosition() (QPointF).
def eventpos(event):
    return event.pos() if isqt5 else event.position().toPoint()


def eventglobalpos(event):
    return event.globalPos() if isqt5 else event.globalPosition().toPoint()


# Qt5 的 QStyle.State_* 是 int-like 旗标（可 int()），Qt6 是 enum.Flag
# （int() 抛 TypeError，须取 .value）。
def stylestateint(state):
    return int(state) if isqt5 else state.value
