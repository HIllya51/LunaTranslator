import os
import modulefinder, shutil, os, sys
import builtins, platform
import sys, zipfile, urllib.request

target = sys.argv[1]
rootDir = os.path.dirname(__file__)
if not rootDir:
    rootDir = os.path.abspath(".")
else:
    rootDir = os.path.abspath(rootDir)
rootthisfiledir = rootDir
rootDir = os.path.abspath(os.path.join(rootDir, "../../src"))
pyversion = platform.python_version()
pyversion2 = "".join(pyversion.split(".")[:2])
x86 = platform.architecture()[0] == "32bit"
arm64 = "(ARM64)" in sys.version
runtime = r"pyrt\runtime"
if x86:
    downlevel = r"C:\Windows\SysWOW64\downlevel"
else:
    downlevel = r"C:\Windows\system32\downlevel"
py37Path = os.path.dirname(sys.executable)
print(py37Path)


def get_dependencies(filename):
    saveopen = builtins.open

    def __open(*arg, **kwarg):
        if len(arg) > 1:
            mode = arg[1]
        else:
            mode = ""
        if "b" not in mode:
            kwarg["encoding"] = "utf8"
        return saveopen(*arg, **kwarg)

    builtins.open = __open
    finder = modulefinder.ModuleFinder()

    finder.run_script(filename)

    dependencies = []
    for name, module in finder.modules.items():
        if module.__file__ is not None:
            dependencies.append(module.__file__)
    builtins.open = saveopen
    return dependencies


def copycheck(src, tgt):
    print(src, tgt, os.path.exists(src))
    if not os.path.exists(src):
        return
    if src.lower().endswith("_ssl.pyd"):
        return
    if not os.path.exists(tgt):
        os.makedirs(tgt, exist_ok=True)
    if os.path.isdir(src):
        tgt = os.path.join(tgt, os.path.basename(src))
        if os.path.exists(tgt):
            shutil.rmtree(tgt)
        shutil.copytree(src, tgt)
        return
    shutil.copy(src, tgt)


all_dependencies: "set[str]" = set()
for _d, _, _fs in os.walk("./LunaTranslator"):
    for f in _fs:
        if not f.endswith(".py"):
            continue
        base = os.path.basename(_d)
        if base in [
            "tts",
            "transoptimi",
            "translator",
            "scalemethod",
            "ocrengines",
            "winhttp",
            "libcurl",
            "network",
            "hiraparse",
            "cishu",
            "textoutput",
        ]:
            continue
        print(base, f)
        got = get_dependencies(os.path.join(_d, f))
        all_dependencies = all_dependencies.union(set(got))
got = get_dependencies("keeprefs.py")
all_dependencies = all_dependencies.union(set(got))
for _ in os.listdir(os.path.join(py37Path, "Lib/encodings")):
    if _.endswith(".py"):
        all_dependencies.add(os.path.join(os.path.join(py37Path, "Lib/encodings"), _))
with zipfile.ZipFile("pylibs.zip", "w") as zipf:
    for dependency in all_dependencies:
        if dependency.startswith("./"):
            continue
        if not dependency.startswith(py37Path):
            continue
        print(dependency)
        end: str = dependency[len(py37Path) + 1 :]
        if end.lower().startswith("lib"):
            end = end[4:]
            if end.lower().startswith("site-packages"):
                end = end[len("site-packages") + 1 :]
        elif end.lower().startswith("dlls"):
            end = end[5:]
        print(end)
        if end.lower().endswith(".py"):
            if end in (r"PyQt5\__init__.py", r"PyQt6\__init__.py"):
                pyqtname = end.split("\\")[0]
                with open(dependency, "r") as ff:
                    s = ff.read()
                dependency += ".1"
                with open(dependency, "w") as ff:
                    ff.write(
                        s.replace(
                            "os.path.dirname(__file__)",
                            r"os.path.join(os.path.dirname(os.path.dirname(__file__)), r'"
                            + pyqtname
                            + r"\pylibs.zip')",
                        )
                    )
            zipf.write(dependency, end)
        else:
            tgtreal = os.path.join(runtime, os.path.dirname(end))
            copycheck(dependency, tgtreal)

