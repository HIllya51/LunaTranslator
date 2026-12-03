#include "GameMaker.h"

bool InsertGameMakerHook()
{

    /*
     * Sample games:
     *   VA-11 Hall A
     */
    const BYTE bytes[] = {
        0x85, 0xF6, // test esi,esi
        0x74, XX,   // je "VA-11 Hall A.exe"+D5014
        0x85, 0xC0, // test eax,eax
        0x74, XX,   // je "VA-11 Hall A.exe"+D5014
        0x50,       // push eax
        0x56        // push esi          << hook here
    };
    enum
    {
        addr_offset = sizeof(bytes) - 1
    };

    ULONG range = min(processStopAddress - processStartAddress, MAX_REL_ADDR);
    ULONG addr = MemDbg::findBytes(bytes, sizeof(bytes), processStartAddress, processStartAddress + range);
    if (!addr)
    {
        return false;
    }

    HookParam hp;
    hp.address = addr + addr_offset;
    hp.offset = regoffset(eax);
    hp.type = USING_STRING | NO_CONTEXT;
    hp.filter_fun = [](TextBuffer *buffer, HookParam *hp)
    {
        // string_pos also sees each intermediate script-command expansion.
        // Keep the completed text rather than emitting every tagged stage.
        static const std::regex script_command(
            R"(\[(XS|C|STOPLIP|SHOW|E|P|SHAKE|V|RES|ECHO|ANNA|HIDEALL|DON2|DON1|CRASH|SHOWF|CHANNEL|CHANGE|SOUND|FRAME|CHAT|SILENCE|CREDITSFADE|BOOM|RUM|BANG|STELLA):[^\[\]\r\n]*\])");
        const auto text = buffer->viewA();
        if (std::regex_search(text.begin(), text.end(), script_command))
            return buffer->clear();
        CharFilter(buffer, '#');
        Utf8TypeChecker(buffer, hp);
    };

    return NewHook(hp, "GameMaker");
}

bool GameMaker::attach_function()
{
    return InsertGameMakerHook();
}