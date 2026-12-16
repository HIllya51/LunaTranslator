#include "PCSX2_1.h"

namespace
{
    void FSLPM66136(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "#cr0");
        s = re::sub(s, R"((\\n)+)", " ");
        s = re::sub(s, R"(\\d$|^\@[a-z]+|#.*?#|\$)");
        s = re::sub(s, R"(@w|\\c)");
        buffer->from(s);
    }
    void SLPM66726(TextBuffer *buffer, HookParam *)
    {
        static lru_cache<std::wstring> cache(5);
        static std::wstring last;
        auto s = buffer->strAW();
        if (cache.touch(s))
            return buffer->clear();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        s = re::sub(s, LR"(<(.*?)>\[(.*?)\])", L"$1");
        strReplace(s, L"\n");
        buffer->fromWA(s);
    }
    void SLPM66491(TextBuffer *buffer, HookParam *)
    {
        auto s = buffer->strAW();
        strReplace(s, L"^");
        s = re::sub(s, L"<(.*?),(.*?)>", L"$1");
        buffer->fromWA(s);
    }
    void SLPM66919(TextBuffer *buffer, HookParam *)
    {
        auto s = buffer->strAW();
        strReplace(s, L"^");
        buffer->fromWA(s);
    }
    void SLPS25468(TextBuffer *buffer, HookParam *)
    {
        auto s = buffer->strAW();
        strReplace(s, L"#");
        buffer->fromWA(s);
    }
    void SLPM66958(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, L"#[a-zA-Z0-9]+");
        buffer->fromWA(s);
    }
    void SLPM65589(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size <= 1)
            return buffer->clear();
        SLPM66958(buffer, hp);
    }
    void SLPM66408(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "%n");
        s = re::sub(s, "%w\\d+");
        buffer->from(s);
    }
    void SLPM66357(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = s.substr(0, s.find("\n\n"));
        if (startWith(s, "<") || startWith(s, ";"))
        {
            if (startWith(s, "<WINDOW NAME"))
                return buffer->from(re::sub(s.substr(0, s.find("\n") - 1), "<WINDOW NAME=\"(.*?)\".*", "$1"));
            return buffer->clear();
        }
        buffer->from(strReplace(strReplace(s, "<KEYWAIT>"), "\n"));
    }
    void SLPM55016(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (startWith(s, "<"))
        {
            if (startWith(s, "<WINDOW NAME"))
                return buffer->from(re::sub(s.substr(0, s.find("\n") - 1), "<WINDOW NAME=\"(.*?)\".*", "\x81\x79$1\x81\x7a"));
            else if (startWith(s, "<SELECT TEXT"))
            {
                std::string collect;
                for (auto &&ss : strSplit(s, "\n"))
                {
                    if (startWith(ss, "<SELECT TEXT"))
                    {
                        if (collect.size())
                            collect += '\n';
                        collect += re::sub(ss, "<SELECT TEXT=\"(.*?)\".*", "$1");
                    }
                }
                return buffer->from(collect);
            }
            else
                return buffer->clear();
        }
        if (!IsShiftjisWord(*(WORD *)s.data()))
            return buffer->clear();
        buffer->from(s.substr(0, 2));
    }
    void SLPM55047(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, "#v\\w+#");
        strReplace(s, "#r\x81\x40");
        strReplace(s, "#r");
        buffer->from(s);
    }
    void SLPM65370(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"((\x81\x40)*\n(\x81\x40)*)");
        s = re::sub(s, R"(^(\x81\x40)*)");
        buffer->from(s);
    }
    void FSLPM65914(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L"①ｎ");
        if (startWith(s, L"Ｖ＿") || std::all_of(s.begin(), s.end(), [](wchar_t c)
                                                 { return (c == L'±') || (c == L'-') || (c == L'\\') || (c == L'．') || (c == L'，') || (c == L'－') || (c == L'　') || (c == L' ') || ((c >= L'０') && (c <= L'９')) || ((c >= L'0') && (c <= L'9')); }))
            return buffer->clear();
        s = re::sub(s, LR"(^([±\s]+[０-９０-９，．\-]+|[０-９0-9，．\-]+)$)");
        buffer->fromWA(s);
    }
    void SLPM55227(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, LR"(@(.*?)@)", L"$1");
        strReplace(s, L"%n");
        buffer->fromWA(s);
    }
    void ULJM06040_1(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("%K"));
        StringFilter(buffer, TEXTANDLEN("%P"));
        // StringFilterBetween(buffer, "\x81k", 2, "\x81l", 2);//〔ちなつ？〕〔直樹☆〕，人名，但可能不全，甚至包含剧透。想了一下还是留下吧
        StringFilter(buffer, TEXTANDLEN("\x81\x99")); // ☆

        StringReplacer(buffer, TEXTANDLEN("\x84\xa5"), TEXTANDLEN("\x81\x5b"));
        StringReplacer(buffer, TEXTANDLEN("\x84\xa7"), TEXTANDLEN("\x81\x5b"));
        auto s = buffer->strA();
        s = re::sub(s, R"(\{(.*?)\}\[(.*?)\])", "$1");
        buffer->from(s);
    }
    void FSLPM66045(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(%\w+\d*\w*)", " ");
        s = re::sub(s, R"(%N+)");
        s = re::sub(s, R"(%K)");
        buffer->from(s);
    }
    void FSLPM66302(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = strSplit(s, L");")[0];
        s = re::sub(s, LR"((\\n)+)", L" ");
        s = re::sub(s, LR"(\\d$|^\@[a-z]+|#.*?#|\$)");
        s = re::sub(s, LR"(@w|\\c)");
        strReplace(s, L"＊Ａ", L"岡崎");
        strReplace(s, L"＊Ｂ", L"朋也");
        buffer->fromWA(s);
    }
    void FSLPS25677(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, LR"(^\[.*$)");
        s = re::sub(s, LR"(\_0C|\_1_5C|\_1C)");
        s = re::sub(s, LR"(^([a-zA-Z]+)|([a-zA-Z]+)$)");
        buffer->fromWA(s);
    }
    void SLPM66272(TextBuffer *buffer, HookParam *hp)
    {
        auto ss = buffer->strA();
        auto s = buffer->strAW();
        if (WideStringToString(s, 932) != ss)
            return buffer->clear();
        strReplace(s, L"#");
        strReplace(s, L"ﾞ");
        strReplace(s, L"!");
        buffer->fromWA(s);
        if (buffer->strAW().size() <= 4)
            buffer->clear();
    }
    void SLPM66499(TextBuffer *buffer, HookParam *hp)
    {
        static int idx = 0;
        if (buffer->size != 2)
        {
            return buffer->clear();
        }
        auto w = *(WORD *)buffer->data;
        if (!(IsShiftjisWord(w)))
        {
            return buffer->clear();
        }
        if (idx++ % 3)
            return buffer->clear();
        StringFilter(buffer, TEXTANDLEN("\x81\x40"));
    }
    void SLPM66239(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\r');
    }
    void SLPS25612(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, L'\r');
        CharFilter(buffer, L'\n');
    }
    void SLPS25395(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(\\n(\x81\x40)*)");
        buffer->from(s);
    }
    void SLPS25887(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(\n(\x81\x40)*)");
        buffer->from(s);
    }
    void SLPS25228(TextBuffer *buffer, HookParam *hp)
    {
        if ((WORD)PCSX2_REG(t0) != 1)
            return buffer->clear();
        SLPS25887(buffer, hp);
    }
    void SLPM66543(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "\\n\n");
        auto __ = strSplit(s, "\n");
        s = __[0];
        strReplace(s, "\\b");
        s = re::sub(s, R"(\\c\(.*?\))");
        s = re::sub(s, R"(\\v\(.*?\))");
        if (all_ascii(s.substr(0, 4)))
            return buffer->clear();
        buffer->from(s);
    }
    void SLPS25483(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("@y"));
        StringFilter(buffer, TEXTANDLEN("@w"));
    }
    void SLPM66861(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("||"));
    }
    void SLPM65964(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("||"));
        auto s = buffer->strA();
        if (endWith(s, "\xab"))
        {
            s = s.substr(0, s.size() - 1);
        }
        strReplace(s, "\x81\x40");
        buffer->from(s);
    }
    void SLPS25604(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("CR"));
    }
    void SLPM55170(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, LR"(\{(.*?)\}\[(.*?)\])", L"$1");
        s = re::sub(s, L"%CG(.*?)%CE");
        s = re::sub(s, L"%[A-Z]+[0-9]*");
        buffer->fromWA(s);
        StringFilter(buffer, TEXTANDLEN("\x81\xe8"));
        StringReplacer(buffer, TEXTANDLEN("\x84\xa5\x84\xa7"), TEXTANDLEN("\x81\x5c\x81\x5c"));
        StringReplacer(buffer, TEXTANDLEN("\x81\xe1\x81\x5c\x81\x5c\x81\xe2"), TEXTANDLEN("\x81\x5c\x81\x5c\x81\x5c\x81\x5c"));
    }
    void SLPM66245(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        static std::wstring last;
        if (last == s)
            return buffer->clear();
        last = s;
        buffer->fromWA(strReplace(s, L"/"));
    }
    void FSLPM65971(TextBuffer *buffer, HookParam *hp)
    {
        static lru_cache<std::string> cache(4);
        auto s = buffer->strA();
        if (cache.touch(s))
            return buffer->clear();
        if (startWith(s, "\x81\x40"))
            s = s.substr(2);
        buffer->from(strReplace(s, "\r"));
    }
    void SLPM65943(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
        s = re::sub(s, "\x02(.*?)\x03(.*?)\x04", "$2");
        s = re::sub(s, "\x01");
        s = re::sub(s, "\xff");
        buffer->from(s);
    }
    void SLPS25689(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        strReplace(s, "@w0");
        s = re::sub(s, "@v\\d+");
        if (last == s)
            return buffer->clear();
        last = s;
        s = re::sub(s, "[\r\n]+(\x81\x40)*");
        buffer->from(s);
    }
    void SLPM55159(TextBuffer *buffer, HookParam *hp)
    {
        SLPM55170(buffer, hp);
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
    }
    void SLPS25870(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("\n\x81\x40"));
        CharFilter(buffer, '\n');
    }
    void SLPM66935(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("\n\x81\x40"));
    }
    void SLPM65937(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
            last = s;
            return;
        }
        last = s;
        std::string name = (char *)emu_addr(0x601C54);
        if (name.size() && name != "\x81\x40")
            name = "\x81\x79" + name + "\x81\x7a";
        else
            name = "";
        buffer->from(name + buffer->strA());
    }
    void SLPM66112(TextBuffer *buffer, HookParam *hp)
    {
        std::string name = (char *)emu_addr(0x330D92);
        if (name.size())
            name = "\x81\x79" + name + "\x81\x7a";
        buffer->from(name + buffer->strA());
        SLPM66935(buffer, hp);
    }
    void SLPM62343(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        StringFilter(buffer, TEXTANDLEN("/K"));
        StringFilter(buffer, TEXTANDLEN("/L"));
        StringFilter(buffer, TEXTANDLEN("\x81\x40"));
    }
    void SLPS25766(TextBuffer *buffer, HookParam *hp)
    {
        SLPM62343(buffer, hp);
        static std::string last;
        auto s = buffer->strA();
        if (last == s)
            return buffer->clear();
        last = s;
    }
    void SLPL25871(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size <= 4)
            return buffer->clear();
        CharFilter(buffer, '\n');
        StringFilter(buffer, TEXTANDLEN("\x81\x40"));
    }
    void FSLPS25547(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        FSLPS25677(buffer, hp);
    }
    void SLPS25809(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("/K"));
        StringFilter(buffer, TEXTANDLEN("\n\x81\x40"));
        CharFilter(buffer, '\n');
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
    }
    template <int i>
    void SLPS25897(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        auto s = buffer->strA();
        static std::string last;
        if (startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
        }
        last = s;
    }
    void SLPM66997(TextBuffer *buffer, HookParam *hp)
    {
        SLPS25897<4>(buffer, hp);
        auto s = buffer->strAW();
        s = re::sub(s, L"\\[(.*?)\\]");
        buffer->fromWA(s);
    }
    void SLPM66858(TextBuffer *buffer, HookParam *hp)
    {
        if (strcmp(hp->name, "SLPM-66858") == 0)
        {
            auto s = buffer->strAW();
            s = re::sub(s, L"\\[(.*?)\\]");
            s = re::sub(s, L"\n(\u3000)+");
            buffer->fromWA(s);
        }
        else if (strcmp(hp->name, "SLPS-25830") == 0)
        {
        }
        SLPS25897<6>(buffer, hp);
    }
    void SLPS25276(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        strReplace(s, "\\k");
        strReplace(s, "\\P");
        auto __ = [](std::string ss)
        {
            if (startWith(ss, " "))
                ss = ss.substr(1);
            if (endWith(ss, "\n"))
                ss = ss.substr(0, ss.size() - 1);
            return ss;
        };
        if (startWith(s, last))
        {
            buffer->from(__(s.substr(last.size())));
        }
        else
        {
            buffer->from(__(s));
        }
        last = s;
    }
    void SLPS25662(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        auto s = buffer->strA();
        static std::string last;
        if (last.size() && startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
        }
        else
        {
            std::string name = (char *)emu_addr(0x1869C60);
            if (name.size())
                name = "\x81\x79" + name + "\x81\x7a";
            buffer->from(name + buffer->strA());
        }
        last = s;
    }
    void FSLPM66127(TextBuffer *buffer, HookParam *hp)
    {
        StringReplacer(buffer, TEXTANDLEN("\x81\x91"), TEXTANDLEN("!!")); //"――"
        StringReplacer(buffer, TEXTANDLEN("\x81\x90"), TEXTANDLEN("!?")); //"――"
    }
    void SLPM65957(TextBuffer *buffer, HookParam *hp)
    {
        FSLPM66127(buffer, hp);
        auto s = buffer->strA();
        s = re::sub(s, "k\x01(.*?)k", "$1"); // 颜色
        buffer->from(s);
    }
    void SLPM55138F(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
        {
            last = s;
            buffer->clear();
            return;
        }
        last = s;
        if (startWith(s, "\xaa\x1b"))
            return buffer->clear();
        if (s[0] == '\xaa')
            s = s.substr(1);
        buffer->from(strReplace(s, "\n"));
    }
    void SLPS25801(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        auto s = buffer->strA();
        static std::string last;
        if (last.size() && startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
        }
        else
        {
            std::string name = (char *)emu_addr(0x342B0F);
            if (name.size())
                name = u8"【" + name + u8"】";
            buffer->from(name + buffer->strA());
        }
        last = s;
    }
    void FSLPM66332(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\x01');
        SLPS25897<3>(buffer, hp);
    }
    void SLPS25897_1(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\n');
        auto s = buffer->strA();
        static std::string last;
        if (last.size() && startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
        }
        else
        {
            std::string name = (char *)emu_addr(0x1869C60);
            if (name.size())
                name = "\x81\x79" + name + "\x81\x7a";
            buffer->from(name + buffer->strA());
        }
        last = s;
    }
    void SLPM55240(TextBuffer *buffer, HookParam *hp)
    {
        StringReplacer(buffer, TEXTANDLEN("%x02\x81\x5c%x01"), TEXTANDLEN("\x81\x5c\x81\x5c")); //"――"
    }
    void FSLPM55195(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("%n\x81\x40"));
        StringFilter(buffer, TEXTANDLEN("%n"));
    }
    void SLPM55079(TextBuffer *buffer, HookParam *hp)
    {
        FSLPM55195(buffer, hp);
        auto s = buffer->strAW();
        s = re::sub(s, L"@(.*?)@", L"$1");
        buffer->fromWA(s);
    }
    void SLPS25749(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(%h\(\d+\))");
        buffer->from(s);
    }
    void SLPS25719(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        strReplace(s, "\\@");
        strReplace(s, "\\n");
        s = re::sub(s, "\\f\\d+");
        if (last == s)
            return buffer->clear();
        last = s;
        buffer->from(s);
    }
    void SLPM66620(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (endWith(s, "p"))
            buffer->from(s.substr(0, s.size() - 1));
    }
    void SLPM66398(TextBuffer *buffer, HookParam *hp)
    {
        SLPM66620(buffer, hp);
        auto s = buffer->strAW();
        strReplace(s, L".");
        strReplace(s, L"r");
        s = re::sub(s, L"v\\d+");
        buffer->fromWA(s);
    }
    void SLPM55154(TextBuffer *buffer, HookParam *hp)
    {
        static lru_cache<std::string> cache(4);
        static std::string last;
        static std::string last2;
        auto s = buffer->strA();
        strReplace(s, "\n");
        strReplace(s, "\r");
        if (startWith(s, "cdrom0"))
            return buffer->clear();
        if (endWith(last, s))
        {
            return buffer->clear();
        }
        if (s.size())
        {
            last = s;
            if (cache.touch(s))
            {
                return buffer->clear();
            }
            if (last2 == s)
            {
                return buffer->clear();
            }
            last2 = s;
        }
    }
    void SLPM55185(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("%n"));
        static std::string last;
        auto s = buffer->strA();
        if (last == s)
            return buffer->clear();
        last = s;
    }
    void SLPM65535(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("#cr0\x81\x40"));
        StringFilter(buffer, TEXTANDLEN("#cr0"));
    }
    void SLPM65634(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("#cr0"));
    }
    void FSLPM66293(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("#cr0"));
        CharFilter(buffer, '\n');
        std::string name = (char *)emu_addr(0x712260);
        buffer->from(name + buffer->strA());
    }
    void FSLPM65997(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (s == u8"　")
            return buffer->clear();
        s = re::sub(s, R"(#Ruby\[(.*?),(.*?)\])", "$1");
        if (hp->type & CODEC_UTF8)
            s = re::sub(s, u8R"((　)*#n(　)*)");
        else
            s = re::sub(s, R"((\x81\x40)*#n(\x81\x40)*)");
        s = re::sub(s, R"(#[A-Za-z]+\[[\d\-,\.]*\])");
        buffer->from(s);
    }
    void FSLPM65997X(TextBuffer *buffer, HookParam *hp)
    {
        StringCharReplacer(buffer, TEXTANDLEN("#n\x81\x40#n"), '\n');
        FSLPM65997(buffer, hp);
    }
    void FSLPM55216(TextBuffer *buffer, HookParam *hp)
    {
        if ((WORD)PCSX2_REG(a2) != 0)
            return buffer->clear();
        FSLPM65997X(buffer, hp);
        all_ascii_Filter(buffer, hp);
    }
    void FSLPM66687(TextBuffer *buffer, HookParam *hp)
    {
        if ((WORD)PCSX2_REG(t2) != 0)
            return buffer->clear();
        FSLPM65997X(buffer, hp);
        all_ascii_Filter(buffer, hp);
    }
    void SLPM66437(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L"d");
        buffer->fromWA(s);
    }
    void SLPM66905(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(\x81\x6f(.*?)\x81\x5e(.*?)\x81\x70)", "$2");
        strReplace(s, "\n");
        strReplace(s, "\x81\x40");
        buffer->from(s);
    }
    void SLPM66150(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (startWith(s, last))
        {
            buffer->from(strReplace(s.substr(last.size()), "\x01"));
            last = s;
            return;
        }
        last = s;
        buffer->from(strReplace(s, "\x01"));
    }
    void SLPM66882(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        switch ((*(uintptr_t *)PCSX2_REG(a0)) & 0xffffff)
        {
        case 0x47b480:
            buffer->from("\x81\x79" + s + "\x81\x7a");
            break;
        case 0x7b2b00:
        {
            static std::string last;
            if (startWith(s, last))
            {
                buffer->from(strReplace(strReplace(s.substr(last.size()), "\x81\x40"), "\n"));
            }
            else
            {
                buffer->from(strReplace(strReplace(s, "\x81\x40"), "\n"));
            }
            last = s;
        }
        break;
        default:
            buffer->from(s + "\n");
        }
    }
    void SLPM66390(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
        {
            buffer->clear();
        }
        else
        {
            buffer->from(re::sub(s, "[\r\n]+(\x81\x40)*"));
        }
        last = s;
    }
    void SLPS25193(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
        {
            buffer->clear();
        }
        else
        {
            buffer->from(re::sub(s, R"(\\[a-zA-Z0-9]+)"));
        }
        last = s;
    }
    void SLPM66225(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
        {
            buffer->clear();
        }
        last = s;
        SLPM66905(buffer, hp);
    }
    void SLPS25414(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        auto len = *(int *)emu_addr(0x20AB10);
        if (!len)
            return;
        auto strx = std::string((char *)emu_addr(0x20AB14), len);
        std::string str;
        for (auto i = 0; i < strx.size(); i++)
        {
            if (strx[i])
            {
                str += strx[i];
            }
            else
            {
                while (i % 4 != 3)
                    i++;
            }
        }
        auto parse = [](std::string str2)
        {
            strReplace(str2, "\\k\\n");
            str2 = re::sub(str2, R"(\\p\d{4})");
            return str2;
        };
        if (startWith(str, last))
        {
            buffer->from(parse(str.substr(last.size())));
        }
        else
        {
            buffer->from(parse(str));
        }
        last = str;
    }
    void SLPS25379(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        static std::string lasts[2];
        std::string collect;
        auto addrs = {0xFA7436, 0xFA7480};
        for (auto str : addrs)
            collect += (char *)emu_addr(str);
        if (last == collect)
            return;
        last = collect;
        int i = -1;
        collect = "";
        for (auto str : addrs)
        {
            i++;
            std::string x = (char *)emu_addr(str);
            if (i && (lasts[i] == x))
                break;
            lasts[i] = x;
            collect += x;
        }
        static std::string last1;
        if (last1.size() && startWith(collect, last1))
        {
            buffer->from(collect.substr(last1.size()));
        }
        else
        {
            buffer->from((char *)emu_addr(0xFA73EC) + collect);
        }
        last1 = collect;
    }
    void SLPM66127X(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto str = (char *)((hp1->offset == PCSX2_REG_OFFSET(a1)) ? PCSX2_REG(a1) : PCSX2_REG(a0));
        std::string collect;
        while (*str)
        {
            std::string __ = str;
            str += __.size() + 1;
            if (startWith(__, "\x81\x40"))
            {
                __ = __.substr(2);
            }
            collect += __;
        }
        buffer->from(strReplace(collect, "\n"));
    }
    template <int a, int b, int c>
    void SLPM66344(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto addrs = {a, b, c};
        std::string collect;
        for (auto str : addrs)
        {
            std::string __ = (char *)emu_addr(str);
            if (startWith(__, "\x81\x40"))
            {
                __ = __.substr(2);
            }
            collect += __;
        }
        buffer->from(collect);
    }
    void SLPM66817(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        static std::string lasts[3];
        std::string collect;
        auto addrs = {0xB9DDE4, 0xB9DE64, 0xB9DEE4};
        for (auto str : addrs)
            collect += (char *)emu_addr(str);
        if (last == collect)
            return;
        last = collect;
        int i = -1;
        collect = "";
        for (auto str : addrs)
        {
            i++;
            std::string x = (char *)emu_addr(str);
            if (i && (lasts[i] == x))
                break;
            lasts[i] = x;
            collect += x;
        }
        static std::string last1;
        if (last1.size() && startWith(collect, last1))
        {
            buffer->from(collect.substr(last1.size()));
        }
        else
        {
            buffer->from(std::string("\x81\x79") + (char *)emu_addr(0xB9DDC4) + "\x81\x7a" + collect);
        }
        last1 = collect;
    }
    void SLPS25220(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        static std::string lasts[3];
        std::string collect;
        auto addrs = {0x312FDC, 0x31230E, 0x312340};
        for (auto str : addrs)
            collect += (char *)emu_addr(str);
        if (last == collect)
            return;
        last = collect;
        int i = -1;
        collect = "";
        for (auto str : addrs)
        {
            i++;
            std::string x = (char *)emu_addr(str);
            if (i && (lasts[i] == x))
                break;
            lasts[i] = x;
            collect += x;
        }
        static std::string last1;
        auto parse = [](std::string str2)
        {
            return strReplace(str2, "\x99\xa2", "\x81\x45");
        };
        if (startWith(collect, last1))
        {
            buffer->from(parse(collect.substr(last1.size())));
        }
        else
        {
            buffer->from(parse(collect));
        }
        last1 = collect;
    }
    void SLPM66892(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        std::string s = (char *)PCSX2_REG(t0) + 0x15010;
        s += (char *)PCSX2_REG(t0);
        strReplace(s, "%n");
        buffer->from(s);
    }
    void SLPM65971(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        if ((WORD)PCSX2_REG(v1) != 1)
            return;
        buffer->from((char *)PCSX2_REG(s0));
    }
    void SLPM65710(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        if ((WORD)PCSX2_REG(s4) != 0x2f3c)
            return;
        buffer->from((char *)PCSX2_REG(a0));
    }
    void SLPM66892_1(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto s = (char *)PCSX2_REG(t0);
        while (*s)
            s -= 1;
        s += 1;
        buffer->from(s);
    }
    void SLPS25150(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        static std::string lasts[4];
        std::string collect;
        auto addrs = {0x461F38, 0x462000, 0x4620CA, 0x462192};
        for (auto str : addrs)
            collect += (char *)emu_addr(str);
        if (last == collect)
            return;
        last = collect;
        int i = -1;
        collect = "";
        for (auto str : addrs)
        {
            i++;
            std::string x = (char *)emu_addr(str);
            if (i && (lasts[i] == x))
                break;
            lasts[i] = x;
            collect += x;
        }
        static std::string last1;
        if (startWith(collect, last1))
        {
            buffer->from(collect.substr(last1.size()));
        }
        else
        {
            buffer->from(collect);
        }
        last1 = collect;
    }
    template <int a, int b, int c, int d>
    void SLPS20394(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static std::string last;
        static std::string lasts[4];
        std::string collect;
        auto addrs = {a, b, c, d};
        for (auto str : addrs)
            collect += (char *)emu_addr(str);
        if (last == collect)
            return;
        last = collect;
        int i = -1;
        collect = "";
        for (auto str : addrs)
        {
            i++;
            std::string x = (char *)emu_addr(str);
            if ((x[0] == 'y') || (x[0] == 'u'))
            {
                x = '\x81' + x;
            }
            if (i && (lasts[i] == x))
                break;
            lasts[i] = x;
            if (endWith(x, "\r"))
                x = x.substr(0, x.size() - 1);
            collect += x;
        }
        strReplace(collect, "\x99\xea", "\x98\xa3");
        strReplace(collect, "\x81\x40");
        buffer->from(collect);
    }
    void SLPM66458(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("\\n"));
        CharFilter(buffer, '\n');
        CharFilter(buffer, '\x01');
    }
    void SLPS25679(TextBuffer *buffer, HookParam *hp)
    {
        StringReplacer(buffer, TEXTANDLEN("\x87\x4e"), TEXTANDLEN("\x81\x60"));
        StringReplacer(buffer, TEXTANDLEN("\x87\x4f"), TEXTANDLEN("\x81\x60"));
        StringReplacer(buffer, TEXTANDLEN("\x87\x50"), TEXTANDLEN("\x81\x60"));
        StringReplacer(buffer, TEXTANDLEN("\x87\x51"), TEXTANDLEN("\x81\x60"));
        StringReplacer(buffer, TEXTANDLEN("\x87\x52"), TEXTANDLEN("\x81\x60"));
        StringReplacer(buffer, TEXTANDLEN("\x87\x5b"), TEXTANDLEN("\x81\x5b"));

        auto s = buffer->strAW();
        s = re::sub(s, LR"(\[(.*?)\*(.*?)\])", L"$1");
        buffer->fromWA(s);
    }
    void SLPM65684(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L".");
        strReplace(s, L"T0");
        buffer->fromWA(s);
    }
    void SLPM66247(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "\x81\x40");
        strReplace(s, "\n");
        std::string name = (char *)emu_addr(0x19EB073);
        if (name.size())
        {
            strReplace(name, "#r");
            s = name + s;
        }

        buffer->from(s);
    }
    void SLPM65607(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        const int val = PCSX2_REG(v1);
        if (val != 0x80000000)
            return;
        buffer->from((char *)PCSX2_REG(t0));
    }
    void SLPS25081(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        const uintptr_t val = PCSX2_REG(a0);
        const uintptr_t val2 = val & 0xFFFF;
        buffer->from_t(val2);
    }
    void SLPM55006(TextBuffer *buffer, HookParam *hp)
    {
        auto __ = buffer->strA();
        if (__.size() % 2)
            return buffer->clear();
        for (int i = 0; i < __.size() / 2; i++)
        {
            if (!IsShiftjisWord(*(WORD *)(__.data() + 2 * i)))
                return buffer->clear();
        }
        static std::string last;
        if (last == __)
            return buffer->clear();
        last = __;
    }
    void SLPM66470(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, "\n(\x81\x40)*");
        buffer->from(s);
        SLPM55006(buffer, hp);
        s = buffer->strA();
        static std::set<std::string> last;
        if (last.find(s) != last.end())
            return buffer->clear();
        last.emplace(s);
    }
    void SLPM65355(TextBuffer *buffer, HookParam *hp)
    {
        static std::string lastoutput;
        static std::string last;
        auto s = buffer->strA();
        if (last == s)
            return buffer->clear();
        if (last.empty())
            last = s;
        if (last.size() == s.size())
        {
            bool good = false;
            for (int i = last.size() - 1; i >= 0; i--)
            {
                if (s[i] != last[i])
                {
                    good = true;
                    buffer->from(s.substr(0, i + 1));
                    break;
                }
            }
            if (!good)
                buffer->clear();
        }
        last = s;
        auto sw = buffer->strAW();
        strReplace(sw, L"@");
        sw = re::sub(sw, L"#\\d+");
        buffer->fromWA(sw);
    }
    void SLPM66755(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "\xf0\x43");
        if (endWith(s, ","))
            s = s.substr(0, s.size() - 1);
        buffer->from(s);
    }
    void SLPM65887(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
        }
        last = s;
    }
    void SLPM66757(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        strReplace(s, "%n");
        s = re::sub(s, R"(%s\d{2})");
        buffer->from(s);
    }
    void SLPS25941(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (last == s)
        {
            return buffer->clear();
        }
        last = s;
        strReplace(s, "$n");
        strReplace(s, "$k");
        s = re::sub(s, R"(\$s\d+)");
        buffer->from(s);
    }
    void SLPS20353(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
        {
            return buffer->clear();
        }
        last = s;
        strReplace(s, "$t");
        strReplace(s, "$d");
        s = re::sub(s, "\x81\x69(.*?)\x81\x6a");
        strReplace(s, "\x81\x79\x81\x7a");
        buffer->from(s);
    }
    void SLPM66460(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
        {
            return buffer->clear();
        }
        last = s;
        s = re::sub(s, R"(@r\(\d,(.*?)\))");
        buffer->from(s);
    }
    void SLPS25668(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
        {
            return buffer->clear();
        }
        last = s;
        if (s.size() == 1)
            return buffer->clear();
        for (int i = 0; i < s.size() / 2; i++)
        {
            if (!IsShiftjisWord(*(WORD *)(s.data() + 2 * i)))
                return buffer->clear();
        }
    }
    void SLPM66605(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
        {
            return buffer->clear();
        }
        last = s;
        if (startWith(s, "*"))
            buffer->from(s.substr(1));
        NewLineCharFilterA(buffer, hp);
    }
    void SLPM62207(TextBuffer *buffer, HookParam *hp)
    {
        SLPM55006(buffer, hp);
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
    }
    void SLPM55098(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        StringFilter(buffer, TEXTANDLEN("cr"));
        StringFilter(buffer, TEXTANDLEN("\x81\x40"));
    }
    void SLPS25941_2(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        SLPS25941(buffer, hp);
        auto s1 = buffer->strA();
        s1 = re::sub(s1, R"(^\d+)");
        buffer->from(s1);
    }
    void SLPM66163(TextBuffer *buffer, HookParam *hp)
    {
        if ((BYTE)PCSX2_REG(at) != 0)
            return buffer->clear();
        static lru_cache<std::wstring> last(4);
        auto s = buffer->strAW();
        if (last.touch(s))
            return buffer->clear();
        buffer->fromWA(remapkatakana(re::sub(re::sub(s, LR"(\{(.*?)/.*?\})", L"$1"), L"<.*?>")));
    }
    void SLPM55184(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("\x81\xa1"));
    }
    void SLPM66734(TextBuffer *buffer, HookParam *hp)
    {
        auto w = *(WORD *)buffer->data;
        if (!(IsShiftjisWord(w)))
        {
            return buffer->clear();
        }
        buffer->size = strstr((char *)buffer->data, "O$") - (char *)buffer->data;
    }
    void SLPM65786(TextBuffer *buffer, HookParam *hp)
    {
        auto w = *(WORD *)buffer->data;
        if (w == 0x4081 || !(IsShiftjisWord(w)))
        {
            buffer->clear();
        }
    }
    void SLPM55156(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        strReplace(s, "\n");
        buffer->from(s);
    }
    void SLPM66918(TextBuffer *buffer, HookParam *hp)
    {
        SLPM55156(buffer, hp);
        auto s = buffer->strA();
        static lru_cache<std::string> last(5);
        if (last.touch(s))
            return buffer->clear();
    }
    void SLPM66743(TextBuffer *buffer, HookParam *hp)
    {
        SLPM66918(buffer, hp);
        StringReplacer(buffer, TEXTANDLEN("\x98\xe6"), TEXTANDLEN("\x9f\x54"));
    }
    void SLPM55052(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = s.substr(0, s.find("\\\r"));
        static std::string last;
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        s = re::sub(s, "<[A-Z].*?[\\dA-Z]>");
        strReplace(s, "\n");
        strReplace(s, "\r");
        buffer->from(s);
    }
    void SLPM66406(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        s = s.substr(1);
        if (!IsShiftjisWord(*(WORD *)s.data()))
        {
            last.clear();
            return buffer->clear();
        }
        buffer->from(s);
    }
    void SLPS25278(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(%[A-Z]+\d*)");
        s = re::sub(s, R"((\x81\x40)*\x87\x53)");
        buffer->from(s);
    }
    void SLPM55197(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        SLPM55170(buffer, hp);
    }
    void SLPM66791(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        buffer->from(re::sub(s, "%B\\d\\w"));
        SLPM55170(buffer, hp);
    }
    void SLPM55102(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L",");
        strReplace(s, L"^");
        strReplace(s, L"\ue09c", L"?");
        buffer->fromWA(s);
    }
    void SLPS25759(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        const uintptr_t val_v0 = PCSX2_REG(v0);
        const uintptr_t val_a0 = PCSX2_REG(a0);
        const uintptr_t p1 = val_v0 & 0x0FFFFFFF;
        uint8_t *storageptr = (uint8_t *)emu_addr(p1);
        if (storageptr == nullptr || !storageptr)
        {
            return;
        }
        const uint8_t b0 = *(storageptr - 1);
        const uint8_t b1 = (uint8_t)(val_a0 & 0x000000FF);

        const uintptr_t sjis = ((uintptr_t)b1 << 8) | b0;

        buffer->from_t(sjis);
    }
    void SLPS25051(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static bool send = false;
        static uint8_t store = 0x00;
        const uintptr_t val1 = PCSX2_REG(v0);
        const uintptr_t val2 = (val1 & 0x000000FF);
        const uint8_t byteval = (uint8_t)val2;

        if (byteval == 0x00)
        {
            return;
        }

        if (!send)
        {
            store = byteval;
        }
        else
        {
            uint8_t b0 = store;
            uint8_t b1 = byteval;

            // game uses ・ (81 45) at newlines and sentence ends
            // i'm replacing these with ASCII space ' ' (00 20)
            // probably should be fixed in a filter func instead, but whatever
            if (b0 == 0x81 && b1 == 0x45)
            {
                b0 = 0x00;
                b1 = 0x20;
            }

            const uintptr_t sjis = ((uintptr_t)b1 << 8) | b0;

            buffer->from_t(sjis);
            store = 0x00;
        }

        send = !send;
    }
    void SLPM55225(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        buffer->from_t(*(char *)PCSX2_REG(a0));
    }
    void SLPS25709(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        buffer->from_t(*(char *)PCSX2_REG(a1));
    }
    void SLPM66641(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto s = (char *)PCSX2_REG(a1);
        while (strstr(s, "\n") != s)
            s -= 1;
        s += 1;
        static std::string last;
        std::string ss = s;
        ss = ss.substr(0, ss.find("\n"));
        ss = re::sub(ss, "<WINDOW(.*?)>");
        if (ss.size() <= 1)
            return;
        if (last == ss)
            return;
        last = ss;
        buffer->from(ss);
    }
    void SLPM66441(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        std::string s = (char *)PCSX2_REG(a3);
        static std::unordered_map<uintptr_t, std::string> last;
        auto found = last.find(PCSX2_REG(a3));
        if (found != last.end() && found->second == s)
            return;
        if (!IsShiftjisWord(*(WORD *)s.data()))
            return;
        last[PCSX2_REG(a3)] = s;
        buffer->from(s);
    }
    void SLPM66285(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static char *last = nullptr;
        auto ptr = (char *)PCSX2_REG(a0);
        while (strstr(ptr, "\r\n\r\n") != ptr)
            ptr -= 1;
        ptr += 4;
        if (last == ptr)
            return;
        last = ptr;
        std::string s = ptr;
        if (startWith(s, "<") || startWith(s, "//") || startWith(s, "["))
            return;
        buffer->from(strReplace(re::sub(s.substr(0, s.find("\r\n\r\n")), "<v \\w+>"), "\r\n"));
    }
    void SLPM66329(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = s.substr(0, s.find("KEYWAIT"));
        std::string ss;
        for (auto _ : strSplit(s, "\n"))
        {
            if (all_ascii(_))
                continue;
            ss += _;
        }
        static std::string last;
        if (endWith(last, ss))
            return buffer->clear();
        last = ss;
        buffer->from(strReplace(ss, "\n"));
    }
    void SLPM25257(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->viewA();
        if (s.size() < 2)
        {
            return;
        }
        // prevent junk strings during game boot
        if (!IsShiftjisWord(*(WORD *)s.data()))
        {
            buffer->clear();
            return;
        }
    }
    void SLPS25617(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("\\c"));
    }
    void SLPM66331(TextBuffer *buffer, HookParam *hp)
    {
        SLPS25897<5>(buffer, hp);
        CharFilter(buffer, '\x01');
    }
    void SLPM66352(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, L"%[a-zA-Z0-9]+");
        strReplace(s, L"⑳", L"　");
        buffer->fromWA(s);
    }
    void SLPM66146(TextBuffer *buffer, HookParam *hp)
    {
        SLPM66352(buffer, hp);
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
    }
    void SLPM65552(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (s.find(L"<8") != s.npos)
            return buffer->clear();
        s = s.substr(0, s.find(L"fﾓ"));
        buffer->fromWA(strReplace(s, L"@"));
    }
    void SLPM66254(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (s == L"ﾕ" || s == L"ﾐ" || buffer->size == 1)
            return buffer->clear();
    }
    void SLPM66157(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size == 1)
            return buffer->clear();
    }
    void SLPM66052(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (s[2] == '"')
        {
            return buffer->fromWA(L"【" + re::search(s, L"\"(.*?)\"").value()[1].str() + L"】");
        }
        if (!startWith(s, L"ﾕ"))
            return buffer->clear();
        buffer->fromWA(s.substr(1));
    }
    void SLPS25540(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (buffer->data[0] <= 0x7f)
            return buffer->clear();
        static std::set<std::string> cache;
        if (cache.find(s) != cache.end())
            return buffer->clear();
        cache.insert(s);
        buffer->from(strReplace(strReplace(strReplace(s, "\x84\x71\x84\x72", "\x81\x5b\x81\x5b"), "\n"), "\n\x81\x40"));
    }
    void SLPM66026(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size <= 8)
            return buffer->clear();
        buffer->size -= 7;
        auto s = buffer->strAW();
        buffer->fromWA(strReplace(strReplace(s, L"@　"), L"@"));
    }
    void SLPS25804(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size > 1000)
            return buffer->clear();
        all_ascii_Filter(buffer, hp);
        StringFilter(buffer, TEXTANDLEN("@n"));
    }
    void SLPM65867(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (!startWith(s, "print"))
            return buffer->clear();
        s = re::sub(s, R"(@\[(.*?)@\])", "\x81\x79$1\x81\x7a");
        strReplace(s, "@n");
        strReplace(s, "@c");
        buffer->from(s.substr(6, s.size() - 7));
    }
    void SLPM65771(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        static lru_cache<std::string> cache(3);
        if (cache.touch(s))
            return buffer->clear();
        buffer->from(s.substr(2));
    }
    void SLPM65832(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        auto sw = buffer->strAW();
        std::wstring ss;
        for (auto c : sw)
        {
            if (c <= 0x7f)
                continue;
            ss += c;
        }
        buffer->fromWA(ss);
    }
    void SLPM65866(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (endWith(last, s))
            return buffer->clear();
        last = s;
        static std::set<std::string> cache;
        if (cache.find(s) != cache.end())
            return buffer->clear();
        cache.insert(s);
        auto sw = buffer->strAW();
        strReplace(sw, L"@");
        strReplace(sw, L"&");
        strReplace(sw, L"\n");
        strReplace(sw, L"　");
        strReplace(sw, L"\xff");
        buffer->fromWA(sw);
    }
    void SLPM65585(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto _ = *(WORD *)PCSX2_REG(a1);
        if (_ <= 0xff || _ == 0x815b)
            return;
        buffer->from_t(_);
        *split = PCSX2_REG(v0);
    }
    void SLPM65785(TextBuffer *buffer, HookParam *hp)
    {
        if (*(WORD *)buffer->data < 0x100)
            buffer->clear();
    }
    void SLPM62375(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        buffer->from((char *)PCSX2_REG(v1), 1);
    }
    void SLPS25409(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        WORD _ = PCSX2_REG(v0) | (PCSX2_REG(a0) << 8);
        buffer->from_t(_);
    }
    void SLPM65016(TextBuffer *buffer, HookParam *hp)
    {
        if ((WORD)PCSX2_REG(a0) > 3)
            return buffer->clear();

        static std::map<WORD, std::string> lasts;
        auto s = buffer->strA();
        auto &last = lasts[(WORD)PCSX2_REG(a0)];
        if (startWith(s, last))
        {
            buffer->from(s.substr(last.size()));
            last = s;
            return;
        }
        last = s;
    }
    void SLPM65762(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (endWith(s, L"p"))
            s = s.substr(0, s.size() - 1);
        strReplace(s, L"kn", L"\n");
        buffer->fromWA(s);
    }
    void SLPM65736(TextBuffer *buffer, HookParam *hp)
    {
        FSLPM65997(buffer, hp);
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
    }
    void SLPM55259(TextBuffer *buffer, HookParam *hp)
    {
        if ((*(DWORD *)PCSX2_REG(a1) != 0x5b) && (*(DWORD *)PCSX2_REG(a1) != 0xffff))
            return buffer->clear();
        FSLPM65997(buffer, hp);
    }
    void SLPM65717(TextBuffer *buffer, HookParam *hp)
    {
        static int idx = 0;
        if ((idx++) % 2 == 0)
            return buffer->clear();
        auto s = buffer->strAW();
        strReplace(s, L"s");
        strReplace(s, L"n");
        buffer->fromWA(s);
    }
    void SLPM65054(TextBuffer *buffer, HookParam *hp)
    {
        static char last = 0;
        auto s = buffer->strA();
        if (last)
        {
            s = last + s;
            last = 0;

            s = strReplace(s, "\x81\xa4");
            s = strReplace(s, "\x81\x8a");
            s = strReplace(s, "\x84\x8d", "\x81\x48");
            s = strReplace(s, "\x81\x80", "\x81\x40");
            s = strReplace(s, "\x84\x8c", "!!");
            return buffer->from(s);
        }
        if (IsDBCSLeadByteEx(932, (s[0])))
        {
            last = s[0];
            return buffer->clear();
        }
        else
        {
            last = 0;
            return buffer->clear();
        }
    }
    void SLPM66779(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (all_ascii(s))
            return buffer->clear();
        buffer->from(strReplace(s, "\n"));
    }
    void SLPM65641(TextBuffer *buffer, HookParam *hp)
    {
        static std::string last;
        auto s = buffer->strA();
        if (all_ascii(s.substr(0, 3)))
            return buffer->clear();
        if (s.size() == 3)
            return buffer->clear();
        if (last == s)
            return buffer->clear();
        last = s;
        StringFilter(buffer, TEXTANDLEN("\x81\xa1"));
    }
    void SLPM67009(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, L"<.*?>");
        s = re::sub(s, L"//　*");
        buffer->fromWA(s);
    }
    void SLPM65555(TextBuffer *buffer, HookParam *hp)
    {
        static lru_cache<std::string> last(4);
        auto s = buffer->strA();
        auto spls = strSplit(s, "\n");
        s.clear();
        for (auto &&_ : spls)
        {
            if (last.touch(_))
                continue;
            if (!s.empty())
                s += '\n';
            s += _;
        }
        buffer->from(s);
    }
    void SLPS25433(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, "%", 2);
    }
    void SLPM67003(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (s.size() == 1)
            return buffer->clear();
        if (all_ascii(s))
            return buffer->clear();
        if (s[0] == L'"')
            return buffer->clear();
        static std::wstring last;
        if (last == s)
            return buffer->clear();
        last = s;
        buffer->fromWA(strReplace(s, L"//"));
    }
    void SLPM62122(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
        buffer->from(strReplace(s, "CR"));
    }
    void SLPM65639(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (all_ascii(s))
            return buffer->clear();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
        StringFilter(buffer, TEXTANDLEN("\\n"));
    }
    void SLPM65448(TextBuffer *buffer, HookParam *hp)
    {
        static lru_cache<std::string> cache(4);
        auto s = buffer->strA();
        if (cache.touch(s))
            return buffer->clear();
        CharFilter(buffer, '\n');
    }
    void SLPM65764(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->size == 1)
            return buffer->clear();
    }
    void SLPM62509(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        std::string name = (char *)emu_addr(0x22BE80);
        if (name.size())
        {
            s = "\x81\x79" + name + "\x81\x7a" + s;
        }
        buffer->from(s);
    }
    void SLPM65671(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L"ｫ");
        strReplace(s, L"ｩ");
        buffer->fromWA(s);
    }
    void SLPS25392(TextBuffer *buffer, HookParam *hp)
    {
        static INT IDX;
        if (IDX++ % 2)
            return buffer->clear();
        StringReplacer(buffer, TEXTANDLEN("\xe9\x85"), TEXTANDLEN("\x81\x79"));
        StringReplacer(buffer, TEXTANDLEN("\xe9\x86"), TEXTANDLEN("\x81\x7a"));
    }
    void SLPS025221(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        if ((DWORD)PCSX2_REG(at) != 0x50210000)
            return;
        std::string s = (char *)PCSX2_REG(a1);
        if (all_ascii(s))
            return;
        static std::string last;
        if (s == last)
            return;
        last = s;
        buffer->from(strReplace(s, "\x81\x40") + "\n");
    }
    void SLPS25219(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        auto s = (char *)PCSX2_REG(a0);
        if ((WORD)PCSX2_REG(v1) == 0x91fc || (WORD)PCSX2_REG(v1) == 0x8f10)
            buffer->from(s);
    }
    void SLPM65559(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        static unsigned char last;
        unsigned char c = PCSX2_REG(a0);
        if (last)
        {
            WORD x = c << 8 | last;
            if (x != 0x4081)
                buffer->from_t(x);
            last = 0;
        }
        else
        {
            if (IsShiftjisLeadByte(c))
                last = c;
        }
    }
    void SLPM66847(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        buffer->from(re::sub(s, "\\$\\w"));
    }
    void SLPM65676(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (s == "\xff" || s == "\x03" || s == "\x01" || s == "&" || s == "@")
            return buffer->clear();
    }
    void SLPS25294(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (all_ascii(s))
            return buffer->clear();
        if (startWith(s, "["))
            return buffer->clear();
        NewLineCharFilterA(buffer, hp);
    }
    void SLPM65282(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        auto ss = strSplit(s, "#cr0");
        if (ss.size() > 1 && ss[0].size() < 10)
        {
            ss[0] = "\x81\x79" + ss[0] + "\x81\x7a";
        }
        s.clear();
        for (auto &&_ : ss)
        {
            s += _;
        }
        buffer->from(s);
    }
    void SLPS25248(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (all_ascii(s) || s == "\x81\x40")
            buffer->clear();
    }
    void SLPM65306(TextBuffer *buffer, HookParam *hp)
    {
        buffer->size -= 7;
        auto s = buffer->strAW();
        strReplace(s, L"@");
        buffer->fromWA(s);
    }
    void SLPS25245(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L"／");
        s = re::sub(s, LR"(%?[ A-Z]+\d+)");
        buffer->fromWA(s);
    }
    void SLPM65255(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = re::sub(s, LR"([・\u0001-\u007f\uf8f3])");
        buffer->fromWA(s);
    }
    void SLPM65275(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(\n(\x81\x40)*)");
        if ((s[0] == 'B' && s[s.size() - 1] == 'B') || (s[0] == 'W' && s[s.size() - 1] == 'W'))
        {
            s = s.substr(1, s.size() - 2);
        }
        buffer->from(s);
    }
    void SLPS25235(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        strReplace(s, L"@");
        buffer->fromWA(s);
    }
    void SLPM65400(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"([\n\r]+(\x81\x40)*)");
        s = re::sub(s, R"(\x81\x6f(.*?)\x81\x5e(.*?)\x81\x70)", "$2");
        buffer->from(s);
    }
    void SLPM65301(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(#cr0(\x81\x40)*)");
        buffer->from(s);
    }
    void SLPM65295(TextBuffer *buffer, HookParam *hp)
    {
        static bool last = false;
        if (IsShiftjisLeadByte(*(BYTE *)buffer->data))
        {
            last = true;
        }
        else
        {
            if (!last)
            {
                buffer->clear();
            }
            last = false;
        }
    }
    void SLPS25238(TextBuffer *buffer, HookParam *hp)
    {
        static int i = 0;
        i++;
        if (i % 2 == 1)
            return buffer->clear();
        auto s = buffer->strA();
        s = re::sub(s, R"(%[A-Z])");
        buffer->from(s);
    }
    void SLPM65154(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, R"(\\[a-z])");
        buffer->from(s);
    }
    void SLPS25256(TextBuffer *buffer, HookParam *hp)
    {
        static int i = 0;
        i++;
        if (i % 2 == 1)
            return buffer->clear();
        SLPM65154(buffer, hp);
    }
    void SLPS25223(TextBuffer *buffer, HookParam *hp)
    {
        StringFilter(buffer, TEXTANDLEN("$n"));
        auto s = buffer->strA();
        if (all_ascii(s))
            buffer->clear();
    }
    void SLPM65239(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        s = re::sub(s, "^(.*?)#cr0", "\x81\x79$1\x81\x7a");
        strReplace(s, "#cr0");
        strReplace(s, "\x81\x79\x81\x40\x81\x40\x81\x40\x81\x40\x81\x7a");
        buffer->from(s);
    }
    void SLPM65910(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->data[0] == '&')
            return buffer->clear();
        auto s = buffer->strAW();
        s = s.substr(0, s.rfind(L"fV"));
        s = re::sub(s, L"@　*");
        buffer->fromWA(s);
    }
    void SLPM66980(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->data[0] == '&')
            return buffer->clear();
        auto s = buffer->strAW();
        s = s.substr(0, s.rfind(L"E\""));
        s = re::sub(s, L"@　*");
        buffer->fromWA(s);
    }
    void SLPS25494(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->viewA();
        if (all_ascii(s))
            return buffer->clear();
        if (s == "\x95\xb6\x8e\x9a\x94\xc5")
            return buffer->clear();
        SLPS25395(buffer, hp);
    }
    void SLPS25444(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (all_ascii(s))
            return buffer->clear();
        static std::wstring last;
        if (last == s)
            return buffer->clear();
        last = s;
        strReplace(s, L"\\c\\n", L"\n");
        s = re::sub(s, L"@P@p *(.*?) *@0", L"【$1】");
        buffer->fromWA(s);
    }
    void SLPM55121(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        if (s == L"<" || s == L"\n" || s == L"\r")
            return buffer->clear();
    }
    void SLPM66214(TextBuffer *buffer, HookParam *hp)
    {
        if (buffer->data[0] != 0xd5)
            buffer->clear();
        else
            buffer->from(buffer->strA().substr(1));
    }
    void SLPM66845(TextBuffer *buffer, HookParam *hp)
    {
        CharFilter(buffer, '\\');
    }
    void SLPM668452(TextBuffer *buffer, HookParam *hp)
    {
        if (PCSX2_REG(a1) & 0xfffffff != 0)
            return buffer->clear();
        if (buffer->data[0] <= 127)
            return buffer->clear();
        auto s = buffer->strA();
        if (all_ascii(s))
            return buffer->clear();
        static std::string last;
        if (last == s)
            return buffer->clear();
        last = s;
        CharFilter(buffer, '\\');
    }
    void SLPM66856F(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strAW();
        s = remapkatakana(s);
        s = re::sub(s, LR"(([^！])r)", L"$1\n");                 // 换行
        s = re::sub(s, LR"(([^！])k)", L"$1");                   // 需要按键
        s = re::sub(s, LR"(([^！])b(.*?)\.<(.*?)>\.)", L"$1$3"); // 注音
        s = re::sub(s, LR"(！([\u0000-\u007F]))", L"$1");
        strReplace(s, L"\uf8f0"); // 行起始
        strReplace(s, L"w80.");
        buffer->fromWA(s);
    }
    void SLPM66737(TextBuffer *buffer, HookParam *hp)
    {
        auto s = buffer->strA();
        if (all_ascii(s))
            return buffer->clear();
        if ((WORD)PCSX2_REG(a2) != 0 && (WORD)PCSX2_REG(a2) != 0xec78)
            return buffer->clear();
        FSLPM65997(buffer, hp);
    }
    void SLPS25693(hook_context *_, HookParam *hp, TextBuffer *buffer, uintptr_t *role)
    {
        auto s = std::string((char *)PCSX2_REG(a1));
        if (s.size() <= 2)
            return;
        s = re::split(s, "[\r\n;]{3}")[0];
        if (!startWith(s, "WINDOW NAME"))
            return;
        static std::string last;
        if (endWith(last, s))
        {
            last = s;
            return;
        }
        last = s;
        s = re::sub(s, R"(WINDOW NAME=\"(.*?)\">)", "\x81\x79$1\x81\x7a");
        s = re::sub(s, R"(<.*?>)");
        s = re::sub(s, R"([\r\n])");
        buffer->from(s);
    }
    void SLPM62597(hook_context *_, HookParam *hp, TextBuffer *buffer, uintptr_t *role)
    {
        *role = (WORD)PCSX2_REG(v0);
        std::string s = (char *)PCSX2_REG(a2);
        s = re::sub(s, "^(\x81\x40)+");
        s = re::sub(s, "(\x81\x40)+$");
        s = re::sub(s, "[\r\n]");
        buffer->from(s);
    }
    inline std::string SLPM66351_READSTRING(const void *p, int addr)
    {
        auto ptr = static_cast<const uint8_t *>(p);
        const uint8_t *tab = (const uint8_t *)emu_addr(addr); // "\x83\x40\x83\x41\x83\x42\x83\x43\x83\x44\x83\x45\x83\x46\x83\x47\x83\x48\x83\x49";
        const int ng = 7140 / 2;
        std::string out;
        while (*ptr)
        {
            while (true)
            {
                const uint16_t v = static_cast<uint16_t>(ptr[0] | (ptr[1] << 8));
                if (v == 0 || v >= ng)
                    break;
                out.push_back(static_cast<char>(tab[2 * v]));
                out.push_back(static_cast<char>(tab[2 * v + 1]));
                ptr += 2;
            }
            out.push_back('\n');
            ptr += 2;
        }
        return out;
    }
    template <int addr>
    void SLPM66351(hook_context *_, HookParam *hp, TextBuffer *buffer, uintptr_t *role)
    {
        auto data = PCSX2_REG(a1);
        auto s = SLPM66351_READSTRING((void *)data, addr);
        s = re::sub(s, "\x81\x46\x81\x6b\x81\x93");
        s = re::sub(s, R"((\x81\x40)*\n(\x81\x40)*)");
        buffer->from(s);
    }
    std::wstring load_charset_with_common(LPCWSTR s)
    {
        return LoadResCharSet(L"PS2COMMON") + LoadResCharSet(s);
    }
    std::wstring fbstringread(const uint8_t *ptr, int which, bool space = false)
    {
        static const uint8_t HR_ADV[0x100] = {
            2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,  // 0x00-0x0f
            2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,  // 0x10-0x1f
            4, 2, 2, 4, 4, 4, 4, 4, 2, 2, 2, 2, 2, 2, 4, 4,  // 0x20-0x2f
            2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 6, 2,  // 0x30-0x3f
            1, 6, 2, 4, 2, 2, 2, 2, 2, 2, 6, 2, 2, 2, 12, 2, // 0x40-0x4f
            2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,  // 0x50-0x5f
            2, 2, 4, 4, 6, 6, 6, 4, 2, 2, 2, 2, 2, 2, 4, 4,  // 0x60-0x6f
            4, 4, 2, 4, 2, 2, 2, 6, 6, 2, 2, 6, 2, 6, 2, 1,  // 0x70-0x7f
            2, 2, 2, 2, 8, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 4,  // 0x80-0x8f
            4, 2, 2, 4, 2, 2, 4, 2, 4, 2, 2, 6, 6, 8, 4, 8,  // 0x90-0x9f
            2, 2, 2, 6, 2, 6, 2, 6, 4, 10, 6, 4, 6, 4, 6, 6, // 0xa0-0xaf
            2, 8, 2, 4, 2, 4, 2, 4, 2, 10, 6, 2, 6, 6, 6, 6, // 0xb0-0xbf
            8, 6, 6, 4, 4, 4, 4, 4, 8, 2, 2, 2, 2, 2, 2, 2,  // 0xc0-0xcf
            2, 2, 2, 2, 2, 2, 2, 2, 2, 4, 2, 4, 2, 2, 2, 4,  // 0xd0-0xdf
            2, 6, 1, 8, 8, 6, 2, 2, 2, 4, 2, 6, 4, 2, 2, 4,  // 0xe0-0xef
            2, 2, 2, 2, 2, 2, 4, 4, 4, 4, 6, 6, 2, 2, 2, 2   // 0xf0-0xff
        };
        static const wchar_t *whichx[] = {L"Fragments_Blue", L"Hanayoi", L"Nanatsuiro", L"Shana", L"Kashimashi", L"LittleAnchor"};
        static auto fb_charset = load_charset_with_common(whichx[which]);
        std::wstring out;
        while (true)
        {
            uint16_t v = ptr[0] | (ptr[1] << 8);
            if (v == 0xffff || v == 0xfffb || v == 0xfffd || v == 0xff9e || v == 0xff5e || v == 0xff5f)
                break; // STOP — end of segment
            if (v == 0xfffe)
            {
                if (space)
                    out.push_back(L'\n');
                ptr += 2;
                continue;
            } // newline
            if (v == 0xfff0)
            { // voice cmd: fff0 <voice-id> <name/extra codes…> ffff <text…> — skip through the terminator
                int k = 0;
                const uint8_t *p = ptr + 4;
                while (k < 64 && (p[0] | (p[1] << 8)) != 0xffff)
                {
                    k++;
                    p += 2;
                }
                ptr += (k + 2) * 2;
                continue;
            }
            if (v >= 0xff00)
            {
                ptr += HR_ADV[v & 0xff];
                continue;
            }
            out += (v < fb_charset.size()) ? fb_charset[v] : L'?';
            ptr += 2;
        }
        return out;
    }
    void SLPM66203(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        const uint8_t *ptr = (const uint8_t *)PCSX2_REG(a0);
        auto out = fbstringread(ptr, 0);
        static std::wstring last;
        if (endWith(last, out))
            return buffer->clear();
        last = out;
        buffer->from(out);
    }
    void SLPS25188(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        static auto charset = LoadResCharSet(L"Erde");
        uint32_t structVA = PCSX2_REG_EMU(a0);
        if (!structVA)
            return buffer->clear();
        uint32_t textVA = *(uint32_t *)emu_addr(structVA + 0x20);
        if (!textVA)
            return buffer->clear();
        const uint8_t *ptr = (const uint8_t *)emu_addr(textVA);
        if (!ptr)
            return buffer->clear();
        std::wstring out;
        for (int guard = 0; guard < 8192; guard++)
        {
            uint8_t b0 = ptr[0];
            if (b0 == 0xff)
                break; // end of message
            if (b0 & 0x80)
            { // 2-byte glyph-index code
                uint16_t code = ((b0 & 0x7f) << 8) | ptr[1];
                out += (code < charset.size()) ? charset[code] : L'?';
                ptr += 2;
            }
            else if (b0 < 0x20)
            { // control code — consumes only this byte
                ptr += 1;
            }
            else
            { // printable ASCII (0x20-0x7e)
                out += (wchar_t)b0;
                ptr += 1;
            }
        }
        buffer->from(out);
    }
    template <int which, int addr>
    void SLPS25868(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        uint32_t streamVA = *(uint32_t *)emu_addr(addr);
        const uint8_t *ptr = (const uint8_t *)emu_addr(streamVA);
        auto out = fbstringread(ptr, which);
        static std::wstring last;
        if (endWith(last, out))
            return buffer->clear();
        last = out;
        buffer->from(out);
    }
    static void read_char_SLPS25850(TextBuffer *buffer, uint16_t ch)
    {
        if (!ch)
            return;
        uint8_t hi = ch >> 8, lo = ch & 0xFF, b[2];
        if (hi)
        {
            b[0] = hi;
            b[1] = lo;
            buffer->from((const char *)b, 2);
        }
        else
        {
            b[0] = lo;
            buffer->from((const char *)b, 1);
        }
    }
    void SLPS25850a1c(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        uint16_t ch = (uint16_t)(PCSX2_REG_EMU(a1) & 0xFFFF);
        read_char_SLPS25850(buffer, ch);
    }
    void SLPS25850a0c(hook_context *context, HookParam *hp1, TextBuffer *buffer, uintptr_t *split)
    {
        uint16_t ch = (uint16_t)(PCSX2_REG_EMU(a0) & 0xFFFF);
        read_char_SLPS25850(buffer, ch);
    }
    static std::string SLPM65703_decode(const uint8_t *ptr, uint32_t count)
    {
        uint32_t tableVA = *(uint32_t *)emu_addr(0x1618688); // [CKanjiTex(0x1618280)+0x408]
        if (!tableVA || tableVA >= 0x2000000 || tableVA + 0xdae * 2 > 0x2000000)
            return "";
        const uint16_t *table = (const uint16_t *)emu_addr(tableVA);
        std::string out;
        for (uint32_t i = 0; i < count && i < 8192; i++)
        {
            uint16_t v = ptr[0] | (ptr[1] << 8);
            ptr += 2;
            if (v == 0xfffd || v == 0xfff0)
                break; // end of message / voice-line cmd
            if (v == 0xfffe)
            {
                // out += '\n';
                continue;
            }
            if (v == 0xaa)
            {
                out += ' ';
                continue;
            }
            if (v >= 0xff00)
                continue;
            if (v < 0xdae)
            {
                uint16_t s = table[v];
                if (s)
                {
                    out += (char)(s & 0xff);
                    out += (char)((s >> 8) & 0xff);
                }
            }
        }
        return out;
    }
    void SLPM65703init(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        auto w = SLPM65703_decode((const uint8_t *)PCSX2_REG(a2), PCSX2_REG_EMU(a3));
        static std::string last;
        if (endWith(last, w))
            return buffer->clear();
        last = w;
        buffer->from(w);
    }
    static void SLPS25332_decode(const uint8_t *dlg, const uint8_t *tbl, std::string &out, uint8_t term)
    {
        for (int i = 0, guard = 0; guard < 4096 && i < 0x400; guard++)
        {
            uint8_t b0 = dlg[i];
            if (b0 == 0 || b0 == term)
                break;
            if (b0 < 0x80)
            {
                i++; // 制御バイト(0x0a, 'R'=0x52, …)
                continue;
            }
            if (i + 1 >= 0x400)
                break;
            uint8_t b1 = dlg[i + 1];
            int idx = ((int)(b0 - 0xa0)) * 60 + ((int)(b1 - 0x40));
            if (idx >= 0 && idx < 3408)
            {
                out += (char)tbl[idx * 2];
                out += (char)tbl[idx * 2 + 1];
            }
            i += 2;
        }
    }
    void SLPS25332(TextBuffer *buffer, HookParam *hp)
    {
        const uint8_t *dlg = (const uint8_t *)emu_addr(hp->emu_addr);
        const uint8_t *spk = (const uint8_t *)emu_addr(0x2d7bc0);
        const uint8_t *tbl = (const uint8_t *)emu_addr(0x320d48);
        if (!dlg || !tbl)
            return buffer->clear();
        std::string out;
        if (spk)
            for (int i = 0; i < 0x28 && spk[i]; i++)
                out += (char)spk[i];
        SLPS25332_decode(dlg, tbl, out, 0);
        buffer->from(out);
    }
    template <int which, bool usesplit = false>
    void SLPM65988char(hook_context *, HookParam *hp, TextBuffer *buffer, uintptr_t *split)
    {
        static const wchar_t *whichx[] = {L"Yoshitsune", L"Futakoi_Alternative", L"Shounen_Onmyouji", L"Darling", L"Bakumatsu"};
        static auto charset = load_charset_with_common(whichx[which]);
        auto code = (uint16_t)(PCSX2_REG_EMU(a0) & 0xffff);
        buffer->from_t(charset[code]);
        if constexpr (usesplit)
        {
            *split = PCSX2_REG_EMU(v0);
        }
    }
    void SLPS25621fff0(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        auto ipVA = *(uint32_t *)emu_addr(0x2DD2E4);
        auto p = (uint8_t *)emu_addr(ipVA + 8);
        std::wstring s = fbstringread(p, 4, true);
        s = re::sub(s, L"　*\n　*");
        buffer->from(s);
    }
    static std::wstring EVENG_readstring(uint8_t *fontobj, uint32_t idx)
    {
        if (!fontobj)
            return {};
        uint32_t count = *(uint32_t *)(fontobj + 0x10);
        if (!count || count > 0x10000 || idx >= count)
            return {};
        uint32_t pairsVA = *(uint32_t *)(fontobj + 0xc);
        uint32_t dataVA = *(uint32_t *)(fontobj + 0x14);
        auto pair = (uint8_t *)emu_addr(pairsVA + idx * 4);
        if (!pair)
            return {};
        uint16_t off = pair[0] | (pair[1] << 8);
        uint16_t cnt = pair[2] | (pair[3] << 8);
        auto p = (uint8_t *)emu_addr(dataVA + (uint32_t)off * 2);
        if (!p)
            return {};
        std::wstring out;
        for (uint32_t i = 0; i < cnt && i < 1024; i++)
        {
            uint16_t code = p[0] | (p[1] << 8);
            p += 2;
            if (code == 0xffff)
                break;

            static auto charset = LoadResCharSet(L"EVE_New_Generation");
            out += (code < charset.size()) ? charset[code] : L'?';
        }
        return out;
    }
    void SLPM66338print(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        auto fontobj = (uint8_t *)PCSX2_REG(a0);
        auto nameIdx = PCSX2_REG_EMU(a3);
        auto textIdx = PCSX2_REG_EMU(t0);
        std::wstring out;
        if (!(nameIdx & 0xffff0000))
        {
            auto name = EVENG_readstring(fontobj, nameIdx);
            if (!name.empty())
                out += L"【" + name + L"】";
        }
        if (!(textIdx & 0xffff0000))
            out += EVENG_readstring(fontobj, textIdx);
        buffer->from(out);
    }
    template <int idx>
    void SLPM66219(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *split)
    {
        static const wchar_t *whichx[] = {L"Tennis_no_Oujisama_GakuenSai", L"Tennis_no_Oujisama_Mystic"};

        auto code = (uint16_t)(PCSX2_REG_EMU(a3) & 0xffff);
        static auto charset = LoadResCharSet(L"Tennis_no_Oujisama") + LoadResCharSet(whichx[idx]);
        if (code >= charset.size() || !charset[code])
            return;
        auto idx = PCSX2_REG_EMU(a1) & 0xff;
        if (idx > 63)
            return;
        *split = FIXED_SPLIT_VALUE << idx;
        buffer->from_t(charset[code]);
    }
    void DevilSummonerGlyph(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        uint32_t glyph = PCSX2_REG_EMU(a1) & 0xffff;
        static auto charset = LoadResCharSet(L"DevilSummoner");
        buffer->from_t(charset[glyph]);
    }
    static const std::wstring &DNAngelCharset()
    {
        static auto charset = LoadResCharSet(L"DNAngel");
        return charset;
    }
    void SLPM65368M_1(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        const auto &charset = DNAngelCharset();
        uint8_t b = PCSX2_REG_EMU(v1) & 0xff;
        uint32_t glyph = 0xFFFFFFFF;
        if (b < 0xf0)
            glyph = b;
        else if (b == 0xf0)
            glyph = 0xef;
        else if (b == 0xf8)
            glyph = 0xf8;
        else if (b == 0xfc)
        {
            buffer->from_t(L'\n');
            return;
        }
        else
            return;
        buffer->from_t(charset[glyph]);
    }
    void SLPM65368M_2(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        const auto &charset = DNAngelCharset();
        uint32_t glyph = PCSX2_REG_EMU(v0) & 0xffff;
        buffer->from_t(charset[glyph]);
    }
    DECLARE_FUNCTION(SLPM65368M, EXPAND_BRACKETS(const wchar_t *_));
    void SLPM65368M_F(TextBuffer *buffer, HookParam *hpx)
    {
        auto s = buffer->strW();
        HookParam hp;
        hp.address = (uintptr_t)SLPM65368M;
        hp.offset = GETARG(1);
        hp.type = USING_STRING | CODEC_UTF16;
        static auto _ = NewHook(hp, hpx->name);
        SLPM65368M(s.c_str());
        buffer->clear();
    }
    static std::string Hfu2Decode(const uint8_t *p, int maxlen, uint32_t table, int limit)
    {
        // loverevo / kazoku3D (D3P h3d 系, 俺の下でAGAKE・家族計画) 共用的文本编码: 自定义 2 字节码 (lead 0xA0-0xDF, trail 0x40-0x7B)
        // → idx=(lead-0xA0)*60+(trail-0x40) → 游戏自己的字形表 (u16 大端 SJIS 码, 0x3030 结束) 得 SJIS; 也兼容明文 SJIS;
        // '^' = 换行; 其余 ASCII 控制码不渲染。渲染器每个文本框每帧都会带整句进来, 用 lru 去重
        std::string s;
        for (int i = 0; i < maxlen;)
        {
            uint8_t b = p[i];
            if (b == 0)
                break;
            if (b == 0x5e)
            { // '^' = line break
                s += '\n';
                i++;
                continue;
            }
            if (b < 0x80)
            { // ASCII control codes are not rendered
                i++;
                continue;
            }
            uint8_t t = (i + 1 < maxlen) ? p[i + 1] : 0;
            int idx = (b - 0xa0) * 60 + (t - 0x40);
            if (b >= 0xa0 && b <= 0xdf && t >= 0x40 && t <= 0x7b && idx < limit)
            {
                auto tab = (const uint8_t *)emu_addr(table + idx * 2);
                s += (char)tab[0]; // big-endian u16 SJIS code
                s += (char)tab[1];
                i += 2;
            }
            else if ((b >= 0x81 && b <= 0x9f) || (b >= 0xe0 && b <= 0xef))
            { // plain Shift-JIS (rodata system messages / speaker names)
                s += (char)b;
                if (i + 1 < maxlen)
                    s += (char)p[i + 1];
                i += 2;
            }
            else
                i++;
        }
        return s;
    }
    static void Hfu2Filter(TextBuffer *buffer, uint32_t table, int limit)
    {
        auto raw = buffer->strA();
        auto s = Hfu2Decode((const uint8_t *)raw.c_str(), raw.size(), table, limit);
        if (s.empty())
            return buffer->clear();
        static lru_cache<std::string> cache(8);
        if (cache.touch(s))
            return buffer->clear();
        s = re::sub(s, R"((\x81\x40)*\n(\x81\x40)*)");
        buffer->from(s);
    }
    void SLPS25796A(TextBuffer *buffer, HookParam *)
    {
        Hfu2Filter(buffer, 0x1CFF78, 0xa68);
    }
    void SLPM65889A(TextBuffer *buffer, HookParam *)
    {
        Hfu2Filter(buffer, 0x2B36A8, 0xd52);
    }
    static std::wstring SLPM65886ReadFF(const uint8_t *ptr)
    {
        static auto charset = LoadResCharSet(L"Guisard_Revolution");
        std::wstring out;
        for (int guard = 0; guard < 1024; guard++)
        {
            uint8_t b = *ptr++;
            if (b == 0xff)
                break;    // 终止
            if (b & 0x80) // 双字节字形码
                out += charset[((b & 0x7f) << 8) | *ptr++];
            else if (b == 4)
                ptr++; // 颜色转义 0x8000+param
            // 其他控制字节: 游戏跳过不画
        }
        return out;
    }
    void SLPM65886(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        uint32_t win = PCSX2_REG_EMU(a0) & 0xff;
        uint32_t id = PCSX2_REG_EMU(a1) & 0xffff;
        if (win > 7)
            return buffer->clear();
        auto ppool = (uint32_t *)emu_addr(0x40fe28 + win * 4);
        if (!ppool)
            return buffer->clear();
        uint32_t pool = *ppool;
        if (pool < 0x100000 || pool >= 0x2000000)
            return buffer->clear();
        auto poolp = (uint32_t *)emu_addr(pool);
        if (!poolp)
            return buffer->clear();
        uint32_t tblOff = poolp[1];
        uint32_t tblVA = pool + tblOff;
        auto tbl = (uint32_t *)emu_addr(tblVA + id * 4);
        if (!tbl)
            return buffer->clear();
        uint32_t textOff = *tbl;
        auto ptr = (const uint8_t *)emu_addr(pool + textOff);
        if (!ptr)
            return buffer->clear();
        auto s = SLPM65886ReadFF(ptr);
        if (s.empty())
            return buffer->clear();
        buffer->from(s);
    }
    void SLPM62586(hook_context *context, HookParam *hp, TextBuffer *buffer, uintptr_t *split)
    {
        static auto charset = LoadResCharSet(L"Kanshikikan");
        auto cell = PCSX2_REG_EMU(a0) & 0x1fffffff;
        if (cell == 0 || cell >= 0x2000000)
            return;
        auto S = *(uint32_t *)emu_addr(cell) & 0x1fffffff;
        if (S == 0 || S >= 0x2000000)
            return;
        static uint32_t lastS = 0;
        static std::wstring passA; // 已输出的上一遍
        static std::wstring passB; // 待判定的潜在重复遍，先攒着不输出
        static bool holding = false;
        static ULONGLONG passAlast = 0, passBfirst = 0;
        if (S == lastS)
            return; // 同一字符重画
        if (S < lastS)
        { // 指针回退：新的一遍开始，结算上一遍
            if (holding)
            {
                bool dup = passB.size() && passB == passA && (passBfirst - passAlast < 200);
                if (passB.size() && !dup)
                {
                    buffer->from(passB); // 不是重复，其实是新的一行，补发
                    passA = passB;
                }
                else if (dup)
                    passA.clear(); // 第二遍绘制，丢弃
                holding = false;
            }
            else if (passA.size())
                holding = true; // 输出完一遍后，下一遍先攒着判定
            passB.clear();
        }
        lastS = S;
        uint16_t code = *(uint16_t *)emu_addr(S);
        if (code >= 0xFFF0) // 控制码
            return;
        if (code >= charset.size() || !charset[code])
            return;
        auto ch = charset[code];
        if (holding)
        {
            if (passB.empty())
                passBfirst = GetTickCount64();
            if (passB.size() < 2048)
                passB += ch;
        }
        else
        {
            passAlast = GetTickCount64();
            if (passA.size() >= 2048)
                passA.clear();
            passA += ch;
            buffer->from_t(ch);
        }
    }
    void SLPM55223(TextBuffer *buffer, HookParam *hp)
    {
        if ((WORD)PCSX2_REG(a2) != 0xffff)
            return buffer->clear();
        NewLineCharFilterA(buffer, hp);
    }
    void SLPM66841(TextBuffer *buffer, HookParam *hp)
    {
        if ((DWORD)PCSX2_REG(t2) != 0)
            return buffer->clear();
        FSLPM65997(buffer, hp);
        all_ascii_Filter(buffer, hp);
    }
    void SLPM65737add(hook_context *, HookParam *, TextBuffer *buffer, uintptr_t *)
    {
        buffer->from(jisx0208_to_shiftjis((const char *)PCSX2_REG(a0)));
    }
    void SLPM66028(TextBuffer *buffer, HookParam *hp)
    {
        static lru_cache<std::string> cache(5);
        std::string s = buffer->strA();
        if (cache.touch(s))
            return buffer->clear();
        buffer->from(s);
    }
}
struct emfuncinfoX
{
    DWORD addr;
    emfuncinfo info;
};
static const emfuncinfoX emfunctionhooks_1[] = {
    // 家族計画～心の絆～
    {0x11bac0, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65889A, "SLPM-65889"}},
    // ナデプロ！！ ～キサマも声優やってみろ！～
    {0x1897B8, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55223, "SLPM-55223"}},
    // 召しませ浪漫茶房
    {0x19fd30, {0, 0, 0, SLPM65737add, 0, "SLPM-65737"}}, // EvMsgWin_AddStr a0=JIS串
    {0x1a0010, {0, 0, 0, SLPM65737add, 0, "SLPM-65737"}}, // EvMsgWin_SetNameStr a0=名
    {0x1a1590, {0, 0, 0, SLPM65737add, 0, "SLPM-65737"}}, // EvSelector_AddItem a0=项文本
    // うるるんクエスト恋遊記
    {0x129b40, {FULL_STRING, 0, 0, SLPM65737add, SLPM66028, "SLPM-66028"}},
    // 幕末恋華・花柳剣士伝
    {0x1a3fc0, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65988char<4>, 0, "SLPS-25818"}},
    // 緋色の欠片 ～あの空の下で～
    {0x1056D0, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, FSLPM66687, "SLPM-66687"}},
    // 緋色の欠片 ～玉依姫奇譚～
    {0x16C960, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, FSLPM65997, std::vector<const char *>{"SLPM-66453", "SLPM-66454"}}},
    // 緋色の欠片 愛蔵版 ～玉依姫奇譚～
    {0x12BBC0, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, FSLPM55216, "SLPM-55216"}},
    // 翡翠の雫 ～緋色の欠片2～
    {0x1AAB60, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, FSLPM65997, std::vector<const char *>{"SLPM-66824", "SLPM-66825"}}},
    // 真翡翠の雫 ～緋色の欠片2～
    {0x172990, {FULL_STRING, PCSX2_REG_OFFSET(a3), 0, 0, FSLPM65997, "SLPM-55217"}},
    // ウィル・オ・ウィスプ
    {0x1056E8, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM66841, std::vector<const char *>{"SLPM-66841", "SLPM-66842"}}},
    // THE 鑑識官
    {0x118958, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a0), 0, SLPM62586, 0, "SLPM-62586"}},
    // Darling Special Backlash ～恋のエキゾースト・ヒート～
    {0x1890c0, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65988char<0>, 0, "SLPM-65653"}},
    // ガイザード・レボリューション ～ 僕らは想いを身に纏う ～
    {0x11ac90, {FULL_STRING | CODEC_UTF16, 0, 0, SLPM65886, 0, "SLPM-65886"}},
    // 少年陰陽師 翼よいま、天へ還れ
    {0x1a4a40, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65988char<2, true>, 0, std::vector<const char *>{"SLPM-66729", "SLPM-66730"}}},
    // フタコイ オルタナティブ 恋と少女とマシンガン
    {0x1902d0, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65988char<1>, 0, "SLPS-25516"}},
    // 俺の下でAGAKE
    {0x119d68, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25796A, "SLPS-25796"}},
    // D・N・ANGEL TV Animation Series ～紅の翼～
    {0x139f6c, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65368M_1, SLPM65368M_F, "SLPM-65368"}},
    {0x13a194, {USING_CHAR | CODEC_UTF16, 0, 0, SLPM65368M_2, SLPM65368M_F, "SLPM-65368"}},
    // リトルアンカー
    {0x1c2c60, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25868<5, 0x355934>, 0, "SLPS-25929"}},
    // デビルサマナー 葛葉ライドウ対超力兵団
    {0x17e928, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a1), 0, DevilSummonerGlyph, 0, "SLPM-66246"}},
    // デビルサマナー 葛葉ライドウ 対 アバドン王 Plus
    {0x193720, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a1), 0, DevilSummonerGlyph, 0, "SLPM-66679"}},
    // テニスの王子様 SWEAT&TEARS 2
    {0x15C430, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65370, "SLPM-65370"}},
    // テニスの王子様 ドキドキサバイバル 山麓のMystic
    {0x15e1b0, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a3), 0, SLPM66219<1>, 0, "SLPM-66608"}},
    // テニスの王子様 ～学園祭の王子様～
    {0x1558E0, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a3), 0, SLPM66219<0>, 0, "SLPM-66219"}},
    // かしまし ～ガールミーツガール～「初めての夏物語。」
    {0x1c1e60, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25621fff0, 0, "SLPS-25621"}},
    // EVE ~new generation~
    {0x10C7F0, {FULL_STRING | CODEC_UTF16, 0, 0, SLPM66338print, 0, "SLPM-66338"}},
    // 少女義経伝
    {0x19ae64, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a0), 0, SLPM65988char<0>, 0, "SLPM-65363"}},
    // 少女義経伝・弐 ～刻を超える契り～
    {0x1aa180, {USING_CHAR | CODEC_UTF16, PCSX2_REG_OFFSET(a0), 0, SLPM65988char<0>, 0, "SLPM-65988"}},
    // DEAR My SUN！！ ～ムスコ★育成★狂騒曲～
    {0x1dad5c, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25804, std::vector<const char *>{"SLPS-25804", "SLPS-25810"}}},
    {0x115fa0, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25804, std::vector<const char *>{"SLPS-25804", "SLPS-25810"}}},
    // SNOW
    {0x2d7870, {DIRECT_READ, 0, 0, 0, SLPS25332, "SLPS-25332"}},
    // 灼眼のシャナ
    {0x1c1de0, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25868<3, 0x324ec4>, 0, "SLPS-25599"}},
    // Under the Moon ～クレセント～
    {0x133e98, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPM-55175"}},
    // ダブルリアクション！ プラス
    {0x1814b0, {FULL_STRING, 0, 0, SLPM65703init, 0, "SLPM-65703"}},
    // ななついろ★ドロップス Pure！！
    {0x1a8990, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25868<2, 0x29f534>, 0, std::vector<const char *>{"SLPS-25757", "SLPS-25758"}}},
    // デザート・キングダム
    {0x106220, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, SLPM55259, "SLPM-55259"}},
    // キミキス [eb!コレ+]
    {0x17f1e0, {0, PCSX2_REG_OFFSET(a1), 0, SLPS25850a1c, 0, "SLPS-25850"}},
    // キミキス
    {0x108b10, {0, PCSX2_REG_OFFSET(a0), 0, SLPS25850a0c, 0, "SLPS-25643"}},
    // 花宵ロマネスク 愛と哀しみ−それは君のためのアリア
    {0x13b3e0, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25868<1, 0x271d54>, 0, "SLPS-25868"}},
    // フラグメンツ・ブルー
    {0x1b2c50, {FULL_STRING | CODEC_UTF16, 0, 0, SLPM66203, 0, "SLPM-66203"}},
    // Erde ～ネズの樹の下で～
    {0x1062f8, {FULL_STRING | CODEC_UTF16, 0, 0, SLPS25188, 0, "SLPS-25188"}},
    // そしてこの宇宙にきらめく君の詩
    {0x12b1d0, {FULL_STRING, 0, 0, SLPM66351<0x1d8fd40>, 0, "SLPM-66351"}},
    // そしてこの宇宙にきらめく君の詩 XXX
    {0x1b6b70, {FULL_STRING, 0, 0, SLPM66351<0x1e7d400>, 0, "SLPM-66659"}},
    // 暴れん坊プリンセス
    {0x2D6490, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65054, "SLPM-65054"}},
    // ギャラクシーエンジェルⅡ 無限回廊の鍵
    {0x284D08, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM66779, std::vector<const char *>{"SLPM-66779", "SLPM-66780"}}},
    // 漢のためのバイブル THE 友情アドベンチャー ～炎多留・魂～
    {0x12fc50, {FULL_STRING, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPM-65393"}},
    {0x12fe80, {FULL_STRING, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPM-65393"}},
    // 学園ヘヴン おかわりっ！
    {0x138950, {0, 0, 0, SLPM62597, 0, "SLPM-62597"}},
    // プリンセス・プリンセス 姫たちのアブナい放課後
    {0x14F0C8, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, SLPS25693, 0, "SLPS-25693"}},
    // モノクローム・ファクター cross road
    {0x1B9120, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, ULJM06040_1, "SLPM-55103"}},
    // 桜蘭高校ホスト部
    {0x1056F8, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM66737, "SLPM-66737"}},
    // Love Songs アイドルがクラスメ～ト
    {0x14A4E8, {0, PCSX2_REG_OFFSET(s2), 0, 0, SLPM65016, std::vector<const char *>{"SLPM-65016", "SLPM-65017"}}},
    // S.Y.K ～新説西遊記～
    {0x1d8f90, {FULL_STRING, PCSX2_REG_OFFSET(a3), 0, 0, FSLPM65997, "SLPM-55206"}},
    // 咎狗の血 True Blood
    {0x1424F8, {FULL_STRING, PCSX2_REG_OFFSET(v0), 0, 0, SLPM66856F, std::vector<const char *>{"SLPM-66855", "SLPM-66856"}}}, //@mills
    // 風色サーフ
    {0x10a328, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(a0), 0, 0, 0, "SLPM-55166"}},
    // 悠久ノ桜
    {0x13DDC0, {FULL_STRING, PCSX2_REG_OFFSET(s2), 0, 0, SLPM66845, "SLPM-66845"}},
    {0x12a630, {FULL_STRING, PCSX2_REG_OFFSET(s2), 0, 0, SLPM668452, "SLPM-66845"}},
    // WHITE CLARITY ～And The tears became you.～
    {0x16AC58, {0, PCSX2_REG_OFFSET(v0), 0, 0, SLPM66214, "SLPM-66214"}},
    // 学園ヘヴン BOY'S LOVE SCRAMBLE！
    {0x1d39b4, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, all_ascii_Filter, "SLPS-25282"}},
    // 不確定世界の探偵紳士 ～悪行双麻の事件ファイル～
    {0x114128, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s2), 0, 0, SLPM55121, "SLPM-55121"}},
    // 第2次スーパーロボット大戦α
    {0x1C3a2c, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25228, "SLPS-25228"}},
    // スーパーロボット大戦Ｚ
    {0x1a0d88, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25887, "SLPS-25887"}},
    // スーパーロボット大戦Z スペシャルディスク
    {0x1a5238, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25887, "SLPS-25920"}},
    // はかれなはーと ～君がために輝きを～
    {0x1053d8, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM66882, "SLPM-66882"}},
    // 花帰葬
    {0x15DAC0, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPM-66471"}},
    // Cherry blossom ～チェリーブロッサム～
    {0x128b78, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25444, "SLPS-25444"}},
    // 薔薇ノ木ニ薔薇ノ花咲ク -Das Versprechen-
    {0x1231C8, {FULL_STRING, PCSX2_REG_OFFSET(t7), 0, 0, SLPM66390, "SLPM-66390"}},
    // ピヨたん ～お屋敷潜入大作戦～
    {0x12396C, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, 0, "SLPM-55032"}},
    // Fragrance Tale ～フレグランス テイル～
    {0x128B7c, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25494, "SLPS-25494"}}, // 也是128b78，但是退让一下
    {0x4A47A0, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPS-25494"}},
    // そして僕らは、・・・and he said
    {0x134A6C, {0, 0, 0, SLPM65971, FSLPM65971, "SLPM-65971"}},
    // Apocripha/0
    {0x1222c8, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, SLPM65710, 0, "SLPM-65710"}},
    // Angel's Feather
    {0x31B880, {DIRECT_READ, 0, 0, SLPS20394<0x31B480, 0x31B880, 0x31BC80, 0x31C080>, 0, std::vector<const char *>{"SLPM-65512", "SLPM-65513"}}},
    // Angel's Feather −黒の残影−
    {0x12D940, {0, PCSX2_REG_OFFSET(t7), 0, 0, SLPM65943, "SLPM-65943"}},
    // 銀のエクリプス
    {0x112858, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM66980, "SLPM-66980"}},
    // カフェ・リンドバーグ -summer season-
    {0x211e08, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65910, "SLPM-65910"}},
    // 裏切りは僕の名前を知っている ～黄昏に堕ちた祈り～
    {0xB424B6, {DIRECT_READ, 0, 0, 0, SLPS25809, "SLPM-55274"}},
    // きみスタ ～きみとスタディ～
    {0x1A37A4, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66376"}},
    // オレンジハニー 僕はキミに恋してる
    {0x6FC7FA, {DIRECT_READ, 0, 0, 0, SLPS25766, "SLPS-25766"}},
    // 紫の焔
    {0xD68412, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-55053"}},
    // ヘルミーナとクルス
    {0x12E374, {0, PCSX2_REG_OFFSET(s1), 0, 0, SLPM62122, "SLPM-62122"}},
    // 君が望む永遠 ～Rumbling hearts～
    {0x230d00, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65154, "SLPM-65154"}},
    // エンジェリック・コンサート
    {0xA2B038, {DIRECT_READ, 0, 0, 0, SLPM65239, "SLPM-65239"}},
    // Canvas～セピア色のモチーフ～
    {0x1940c8, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25223, "SLPS-25223"}},
    // Never7 ～the end of infinity～
    {0x1a0dd0, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25256, "SLPS-25256"}},
    // カナリア～この想いを歌に乗せて～
    {0x1c6be4, {0, PCSX2_REG_OFFSET(a0), 0, SLPS25219, 0, "SLPS-25219"}},
    // 探偵学園Q ～奇翁館の殺意～
    {0x158040, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM67003, "SLPM-65450"}},
    // トライアングルアゲイン2
    {0x16598c, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65255, "SLPM-65273"}},
    // EVE burst error PLUS
    {0x49B590, {DIRECT_READ, 0, 0, 0, 0, "SLPM-65320"}},
    // あいかぎ ～ぬくもりとひだまりの中で～
    {0x4F263C, {DIRECT_READ, 0, 0, 0, 0, "SLPS-25274"}},
    // My Merry May
    {0x1293C0, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25193, std::vector<const char *>{"SLPS-25192", "SLPS-25193"}}},
    // My Merry Maybe
    {0x1598b0, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25238, "SLPS-25238"}},
    // My Merry May with be
    {0x1DB7DC, {0, PCSX2_REG_OFFSET(a3), 0, 0, FSLPM66045, "SLPM-66045"}},
    // とらかぷっ！だーっしゅ！！でらっくすぱっく
    {0xA5E964, {DIRECT_READ, 0, 0, 0, SLPM65301, "SLPM-65301"}},
    // カフェ・リトルウィッシュ ～魔法のレシピ～
    {0x11a9b8, {0, PCSX2_REG_OFFSET(v0), 0, 0, SLPM65295, "SLPM-65295"}},
    // ゆめりあ
    {0x227374, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25235, "SLPS-25235"}},
    // 最終兵器彼女
    {0xAF4351, {DIRECT_READ, 0, 0, 0, SLPM65275, "SLPM-65275"}},
    // D→A:BLACK
    {0x177298, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPS-25292"}},
    // ビストロ・きゅーぴっと2 特別版
    {0x14A3FC, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPM65255, "SLPM-65255"}},
    // ファンタスティックフォーチュン2 ☆☆☆
    {0x36DA10, {DIRECT_READ, 0, 0, 0, SLPM66458, "SLPS-25396"}},
    // ビストロ・きゅーぴっと2 特別版
    {0xF61D20, {DIRECT_READ, 0, 0, 0, SLPM65535, "SLPM-65347"}},
    // トゥルーラブストーリー サマーデイズ アンド イエット...
    {0x168B1C, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25245, "SLPS-25245"}},
    // SAKURA～雪月華～
    {0x25B5C0, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65306, "SLPM-65306"}},
    // キノの旅 -the Beautiful World-
    {0x12920c, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s1), 0, 0, SLPS25248, "SLPS-25248"}},
    // グリーングリーン ～鐘の音ロマンティック～
    {0x94B318, {DIRECT_READ, 0, 0, 0, SLPM65282, std::vector<const char *>{"SLPM-65281", "SLPM-65282"}}},
    // カンブリアンQTS ～化石になっても～
    {0x159e10, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65448, "SLPM-65448"}},
    // アラビアンズ・ロスト ～The engagement on desert～
    {0x3A2F70, {DIRECT_READ, 0, 0, 0, SLPM66847, "SLPM-66847"}},
    // INTERLUDE
    {0x572040, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPS-25283"}},
    // てんたま -1st Sunny Side-
    {0x1DFD630, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPS-25298"}},
    // てんたま2wins
    {0x4A3A60, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-65520"}},
    // Remember11 ～the age of infinity～
    {0xAFCF80, {DIRECT_READ, 0, 0, 0, 0, "SLPM-65550"}},
    // 宇宙のステルヴィア
    {0x4CDE54, {0, PCSX2_REG_OFFSET(s1), 0, 0, SLPS25294, "SLPS-25294"}},
    // ステディ×スタディ
    {0x194EA40, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-65557"}},
    // ロスト・アヤ・ソフィア
    {0x1992960, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-65592"}},
    // ふぁいなる・アプローチ
    {0x21298C, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65676, "SLPM-65676"}},
    // W ～ウィッシュ～
    {0x1107C0, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM65671, "SLPM-65671"}},
    // D→A:WHITE
    {0x1769bc, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPS-25438"}},
    // Princess Holiday～転がるりんご亭千夜一夜～
    {0x13c208, {0, PCSX2_REG_OFFSET(a1), 0, SLPM65585, 0, "SLPM-65585"}},
    // おしえて！ ぽぽたん
    {0xB116A4, {DIRECT_READ, 0, 0, 0, SLPM65535, "SLPM-65535"}},
    // メンアットワーク！3 愛と青春のハンター学園
    {0x16fd1c, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s0), 0, 0, SLPM65764, "SLPM-65764"}},
    // DESIRE
    {0x1072D0, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25392, "SLPS-25392"}},
    // セイント・ビースト ～螺旋の章～
    {0x1056DC, {0, PCSX2_REG_OFFSET(s0), 0, 0, 0, "SLPS-25807"}},
    // てのひらをたいように ～永久の絆～
    {0x211590, {0, 0, 0, SLPM65559, 0, "SLPM-65559"}},
    // パティシエなにゃんこ ～初恋はいちご味～
    {0x147A70, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65639, "SLPM-65639"}},
    // 水月 ～迷心～
    {0x1e6a20, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55170, "SLPM-65751"}},
    // 夏少女 Promised Summer
    {0xBBBA70, {DIRECT_READ, 0, 0, 0, SLPM65634, "SLPM-65634"}},
    // 十六夜れんか ～かみふるさと～
    {0x112F2C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(v1), 0, 0, 0, "SLPM-65545"}},
    // オレンジポケット -リュート-
    {0x12AF28, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPM-65524"}},
    // 3LDK ～幸せになろうよ～
    {0x15562C, {0, 0, 0, SLPM65607, SLPM66861, "SLPM-65607"}},
    // 帝国千戦記
    {0x1DB228, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25433, "SLPS-25433"}},
    // サクラ大戦 ～熱き血潮に～
    {0x1f1420, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM67003, "SLPM-67003"}},
    // サクラ大戦Ⅴ ～さらば愛しき人よ～
    {0x1F6E550, {DIRECT_READ, 0, 0, 0, SLPM67009, "SLPM-67009"}},
    {0x645CC0, {DIRECT_READ, 0, 0, 0, SLPM67009, "SLPM-67009"}},
    {0x1F6E790, {DIRECT_READ, 0, 0, 0, SLPM67009, "SLPM-67009"}}, // 不知道为什么地址变成这个了，可能不是很稳定
    // 月は東に日は西に -Operation Sanctuary-
    {0x131890, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65717, "SLPM-65717"}},
    // うたう♪タンブリング・ダイス ～私たち3人、あ・げ・る～
    {0x122A60, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65641, "SLPM-65641"}},
    // CROSS+CHANNEL ～To all people～
    {0x198500, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55170, "SLPM-65546"}},
    // THE 恋愛ホラーアドベンチャー～漂流少女～
    {0x1A1640, {DIRECT_READ, 0, 0, 0, SLPM62343, "SLPM-62343"}},
    // THE 外科医
    {0x22BF40, {DIRECT_READ, 0, 0, SLPM66344<0x22BF40, 0x22BF6F, 0x22BF9E>, SLPM62509, "SLPM-62509"}},
    // THE 娘育成シミュレーション
    {0x132234, {0, 0, 0, SLPM62375, 0, "SLPM-62375"}},
    // THE 恋愛アドベンチャー ～BITTERSWEET FOOLS～
    {0x16C798, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM62207, "SLPM-62207"}},
    // THE 呪いのゲーム
    {0x128D58, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s1), 0, 0, 0, "SLPS-25581"}}, //@mills
    // ドラゴンクエストⅤ 天空の花嫁
    {0x745A7C, {DIRECT_READ, 0, 0, 0, SLPM65555, "SLPM-65555"}},
    // プリンセスナイトメア
    {0x3E1960, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-66973"}},
    // Routes PE
    {0x175D48, {USING_CHAR, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPS-25727"}},
    // Drastic Killer
    {0x1AC6040, {DIRECT_READ, 0, 0, 0, SLPS25870, std::vector<const char *>{"SLPS-25870", "SLPS-25871"}}},
    // カラフルBOX ～to LOVE～
    {0xD1A970, {DIRECT_READ, 0, 0, 0, SLPM65589, "SLPM-65589"}},
    // PIZZICATO POLKA ～縁鎖現夜～
    {0x1DA6C0, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55170, "SLPM-65611"}},
    // なついろ ～星屑のメモリー～
    {0x16D22C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s0), 0, 0, SLPM65785, "SLPM-65785"}},
    // こころの扉 初回限定版 [コレクターズエディション]
    {0x12A508, {0, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPS-25348"}},
    // センチメンタルプレリュード
    {0x1653680, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPS-25395"}},
    // 蒼のままで・・・・・・
    {0x2DB2B0, {DIRECT_READ, 0, 0, 0, SLPM65736, "SLPM-65736"}},
    // 片神名 ～喪われた因果律～
    {0x1CF65c, {DIRECT_READ, 0, 0, 0, SLPM65762, "SLPM-65762"}},
    // 双恋—フタコイ—
    {0x18A4F8, {USING_CHAR, 0, 0, SLPS25409, 0, "SLPS-25409"}},
    // ラブルートゼロ KissKiss☆ラビリンス
    {0x2E8368, {DIRECT_READ, 0, 0, 0, SLPS25604, "SLPM-55149"}},
    // ふしぎ遊戯 朱雀異聞
    {0xF7294C, {DIRECT_READ, 0, 0, 0, FSLPM65997, std::vector<const char *>{"SLPM-66998", "SLPM-66999"}}},
    // ふしぎ遊戯 玄武開伝 外伝 鏡の巫女
    {0x17975E5, {DIRECT_READ, 0, 0, 0, FSLPM65997, std::vector<const char *>{"SLPM-66023", "SLPM-66024"}}}, // &&
    // きまぐれストロベリーカフェ
    {0x2151f0, {DIRECT_READ, 0, 0, SLPM66344<0x2151f0, 0x215215, 0x21523a>, 0, "SLPM-65381"}},
    // Yo-Jin-Bo ～運命のフロイデ～
    {0x20EE00, {FULL_STRING, PCSX2_REG_OFFSET(t4), 0, 0, SLPM66543, "SLPM-66543"}},
    // 永遠のアセリア −この大地の果てで−
    {0x141A80, {0, PCSX2_REG_OFFSET(t7), 0, 0, SLPS25468, "SLPS-25468"}},
    // IZUMO コンプリート
    {0x12DD1C, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPM65832, "SLPM-65832"}},
    // 新世紀エヴァンゲリオン 綾波育成計画 with アスカ補完計画
    {0xF2AA20, {DIRECT_READ, 0, 0, 0, 0, "SLPM-65334"}},
    // 新世紀エヴァンゲリオン 鋼鉄のガールフレンド2nd
    {0x126BC4, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65867, "SLPM-65867"}},
    // 何処へ行くの、あの日 ～光る明日へ…～
    {0x219A2C, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65866, "SLPM-65866"}},
    // 月は切り裂く ～探偵 相楽恭一郎～
    {0x19722F5, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-65895"}},
    // すい～とし～ずん
    {0x20B810, {DIRECT_READ, 0, 0, 0, SLPS25483, "SLPS-25483"}},
    // ナチュラル2 -DUO- 桜色の季節 DXパック
    {0x132150, {0, PCSX2_REG_OFFSET(s3), 0, 0, SLPM65771, "SLPM-65771"}},
    // マビノ×スタイル
    {0x4DC238, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-65941"}},
    // Dear My Friend ～Love like powdery snow～
    {0x16EA9C, {0, PCSX2_REG_OFFSET(s0), 0, 0, SLPM66052, "SLPM-65918"}},
    // 初恋-first kiss- 初回限定版
    {0x2133F8, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM66026, "SLPM-66026"}},
    // for Symphony ～with all one's heart～
    {0x2AFEF0, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPS-25506"}},
    // ホームメイド ～終の館～
    {0x16CBB4, {0, PCSX2_REG_OFFSET(s0), 0, 0, SLPM66052, "SLPM-65962"}},
    // まじかる☆ている ～ちっちゃな魔法使い～
    {0x17F3A8, {DIRECT_READ, 0, 0, 0, SLPM66861, "SLPM-65964"}},
    {0x110DA0, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM65964, "SLPM-65964"}},
    // Like Life an hour
    {0x1AE51C, {0, PCSX2_REG_OFFSET(t0), 0, 0, SLPM65887, "SLPM-65887"}},
    // らぶドル ～Lovely Idol～
    {0x190888, {DIRECT_READ, 0, 0, 0, 0, "SLPM-65968"}},
    // スクールランブル ねる娘は育つ。
    {0x18C0A0, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25540, "SLPS-25540"}},
    // 巫女舞 ～永遠の想い～
    {0x165E38, {0, PCSX2_REG_OFFSET(s2), 0, 0, SLPM66052, "SLPM-66052"}},
    // 雪語り リニューアル版
    {0x4152C0, {DIRECT_READ, 0, 0, 0, SLPM66458, "SLPS-25482"}},
    // ラムネ ～ガラスびんに映る海～ 初回限定版
    {0x256070, {DIRECT_READ, 0, 0, 0, SLPM66458, "SLPM-66083"}},
    // 双恋島 恋と水着のサバイバル！
    {0x15C5E8, {0, PCSX2_REG_OFFSET(s4), 0, 0, 0, "SLPS-25543"}},
    // 極上生徒会
    {0x1DB1A60, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-66086"}},
    // しろがねの鳥籠
    {0x424710, {DIRECT_READ | CODEC_UTF8, 0, 0, 0, SLPM66150, "SLPM-66150"}},
    // 星界の戦旗
    {0x60300C, {DIRECT_READ, 0, 0, SLPM66344<0x60300C, 0x6030EC, 0x6031CC>, SLPM65937, "SLPM-65937"}},
    // ふしぎの海のナディア
    {0x330D08, {DIRECT_READ, 0, 0, SLPM66344<0x330D08, 0x330D36, 0x330D64>, SLPM66112, "SLPM-66112"}},
    // ルーンプリンセス 初回限定版
    {0x11AA2C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(t5), 0, 0, SLPM66157, "SLPM-66157"}},
    // 式神の城 七夜月幻想曲
    {0x1722E8, {0, PCSX2_REG_OFFSET(s4), 0, 0, NewLineCharFilterA, "SLPM-66069"}},
    // ふぁいなりすと
    {0x167428, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s2), 0, 0, SLPM66254, "SLPM-66254"}},
    // メタルウルフREV
    {0x125830, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM65552, "SLPM-65552"}},
    // ジュエルスオーシャン Star of Sierra Leone
    {0x115CB8, {0, PCSX2_REG_OFFSET(s2), 0, 0, SLPM66245, "SLPM-66245"}},
    // 闇夜にささやく ～探偵 相楽恭一郎～
    {0x186AB6C, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66296"}},
    // 魔法先生ネギま！ 課外授業 乙女のドキドキ・ビーチサイド
    {0x2A1CF8, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM66329, "SLPM-66329"}},
    // e'tude prologue ～揺れ動く心のかたち～
    {0x2EF2C0, {DIRECT_READ, 0, 0, 0, SLPS25617, "SLPS-25617"}},
    // 高円寺女子サッカー 1st stage限定版
    {0x53FA10, {CODEC_UTF8 | DIRECT_READ, 0, 0, 0, SLPM66331, "SLPM-66331"}},
    // つよきす ～Mighty Heart～
    {0x99A124, {DIRECT_READ, 0, 0, 0, SLPM66408, "SLPM-66408"}},
    // ローゼンメイデン ドゥエルヴァルツァ
    {0x2178C4, {0, PCSX2_REG_OFFSET(t0), 0, 0, SLPM66357, "SLPM-66357"}},
    // F～ファナティック～
    {0x102748, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(t2), 0, 0, 0, std::vector<const char *>{"SLPM-65296", "SLPM-65297"}}}, //@mills
    // 想いのかけら ～Close to ～
    {0xC28066, {DIRECT_READ, 0, 0, 0, SLPM25257, "SLPS-25257"}}, //@mills
    // 舞-HiME 運命の系統樹
    {0x4AEE40, {DIRECT_READ, 0, 0, 0, 0, "SLPS-25508"}}, //@mills
    // 桜華 ～心輝かせる桜～
    {0x16AABC, {0, PCSX2_REG_OFFSET(s1), 0, 0, SLPM66406, "SLPM-66406"}},
    // ギャラクシーエンジェルⅡ ～絶対領域の扉～
    {0x1529DC3, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-66243"}},
    // 魂響 ～御霊送りの詩～
    {0x1D344D0, {DIRECT_READ, 0, 0, 0, SLPM66757, "SLPM-66433"}},
    // あそびにいくヨ！ ～ちきゅうぴんちのこんやくせんげん～
    {0x1A80F42, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66457"}},
    // スクールランブル二学期 恐怖の(?)夏合宿！ 洋館に幽霊現る！？ お宝を巡って真っ向勝負!!!の巻
    {0x19C8D4, {DIRECT_READ, 0, 0, 0, 0, "SLPS-25669"}},
    // あやかしびと -幻妖異聞録-
    {0x23F138, {DIRECT_READ, 0, 0, 0, SLPM66491, "SLPM-66491"}},
    // Strawberry Panic！
    {0x1E53908, {DIRECT_READ | CODEC_UTF16, 0, 0, 0, SLPS25612, "SLPS-25612"}},
    // パルフェ Chocolat Second Style
    {0x1E0C7Fb, {DIRECT_READ, 0, 0, 0, SLPM66398, "SLPM-66398"}},
    // レッスルエンジェルス SURVIVOR
    {0x7EA530, {DIRECT_READ, 0, 0, 0, SLPM66239, "SLPM-66239"}},
    // _summer##
    {0x15EDDC, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM66460, "SLPM-66460"}},
    // 鳥篭の向こうがわ
    {0x12B96C, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25668, "SLPS-25668"}},
    // 龍刻 Ryu-Koku
    {0x1E15280, {DIRECT_READ, 0, 0, 0, FSLPM66045, "SLPM-66534"}},
    // 夢見師
    {0x1AD96C, {DIRECT_READ, 0, 0, 0, SLPM66861, "SLPM-66618"}},
    // 乙女の事情
    {0x1B090C, {DIRECT_READ, 0, 0, 0, SLPM66861, "SLPM-66507"}},
    // 神様家族 応援願望
    {0x1293AC, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM66499, "SLPM-66499"}},
    // Gift -prism-
    {0x4B5A50, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-66530"}},
    // 女子高生 GAME'S-HIGH！
    {0x12A5445, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66495"}},
    // 世界ノ全テ ～two of us～
    {0x1C0F98, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55156, "SLPM-66544"}},
    // ホワイトブレス～絆～
    {0x1EC6018, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-66607"}},
    // 保健室へようこそ
    {0x1A0510, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66440"}},
    // I”s Pure
    {0xDADAF8, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66570"}},
    // REC☆ドキドキ声優パラダイス☆
    {0x16BA7B2, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66565"}},
    // すくぅ～る らぶっ！～恋と希望のメトロノーム～
    {0x14FE48, {0, 0, 0, SLPM66641, 0, "SLPM-66641"}},
    // 「ラブ★コン ～パンチDEコント～」[通常版]
    {0x18B810, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM66470, "SLPM-66470"}},
    // 蒼い空のネオスフィア ～ナノカ・フランカ発明工房記2～
    {0x1AEEB4B, {DIRECT_READ, 0, 0, 0, SLPS25749, "SLPS-25749"}},
    // 智代アフター ～It's a Wonderful Life～ CS Edition
    {0x58E7C5, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66611"}},
    // はぴねす！でらっくす
    {0x1A13B4, {DIRECT_READ, 0, 0, 0, SLPS25719, "SLPS-25719"}},
    // ひぐらしのなく頃に祭
    {0x1E0697C, {DIRECT_READ, 0, 0, 0, SLPM66620, "SLPM-66620"}},
    // きると ～貴方と紡ぐ夢と恋のドレス～
    {0x113470, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM66734, "SLPM-66734"}},
    // シムーン 異薔薇戦争 封印のリ・マージョン
    {0x1D3D178, {DIRECT_READ, 0, 0, 0, SLPS25689, "SLPS-25689"}},
    // お嬢様組曲 -Sweet Concert-
    {0x116E34, {0, PCSX2_REG_OFFSET(t5), 0, 0, SLPM66726, "SLPM-66726"}},
    // まじしゃんず・あかでみい
    {0x2DB307, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPS-25775"}},
    // 許嫁
    {0x1B22E4, {DIRECT_READ, 0, 0, 0, SLPM66861, "SLPM-66732"}},
    // 魔女っ娘ア・ラ・モードⅡ ～魔法と剣のストラグル～
    {0x549F50, {DIRECT_READ, 0, 0, 0, SLPM66755, "SLPM-66755"}},
    // Que ～エンシェントリーフの妖精～
    {0x8A2488, {DIRECT_READ, 0, 0, 0, SLPM66757, "SLPM-66757"}},
    // IZUMO零 ～横濱あやかし絵巻～
    {0x657790, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66764"}},
    // 夜刀姫斬鬼行 -剣の巻-
    {0x10BC0C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(t0), 0, 0, SLPM65786, "SLPM-66598"}},
    // キャッスルファンタジア アリハト戦記
    {0x127184, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPM66605, "SLPM-66605"}},
    // 月面兎兵器ミーナ -ふたつのPROJECT M-
    {0x394E3C, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66754"}},
    // プリンセスコンチェルト
    {0x389920, {0, 0, 0, SLPM66285, 0, "SLPM-66285"}},
    // 妖鬼姫伝 ～あやかし幻灯話～
    {0xD103A2, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66826"}},
    // StarTRain -your past makes your future-
    {0x18E980, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66879"}},
    // カラフルアクアリウム～My Little Mermaid～
    {0x9D9804, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66805"}},
    // 熱帯低気圧少女
    {0x1B4044, {DIRECT_READ, 0, 0, 0, SLPM66861, "SLPM-66861"}},
    // ぷりサガ～プリンセスをさがせ～
    {0x114128, {0, PCSX2_REG_OFFSET(s2), 0, 0, SLPM55016, "SLPM-66890"}},
    // 最終試験くじら−Alive− //SLPM-66809
    // 水夏A.S+ Eternal Name //SLPM-66787
    {0x1FFE8C0, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, std::vector<const char *>{"SLPM-66809", "SLPM-66787"}}},
    // プリンセスメーカー5
    {0x19B5D4, {0, PCSX2_REG_OFFSET(v0), 0, 0, SLPM66918, "SLPM-66918"}},
    // School Days L×H
    {0x1421AC, {0, PCSX2_REG_OFFSET(v1), 0, 0, 0, "SLPM-67015"}},
    // IZUMO2 学園狂想曲 ダブルタクト
    {0xDDC80E, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66908"}},
    // 君が主で執事が俺で～お仕え日記～
    {0x1EF66E0, {DIRECT_READ, 0, 0, 0, FSLPM55195, "SLPM-66933"}},
    // Φなる・あぷろーち 2 ～1st priority～
    {0x1B64F4, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66942"}},
    // 12RIVEN - the Ψcliminal of integral -
    {0x1D3DDB0, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-66901"}},
    // 吸血奇譚 ムーンタイズ
    {0x2B1780, {DIRECT_READ, 0, 0, 0, SLPM66919, "SLPM-66919"}},
    // true tears～トゥルーティアーズ～
    {0x564568, {DIRECT_READ, 0, 0, 0, SLPM66935, "SLPM-66935"}},
    // プリズム・アーク -AWAKE-
    {0x173F94, {0, PCSX2_REG_OFFSET(s1), 0, 0, 0, "SLPM-66846"}},
    // 終末少女幻想アリスマチック Apocalypse
    {0x1BCA7D0, {DIRECT_READ, 0, 0, 0, SLPM66997, "SLPM-66997"}},
    // ほしがりエンプーサ
    {0x3649D0, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPM-66969"}},
    // ほしフル～星の降る街～
    {0x6F0B28, {DIRECT_READ, 0, 0, SLPM66344<0x6F0B28, 0x6F0B5D, 0x6F0B92>, 0, "SLPM-66920"}},
    // H2Oプラス
    {0xD88890, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66921"}},
    // Lの季節2 ～Invisible Memories～
    {0x1D43970, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-55009"}},
    // アオイシロ
    {0xB2F560, {DIRECT_READ, 0, 0, 0, SLPM66958, "SLPM-66958"}},
    // よつのは ～a journey of sincerity～
    {0x114218, {0, PCSX2_REG_OFFSET(s2), 0, 0, SLPM55016, "SLPM-55016"}},
    // 白銀のソレイユ Contract to the future 未来への契約
    {0x1FFD934, {DIRECT_READ, 0, 0, 0, SLPS25897<3>, "SLPM-55026"}},
    // Sugar+Spice！ ～あの子のステキな何もかも～
    {0x64508E, {DIRECT_READ, 0, 0, 0, SLPM55047, "SLPM-55047"}},
    // シークレットゲーム -KILLER QUEEN-
    {0x1BC90C0, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55028"}},
    // レッスルエンジェルス サバイバー2
    {0xEAC080, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-55058"}},
    // 夢見白書 ～Second Dream～
    {0x1B3EC4, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55071"}},
    // Scarlett ～日常の境界線～
    {0x4906D9, {DIRECT_READ, 0, 0, 0, SLPM55079, "SLPM-55079"}},
    // 恋する乙女と守護の楯
    {0x13294C, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55098, "SLPM-55098"}},
    // 大奥記
    {0x1BF050, {0, 0, 0, SLPM66441, 0, "SLPM-66441"}},
    // Piaキャロットへようこそ！！G.P. ～学園プリンセス～
    {0x23AF40, {DIRECT_READ, 0, 0, 0, SLPM55102, "SLPM-55102"}},
    // Piaキャロットへようこそ！！3 ～round summer～
    {0x11f960, {0, 0, 0, SLPS025221, 0, "SLPS-25221"}},
    // Clear ～新しい風の吹く丘で～
    {0x1D0C580, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55136"}},
    // ヒャッコ よろずや事件簿！
    {0x17B6D4, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55159, "SLPM-55159"}},
    // トリガーハート エグゼリカ エンハンスド
    {0x324694, {0, PCSX2_REG_OFFSET(s0), 0, 0, SLPM55052, "SLPM-55052"}},
    // Memories Off Duet ～1st & 2nd Stories～
    {0xA929BC, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPS-25226"}},
    // Memories Off ～それから～
    {0xB9B400, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-65610"}},
    // Memories Off ～それから again～
    {0x1E03CF0, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-66352"}},
    // Memories Off AfterRain vol.1 折鶴
    {0xC49B80, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-65857"}},
    // Memories Off AfterRain Vol.2 想演
    {0xC49D00, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-65903"}},
    // Memories Off #5 とぎれたフィルム
    {0x1F34FE0, {DIRECT_READ, 0, 0, 0, SLPM66146, std::vector<const char *>{"SLPM-66146", "SLPM-66147"}}},
    // Memories Off #5 encore
    {0x1D4E270, {DIRECT_READ, 0, 0, 0, SLPM66791, "SLPM-66791"}},
    // Memories Off 6 ～T-Wave～
    {0x1A1528, {0, PCSX2_REG_OFFSET(s3), 0, 0, SLPM55197, "SLPM-66988"}},
    // Memories Off 6 Next Relation
    {0x17F334, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPM55197, "SLPM-55197"}},
    // Your Memories Off ～Girls Style～
    {0x1DC840, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55170, "SLPM-66928"}},
    // メモオフみっくす
    {0x1943860, {DIRECT_READ, 0, 0, 0, SLPS25278, "SLPS-25278"}},
    // メルティブラッド アクトレスアゲイン
    {0x853710, {DIRECT_READ, 0, 0, 0, SLPM55184, "SLPM-55184"}},
    // つよきす2学期 ～Swift Love～
    {0x19E41C, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55154, "SLPM-55154"}},
    // Sweet Honey Coming [DXパック]
    {0x1DDB4D0, {DIRECT_READ, 0, 0, 0, SLPM55185, "SLPM-55185"}},
    // お掃除戦隊くりーんきーぱー H
    {0x14658A4, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-55220"}},
    // 顔のない月 Select story
    {0xB3FCDC, {DIRECT_READ, 0, 0, 0, 0, "SLPM-62784"}},
    // ef - A Fairy Tale of the Two.
    {0xA10588, {DIRECT_READ, 0, 0, 0, SLPM55240, "SLPM-55240"}},
    // スズノネセブン！～Rebirth Knot～
    {0x1FF9A70, {DIRECT_READ, 0, 0, 0, FSLPM55195, "SLPM-55243"}},
    // 萌え萌え2次大戦（略）☆デラックス
    {0x1ACF30, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPM55156, "SLPS-25896"}},
    // 萌え萌え2次大戦(略)2[chu～♪]
    {0x1A2690, {0, PCSX2_REG_OFFSET(t4), 0, 0, NewLineCharFilterA, "SLPS-25956"}},
    // ストライクウィッチーズ あなたとできること
    {0x10A948, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(a0), 0, 0, 0, "SLPM-55174"}},
    // 恋姫†夢想 ～ドキッ☆乙女だらけの三国志演義～
    {0x66C5C0, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPM-55068"}},
    // 真・恋姫†夢想 ～乙女繚乱☆三国志演義～
    {0xBC9740, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPM-55288"}},
    // 神曲奏界ポリフォニカ
    {0x1239C8, {0, PCSX2_REG_OFFSET(s0), 0, 0, SLPM66743, "SLPM-66743"}},
    // 神曲奏界ポリフォニカ 0～4話フルパック
    {0x3B56F0, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66977"}},
    // 神曲奏界ポリフォニカ THE BLACK -EPSODE 1 & 2 BOX EDITION-
    {0x309570, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55095"}},
    // 神曲奏界ポリフォニカ ３&４話完結編
    {0x38A8B0, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66909"}},
    // 神曲奏界ポリフォニカ アフタースクール
    {0x32A3F0, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55270"}},
    // 戦極姫 ～戦乱に舞う乙女達～
    {0x13C16C, {0, 0, 0, SLPM55225, 0, "SLPM-55225"}},
    // 戦極姫2・炎 ～百華、戦乱辰風の如く～
    {0x1C5D7C, {0, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPM-55278"}},
    // 花と乙女に祝福を ～春風の贈り物～
    {0x109C5C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(a1), 0, 0, SLPM65786, "SLPM-55263"}},
    // Monochrome (モノクローム)
    {0x4B7A60, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-65682"}},
    // Missing Blue
    {0x12A80C, {0, 0, 0, SLPS25051, 0, std::vector<const char *>{"SLPS-25039", "SLPS-25051"}}}, //@mills
    // 四八 （仮）
    {0x17529C, {0, 0, 0, SLPS25759, 0, "SLPS-25759"}}, //@mills
    // かまいたちの夜2 ～監獄島のわらべ唄～
    {0x111C78, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPS-25135"}}, //@mills
    // かまいたちの夜x3 三日月島事件の真相
    {0x112830, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(v0), 0, 0, 0, "SLPM-66452"}}, //@mills
    // 桃華月憚 ～光風の陵王～
    {0x29AB3C, {0, 0, 0, 0, 0, "SLPM-55200"}},
    // 夏色の砂時計
    {0x205554, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(v1), 0, 0, 0, std::vector<const char *>{"SLPM-65136", "SLPM-65125", "SLPS-25026"}}},
    // なついろ ～星屑のメモリー～
    {0x16D230, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s0), 0, 0, SLPM65786, "SLPM-65786"}},
    // 夏色小町【一日千夏】
    {0x2AB318, {DIRECT_READ, 0, 0, 0, SLPM65355, std::vector<const char *>{"SLPM-65355", "SLPM-65356"}}},
    // SDガンダム - G GENERATION WARS
    {0x4BF474, {0, PCSX2_REG_OFFSET(a1), 0, 0, SLPS25941, "SLPS-25941"}},
    {0x51B59C, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPS25941_2, "SLPS-25941"}},
    // 風雨来記
    {0x1FFACA0, {DIRECT_READ, 0, 0, 0, SLPM66458, "SLPM-66458"}},
    // 風雨来記2
    {0x259400, {0, PCSX2_REG_OFFSET(a2), 0, 0, SLPM66163, "SLPM-66163"}},
    // あかね色に染まる坂 ぱられる
    {0x126660, {0, PCSX2_REG_OFFSET(v1), 0, 0, SLPM55006, "SLPM-55006"}},
    // 赤川次郎ミステリー月の光　 ～沈める鐘の殺人～
    {0x118150, {USING_CHAR | CODEC_ANSI_BE, PCSX2_REG_OFFSET(a0), 0, 0, 0, "SLPS-20196"}}, //@mills
    // 最終電車
    {0x1264EC, {0, 0, 0, SLPS25081, 0, "SLPS-25081"}}, //@mills
    // 夏夢夜話
    {0x7689BC, {DIRECT_READ, 0, 0, 0, SLPS25276, "SLPS-25276"}},
    // マイネリーベ 優美なる記憶
    {0x19BF230, {DIRECT_READ, 0, 0, 0, SLPM65684, "SLPM-65684"}},
    // マイネリーベⅡ ～誇りと正義と愛～
    {0x1FFD0DC, {DIRECT_READ, 0, 0, 0, SLPM66247, "SLPM-66247"}},
    // 幻想水滸伝V
    {0x24CB94, {0, PCSX2_REG_OFFSET(a3), 0, 0, NewLineCharFilterA, std::vector<const char *>{"SLPM-66286", "SLPM-66170", "SLPM-74238"}}},
    // セパレイトハーツ (Separate Hearts)
    {0x1F63320, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-66298"}}, //@mills
    // アカイイト
    {0x136800, {0, PCSX2_REG_OFFSET(t0), 0, 0, FSLPM66136, "SLPM-65732"}},
    // Nana
    {0x15036C, {0, PCSX2_REG_OFFSET(a3), 0, 0, FSLPM65914, "SLPM-65914"}},
    // CLANNAD - ゲオオンラインストア
    {0x14AC38, {0, PCSX2_REG_OFFSET(s4), 0, 0, FSLPM66302, "SLPM-66302"}},
    // 苺ましまろ
    {0x1439F4, {0, PCSX2_REG_OFFSET(s1), 0, 0, FSLPS25547, "SLPS-25547"}},
    // ブラッドプラス ワン ナイト キス
    {0x267B58, {0, PCSX2_REG_OFFSET(a3), 0, 0, FSLPS25677, "SLPS-25677"}},
    {0x268260, {0, PCSX2_REG_OFFSET(a3), 0, 0, FSLPS25677, "SLPS-25677"}},
    // プリンセスラバー！ Eternal Love For My Lady
    {0x92748C, {DIRECT_READ, 0, 0, 0, FSLPM55195, "SLPM-55195"}},
    // 破滅のマルス
    {0x308460, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-65997"}},
    // フレンズ ～青春の輝き～
    {0x456048, {DIRECT_READ, 0, 0, 0, 0, "SLPS-25385"}},
    // SAMURAI 7
    {0x190FDac, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66399"}},
    // 高円寺女子サッカー
    {0x53FA10, {DIRECT_READ | CODEC_UTF8, 0, 0, 0, FSLPM66332, "SLPM-66332"}},
    // 銀魂 銀さんと一緒！ボクのかぶき町日記
    {0x8DA13A, {DIRECT_READ, 0, 0, 0, SLPS25809, "SLPS-25809"}},
    // 好きなものは好きだからしょうがない！！ -FIRST LIMIT & TARGET†NIGHTS- Sukisho！ Episode ＃01+＃02
    {0x268CE9, {DIRECT_READ, 0, 0, SLPS20394<0x268CE9, 0x268D2A, 0x268D6B, 0x268DAC>, 0, "SLPS-20352"}}, //[ディスク 1]
    {0x1010dc, {FULL_STRING, PCSX2_REG_OFFSET(a2), 0, 0, SLPS20353, "SLPS-20353"}},                      //[ディスク 2]
    // 好きなものは好きだからしょうがない！！ -RAIN- Sukisyo！ Episode #03
    {0x2AF161, {DIRECT_READ, 0, 0, SLPS20394<0x2AF161, 0x2AFAA8, 0x2AEFA4, 0x2AEFE5>, 0, "SLPS-20394"}},
    // ドラスティックキラー
    {0x1AC5D40, {DIRECT_READ, 0, 0, 0, SLPL25871, "SLPS-25871"}},
    {0x1AC6970, {DIRECT_READ, 0, 0, 0, SLPL25871, "SLPS-25871"}},
    // うたわれるもの 散りゆく者への子守唄
    {0x50574C, {DIRECT_READ, 0, 0, 0, SLPS25679, std::vector<const char *>{"SLPS-25678", "SLPS-25679"}}},
    // Only you リベルクルス ドラマCD付き
    {0x461F38, {DIRECT_READ, 0, 0, SLPS25150, 0, "SLPS-25150"}},
    // D.C.P.S. ～ダ・カーポ～ プラスシチュエーション
    {0x114384, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM65400, "SLPM-65400"}},
    // D.C.Ⅱ P.S. ～ダ・カーポⅡ～ プラスシチュエーション DXパック
    {0x10daf8, {FULL_STRING, PCSX2_REG_OFFSET(a1), 0, 0, 0, "SLPM-66922"}},
    // D.C. ～ダ・カーポ～ the Origin
    {0x517688, {DIRECT_READ, 0, 0, 0, SLPM66905, "SLPM-66905"}},
    // D.C.I.F. ～ダ・カーポ～イノセント・フィナーレ～
    {0x114068, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM55156, "SLPM-55156"}},
    // D.C.F.S. ～ダ・カーポ～ フォーシーズンズ DXパック
    {0x112A98, {0, PCSX2_REG_OFFSET(a0), 0, 0, SLPM66225, "SLPM-66225"}},
    // Soul Link EXTENSION
    {0x1E14A3C, {DIRECT_READ, 0, 0, 0, SLPM66437, "SLPM-66437"}},
    // デ・ジ・キャラット ファンタジー エクセレント
    {0x10E2C80, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-65396"}},
    // I/O
    {0xF0BF80, {DIRECT_READ, 0, 0, 0, SLPM66272, "SLPM-66272"}},
    // シークレット・オブ・エヴァンゲリオン
    {0x842E48, {DIRECT_READ, 0, 0, 0, SLPS25897<2>, "SLPM-66569"}},
    // PANDORA ～君の名前を僕は知る～
    {0x1690C50, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-55269"}},
    // 学園アリス ～きらきら★メモリーキッス～
    {0x711FC0, {DIRECT_READ, 0, 0, 0, FSLPM66293, "SLPM-66293"}},
    // After...～忘れえぬ絆～
    {0x15DA4c, {DIRECT_READ, 0, 0, 0, SLPS25897<1>, "SLPM-65481"}},
    // いつか、届く、あの空に。 ～陽の道と緋の昏と～ //SLPM-66858
    // ゼロの使い魔 夢魔が紡ぐ夜風の幻想曲 //SLPS-25830
    {0x1FFD900, {DIRECT_READ, 0, 0, 0, SLPM66858, std::vector<const char *>{"SLPM-66858", "SLPS-25830"}}},
    // ゼロの使い魔 迷子の終止符と幾千の交響曲
    {0x1FFD934, {DIRECT_READ, 0, 0, 0, SLPS25897_1, "SLPS-25897"}},
    // ゼロの使い魔 小悪魔と春風の協奏曲
    {0x1C0E38, {0, 0, 0, SLPS25709, NewLineCharFilterA, "SLPS-25709"}},
    // スキップ・ビート
    {0x1CF70F0, {DIRECT_READ, 0, 0, 0, SLPM55170, "SLPM-55170"}},
    // Myself;Yourself
    {0x1443e8, {0, 0, 0, SLPM66892, 0, std::vector<const char *>{"SLPM-66891", "SLPM-66892"}}},   // &&
    {0x13F1F8, {0, 0, 0, SLPM66892_1, 0, std::vector<const char *>{"SLPM-66891", "SLPM-66892"}}}, // &&
    // Myself; Yourself それぞれのfinale
    {0x1C785A8, {DIRECT_READ, 0, 0, 0, 0, "SLPM-55163"}},
    // ARIA The ORIGINATION ～蒼い惑星のエルシエロ～
    {0x10F8488, {DIRECT_READ, 0, 0, 0, SLPM66352, "SLPM-55014"}},
    // ARIA The NATURAL ～遠い記憶のミラージュ～
    {0x1137428, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66536"}},
    // 猛獣使いと王子様
    {0x16681E0, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-55264"}},
    // 120円の春
    {0x1CEAF56, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPM-65843"}},
    // ゲームになったよ！ドクロちゃん～健康診断大作戦～
    {0x1B9Bbec, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66186"}},
    // 地獄少女 澪縁
    {0x2A078F, {DIRECT_READ, 0, 0, 0, NewLineCharFilterA, "SLPM-55213"}},
    // エーデルブルーメ
    {0x46631C, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66975"}},
    // セキレイ ～未来からのおくりもの～
    {0x4639C5, {DIRECT_READ, 0, 0, 0, SLPM55227, "SLPM-55227"}},
    // Fate/stay night[Realta Nua]
    {0x2C0DD5, {DIRECT_READ, 0, 0, 0, 0, "SLPM-66513"}},
    // アルトネリコ 世界の終わりで詩い続ける少女
    {0xC3FC8C, {DIRECT_READ, 0, 0, 0, SLPS25604, "SLPS-25604"}},
    // アルトネリコ 世界の終わりで詩い続ける少女 [PlayStation2 the Best]
    {0xC3F6CC, {DIRECT_READ, 0, 0, 0, SLPS25604, "SLPS-73249"}},
    // アルトネリコ2 世界に響く少女たちの創造詩
    {0xAF15BC, {DIRECT_READ, 0, 0, 0, SLPS25604, "SLPS-25819"}},
    // アルトネリコ2 世界に響く少女たちの創造詩 [PlayStation2 the Best]
    {0xAF1B3C, {DIRECT_READ, 0, 0, 0, SLPS25604, "SLPS-73263"}},
    // CLOCK ZERO ～終焉の一秒～
    {0x1A07855, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-55281"}},
    // ToHeart2
    {0x20AB10, {DIRECT_READ, 0, 0, SLPS25414, 0, "SLPS-25414"}},
    // 仔羊捕獲ケーカク！ スイートボーイズライフ
    {0x911CA2, {DIRECT_READ, 0, 0, 0, FSLPM65997, "SLPM-66582"}},
    // Palais de Reine
    {0xB9DDC4, {DIRECT_READ, 0, 0, SLPM66817, 0, "SLPM-66817"}},
    // 東京魔人學園外法帖血風録
    {0xFA73EC, {DIRECT_READ, 0, 0, SLPS25379, 0, std::vector<const char *>{"SLPS-25378", "SLPS-25379"}}},
    // エリュシオン～永遠のサンクチュアリ～
    {0x312FDC, {DIRECT_READ, 0, 0, SLPS25220, 0, "SLPS-25220"}},
    // 純情ロマンチカ ～恋のドキドキ大作戦
    {0x83907A, {DIRECT_READ, 0, 0, 0, SLPS25809, "SLPS-25902"}},
    // 今日からマ王！はじマりの旅 [プレミアムBOX]
    {0x356FB0, {DIRECT_READ | CODEC_UTF8, 0, 0, 0, SLPS25662, "SLPS-25662"}},
    // 今日からマ王！ 眞マ国の休日
    {0x3428D0, {DIRECT_READ | CODEC_UTF8, 0, 0, 0, SLPS25801, "SLPS-25801"}},
    // 遙かなる時空の中で ～八葉抄～
    {0x1AD28C, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, SLPM66127X, SLPM65957, "SLPM-65957"}},
    // 遙かなる時空の中で 夢の浮橋
    {0x1ECF7C, {0, PCSX2_REG_OFFSET(s4), 0, 0, SLPM55138F, "SLPM-55138"}},
    // 遙かなる時空の中で 舞一夜
    {0x1c04ec, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(a3), 0, 0, FSLPM66127, "SLPM-66548"}},
    // 遙かなる時空の中で3
    {0x24CAE8, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(t7), 0, 0, FSLPM66127, std::vector<const char *>{"SLPM-65834", "SLPM-65849", "SLPM-65850"}}},
    {0x24CA50, {0, PCSX2_REG_OFFSET(a1), 0, SLPM66127X, FSLPM66127, std::vector<const char *>{"SLPM-65834", "SLPM-65849", "SLPM-65850"}}},
    // 遙かなる時空の中で3 運命の迷宮
    {0x1FD73C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(t7), 0, 0, FSLPM66127, std::vector<const char *>{"SLPM-66344", "SLPM-66347", "SLPM-66348"}}}, // 开场
    {0x1FD6A0, {0, PCSX2_REG_OFFSET(a1), 0, SLPM66127X, FSLPM66127, std::vector<const char *>{"SLPM-66344", "SLPM-66347", "SLPM-66348"}}},
    // 遙かなる時空の中で3 十六夜記 Harukanaru Toki no Naka de 3 - Izayoiki
    {0x25882C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(t7), 0, 0, FSLPM66127, std::vector<const char *>{"SLPM-66099", "SLPM-66100", "SLPM-66127"}}},
    {0x258790, {0, PCSX2_REG_OFFSET(a1), 0, SLPM66127X, FSLPM66127, std::vector<const char *>{"SLPM-66099", "SLPM-66100", "SLPM-66127"}}},
    // 遙かなる時空の中で4
    {0x1B043C, {USING_CHAR | DATA_INDIRECT, PCSX2_REG_OFFSET(s1), 0, 0, FSLPM66127, "SLPM-66952"}},
    {0x1B0360, {0, PCSX2_REG_OFFSET(a1), 0, SLPM66127X, FSLPM66127, "SLPM-66952"}},
    // 空色の風琴 ～Remix～
    {0x1A9238, {DIRECT_READ, 0, 0, 0, SLPS25395, "SLPM-65848"}},
    {0x10c324, {FULL_STRING, PCSX2_REG_OFFSET(a0), 0, 0, SLPS25395, "SLPM-65848"}},
};

extern void pcsx2_load_functions(std::unordered_map<DWORD, emfuncinfo> &m)
{
    for (auto i = 0; i < ARRAYSIZE(emfunctionhooks_1); i++)
    {
        m.emplace(emfunctionhooks_1[i].addr, emfunctionhooks_1[i].info);
    }
}