import sys
import os


def switchdir():
    dirname = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(dirname)
    sys.path.insert(1, ".")
    # 0 是当前目录
    # 后面的是系统库或runtime
    # 由于自动更新不会删除，runtime下可能有历史遗留的同名文件被优先导入


switchdir()

import gobject
import windows
from urllib.parse import urlsplit
from traceback import print_exc
import argparse


def dopathexists(file: str):
    import NativeUtils

    if not file:
        return False
    if not isinstance(file, str):
        file = str(file)
    if not file.strip():
        return False
    file = NativeUtils.CheckMaybeUNCFile(file)
    if not file:
        return False
    return bool(windows.PathFileExists(os.path.abspath(file)))


originisdir = os.path.isdir
originisfile = os.path.isfile


def doisdir(file: str):
    return dopathexists(file) and originisdir(file)


def doisfile(file: str):
    return dopathexists(file) and originisfile(file)


def safestartfile(f):

    # startfile在windows上，有时会谜之把http链接当成exe用run导致崩溃
    windows.ShellExecute(
        None,
        "open",
        f,
        None,
        None,
        windows.SW_SHOWNORMAL,
    )


def overridepathexists():
    # win7上，如果假如没有D盘，然后os.path.exists("D:/...")，就会弹窗说不存在D盘
    # 对于不存在的UNC路径，会先进行网络探测，达到timeout才会返回，导致非常卡顿
    os.path.exists = dopathexists
    os.path.isdir = doisdir
    os.path.isfile = doisfile
    os.startfile = safestartfile


def prepareqtenv():

    # pyqt5.15依赖AddDllDirectory来加载Qt，在Win7早期版本上无法成功，导致缺失dll，手动加载Qt可解。
    # The arm64 build uses PyQt6 (PyQt5 has no arm64 wheels); its layout is PyQt6/Qt6/{bin,plugins}.
    # In Qt6, QSvgWidget lives in a separate Qt6SvgWidgets.dll (Qt5 has no such file).
    qtdlls = ("Core.dll", "Gui.dll", "Widgets.dll", "Svg.dll", "SvgWidgets.dll")
    if not gobject.runtime_for_xp:
        for qtver in ("Qt5", "Qt6"):
            qtdir = "{}/Py{}/{}/bin".format(gobject.runtimedir, qtver, qtver)
            if os.path.isdir(qtdir):
                for _ in qtdlls:
                    dll = os.path.join(qtdir, qtver + _)
                    if os.path.isfile(dll):
                        windows.LoadLibrary(dll)

    from qtsymbols import QApplication, isqt5, Qt, QFont, QLocale

    if not isqt5:
        plgs = "{}/PyQt6/Qt6/plugins".format(gobject.runtimedir)
        if os.path.exists(plgs):
            QApplication.addLibraryPath(plgs)
    if isqt5:
    
        # 中文字符下不能自动加载
        if not gobject.runtime_for_xp:
            plgs = "{}/PyQt5/Qt5/plugins".format(gobject.runtimedir)
        else:
            plgs = "{}/Lib/site-packages/PyQt5/plugins".format(gobject.runtimedir)

        if os.path.exists(plgs):
            QApplication.addLibraryPath(plgs)
        if not gobject.runtime_for_xp:
            QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling)
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps)
    if not gobject.runtime_for_xp:
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    font = QFont()
    font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
    font.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    # 必须PreferFullHinting，不能PreferNoHinting，否则阿拉伯语显示不出来
    QApplication.setFont(font)
    QLocale.setDefault(QLocale(QLocale.Language.C, QLocale.Country.AnyCountry))
    # 香港地区数字乱码


def loadmainui(startwithgameuid):
    from LunaTranslator import BASEOBJECT

    gobject.base = BASEOBJECT()
    gobject.base.loadui(startwithgameuid)


def checklang():

    from myutils.config import globalconfig
    from language import GetUILanguage, Languages

    if "languageuse2" in globalconfig:
        return
    lang = GetUILanguage(windows.GetLocale())
    globalconfig["languageuse2"] = lang.code
    globalconfig["tgtlang4"] = lang.code
    if lang == Languages.Chinese:
        globalconfig["fanyi"]["youdaodict"]["use"] = True
    else:
        globalconfig["fanyi"]["google"]["use"] = True


def mayberror(error=None):
    from gui.RichMessageBox import RichMessageBox
    from myutils.config import _TR

    if error:
        error, error_t = error
        RichMessageBox(None, (_TR("成功"), _TR("失败"))[error], error_t, iserror=error)
        if error:
            os._exit(0)


def _parseargs(args):
    try:
        URLProtocol: str = args.URLProtocol
        Exec: str = args.Exec
        if URLProtocol:
            print(URLProtocol)
            result = urlsplit(URLProtocol)
            netloc = result.netloc.lower()
            if netloc == "bangumioauth":
                # code=xxx
                bangumioauth = gobject.getcachedir("bangumioauth")
                with open(bangumioauth, "w", encoding="utf8") as ff:
                    ff.write(result.query[5:])
                os._exit(0)
            elif netloc == "exec":
                # lunatranslator://Exec?{gameuid}
                return result.query
            elif netloc == "llmapi":
                return 2, result
        if Exec:
            return 1, Exec
    except Exception:
        print_exc()