copycheck("pylibs.zip", runtime)

copycheck(os.path.join(py37Path, "python3.dll"), runtime)
copycheck(os.path.join(py37Path, f"python{pyversion2}.dll"), runtime)
copycheck(os.path.join(py37Path, "Dlls/sqlite3.dll"), runtime)

copycheck(os.path.join(py37Path, "DLLs/libffi-7.dll"), runtime)
copycheck(os.path.join(py37Path, "DLLs/libffi-8.dll"), runtime)

try:
    from PyQt5 import QtCore

    qtver = "Qt5"
except:
    qtver = "Qt6"

pyqtdir = os.path.join(py37Path, f"Lib/site-packages/Py{qtver}")
pyqtbindir = os.path.join(pyqtdir, f"{qtver}/bin")
pyqtplgdir = os.path.join(pyqtdir, f"{qtver}/plugins")

targetpyqtdir = os.path.join(runtime, f"Py{qtver}")
targetpyqtbindir = os.path.join(targetpyqtdir, f"{qtver}/bin")
targetpyqtplgdir = os.path.join(targetpyqtdir, f"{qtver}/plugins")


if target == "win7":
    copycheck(rf"{downlevel}\ucrtbase.dll", runtime)

    copycheck(os.path.join(pyqtbindir, f"vcruntime140.dll"), runtime)
    copycheck(os.path.join(pyqtbindir, f"vcruntime140_1.dll"), runtime)
    copycheck(os.path.join(pyqtbindir, f"msvcp140.dll"), runtime)
    copycheck(os.path.join(pyqtbindir, f"msvcp140_1.dll"), runtime)
elif target == "win10":
    # 动态链接CVUtils需要concrt140，否则不用
    copycheck(r"c:\windows\system32\concrt140.dll", runtime)
    copycheck(r"c:\windows\system32\vcruntime140.dll", runtime)
    copycheck(r"c:\windows\system32\vcruntime140_1.dll", runtime)
    copycheck(r"c:\windows\system32\msvcp140.dll", runtime)
    copycheck(r"c:\windows\system32\msvcp140_1.dll", runtime)
    copycheck(r"c:\windows\system32\msvcp140_2.dll", runtime)
for _ in os.listdir(pyqtdir):
    if _.startswith("sip"):
        copycheck(os.path.join(pyqtdir, _), targetpyqtdir)

copycheck(os.path.join(pyqtbindir, f"{qtver}Core.dll"), targetpyqtbindir)
copycheck(os.path.join(pyqtbindir, f"{qtver}Svg.dll"), targetpyqtbindir)
copycheck(os.path.join(pyqtbindir, f"{qtver}SvgWidgets.dll"), targetpyqtbindir)
copycheck(os.path.join(pyqtdir, f"QtSvg.pyd"), targetpyqtdir)
# Qt6 moved QSvgWidget into a separate QtSvgWidgets module (absent in Qt5, so copycheck skips it)
copycheck(os.path.join(pyqtdir, f"QtSvgWidgets.pyd"), targetpyqtdir)
copycheck(os.path.join(pyqtbindir, f"{qtver}Gui.dll"), targetpyqtbindir)

copycheck(os.path.join(pyqtbindir, f"{qtver}Widgets.dll"), targetpyqtbindir)

copycheck(os.path.join(pyqtplgdir, f"iconengines"), targetpyqtplgdir)
copycheck(os.path.join(pyqtplgdir, f"imageformats"), targetpyqtplgdir)
copycheck(
    os.path.join(pyqtplgdir, f"platforms/qwindows.dll"),
    os.path.join(targetpyqtplgdir, f"platforms"),
)

copycheck(
    os.path.join(pyqtplgdir, f"styles/qmodernwindowsstyle.dll"),
    os.path.join(targetpyqtplgdir, f"styles"),
)
copycheck(
    os.path.join(pyqtplgdir, f"styles/qwindowsvistastyle.dll"),
    os.path.join(targetpyqtplgdir, f"styles"),
)


