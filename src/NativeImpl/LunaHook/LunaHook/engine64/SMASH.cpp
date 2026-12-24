#include "SMASH.h"
namespace
{
    // 剧本文字的路径：KAGParser 文本块处理器 → 包装函数 → KAGTextLayer 覆写的 TextLayerBase::setText(const char *utf8, ...)
    // （TextLayerBase 虚表第 5 项，调用为 call qword ptr [rax+20h]）。包装函数：
    //   mov r10,rcx ; mov r8,[剧本管理器单例] ; lea rcx,[r8+6B8h] ; mov r8,rdx(文本) ; mov rdx,r10 ; call [rax+20h]
    // 所有写入消息层的文本（含「」拆分后的片段、UI 字符串）都经过这里，r8/rdx 为 NUL 结尾的 UTF-8 字符串。
    // exe 的 .text 在磁盘上是加密的（启动时由 .bind 节的 stub 解密），特征码只能在内存里搜索。
    bool hookSetText()
    {
        BYTE bytes[] = {
            0x48, 0x89, 0x5C, 0x24, 0x10, // mov [rsp+10h],rbx
            0x48, 0x89, 0x74, 0x24, 0x18, // mov [rsp+18h],rsi
            0x48, 0x89, 0x7C, 0x24, 0x20, // mov [rsp+20h],rdi
            0x55,                       // push rbp
            0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57,
            0x48, 0x8D, 0x6C, 0x24, XX, // lea rbp,[rsp+XX]
            0x48, 0x81, 0xEC, XX4,      // sub rsp,imm32
            0x45, 0x8B, 0xF9,          // mov r15d,r9d
            0x49, 0x8B, 0xF8,          // mov rdi,r8        <- text
            0x4C, 0x8B, 0xEA,          // mov r13,rdx
            0x48, 0x8B, 0xD9,          // mov rbx,rcx
            0x33, 0xF6,                // xor esi,esi
            0x40, 0x38, 0xB1, XX4,     // cmp byte ptr [rcx+XX],sil
            0x74, XX,                  // je short
            0x48, 0x8B, 0x01,          // mov rax,[rcx]
            0x33, 0xD2,                // xor edx,edx
            0xFF, 0x50, 0x30,          // call qword ptr [rax+30h]
        };
        auto addr = MemDbg::findBytes(bytes, sizeof(bytes), processStartAddress, processStopAddress);
        if (!addr)
            return false;
        addr = MemDbg::findEnclosingAlignedFunction(addr);
        if (!addr)
            return false;
        HookParam hp;
        hp.address = addr;
        hp.type = CODEC_UTF8 | USING_STRING | FULL_STRING | EMBED_ABLE | EMBED_AFTER_NEW | NO_CONTEXT;
        hp.offset = regoffset(r8);
        return NewHook(hp, "smash");
    }
    bool hookSetTextWrapper()
    {
        // 备用：调用 setText 的包装函数本身，rdx 为同一段文本
        BYTE bytes[] = {
            0x48, 0x89, 0x5C, 0x24, 0x08, // mov [rsp+8],rbx
            0x57,                       // push rdi
            0x48, 0x83, 0xEC, 0x30,     // sub rsp,30h
            0x4C, 0x8B, 0xD1,          // mov r10,rcx
            0x4C, 0x8B, 0x05, XX4,     // mov r8,[rip+XX]   ; 剧本管理器单例
            0x4D, 0x85, 0xC0,          // test r8,r8
            0x74, XX,                  // je short
            0x49, 0x8D, 0x88, XX4,     // lea rcx,[r8+6B8h] ; TextLayerBase 子对象
            0x48, 0x8B, 0x1D, XX4,     // mov rbx,[rip+XX]
            0x48, 0x85, 0xDB,          // test rbx,rbx
            0x74, XX,                  // je short
            0xF0, 0xFF, 0x43, 0x08,    // lock inc dword ptr [rbx+8]
            0x48, 0x8B, 0x1D, XX4,     // mov rbx,[rip+XX]
            0x4C, 0x8B, 0x05, XX4,     // mov r8,[rip+XX]
            0x4C, 0x89, 0x44, 0x24, 0x20, // mov [rsp+20h],r8
            0x48, 0x89, 0x5C, 0x24, 0x28, // mov [rsp+28h],rbx
            0x48, 0x8B, 0x01,          // mov rax,[rcx]
            0x45, 0x0F, 0xB6, 0x88, XX4, // movzx r9d,byte ptr [r8+XX]
            0x4C, 0x8B, 0xC2,          // mov r8,rdx        <- text
            0x49, 0x8B, 0xD2,          // mov rdx,r10
            0xFF, 0x50, 0x20,          // call qword ptr [rax+20h]
        };
        auto addr = MemDbg::findBytes(bytes, sizeof(bytes), processStartAddress, processStopAddress);
        if (!addr)
            return false;
        HookParam hp;
        hp.address = addr;
        hp.type = CODEC_UTF8 | USING_STRING | FULL_STRING | EMBED_ABLE | EMBED_AFTER_NEW | NO_CONTEXT;
        hp.offset = regoffset(rdx);
        return NewHook(hp, "smash");
    }
}
bool SMASH::attach_function()
{
    return hookSetText() || hookSetTextWrapper();
}
