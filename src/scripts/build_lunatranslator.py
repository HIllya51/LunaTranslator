import os, sys, re
import shutil
import subprocess, time
import hashlib
import platform

rootDir = os.path.dirname(__file__)
if not rootDir:
    rootDir = os.path.abspath(".")
else:
    rootDir = os.path.abspath(rootDir)
rootthisfiledir = rootDir


absthisfile = os.path.join(rootthisfiledir, os.path.basename(__file__))

rootDir = os.path.abspath(os.path.join(rootDir, ".."))

originmakedirs = os.makedirs


def fuckmakedirs(*a, **kw):
    try:
        originmakedirs(*a, **kw)
    except:
        pass


os.makedirs = fuckmakedirs


def fuckmove(src, tgt):
    print(src, tgt)
    try:
        shutil.move(src, tgt)
    except:
        try:
            shutil.copy(src, tgt)
        except:
            shutil.copytree(src, tgt)


pluginDirs = ["DLL32", "DLL64"]

localeEmulatorFile = "https://github.com/xupefei/Locale-Emulator/releases/download/v2.5.0.1/Locale.Emulator.2.5.0.1.zip"
LocaleRe = "https://github.com/InWILL/Locale_Remulator/releases/download/v1.6.0/Locale_Remulator.1.6.0.zip"

"https://web.archive.org/web/20220828191750/https://curl.se/windows/dl-7.84.0_9/curl-7.84.0_9-win32-mingw.zip"
curlFile32xp = "https://web.archive.org/web/20220101212640if_/https://curl.se/windows/dl-7.80.0/curl-7.80.0-win32-mingw.zip"
curlFile32 = "https://web.archive.org/web/20260102155019if_/https://curl.se/windows/dl-8.8.0_3/curl-8.8.0_3-win32-mingw.zip"
curlFile64 = "https://web.archive.org/web/20260106011529if_/https://curl.se/windows/dl-8.8.0_3/curl-8.8.0_3-win64-mingw.zip"
curlFileArm64 = "https://web.archive.org/web/20260104163623if_/https://curl.se/windows/dl-8.8.0_3/curl-8.8.0_3-win64a-mingw.zip"


def downloadcopylibcurl(which, to):
    urls1 = {"32": curlFile32, "64": curlFile64, "xp": curlFile32xp, "arm64": curlFileArm64}
    urls2 = {
        "32": "https://github.com/HIllya51/LunaTranslator/releases/latest/download/LunaTranslator_x86_win7.zip",
        "64": "https://github.com/HIllya51/LunaTranslator/releases/latest/download/LunaTranslator_x64.zip",
        "xp": "https://github.com/HIllya51/LunaTranslator/releases/latest/download/LunaTranslator_x86_winxp.zip",
    }
    for urls in (urls1, urls2):
        if which not in urls:
            continue
        os.chdir(f"{rootDir}/scripts/temp")
        url = urls[which]
        subprocess.run(f"curl -C - -LO {url}")
        subprocess.run(f"7z x -y {url.split('/')[-1]}")
        os.chdir(rootDir)
        outputDirName32 = url.split("/")[-1].replace(".zip", "")
        for _dir, _, _fs in os.walk(f"scripts/temp/{outputDirName32}"):
            for _f in _fs:
                if _f == "libcurl.dll":
                    shutil.move(os.path.join(_dir, _f), to)
                    return
                if _f == "libcurl-x64.dll":
                    shutil.move(os.path.join(_dir, _f), to)
                    return
                if _f == "libcurl-arm64.dll":
                    shutil.move(os.path.join(_dir, _f), to)
                    return
    raise Exception()


availableLocales = ["cht", "en", "ja", "ko", "ru", "zh"]

