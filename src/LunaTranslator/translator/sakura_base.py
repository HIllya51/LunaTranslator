from translator.basetranslator import basetrans, GptTextWithDict, GptDict
import requests
from urllib.parse import urlsplit, urlunsplit
from myutils.utils import APIType, common_list_models
from myutils.proxy import getproxy
from translator.gptcommon import (
    createheaders,
    common_create_gpt_data,
    parsestreamresp,
    common_parse_normal_response,
)
from language import Languages
import NativeUtils
from gui.customparams import *


def _maybe_override_local_llama_port(url: str):
    if not url:
        return url
    url = url.strip()
    parsed = urlsplit("http://" + url if "://" not in url else url)
    host = (parsed.hostname or "").lower()
    if host not in ("127.0.0.1", "localhost"):
        return url
    port = NativeUtils.GetProcessListenPort("llama-server.exe")
    if not port:
        return url
    userinfo = ""
    if parsed.username is not None:
        userinfo = parsed.username
        if parsed.password is not None:
            userinfo += ":" + parsed.password
        userinfo += "@"
    hostpart = parsed.hostname
    if ":" in hostpart:
        hostpart = "[" + hostpart + "]"
    netloc = "{}{}:{}".format(userinfo, hostpart, port)
    return urlunsplit(
        (parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment)
    )


def list_models(typename, regist: dict):
    """同 gptcommon.list_models，但本类翻译时会用
    _maybe_override_local_llama_port 猜测本地 llama-server 的实际
    端口——模型列表也要走同样的地址，否则本地部署时列表拉取失败。"""

    return common_list_models(
        getproxy(("fanyi", typename)),
        APIType(
            _maybe_override_local_llama_port(regist["API接口地址"]())
        ),
        regist.get("SECRET_KEY", lambda: "")().split("|")[0],
    )


