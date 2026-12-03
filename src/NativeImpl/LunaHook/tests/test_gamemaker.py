"""Exercise the production x86 GameMaker registration/filter (Windows, MSVC).

Run from an x86 Visual Studio Developer Command Prompt:
    python tests/test_gamemaker.py
No game assets, injection, Python packages, or downloads are required.
Only executable scanning and hook installation are replaced by test seams.
The TextBuffer and character filter implementations are read from this tree.
"""
from pathlib import Path
import subprocess
import sys
import tempfile


def definition(source, signature):
    start = source.index(signature)
    opening = source.index("{", start)
    depth, end = 1, opening + 1
    while depth:
        depth += (source[end] == "{") - (source[end] == "}")
        end += 1
    return source[start:end]


root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
types = (root / "include/types.h").read_text(encoding="utf-8")
filters = (root / "LunaHook/util/stringfilters.cpp").read_text(encoding="utf-8")
text_buffer = definition(types, "struct TextBuffer\n{") + ";"
character_filter = "\n".join([
    definition(filters, "inline char *str_chr("),
    definition(filters, "template <class CharT>\ninline void CharFilter_impl("),
    definition(filters, "void CharFilter(TextBuffer *buffer, char ch)"),
])
prefix = r'''
#define NOMINMAX
#include <windows.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <optional>
#include <regex>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>
using std::min;
constexpr size_t TEXT_BUFFER_SIZE = 8192;
std::optional<std::wstring> StringToWideString(std::string_view, UINT);
std::string WideStringToString(const std::wstring&, UINT);
size_t strSize(const std::string&);
'''
seams = r'''
enum class CHECK_BY { FILE };
struct ENGINE {
    CHECK_BY check_by{};
    const wchar_t* check_by_target = nullptr;
    bool is_engine_certain = false;
};
struct HookParam {
    ULONG address = 0;
    int offset = 0;
    uint64_t type = 0;
    void (*filter_fun)(TextBuffer*, HookParam*) = nullptr;
};
ULONG processStartAddress = 0x400000;
ULONG processStopAddress = 0x900000;
constexpr ULONG MAX_REL_ADDR = 0x7fffffff;
bool pattern_found = true;
namespace MemDbg {
    ULONG findBytes(const void*, size_t, ULONG, ULONG) {
        return pattern_found ? 0x401000 : 0;
    }
}
enum Register { eax };
int regoffset(Register) { return -4; }
HookParam installed;
int installs = 0;
bool NewHook(const HookParam& hp, const char*) {
    installed = hp;
    ++installs;
    return true;
}
'''
tests = r'''
int passed = 0, failed = 0;
void check(bool ok, const char* name) {
    std::printf("%s %s\n", ok ? "PASS" : "FAIL", name);
    ok ? ++passed : ++failed;
}
std::string filter(std::string_view text) {
    std::vector<BYTE> bytes(text.begin(), text.end());
    bytes.push_back(0);
    TextBuffer buffer{bytes.data(), text.size()};
    installed.filter_fun(&buffer, &installed);
    return buffer.strA();
}
int main() {
    check(InsertGameMakerHook() && installs == 1 && installed.filter_fun,
          "engine installs its production filter");
    check((installed.type & CODEC_UTF8) != 0, "UTF-8 registration is retained");
    const char* commands[] = {
        "XS:actor,talk", "C:41", "STOPLIP:", "SHOW:1,sprite", "E:1",
        "P:1", "SHAKE:1", "V:1", "RES:1", "ECHO:1", "ANNA:1", "HIDEALL:",
        "DON2:", "DON1:", "CRASH:", "SHOWF:1", "CHANNEL:1", "CHANGE:1",
        "SOUND:1", "FRAME:1", "CHAT:1", "SILENCE:", "CREDITSFADE:",
        "BOOM:", "RUM:", "BANG:", "STELLA:1"
    };
    for (const auto command : commands) {
        const std::string intermediate = std::string("[") + command + u8"]話者：合成テスト。";
        const std::string name = std::string("skip intermediate command ") + command;
        check(filter(intermediate).empty(), name.c_str());
    }
    const std::vector<std::string> stages = {
        u8"[XS:actor,talk][C:41]話者：[C:C]合成テスト。[STOPLIP:]",
        u8"[XS:actor,talk][C:41]話者：[C:C]合成テスト。[STOPLIP:]",
        u8"[C:41]話者：[C:C]合成テスト。[STOPLIP:]",
        u8"話者：[C:C]合成テスト。[STOPLIP:]",
        u8"話者：合成テスト。[STOPLIP:]",
        u8"話者：合成テスト。"
    };
    std::vector<std::string> output;
    for (const auto& stage : stages) {
        auto text = filter(stage);
        if (!text.empty()) output.push_back(text);
    }
    check(output == std::vector<std::string>{u8"話者：合成テスト。"},
          "script processing stages produce exactly one clean dialogue");
    check(filter(u8"話者：[メモ]を見て。[HP:100]はそのまま。") ==
          u8"話者：[メモ]を見て。[HP:100]はそのまま。",
          "ordinary brackets and unknown command-like literals are preserved");
    check(filter(u8"話者：[C:41") == u8"話者：[C:41",
          "unclosed brackets are preserved");
    check(filter("broken [C:41 [note]") == "broken [C:41 [note]",
          "an unclosed command cannot borrow a later bracket's closing delimiter");
    for (const int count : {1024, 4096, 16384}) {
        std::string malformed;
        for (int i = 0; i < count; ++i) malformed += "[C:";
        try {
            check(filter(malformed) == malformed, "long unclosed commands are safe and preserved");
        } catch (const std::regex_error&) {
            check(false, "long unclosed commands are safe and preserved");
        }
    }
    try {
        check(filter("[XS:" + std::string(6000, 'a') + "]").empty(),
              "a long complete command is skipped safely");
    } catch (const std::regex_error&) {
        check(false, "a long complete command is skipped safely");
    }
    check(filter(u8"話者：ねえねえ、そうそう。") == u8"話者：ねえねえ、そうそう。",
          "repetition inside real dialogue is preserved");
    check(filter(u8"話者：同じ台詞。") == u8"話者：同じ台詞。" &&
          filter(u8"話者：同じ台詞。") == u8"話者：同じ台詞。",
          "a later identical utterance is not permanently suppressed");
    check(filter("line#one#two") == "lineonetwo", "existing hash filtering is retained");
    check(filter(u8"話者：𠮷野家。") == u8"話者：𠮷野家。", "four-byte UTF-8 is preserved");
    check(filter("").empty(), "empty input is safe");
    pattern_found = false;
    check(!InsertGameMakerHook() && installs == 1, "no hook without a matching engine pattern");
    std::printf("%d passed, %d failed\n", passed, failed);
    return failed ? 1 : 0;
}
'''
source = "\n".join([
    prefix,
    '#include "' + (root / "include/const.h").as_posix() + '"',
    text_buffer, character_filter, seams,
    '#include "' + (root / "LunaHook/engine32/GameMaker.cpp").as_posix() + '"',
    tests,
])
with tempfile.TemporaryDirectory(prefix="gamemaker-test-") as folder:
    cpp = Path(folder) / "gamemaker_test.cpp"
    exe = Path(folder) / "gamemaker_test.exe"
    cpp.write_text(source, encoding="utf-8")
    subprocess.run(["cl", "/nologo", "/std:c++17", "/utf-8", "/EHsc",
                    str(cpp), "/Fe:" + str(exe)], cwd=folder, check=True)
    sys.exit(subprocess.run([str(exe)]).returncode)