myfiles = [
    "files/DLL32/CVUtils.dll",
    "files/DLL64/CVUtils.dll",
    "files/DLL32/NativeUtils.dll",
    "files/DLL64/NativeUtils.dll",
    "files/LunaHook/LunaHook32.dll",
    "files/LunaHook/LunaHook64.dll",
    "files/LunaHook/LunaHost32.dll",
    "files/LunaHook/LunaHost64.dll",
    "files/LunaSubprocess32.exe",
    "files/LunaSubprocess64.exe",
    "LunaTranslator.exe",
    "LunaTranslator_admin.exe",
]


def createPluginDirs():
    os.chdir(rootDir + "\\files")
    for pluginDir in pluginDirs:
        if not os.path.exists(pluginDir):
            os.mkdir(pluginDir)
    os.chdir(rootDir)


def move_directory_contents(source_dir, destination_dir):
    contents = os.listdir(source_dir)

    for item in contents:
        if item == ".git":
            continue
        item_path = os.path.join(source_dir, item)
        try:
            fuckmove(item_path, destination_dir)
        except:
            for k in os.listdir(item_path):
                fuckmove(
                    os.path.join(item_path, k), os.path.join(destination_dir, item)
                )


def downloadmapie():
    os.chdir(f"{rootDir}/scripts/temp")
    subprocess.run(
        f"curl -C - -LO https://github.com/HIllya51/Magpie/releases/download/common/magpie.zip"
    )
    subprocess.run(f"7z x -y magpie.zip")
    os.chdir(rootDir)
    os.rename("scripts/temp/Magpie", "files/Magpie")


def downloadlr():

    os.chdir(f"{rootDir}/scripts/temp")
    subprocess.run(f"curl -C - -LO {LocaleRe}")
    base = LocaleRe.split("/")[-1]
    fn = os.path.splitext(base)[0]
    subprocess.run(f"7z x -y {base}")
    os.chdir(rootDir)
    os.makedirs("files/Locale/Locale_Remulator")

    for f in [
        "LRHookx64.dll",
        "LRHookx32.dll",
        # "LRConfig.xml",
        "LRProc.exe",
        "LRSubMenus.dll",
    ]:
        fuckmove(os.path.join("scripts/temp", fn, f), "files/Locale/Locale_Remulator")


def downloadLocaleEmulator():
    os.chdir(f"{rootDir}/scripts/temp")
    subprocess.run(f"curl -C - -LO {localeEmulatorFile}")
    subprocess.run(f"7z x -y {localeEmulatorFile.split('/')[-1]} -oLocaleEmulator")

    p = subprocess.Popen(os.path.abspath("LocaleEmulator/LEInstaller.exe"))
    while 1:
        if os.path.exists("LocaleEmulator/LECommonLibrary.dll"):
            break
        time.sleep(0.1)
    p.kill()

    for f in [
        "LoaderDll.dll",
        "LocaleEmulator.dll",
        "LEProc.exe",
        # "LEConfig.xml",
        "LECommonLibrary.dll",
    ]:
        os.chdir(rootDir)
        os.makedirs("files/Locale/Locale.Emulator")
        fuckmove(
            os.path.join("scripts/temp/LocaleEmulator", f),
            "files/Locale/Locale.Emulator",
        )


def downloadNtlea():
    os.chdir(f"{rootDir}/scripts/temp")
    ntleaFile = (
        "https://github.com/zxyacb/ntlea/releases/download/0.46/ntleas046_x64.7z"
    )
    subprocess.run(f"curl -C - -LO {ntleaFile}")
    subprocess.run(f"7z x -y {ntleaFile.split('/')[-1]} -ontlea")

    os.chdir(rootDir)
    os.makedirs("files/Locale/ntleas046_x64")
    shutil.copytree("scripts/temp/ntlea/x86", "files/Locale/ntleas046_x64/x86")
    shutil.copytree("scripts/temp/ntlea/x64", "files/Locale/ntleas046_x64/x64")


def downloadCurl(target, arch=""):
    if 0 and target == "winxp":
        downloadcopylibcurl("xp", "files/DLL32")
        return
    downloadcopylibcurl("xp", "files/DLL32")
    # In the arm64 package, DLL64 holds the arm64 dlls
    downloadcopylibcurl("arm64" if arch == "arm64" else "64", "files/DLL64")