def downloadfluentstyleplugin(arch, target):
    """FluentUI3 样式插件：按构建目标取 HIllya51/FluentUIStyle 的
    common release 对应资产（win10 为完整 SDK zip，win7/xp 为纯插件
    zip——dll 在 zip 根），落到 Qt 自己的插件目录
    runtime/PyQt5/Qt5/plugins/styles（打包后即
    files/runtime??/PyQt5/Qt5/plugins/styles）——main.py 已
    addLibraryPath 该目录，app.setStyle("FluentUI3") 自动发现；缺失时
    回退基础样式。插件自包含——导入表仅 Qt5*/VCRT/dwmapi，无需 SDK
    bin 下其它 dll。"""
    variant = {
        # (arch, target): (资产名, zip 内插件路径)
        ("x64", "win10"): (
            "FluentUI3-SDK-common-Windows-Qt5.15.2-x64.zip",
            "plugins/styles/FluentUI3StylePlugin.dll",
        ),
        ("x64", "win7"): (
            "FluentUI3StylePlugin-common-Windows-Qt5.15.2-x64-Win7.zip",
            "FluentUI3StylePlugin.dll",
        ),
        ("x86", "winxp"): (
            "FluentUI3StylePlugin-common-Windows-Qt5.15.2-x86-XP.zip",
            "FluentUI3StylePlugin.dll",
        ),
    }.get((arch, target))
    if variant is None:
        return
    fname, inner = variant
    url = (
        "https://github.com/HIllya51/FluentUIStyle/releases/download/"
        "common/" + fname
    )
    os.makedirs("scripts/temp", exist_ok=True)
    zipp = os.path.join("scripts/temp", fname)
    if not os.path.exists(zipp):
        urllib.request.urlretrieve(url, zipp)
    dst = os.path.join(targetpyqtplgdir, "styles")
    os.makedirs(dst, exist_ok=True)
    with zipfile.ZipFile(zipp) as zipf:
        with zipf.open(inner) as src,                 open(os.path.join(dst, "FluentUI3StylePlugin.dll"), "wb") as ff:
            ff.write(src.read())


# There is no FluentUI3 plugin for arm64 (PyQt6); the app falls back to the base style without it
downloadfluentstyleplugin("arm64" if arm64 else "x86" if x86 else "x64", target)


if target == "winxp":
    embedurl = "https://github.com/R-YaTian/CPython3.7.17WinXP/releases/download/3.7.17_final/python-3.7.17-embed-win32.zip"
    embeddir = os.path.dirname(os.path.abspath(runtime))
    embedzip = os.path.join(embeddir, "python-3.7.17-embed-win32.zip")
    os.makedirs(embeddir, exist_ok=True)
    urllib.request.urlretrieve(embedurl, embedzip)
    with zipfile.ZipFile(embedzip) as zipf:
        embedfiles = {
            os.path.basename(_).lower(): _
            for _ in zipf.namelist()
            if _.lower().endswith((".dll", ".exe", ".pyd"))
        }
        for _dir, _, _fs in os.walk(runtime):
            for _f in _fs:
                if _f.lower() not in embedfiles:
                    continue
                src = embedfiles[_f.lower()]
                print("replace", os.path.join(_dir, _f), "<-", src)
                with open(os.path.join(_dir, _f), "wb") as ff:
                    ff.write(zipf.read(src))
        with open(os.path.join(runtime, "vcruntime140.dll"), "wb") as ff:
            ff.write(zipf.read("vcruntime140.dll"))

    ltlurl = "https://github.com/Chuyu-Team/VC-LTL5/releases/download/v5.3.1/VC-LTL.Redist.Dlls.zip"
    ltlzip = os.path.join(embeddir, "VC-LTL.Redist.Dlls.zip")
    urllib.request.urlretrieve(ltlurl, ltlzip)
    with zipfile.ZipFile(ltlzip) as zipf:
        ltldll = f"Dlls/{'x86' if x86 else 'x64'}/ucrtbase.dll"
        print("vcltl", ltldll)
        with open(os.path.join(runtime, "ucrtbase.dll"), "wb") as ff:
            ff.write(zipf.read(ltldll))
