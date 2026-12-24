
// Fate/stay night REMASTERED (fsn2-win64vc14-release.exe)
// 引擎：smash 框架（fuzz, Inc.）。exe 通过 null-ge-win64vc14-release-dynamic.dll 的 bindGameEngine 绑定引擎，
// 根目录带 smashboot.dat；剧本系统是 KAGParser 的移植（krkrz 命名空间），文字最终经 KAGTextLayer 画到消息层。
class SMASH : public ENGINE
{
public:
    SMASH()
    {
        check_by = CHECK_BY::FILE_ANY;
        check_by_target = check_by_list{L"null-ge-*-dynamic.dll", L"smashboot.dat"};
        is_engine_certain = false;
    };
    bool attach_function();
};