def downloadOCRModel():
    os.chdir(rootDir + "\\files")
    if not os.path.exists("ocrmodel"):
        os.mkdir("ocrmodel/")
    link = "https://lunatranslator.org/r2/luna/ocr_models_v6/jazhchten.zip"
    os.chdir("ocrmodel")
    __ = hashlib.md5(link.encode()).hexdigest()
    os.makedirs(__)
    os.chdir(__)
    subprocess.run(f"curl -C - -LO {link}")
    subprocess.run(f"7z x -y jazhchten.zip")
    with open("jazhchten.zip", "rb") as ff:
        md5 = hashlib.md5(ff.read()).hexdigest()
    os.remove(f"jazhchten.zip")
    os.chdir("..")
    os.rename(__, md5)
    os.chdir(rootDir)


def get_cmake_args(arch, target):

    archA = {"x86": "win32", "x64": "x64", "arm64": "ARM64"}[arch]
    if target == "win10":
        config = "-DWIN10ABOVE=ON"
    elif target == "win7":
        config = "-DWIN10ABOVE=OFF"
    elif target == "winxp":
        config = "-DWINXP=ON -DWIN10ABOVE=OFF"
    if 0:
        vsver = (
            "Visual Studio 17 2022" if target == "winxp" else "Visual Studio 18 2026"
        )
        Tool = "v141_xp" if target == "winxp" else f"host={arch}"
    else:
        vsver = "Visual Studio 18 2026"
        Tool = f"host={arch}"
    # The VS generator's -T host= only accepts x86/x64; when omitted, the host's native toolchain is used.
    # It is also omitted on arm64 hosts (windows-11-arm), so x86/x64 are built with the native arm64 cross-compilers
    # instead of x86/x64-hosted toolchains that may not be installed. platform.machine() reports the OS architecture.
    hostarm64 = platform.machine().lower() == "arm64"
    if arch == "arm64" or hostarm64:
        args = f'-G "{vsver}" -A {archA}'
    else:
        args = f'-G "{vsver}" -A {archA} -T {Tool}'
    return config, args


def loop_parse_file(target):
    if target == "winxp":
        os.system(f"{sys.executable} -m pip install pefile")

    targetversion = {
        "MajorOperatingSystemVersion": 5,
        "MinorOperatingSystemVersion": 1,
        "MajorSubsystemVersion": 5,
        "MinorSubsystemVersion": 1,
    }
    for _dir, _, _fs in os.walk("builds"):
        print(_dir, _fs)
        for _f in _fs:
            ff = os.path.join(_dir, _f)
            if os.path.splitext(ff)[1].lower() not in (".dll", ".exe"):
                os.remove(ff)
            elif target == "winxp":
                import pefile, tempfile

                temp_dir = tempfile.gettempdir()
                tempf = os.path.join(temp_dir, os.path.basename(ff))
                shutil.copy(ff, tempf)
                p = pefile.PE(tempf)
                for headerName in ("OPTIONAL_HEADER", "FILE_HEADER", "DOS_HEADER"):
                    if not hasattr(p, headerName):
                        continue
                    h = getattr(p, headerName)

                    for k, v in targetversion.items():
                        try:
                            setattr(h, k, v)
                        except:
                            pass
                p.write(ff)


def buildhook(arch, target, hookonly=False):

    os.chdir("NativeImpl/LunaHook")

    config, args = get_cmake_args(arch, target)
    # arm64 builds only LunaHost: the LunaHook32/64 injected into games come from the x86/x64 builds
    if arch != "arm64":
        subprocess.run(
            f"cmake {config} -DBUILD_HOST=OFF ./CMakeLists.txt {args} -B ./build/{arch}_{target}_2"
        )
        subprocess.run(
            f"cmake --build ./build/{arch}_{target}_2 --config Release --target ALL_BUILD -j {os.cpu_count()}"
        )
    if hookonly:
        return
    if target != "win10":
        config += " -DUSE_VC_LTL=ON "
    subprocess.run(
        f"cmake {config} -DBUILD_HOOK=OFF ./CMakeLists.txt {args} -B ./build/{arch}_{target}_1"
    )
    subprocess.run(
        f"cmake --build ./build/{arch}_{target}_1 --config Release --target ALL_BUILD -j {os.cpu_count()}"
    )
    loop_parse_file(target)