class TS(basetrans):

    def result_cache_key(self, src, tgt, sentence):
        __ = {}
        __.update(self.rawconfig)
        if "modellistcache" in __:
            __.pop("modellistcache")
        return (
            src,
            tgt,
            sentence,
            str(__),
        )

    def __init__(self, typename):
        super().__init__(typename)
        self.maybeuse = {}
        self.context = []
        self.contextReal = []
        self.__model = None

    def make_gpt_dict_text(self, gpt_dict: GptDict, needinfo=True, split="->"):
        gpt_dict_text_list = []
        for gpt in gpt_dict:
            src = gpt.src

            dst = self.checklangzhconv(self.srclang, gpt.dst)
            info = self.checklangzhconv(self.srclang, gpt.info)

            if info and needinfo:
                single = "{}{}{} #{}".format(src, split, dst, info)
            else:
                single = "{}{}{}".format(src, split, dst)
            gpt_dict_text_list.append(single)

        gpt_dict_raw_text = "\n".join(gpt_dict_text_list)
        return gpt_dict_raw_text

    def _gpt_common_parse_context_2(
        self, messages: list, context, contextnum, ja=False, native=False
    ):
        msgs: "list[str]" = []
        self._gpt_common_parse_context(msgs, context, contextnum)
        __ja, __zh = [], []
        for i, _ in enumerate(msgs):
            [__zh, __ja][i % 2 == 0].append(_.strip())
        if __ja:
            if ja:
                messages.append(
                    {
                        "role": "user",
                        "content": ("" if native else "将下面的日文文本翻译成中文：")
                        + "\n".join(__ja),
                    }
                )
            messages.append({"role": "assistant", "content": "\n".join(__zh)})

    def sakura_make_messages(
        self, contextnum, prompt_version, query, gpt_dict: GptDict = None
    ):
        if prompt_version == "SakuraLLM v0.9":
            messages = [
                {
                    "role": "system",
                    "content": "你是一个轻小说翻译模型，可以流畅通顺地以日本轻小说的风格将日文翻译成简体中文，并联系上下文正确使用人称代词，不擅自添加原文中没有的代词。",
                }
            ]
            self._gpt_common_parse_context_2(messages, self.context, contextnum)
            messages.append(
                {"role": "user", "content": "将下面的日文文本翻译成中文：" + query}
            )
        elif prompt_version == "SakuraLLM v0.10":
            messages = [
                {
                    "role": "system",
                    "content": "你是一个轻小说翻译模型，可以流畅通顺地使用给定的术语表以日本轻小说的风格将日文翻译成简体中文，并联系上下文正确使用人称代词，注意不要混淆使役态和被动态的主语和宾语，不要擅自添加原文中没有的代词，也不要擅自增加或减少换行。",
                }
            ]
            self._gpt_common_parse_context_2(messages, self.context, contextnum)
            gpt_dict_raw_text = self.make_gpt_dict_text(gpt_dict)
            content = (
                "根据以下术语表（可以为空）：\n"
                + gpt_dict_raw_text
                + "\n\n"
                + "将下面的日文文本根据上述术语表的对应关系和备注翻译成中文："
                + query
            )
            messages.append({"role": "user", "content": content})
        elif prompt_version == "SakuraLLM v1.0":
            messages = [
                {
                    "role": "system",
                    "content": "你是一个轻小说翻译模型，可以流畅通顺地以日本轻小说的风格将日文翻译成简体中文，并联系上下文正确使用人称代词，不擅自添加原文中没有的代词。",
                }
            ]
            self._gpt_common_parse_context_2(messages, self.context, contextnum, True)
            if gpt_dict:
                content = (
                    "根据以下术语表（可以为空）：\n"
                    + self.make_gpt_dict_text(gpt_dict)
                    + "\n"
                    + "将下面的日文文本根据对应关系和备注翻译成中文："
                    + query
                )
            else:
                content = "将下面的日文文本翻译成中文：" + query
            messages.append({"role": "user", "content": content})
        elif prompt_version in ("GalTransl", "SakuraLLM v1.5"):
            messages = [
                {
                    "role": "system",
                    "content": (
                        "你是一个视觉小说翻译模型，可以通顺地使用给定的术语表以指定的风格将日文翻译成简体中文，并联系上下文正确使用人称代词，注意不要混淆使役态和被动态的主语和宾语，不要擅自添加原文中没有的特殊符号，也不要擅自增加或减少换行。"
                        if prompt_version == "GalTransl"
                        else "你是一个日本二次元领域的日语翻译模型，可以流畅通顺地以日本轻小说/漫画/Galgame的风格将日文翻译成简体中文，并联系上下文正确使用人称代词，不擅自添加原文中没有的代词。"
                    ),
                }
            ]
            __gptdict = self.make_gpt_dict_text(gpt_dict)
            __msg = []
            self._gpt_common_parse_context_2(
                __msg, self.context, contextnum, True, True
            )
            __msg = __msg[1]["content"] if __msg else ""
            content = (
                (("历史翻译：" + __msg + "\n\n") if __msg else "")
                + (
                    (
                        "参考以下术语表（可为空，格式为src->dst #备注）\n"
                        + __gptdict
                        + "\n\n"
                    )
                    if __gptdict
                    else ""
                )
                + ("根据以上术语表的对应关系和备注，" if __gptdict else "")
                + ("结合历史剧情和上下文，" if __msg else "")
                + "将下面的文本从日文翻译成简体中文：\n"
                + query
            )
            messages.append({"role": "user", "content": content})
        return messages

    def index_make_messages(self, query, gpt_dict: GptDict = None):
        src = self.srclang_1.zhsname
        tgt = self.tgtlang_1.zhsname
        pairs = "、".join(
            "{}→{}".format(
                item.src, self.checklangzhconv(self.srclang, item.dst))
            for item in gpt_dict or []
            if item.src and item.dst
        )
        if not (pairs):
            content = (
                "请将以下{}文本翻译为{}，直接输出翻译结果，"
                "不要进行任何解释。\n\n{}".format(src, tgt, query)
            )
        else:
            constraints = []
            constraints.append(
                    "1. 【硬性要求】专名/术语对照: " + pairs)
            constraints.append(
                    " 2. 【注意】保持流畅通顺的日本轻小说的风格")   
            content = (
                "请将以下{}{}翻译成{}，并且严格遵循所有约束要求。\n\n"
                "【源文】\n{}\n\n"
                "【约束要求】\n{}\n\n"
                "只输出译文，不要有任何额外说明。".format(
                    src, "文本", tgt, query, "\n".join(constraints))
            )
        return [{"role": "user", "content": content}]

    def hymt2_make_messages(self, contextnum, query, gpt_dict: GptDict = None):
        if not gpt_dict:
            if self.tgtlang_1 in (Languages.Chinese, Languages.TradChinese):
                messages = [
                    {
                        "role": "user",
                        "content": "将以下文本翻译成{},注意只需要输出翻译后的结果,不要额外解释:\n\n{}".format(
                            self.tgtlang_1.engname, query
                        ),
                    }
                ]
            else:
                messages = [
                    {
                        "role": "user",
                        "content": "Translate the following text into {}. Note that you should only output the translated result without any additional explanation:\n\n{}".format(
                            self.tgtlang_1.engname, query
                        ),
                    }
                ]
        else:
            if self.tgtlang_1 in (Languages.Chinese, Languages.TradChinese):
                messages = [
                    {
                        "role": "user",
                        "content": """参考下面的翻译：
{}
将以下文本翻译为{}，注意只需要输出翻译后的结果，不要额外解释：\n\n{}""".format(
                            self.make_gpt_dict_text(gpt_dict, False, "翻译成"),
                            self.tgtlang_1.zhsname,
                            query,
                        ),
                    }
                ]
            else:
                messages = [
                    {
                        "role": "user",
                        "content": """Reference the following translations:
{}
Translate the following text into {}. Note that you must ONLY output the translated result without any additional explanation:\n\n{}""".format(
                            self.make_gpt_dict_text(
                                gpt_dict, False, " translates to "),
                            self.tgtlang_1.engname,
                            query,
                        ),
                    }
                ]
        if contextnum and len(self.contextReal):
            l = min(contextnum, len(self.contextReal) // 2)
            messages = self.contextReal[-2 * l :] + messages
        return messages

    def make_messages(self, prompt_version: str, query, gpt_dict: GptDict = None):
        contextnum = (
            self.config["append_context_num"] if self.config["use_context"] else 0
        )
        if prompt_version == "auto":
            sysprompt = self._gptlike_createsys(None, None)
            messages = [{"role": "system", "content": sysprompt}]
            messages.append({"role": "user", "content": query})
            self.needzhconv = False
        elif prompt_version == "GalTransl" or prompt_version.startswith("SakuraLLM"):
            messages = self.sakura_make_messages(
                contextnum, prompt_version, query, gpt_dict
            )
            self.needzhconv = True
        elif prompt_version in ("Hy-MT2", "Hy-MT3"):
            messages = self.hymt2_make_messages(contextnum, query, gpt_dict)
            self.needzhconv = False
        elif prompt_version == "Index-Translate":
            messages = self.index_make_messages(query, gpt_dict)
            self.needzhconv = False
        return messages

    def maybedetectprompttype(self, prompt_version):
        if prompt_version != "auto":
            return prompt_version
        for m in (self.config["model"], self.__model):
            if (not m) or (m == "sukinishiro"):
                continue
            mlow = m.lower()
            if "hy-mt2" in mlow:
                return "Hy-MT2"
            if "hy-mt3" in mlow:
                return "Hy-MT3"
            if "index-translate" in mlow:
                return "Index-Translate"
            if "galtransl" in mlow:
                return "GalTransl"
            if "sakura" in mlow:
                if "qwen3-v1.5" in mlow:
                    return "SakuraLLM v1.5"
                if "qwen2.5-v1.0" in mlow:
                    return "SakuraLLM v1.0"
                if "v0.10" in mlow:
                    return "SakuraLLM v0.10"
                if "v0.9" in mlow:
                    return "SakuraLLM v0.9"
        return prompt_version

    def translate(self, query_: GptTextWithDict):
        self.checkempty("API接口地址")

        gpt_dict = query_.dictionary
        apitype = APIType(
            _maybe_override_local_llama_port(self.config.get("API接口地址", ""))
        )
        prompt_version = self.maybedetectprompttype(self.config["prompt_version_1"])
        query = (
            query_.rawtext if prompt_version != "SakuraLLM v0.9" else query_.parsedtext
        )

        messages = self.make_messages(prompt_version, query, gpt_dict=gpt_dict)

        extrabody, extraheader = getcustombodyheaders(
            self.config.get("customparams"), **locals()
        )
        usingstream = self.config["流式输出"]

        headers = createheaders(
            apitype,
            "",
            self.maybeuse,
            self.proxy,
            extraheader,
        )
        _json = common_create_gpt_data(self.config, messages, extrabody)
        response = self.proxysession.post(
            apitype.finalurl(), headers=headers, json=_json, stream=usingstream
        )
        getmodelhook = []
        try:
            if usingstream:
                respmessage = yield from parsestreamresp(
                    apitype,
                    response,
                    True,
                    False,
                    self.config["model"],
                    getmodelhook=getmodelhook,
                )
            else:
                respmessage = common_parse_normal_response(
                    response, apitype, hidethinking=True, getmodelhook=getmodelhook
                )
                yield respmessage
        except requests.exceptions.RequestException:
            raise ValueError("无法连接，可能未正确部署Sakura模型")
        self.__model = getmodelhook[0] if getmodelhook else self.config["model"]
        if not (query.strip() and respmessage.strip()):
            return
        self.context.append(query_.rawtext)
        self.context.append(respmessage)
        self.contextReal.append({"role": "user", "content": query_.rawtext})
        self.contextReal.append({"role": "assistant", "content": respmessage})