def parsellmapi(result):
    import json
    import uuid
    import base64
    from urllib.parse import parse_qsl, SplitResult
    from myutils.config import copyllmapi

    # lunatranslator://llmapi/base64?data=……
    # lunatranslator://llmapi/info?……
    # name/id [可空]
    # uid [可空]
    # apiUrl/baseUrl 必选
    # apiKey 必选
    # model [可空]
    # 其他参数 [随意]
    result: SplitResult = result
    query = dict(parse_qsl(result.query))
    if result.path == "/base64":
        _args: dict = json.loads(base64.b64decode(query.get("data").encode()).decode())
    elif result.path == "/info":
        _args = query
    args = _args
    args.update(
        {
            "name": _args.get("name", _args.get("id")),
            "uid": _args.get("uid"),
            "API接口地址": _args.get("apiUrl", _args.get("baseUrl")),
            "SECRET_KEY": _args.get("apiKey"),
            "model": _args.get("model", ""),
        }
    )
    if not (args["API接口地址"] and args["SECRET_KEY"]):
        raise Exception()
    if not (args["uid"]):
        args["uid"] = str(uuid.uuid4())
    if not (args["name"]):
        args["name"] = args["uid"]
    copyllmapi("chatgpt-3rd-party", args["name"], args["uid"], args=args, use=True)


def checkargs(args):
    from traceback import format_exc
    from myutils.config import _TR

    startwithgameuid = None
    error = None
    _ = _parseargs(args)
    if _:
        if _[0] == 1:
            startwithgameuid = _[1]
        elif _[0] == 2:
            if gobject.isRunningAlreadyExists:
                error = 1, _TR("请先关闭软件，然后再导入！")
            else:
                try:
                    parsellmapi(_[1])
                    error = 0, _TR("添加成功")
                except:
                    error = 1, format_exc()
    return startwithgameuid, error


def checkrunning(args):
    import hashlib
    import NativeUtils
    from qtsymbols import QMessageBox
    from myutils.config import _TR

    # 将 userconfig 作为 mutex 名的一部分，使得不同 userconfig 文件夹之间互不干扰
    _name = "LUNA_IS_RUNNING_MUTEX_{}".format(
        hashlib.md5(os.path.abspath(gobject.thisuserconfig).encode("utf-8")).hexdigest()
    )
    gobject.isRunningMutex = NativeUtils.SimpleCreateMutex(_name)
    gobject.isRunningAlreadyExists = (
        windows.GetLastError() == windows.ERROR_ALREADY_EXISTS
    )
    # 仅在正常启动（非 URLProtocol / Exec 调起）时，若已有同类实例运行则询问是否再启动一次
    if gobject.isRunningAlreadyExists and not (args.URLProtocol or args.Exec):
        msg_box = QMessageBox(None)
        msg_box.setIcon(QMessageBox.Icon.Warning)
        msg_box.setWindowTitle(_TR("警告"))
        msg_box.setText(_TR("检测到软件已在运行，是否再次启动？"))
        msg_box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        if msg_box.exec() != QMessageBox.StandardButton.Yes:
            os._exit(0)


def create_argparser():
    parser = argparse.ArgumentParser()
    parser.add_argument("--URLProtocol", required=False)
    parser.add_argument("--Exec", required=False)
    parser.add_argument("--userconfig", required=False)
    args = parser.parse_args()
    return args


def check_userdir(args):
    userconfig = args.userconfig
    gobject.thisuserconfig = userconfig if userconfig else gobject.thisuserconfig
    sys.path.insert(1, gobject.thisuserconfig)


if __name__ == "__main__":
    args = create_argparser()
    check_userdir(args)

    checklang()
    if 1:
        from myutils.config import checkintegrity

        error2 = checkintegrity()
        if not error2:
            # 对于如果使用的动态链接的x64_win10版本，由于vc++在14.38->14.40之间破坏了兼容性，
            # 虽然打包版已经正确处理了依赖，不过在测试时，如果先加载Qt则会导致加载Qt自带的14.26vcrt导致NativeUtils内部无法正确初始化
            # 因此如果编译为动态的，测试时必须先加载14.40+vcrt来避免Qt捣乱，这里采用的方法即是预先加载它使其加载系统的vcrt
            # 虽然这个仅是对测试时的问题，不过没有负面影响，因此没问题。
            import NativeUtils
        overridepathexists()
    prepareqtenv()
    from qtsymbols import QApplication

    app = QApplication(sys.argv)
    # app.setQuitOnLastWindowClosed(False)
    if 1:
        mayberror(error2)
    checkrunning(args)
    startwithgameuid, error = checkargs(args)
    mayberror(error)
    loadmainui(startwithgameuid)
    app.exit(app.exec())