def buildPlugins(arch, target, configx="", sexe=False):
    os.chdir(rootDir + "/NativeImpl")
    config, args = get_cmake_args(arch, target)

    sysver = " -DCMAKE_SYSTEM_VERSION=10.0.26621.0 "

    if arch == "x86" and target == "win10":
        # 对于64位会使用自带的vcrt，win7/xp会静态编译，仅win10 LunaSubprocess32这个文件可能会缺少vcrt，因此把它也静态编译以避免无法运行导致注入失败。
        config += " -DSTATIC_FORCE=ON"
    config += configx
    if sexe:
        config += " -DBUILD_S_EXE_ONLY=ON"
    subprocess.run(
        f"cmake {config} ./CMakeLists.txt {args} -B ./build/{arch}_{target} {sysver}"
    )
    subprocess.run(
        f"cmake --build ./build/{arch}_{target} --config Release --target ALL_BUILD -j {os.cpu_count()}"
    )
    loop_parse_file(target)
    os.chdir(rootDir)


def downloadalls(target, arch=""):
    os.chdir(rootDir)
    os.makedirs("scripts/temp")
    createPluginDirs()
    downloadNtlea()
    downloadCurl(target, arch)
    downloadLocaleEmulator()
    downloadlr()
    if 0 and target == "winxp":
        return
    downloadmapie()
    downloadOCRModel()


