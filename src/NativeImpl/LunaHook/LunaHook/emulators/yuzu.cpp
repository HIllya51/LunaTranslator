#include "yuzu.h"
#include "yuzu_1.h"
#include "JIT_Keeper.hpp"

namespace
{
    auto idxDescriptor = 2;
    auto idxEntrypoint = 3;

    uintptr_t getRegisterBlock()
    {
        // Dynarmic::Backend::X64::EmitX64::RegisterBlock
        auto RegisterBlockSig1 = "E8 ?? ?? ?? ?? 4? 8B ?? 4? 8B ?? 4? 8B ?? E8 ?? ?? ?? ?? 4? 89?? 4? 8B???? ???????? 4? 89?? ?? 4? 8B?? 4? 89";
        auto RegisterBlock = find_pattern(RegisterBlockSig1, processStartAddress, processStopAddress);
        if (RegisterBlock)
        {
            auto beginSubSig1 = "CC 40 5? 5? 5?";
            auto subs = find_pattern(beginSubSig1, RegisterBlock - 0x400, RegisterBlock);
            if (subs)
                return subs + 1;
        }

        auto PatchSig1 = "4????? 4????? 4????? FF?? ?? 4????? ?? 4????? 75 ?? 4????? ?? 4????? ?? 4?";
        auto Patch = find_pattern(PatchSig1, processStartAddress, processStopAddress);
        if (Patch)
        {
            BYTE sig3[] = {0x48, 0x83, 0xec, XX, 0x48};
            auto subs = reverseFindBytes(sig3, sizeof(sig3), Patch - 0x80, Patch, 0, true);
            if (subs)
            {
                idxDescriptor = 1;
                idxEntrypoint = 2;
                return subs;
            }
        }

        // citron-neo 2026-04-17
        BYTE sig3[] = {
            0xff, 0x50, 0x10,
            0x48, 0x8B, XX, XX, XX,
            0x48, 0x83, 0xfa, 0x0f,
            0x76, XX,
            0x48, 0x8b, XX, XX, XX,
            0x48, 0xff, 0xc2,
            0x48, 0x81, 0xfa, 0x00, 0x10, 0x00, 0x00,
            0x72, XX,
            0x48, 0x8b, 0x48, 0xf8,
            0x48, 0x2b, 0xc1,
            0x48, 0x83, 0xe8, 0x08,
            0x48, 0x83, 0xf8, 0x1f,
            0x77, XX,
            0x48, 0x83, 0xc2, 0x27,
            0xeb, XX,
            0xb9, 0x05, 0x00, 0x00, 0x00,
            0xcd, 0x29 // int 29, 约等于invoke_watson
        };
        RegisterBlock = MemDbg::findBytes(sig3, sizeof(sig3), processStartAddress, processStopAddress);
        if (RegisterBlock)
        {
            auto addr = MemDbg::findEnclosingAlignedFunction(RegisterBlock, 0x40);
            if (addr)
                return addr;
        }

        BYTE sig4[] = {
            // Eden-Windows-v0.0.4-rc3-amd64-msvc-standard
            0xff, 0x50, 0x10,
            0x48, 0x8B, XX, XX, XX,
            0x48, 0x83, 0xfa, 0x0f,
            0x76, XX,
            0x48, 0x8b, XX, XX, XX,
            0x48, 0xff, 0xc2,
            0x48, 0x8b, 0xc1,
            0x48, 0x81, 0xfa, 0x00, 0x10, 0x00, 0x00,
            0x72, XX,
            0x48, 0x8b, 0x49, 0xf8,
            0x48, 0x83, 0xc2, 0x27,
            0x48, 0x2b, 0xc1,
            0x48, 0x83, 0xe8, 0x08,
            0x48, 0x83, 0xf8, 0x1f,
            0x76, XX,
            0X45, 0x33, 0xc9,
            0x48, XX4, XX4,
            0x45, 0x33, 0xc0,
            0x33, 0xd2,
            0x33, 0xc9,
            0xff, 0x15 //_invoke_watson
        };

        BYTE sig5[] = {
            // Eden-Windows-v0.2.0-amd64-msvc-standard
            0xff, 0x50, 0x10,
            0x48, 0x8B, XX, XX, XX,
            0x48, 0x83, 0xf8, 0x10,
            0x72, XX,
            0x48, 0x8b, XX, XX, XX,
            0x48, 0x8d, 0x50, 0x01,
            0x48, 0x81, 0xfa, 0x00, 0x10, 0x00, 0x00,
            0x72, XX,
            0x4c, 0x8b, 0x41, 0xf8,
            0x48, 0x83, 0xc1, 0xf8,
            0x4c, 0x29, 0xc1,
            0x48, 0x83, 0xf9, 0x20,
            0x73, XX,
            0X48, 0x83, 0xc0, 0x28,
            0x48, 0x89, 0xc2,
            0x4c, 0x89, 0xc1,
            0xe8, XX4};

        BYTE sig6[] = {
            // Eden-Windows-ef22d01ad2-amd64-msvc-standard
            0xff, 0x50, 0x10,
            0x48, 0x8B, XX, XX, XX,
            0x48, 0x83, 0xf8, 0x10,
            0x72, XX,
            0x48, 0x8b, XX, XX, XX,
            0x48, 0x8d, 0x50, 0x01,
            0x48, 0x81, 0xfa, 0x00, 0x10, 0x00, 0x00,
            0x72, XX,
            0x4c, 0x8b, 0x41, 0xf8,
            0x48, 0x83, 0xc1, 0xf8,
            0x4c, 0x29, 0xc1,
            0x48, 0x83, 0xf9, 0x20,
            0x0f, 0x83, XX4,
            0X48, 0x83, 0xc0, 0x28,
            0x48, 0x89, 0xc2,
            0x4c, 0x89, 0xc1,
            0xe8, XX4};
        RegisterBlock = MemDbg::findBytes(sig4, sizeof(sig4), processStartAddress, processStopAddress);
        if (!RegisterBlock)
            RegisterBlock = MemDbg::findBytes(sig5, sizeof(sig5), processStartAddress, processStopAddress);
        if (!RegisterBlock)
            RegisterBlock = MemDbg::findBytes(sig6, sizeof(sig6), processStartAddress, processStopAddress);
        if (RegisterBlock)
        {
            auto addr = MemDbg::findEnclosingAlignedFunction(RegisterBlock, 0x40);
            if (addr)
                return addr;
            BYTE ff[] = {0x40, 0x53, 0x55, 0x56, 0x57}; // Eden-Windows-v0.0.4-amd64-msvc-standard
            addr = reverseFindBytes(ff, sizeof(ff), RegisterBlock - 0x40, RegisterBlock, 0, true);
            if (addr)
                return addr;
        }
        return 0;
    }

    std::unordered_map<DWORD, emfuncinfo> emfunctionhooks;

    struct GameInfo
    {
        std::string name{""};
        uint64_t id{0};
        std::string version{""};
        uint32_t eden_startup_addr_offset = 0;
    } game_info;
    bool checkiscurrentgame(const emfuncinfo &em)
    {
        if ((game_info.version.size()) && game_info.name.size() && (game_info.id != 0))
        {
            // 判断是有效的info
            auto checkversion = (em._version == 0) || (std::string(em._version) == (game_info.version));
            bool checkid;

            auto visitf = [&](auto &&_ids)
            {
                using T = std::decay_t<decltype(_ids)>;
                if constexpr (std::is_same_v<T, uint64_t>)
                {
                    checkid = _ids == game_info.id;
                }
                else if constexpr (std::is_same_v<T, std::vector<uint64_t>>)
                {
                    checkid = std::any_of(_ids.begin(), _ids.end(), [=](uint64_t _id)
                                          { return _id == game_info.id; });
                }
            };
            std::visit(visitf, em._id);

            return checkid && checkversion;
        }
        else
        {
            // 加载游戏后在hook，没有办法获取id。
            // 标题里没有id，只有version，没啥必要判断了，直接true得了。
            return true;
        }
    }
}
namespace
{
    std::string ull2hex(uint64_t u)
    {
        std::stringstream num;
        num << std::uppercase
            << std::hex
            << std::setw(16)
            << std::setfill('0')
            << u;
        return num.str();
    }
}
namespace
{
    bool LOG_INFO()
    {
        // 其中，部分版本的target是放在string_view里的，部分版本的target是个裸char*指针。
        static const char target[] = "Booting game: {:016X} | {} | {}";
        auto addr = MemDbg::findBytes(target, sizeof(target), processStartAddress, processStopAddress);
        if (!addr)
            return false;
        auto laddr = MemDbg::find_leaorpush_addr(addr, processStartAddress, processStopAddress);
        if (!laddr)
            return false;
        /*
.text:0000000140B117B2 48 8D 05 67 EB 51 00                          lea     rax, aBootingGame016 ; "Booting game: {:016X} | {} | {}"
.text:0000000140B117B9 48 89 44 24 28                                mov     qword ptr [rsp+420h+var_3F8], rax
.text:0000000140B117BE 48 8D 05 DB EA 51 00                          lea     rax, aBootgame  ; "BootGame"
.text:0000000140B117C5 48 89 44 24 20                                mov     [rsp+420h+Reserved], rax
.text:0000000140B117CA 41 B9 5B 08 00 00                             mov     r9d, 85Bh
.text:0000000140B117D0 4D 8B C2                                      mov     r8, r10
.text:0000000140B117D3 B2 02                                         mov     dl, 2
.text:0000000140B117D5 B1 52                                         mov     cl, 52h ; 'R'
.text:0000000140B117D5                               ;   } // starts at 140B11600
.text:0000000140B117D7                               ;   try {
.text:0000000140B117D7 E8 44 55 73 FF                                call    sub_140246D20
        */
        BYTE sig[] = {
            0xb2, XX,
            0xb1, XX,
            0xe8, XX4};
        BYTE sig2[] = {
            0xb1, XX,
            0xb2, XX,
            0x41, 0xB9, XX4,
            0xe8, XX4};
        BYTE sig3[] = {
            0xb2, 0x02,
            0x48, 0x89, XX, XX, XX,
            0x4c, 0x89, XX, XX, XX,
            0x48, XX4, XX4,
            0xe8, XX4};
        auto addr1 = MemDbg::findBytes(sig, sizeof(sig), laddr, laddr + 0x100);
        auto addr2 = MemDbg::findBytes(sig2, sizeof(sig2), laddr, laddr + 0x100);
        auto addr3 = MemDbg::findBytes(sig3, sizeof(sig3), laddr, laddr + 0x100);
        addr = (addr1 && addr2) ? max(addr1, addr2) : (addr1 ? addr1 : addr2);
        addr = addr ? addr : addr3;
        if (!addr)
            return false;
        int ver = addr == addr2 ? 1 : (addr == addr1 ? 0 : 2);
        HookParam hp;
        if (ver == 0)
        {
            hp.address = addr + 9 + *(int *)(addr + 5);
            hp.user_value = *(char *)(addr + 1) | ((*(char *)(addr + 3)) << 8);
        }
        else if (ver == 1)
        {
            hp.address = addr + 2 + 2 + 6 + 5 + *(int *)(addr + 2 + 2 + 6 + 1);
            hp.user_value = *(char *)(addr + 3) | ((*(char *)(addr + 1)) << 8);
        }
        else if (ver == 2)
        {
            hp.address = addr + 2 + 5 + 5 + 9 + 5 + *(int *)(addr + 2 + 5 + 5 + 9 + 1);
        }
        hp.text_fun = [](hook_context *context, HookParam *hp, TextBuffer *buffer, uintptr_t *split)
        {
            if (hp->user_value && (((uint8_t)context->argof(2) | ((uint8_t)context->argof(1) << 8)) != hp->user_value))
                return;
            auto loadinfo = (char *)context->argof(5);
            if (strcmp("BootGame", loadinfo))
                return;
            loadinfo = (char *)context->argof(6);
            if (!((strcmp(target, loadinfo) == 0) ||
                  ((!IsBadReadPtr(*(char **)loadinfo, sizeof(target))) &&
                   (strcmp(target, *(char **)loadinfo) == 0))))
                return;
            auto param = (uint64_t *)context->argof(7);

            auto args = (uint64_t *)param[1];
            uint64_t title_id;
            std::string title_name, title_version;

            const auto uidrange = 0x0100000000000000ull;
            if (args[0] > uidrange && !IsBadReadPtr((LPVOID)args[2], args[3]) && !IsBadReadPtr((LPVOID)args[4], args[5]))
            {
                title_id = args[0];
                title_name = std::string((const char *)args[2], args[3]);
                title_version = std::string((const char *)args[4], args[5]);
            }
            else if (args[3] > uidrange && !IsBadReadPtr((LPVOID)args[4], args[5]) && !IsBadReadPtr((LPVOID)args[6], args[7]))
            {
                // Eden-Windows-ef22d01ad2-amd64-msvc-standard
                title_id = args[3];
                title_name = std::string((const char *)args[4], (size_t)args[5]);
                title_version = std::string((const char *)args[6], (size_t)args[7]);
            }

            title_name = title_name.substr(0, title_name.size() - sizeof("(64-bit)")); // const auto instruction_set_suffix = is_64bit ? tr("(64-bit)") : tr("(32-bit)");
            game_info = GameInfo{title_name, title_id, title_version};
            if (game_info.id)
            {
                Msg::EmuGameInfo(ull2hex(game_info.id).c_str(), game_info.name.c_str(), game_info.version.c_str());
            }
            jitaddrclear();
        };
        return NewHook(hp, "LOG_INFO");
    }
}
namespace
{
    void NS_CheckEmAddrHOOKable(uint32_t em_address, uintptr_t entrypoint)
    {
        auto found = emfunctionhooks.find(em_address);
        if (found == emfunctionhooks.end())
            return;
        auto op = found->second;
        if (!(checkiscurrentgame(op)))
            return;

        HookParam hpinternal;
        hpinternal.address = entrypoint;
        hpinternal.emu_addr = em_address; // 用于生成hcode
        hpinternal.type = NO_CONTEXT | BREAK_POINT | op.type;
        if (!(op.type & USING_CHAR))
            hpinternal.type |= USING_STRING;
        hpinternal.codepage = 932;
        hpinternal.text_fun = op.hookfunc;
        hpinternal.filter_fun = op.filterfun;
        hpinternal.offset = op.offset;
        hpinternal.padding = op.padding;
        hpinternal.jittype = JITTYPE::YUZU;

        std::string ids;
        auto visitf = [&](auto &&_ids)
        {
            using T = std::decay_t<decltype(_ids)>;
            if constexpr (std::is_same_v<T, uint64_t>)
            {
                ids = ull2hex(_ids);
            }
            else if constexpr (std::is_same_v<T, std::vector<uint64_t>>)
            {
                if (std::any_of(_ids.begin(), _ids.end(), [=](uint64_t _id)
                                { return _id == game_info.id; }))
                {
                    ids = ull2hex(game_info.id);
                }
                else
                {
                    ids = ull2hex(_ids[0]);
                }
            }
        };
        std::visit(visitf, op._id);

        NewHook(hpinternal, ids.c_str());
    }
}
struct NSGameInfoC
{
    GameInfo info;
    bool load()
    {
        game_info = std::move(info);
        if (game_info.id)
        {
            Msg::EmuGameInfo(ull2hex(game_info.id).c_str(), game_info.name.c_str(), game_info.version.c_str());
        }
        return true;
    }
    void save()
    {
        info = std::move(game_info);
    }
};
// template <typename T1, typename T2>
// void vectorpairAsmap(const std::array<T1> &, std::unordered_map<T2> &)
// {
// }