if __name__ == "__main__":
    os.chdir(rootDir)

    if sys.argv[1] == "download":
        downloadalls(sys.argv[2] if len(sys.argv) >= 3 else "")
    elif sys.argv[1] == "loadversion":
        with open("version.txt", "r", encoding="utf8") as ff:
            spl = ff.read().strip().split(".")
            if len(spl) == 3:
                spl.append(0)
            version_major, version_minor, version_patch, version_revison = spl
            versionstring = f"v{version_major}.{version_minor}.{version_patch}"
            if int(version_revison):
                versionstring += f".{version_revison}"
            print("version=" + versionstring)
            exit()
    elif sys.argv[1] in ("cpp", "hook"):
        if sys.argv[-1] != "0":
            # Full build for the primary arch; only the needed parts for the others (cpp: LunaSubprocess, hook: LunaHook).
            # The arm64 package also needs the x86/x64 LunaSubprocess and LunaHook to inject into x86/x64 games.
            primary, target = sys.argv[2], sys.argv[3]
            arches = ["x86", "x64"] + (["arm64"] if primary == "arm64" else [])
            for arch in arches:
                partial = str(int(arch != primary))
                subprocess.run(
                    [sys.executable, absthisfile, sys.argv[1], arch, target, partial, "0"]
                )
            exit(0)
        if sys.argv[1] == "cpp":
            buildPlugins(sys.argv[2], sys.argv[3], sexe=int(sys.argv[4]))
        else:
            buildhook(sys.argv[2], sys.argv[3], hookonly=int(sys.argv[4]))
    elif sys.argv[1] == "pyrt":
        arch = sys.argv[2]
        pythonversion = sys.argv[3]
        target = sys.argv[4]
        py37Path = (
            f"C:\\hostedtoolcache\\windows\\Python\\{pythonversion}\\{arch}\\python.exe"
        )
        os.chdir(rootDir)
        subprocess.run(f"{py37Path} -m pip install --upgrade pip")
        if 1:  # target == "win7":
            if target == "winxp":
                subprocess.run(f"{py37Path} -m pip install tinycss2 PyQt5-winxp")
            elif arch == "arm64":
                # PyQt5 has no win_arm64 wheels
                subprocess.run(f"{py37Path} -m pip install tinycss2 PyQt6")
            else:
                subprocess.run(f"{py37Path} -m pip install tinycss2 PyQt5")
        else:
            subprocess.run(f"{py37Path} -m pip install tinycss2 pyqt6")

        # 3.8之后会莫名其妙引用这个b东西，然后这个b东西会把一堆没用的东西导入进来
        shutil.rmtree(os.path.join(os.path.dirname(py37Path), "Lib\\test"))
        shutil.rmtree(os.path.join(os.path.dirname(py37Path), "Lib\\unittest"))
        # 放弃，3.8需要安装KB2533623才能运行，3.7用不着。
        # 必须检查退出码：collectpyruntime 崩溃时 pyrt/runtime 不会产出，
        # 后续 collectall 的 copycheck 静默跳过，会打出一个没有 Python
        # 运行时的残缺包（曾因源码里出现 3.8+ 语法在 py3.7 下崩掉）
        subprocess.run(
            f"{py37Path} {os.path.join(rootthisfiledir,'collectpyruntime.py')} {target}",
            check=True,
        )
    elif sys.argv[1] == "merge":
        arch = sys.argv[2]
        target = sys.argv[3]
        downloadalls(target, arch)

        os.chdir(rootDir)

        shutil.copytree(
            f"NativeImpl/LunaHook/builds/Release_{target}", "files/LunaHook"
        )
        # arm64 package: DLL64 and LunaHost64 come from the arm64 build; LunaHook32/64 and LunaSubprocess32/64 stay x86/x64
        dll64arch = "arm64" if arch == "arm64" else "x64"
        if arch == "arm64":
            shutil.copy(
                f"NativeImpl/LunaHook/builds/Release_{target}_arm64/LunaHost64.dll",
                "files/LunaHook",
            )
        shutil.copytree(f"NativeImpl/builds/_x64_{target}", "NativeImpl/builds")
        shutil.copytree(f"NativeImpl/builds/_x86_{target}", "NativeImpl/builds")
        os.makedirs("files/DLL32")
        shutil.copy(f"NativeImpl/builds/_x86_{target}/LunaSubprocess32.exe", "files")
        os.system(f"robocopy NativeImpl/builds/_x86_{target} files/DLL32 *.dll")
        os.makedirs("files/DLL64")
        shutil.copy(f"NativeImpl/builds/_x64_{target}/LunaSubprocess64.exe", "files")
        os.system(
            f"robocopy NativeImpl/builds/_{dll64arch}_{target} files/DLL64 *.dll"
        )

        os.system(f"python {os.path.join(rootthisfiledir,'getllamacppinfo.py')}")
        # 同上：collectall 失败必须让 job 失败，不能产出残包
        subprocess.run(
            f"python {os.path.join(rootthisfiledir,'collectall.py')} {arch} {target}",
            check=True,
        )
    elif sys.argv[1] == "exedlls":
        os.makedirs("../collect")
        for _ in (
            "LunaTranslator_x64",
            "LunaTranslator_arm64",
            "LunaTranslator_x64_win7",
            # "LunaTranslator_x86_win7",
            "LunaTranslator_x86_winxp",
        ):
            for __ in myfiles:
                f = os.path.join("../build", _, __)
                if os.path.exists(f):
                    t = os.path.join("../collect", _, __)
                    os.makedirs(os.path.dirname(t))
                    shutil.copy(f, t)
    elif sys.argv[1] == "repack":
        os.makedirs("../signed_exedlls")
        for _dir, _, _fs in os.walk("../signed_exedlls"):
            print(_dir, _fs)
            for _f in _fs:
                f2 = os.path.join(_dir, _f)
                shutil.copy(f2, f2.replace("signed_exedlls", "build"))
        os.makedirs("../signed")
        os.chdir("../build")
        for d in os.listdir("."):
            os.system(
                rf'"C:\Program Files\7-Zip\7z.exe" a -m0=Deflate -mx9 {d}.zip {d}'
            )
            shutil.move(f"{d}.zip", "../signed")