bool yuzu::attach_function1()
{
    auto RegisterBlock = getRegisterBlock();
    if (!RegisterBlock)
        return false;
    yuzu_load_functions(emfunctionhooks);
    JIT_Keeper<NSGameInfoC>::CreateStatic(NS_CheckEmAddrHOOKable);
    if (!LOG_INFO())
        return false;
    HookParam hp;
    hp.address = RegisterBlock;
    hp.user_value = (decltype(hp.user_value))this;
    hp.text_fun = [](hook_context *context, HookParam *hp, TextBuffer *buffer, uintptr_t *split)
    {
        auto descriptor = context->argof(idxDescriptor + 1); // r8
        auto entrypoint = context->argof(idxEntrypoint + 1); // r9
        if (!entrypoint)
            return;
        auto em_address = *(uint64_t *)descriptor;
        auto type = (yuzu *)hp->user_value;
        if (type->iscitron_neo)
        {
            // citron neo的蜜汁修改。example: ひめひび -Princess Days-
            // 旧版citron没有这个问题。但为了省事，就这样了吧。
            if (em_address < 0x80000000 && em_address > 0x700000)
                em_address -= 0x500000;
        }
        else if (type->isedenv0_0_4_rc2_above)
        {
            if (em_address & 0xfff != 0)
            {
                // 非初始化启动。
                hp->text_fun = nullptr;
                return;
            }
            if (game_info.eden_startup_addr_offset == 0)
            {
                if (em_address >= 0x80000000)
                {
                    game_info.eden_startup_addr_offset = em_address - 0x80000000;
                }
                else if (em_address >= 0x200000)
                {
                    game_info.eden_startup_addr_offset = em_address - 0x200000;
                }
            }
            em_address = em_address - game_info.eden_startup_addr_offset;
        }
        static bool starttrace = true;
        if ((!starttrace) && WinKey::isKeyShiftPressed())
        {
            Msg::Log("start trace");
            starttrace = true;
        }
        if (starttrace)
            jitaddraddr(em_address, entrypoint, JITTYPE::YUZU);
        NS_CheckEmAddrHOOKable(em_address, entrypoint);
        delayinsertNewHook(em_address);
    };
    return NewHook(hp, "RegisterBlock");
}
bool yuzu::attach_function()
{
    if (!attach_function1())
        Msg::EmuWarning(TR[EMUVERSIONUNSUPPORT]);
    return true;
}
