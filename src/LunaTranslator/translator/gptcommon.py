from translator.basetranslator import basetrans, GptTextWithDict, GptDict
import json, requests, hmac, hashlib, NativeUtils, re, functools
from datetime import datetime, timezone
from myutils.utils import (
    APIType,
    common_list_models,
    common_parse_normal_response,
    common_parse_gemini_response_text,
    common_create_gemini_request,
    common_create_gpt_data,
)
from myutils.proxy import getproxy
from language import Languages
from gui.customparams import getcustombodyheaders


def list_models(typename, regist: dict):
    return common_list_models(
        getproxy(("fanyi", typename)),
        APIType(regist["API接口地址"]()),
        regist.get("SECRET_KEY", lambda: "")().split("|")[0],
    )


def stream_event_parser(response: requests.Response):

    for response_data in response.iter_lines(decode_unicode=True):
        response_data = response_data.strip()
        if not response_data:
            continue
        if not response_data.startswith("data: "):
            continue
        response_data = response_data[6:]
        if response_data == "[DONE]":
            break
        try:
            json_data: dict = json.loads(response_data)
        except:
            raise Exception(response_data)
        yield json_data


def commonparseresponse_good(
    response: requests.Response,
    hidethinking: bool,
    markdown2html: bool,
    getmodelhook: list = None,
):
    message = ""
    thinkcnt = 0
    isthinking = False
    isreasoning_content = False
    unsafethinkonce = True
    for json_data in stream_event_parser(response):
        if getmodelhook is not None and json_data.get("model"):
            getmodelhook.append(json_data.get("model"))
        try:
            if len(json_data["choices"]) == 0:
                continue
            delta: dict = json_data["choices"][0].get("delta", {})
            msg: str = delta.get("content", None)
            reasoning_content: str = delta.get("reasoning_content", None)
            if reasoning_content:
                if hidethinking:
                    isreasoning_content = True
                    thinkcnt += len(reasoning_content)
                    yield "\0"
                    yield "thinking {} ...".format(thinkcnt)
                else:
                    yield reasoning_content
            elif msg:
                if isreasoning_content:
                    isreasoning_content = False
                    yield "\0"
                if hidethinking and (msg.strip() == "<think>"):
                    yield "thinking ..."
                    isthinking = True
                elif hidethinking and isthinking:
                    if msg.strip() == "</think>":
                        isthinking = False
                        yield "\0"
                    else:
                        thinkcnt += len(msg)
                        yield "\0"
                        yield "thinking {} ...".format(thinkcnt)

                else:
                    # 有时，会没有<think>只有</think>比如使用prefill的时候。移除第一个</think>之前的内容
                    if hidethinking and unsafethinkonce and (msg.strip() == "</think>"):
                        isthinking = False
                        message = ""
                        unsafethinkonce = False
                        yield "\0"
                    elif hidethinking and (not message) and (not msg.strip()):
                        # 跳过</think>后的\n
                        pass
                    else:
                        message += msg
                        if markdown2html:
                            _msg = NativeUtils.Markdown2Html(message)
                            yield "\0"
                            yield "LUNASHOWHTML" + _msg
                        else:
                            yield msg
            rs = json_data["choices"][0].get("finish_reason")
            if rs and rs != "null" and not (msg or reasoning_content):
                break
        except:
            raise Exception(json_data)
    return message


def parseresponsegemini(response: requests.Response, markdown2html: bool):
    line = ""
    _gemini_text_line = re.compile(r'^"text"\s*:\s*("(?:\\.|[^"\\])*")\s*,?$')
    for __x in response.iter_lines(decode_unicode=True):
        __x = __x.strip()
        if not __x:
            continue
        if __x.startswith("data: "):
            __x = __x[6:].strip()
            if __x == "[DONE]":
                break
        try:
            text = common_parse_gemini_response_text(json.loads(__x))
        except:
            text = None
        if text is None:
            match = _gemini_text_line.match(__x)
            if not match:
                continue
            try:
                text = json.loads(match.group(1))
            except:
                # Some Gemini variants add non-text fields around text chunks.
                continue
        if not text:
            continue
        line += text
        if markdown2html:
            _msg = NativeUtils.Markdown2Html(line)
            yield "\0"
            yield "LUNASHOWHTML" + _msg
        else:
            yield text
    return line


def parseresponseclaude(response: requests.Response):
    message = ""
    for response_data in response.iter_lines(decode_unicode=True):
        response_data = response_data.strip()
        if not response_data:
            continue
        if response_data.startswith("data: "):
            try:
                json_data = json.loads(response_data[6:])
                if json_data["type"] == "message_stop":
                    break
                elif json_data["type"] == "content_block_delta":
                    msg = json_data["delta"]["text"]
                    message += msg
                elif json_data["type"] == "content_block_start":
                    msg = json_data["content_block"]["text"]
                    message += msg
                else:
                    continue
            except:
                raise Exception(response_data)
            yield msg
    return message


def parseresponseQWENMT(response: requests.Response):
    message = ""
    for json_data in stream_event_parser(response):
        try:
            if len(json_data["choices"]) == 0:
                continue
            delta: dict = json_data["choices"][0].get("delta", {})
            msg: str = delta.get("content", None)
            if msg:
                if msg.startswith(message):
                    yield msg[len(message) :]
                else:
                    yield "\0"
                    yield msg
                message = msg
            rs = json_data["choices"][0].get("finish_reason")
            if rs and rs != "null":
                break
        except:
            raise Exception(json_data)
    return message


def parsestreamresp(
    apitype: APIType,
    response: requests.Response,
    hidethinking: bool,
    markdown2html: bool,
    model: str,
    getmodelhook=None,
):
    if (response.status_code != 200) and (
        not response.headers.get("Content-Type", "").startswith("text/event-stream")
    ):
        # application/json
        # text/html
        raise Exception(response)
    if apitype == APIType.gemini:
        respmessage = yield from parseresponsegemini(response, markdown2html)
    elif apitype == APIType.claude:
        respmessage = yield from parseresponseclaude(response)
    elif model.startswith("qwen-mt-") and apitype == APIType.aliyuncs:
        respmessage = yield from parseresponseQWENMT(response)
    else:
        respmessage = yield from commonparseresponse_good(
            response, hidethinking, markdown2html, getmodelhook=getmodelhook
        )
    return respmessage


class qianfanIAM:

    @staticmethod
    def sign(access_key_id: str, secret_access_key: str):
        now = datetime.now(timezone.utc)
        canonical_time = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        sign_key_info = "bce-auth-v1/{}/{}/8640000".format(
            access_key_id, canonical_time
        )
        sign_key = hmac.new(
            secret_access_key.encode(), sign_key_info.encode(), hashlib.sha256
        ).hexdigest()
        string_to_sign = "GET\n/v1/BCE-BEARER/token\nexpireInSeconds=8640000\nhost:iam.bj.baidubce.com"
        sign_result = hmac.new(
            sign_key.encode(), string_to_sign.encode(), hashlib.sha256
        ).hexdigest()
        return "{}/host/{}".format(sign_key_info, sign_result)

    @staticmethod
    def getkey(ak: str, sk: str, proxy):
        headers = {
            "Host": "iam.bj.baidubce.com",
            "Authorization": qianfanIAM.sign(ak, sk),
        }
        return requests.get(
            "https://iam.bj.baidubce.com/v1/BCE-BEARER/token",
            params={"expireInSeconds": 8640000},
            headers=headers,
            proxies=proxy,
        ).json()["token"]


def createheaders(apitype: APIType, curkey: str, maybeuse: dict, proxy, extra):
    _ = {}
    if curkey:
        # 部分白嫖接口可以不填，填了反而报错
        _.update({"Authorization": "Bearer " + curkey})
    if apitype == APIType.azure:
        _.update({"api-key": curkey})
    elif (apitype == APIType.qianfan) and (":" in curkey):
        if not maybeuse.get(curkey):
            Access_Key, Secret_Key = curkey.split(":")
            key = qianfanIAM.getkey(Access_Key, Secret_Key, proxy)
            maybeuse[curkey] = key
        _.update({"Authorization": "Bearer " + maybeuse[curkey]})
    if extra:
        _.update(extra)
    return _


class gptcommon(basetrans):
    supports_ocr_shared_context = True

    def langmap(self):
        return Languages.createenglishlangmap()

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
        self._context = []
        self._context_skipinter = 0
        self._context_skipinter_shouldmove = False
        self.maybeuse = {}
        super().__init__(typename)

    def translate(self, query_2: GptTextWithDict):
        self.checkempty("API接口地址")
        if isinstance(query_2, str):
            query_2 = GptTextWithDict(query_2)
        extrabody, extraheader = getcustombodyheaders(
            self.config.get("customparams"), **locals()
        )
        usingstream = self.config["流式输出"]
        messages, query, query_1 = self.commoncreatemessages(query_2)
        apitype = APIType(self.config.get("API接口地址", ""))
        if apitype == APIType.gemini:
            response = self.request_gemini(apitype, messages, extrabody, extraheader)
        elif apitype == APIType.claude:
            response = self.req_claude(
                messages, extrabody, extraheader, self.config.get("cachecontext", True)
            )
        else:
            headers = createheaders(
                apitype,
                self.multiapikeycurrent["SECRET_KEY"],
                self.maybeuse,
                self.proxy,
                extraheader,
            )
            _json = common_create_gpt_data(
                self.config,
                self.__parse_qwen_mt_turbo(apitype, messages),
                extrabody,
                apitype,
            )
            response = self.proxysession.post(
                apitype.finalurl(), headers=headers, json=_json, stream=usingstream
            )
        hidethinking = self.config.get("hidethinking", True)
        markdown2html = self.config.get("markdown2html", False)
        if usingstream:
            respmessage = yield from parsestreamresp(
                apitype, response, hidethinking, markdown2html, self.config["model"]
            )
        else:
            respmessage = common_parse_normal_response(
                response, apitype, hidethinking=hidethinking
            )
            if markdown2html:
                yield "LUNASHOWHTML" + NativeUtils.Markdown2Html(respmessage)
            else:
                yield respmessage
        if not (respmessage and query_1.strip() and respmessage.strip()):
            return
        # 改为始终使用query来作为history请求
        self._context.append({"role": "user", "content": query, "query_1": query_1})
        self._context.append({"role": "assistant", "content": respmessage})

    def __parse_qwen_mt_turbo(self, apitype: APIType, messages: list):
        if self.config["model"].startswith("qwen-mt-") and apitype == APIType.aliyuncs:
            if messages and messages[0]["role"] == "system":
                messages.pop(0)
        return messages

    def __replace_history(self, which, match: re.Match):
        n = (
            self.config["附带上下文个数"]
            if match.group(1) == "N"
            else int(match.group(1))
        )
        __message: "list[dict]" = []
        self._gpt_common_parse_context(__message, self._context, n)
        check = lambda k: (which == 2) or (k == ("user", "assistant")[which])
        __message = [
            _.get("query_1", _.get("content"))
            for _ in __message
            if (check(_.get("role")))
        ]
        return "\n".join(__message)

    def __parsecontextN(self, query):
        for k, b in (
            (r"\{contextOriginal\[(N|[\d+])\]\}", 0),
            (r"\{contextTranslation\[(N|[\d+])\]\}", 1),
            (r"\{contextBoth\[(N|[\d+])\]\}", 2),
        ):
            query = re.sub(k, functools.partial(self.__replace_history, b), query)
        return query

    def __if_has_dwp(self, dictionary: GptDict, prompt):
        _has = re.search(r"\{DictWithPrompt(.*?)\[(.*?)\]\}", prompt)
        if _has:

            def __rep(m: re.Match):
                tabsplit = m.groups()[0] == "TabSplit"
                nextc = m.groups()[2]
                if not dictionary:
                    if nextc == "\n":
                        return ""
                    return nextc
                __ = []
                for _ in dictionary:
                    info = ("", (" #{}", "\t{}")[tabsplit].format(_.info))[bool(_.info)]
                    single = (
                        "{}{}{}{}".format(
                            ("\t", "")[tabsplit], _.src, ("->", "\t")[tabsplit], _.dst
                        )
                        + info
                    )
                    __.append(single)
                if nextc != "\n":
                    nextc = "\n" + nextc
                pro: str = m.groups()[1]
                if not pro.endswith("\n"):
                    pro += "\n"
                return pro + "\n".join(__) + nextc

            prompt = re.sub(r"\{DictWithPrompt(.*?)\[(.*?)\]\}([\s\S]?)", __rep, prompt)
        return prompt, bool(_has)

    def __gpt_create_query_maybe_with_dict(self, query_2: GptTextWithDict, _has_1, reference):

        user_prompt = self._gptlike_get_user_prompt(
            "use_user_user_prompt", "user_user_prompt"
        )
        user_prompt, _has = self.__if_has_dwp(query_2.dictionary, user_prompt)
        _has = _has or _has_1
        query_1 = (query_2.parsedtext, query_2.rawtext)[_has]
        parts = [
            self.__parsecontextN(part.replace("{sentence}", query_1))
            for part in user_prompt.split("{ocrSharedContext}")
        ]
        return reference.join(parts), "".join(parts), query_1, len(parts) > 1

    def commoncreatemessages(self, query_2: GptTextWithDict):
        sysprompt = self._gptlike_createsys("使用自定义promt", "自定义promt")
        sysprompt, _has = self.__if_has_dwp(query_2.dictionary, sysprompt)
        reference = "\n".join(query_2.ocr_shared_context)
        query, history_query, query_1, user_has_reference = (
            self.__gpt_create_query_maybe_with_dict(query_2, _has, reference)
        )
        if reference and not user_has_reference and "{ocrSharedContext}" not in sysprompt:
            query = ("[Reference only — text from other regions of the same screen, do not translate]\n"
                     + reference + "\n[Text to translate]\n" + query)
        sysprompt = reference.join(
            self.__parsecontextN(part) for part in sysprompt.split("{ocrSharedContext}")
        )
        message = [{"role": "system", "content": sysprompt}]
        checknum = self.config["附带上下文个数"]
        __message = []
        if self.config.get("cachecontext", True):
            if self._context_skipinter_shouldmove:
                self._context_skipinter = len(self._context) - (checknum // 2) * 2
                self._context_skipinter_shouldmove = False
            if len(self._context) < checknum:
                self._context_skipinter = 0
            self._gpt_common_parse_context(
                __message,
                self._context[self._context_skipinter :],
                checknum,
            )
        self._context_skipinter_shouldmove = len(__message) == checknum * 2
        message.extend(__message)
        message.append({"role": "user", "content": query})
        prefill = self._gptlike_create_prefill("prefill_use", "prefill")
        if prefill:
            message.append({"role": "assistant", "content": prefill})
        return message, history_query, query_1

    def request_gemini(self, apitype, messages: list, extrabody, extraheader):

        sysprompt = messages[0]["content"]
        messages.pop(0)
        for i, item in enumerate(messages):
            messages[i] = {
                "role": {"assistant": "model", "user": "user"}[item["role"]],
                "parts": [{"text": item["content"]}],
            }
        return common_create_gemini_request(
            self.proxysession,
            self.config,
            self.multiapikeycurrent["SECRET_KEY"],
            sysprompt,
            messages,
            extraheader,
            extrabody,
            apitype,
        )

    def req_claude(self, messages: list, extrabody, extraheader, cache_control):
        sysprompt = messages[0]["content"]
        messages.pop(0)

        if cache_control and isinstance(sysprompt, str):
            sysprompt = [
                {
                    "type": "text",
                    "text": sysprompt,
                    "cache_control": {"type": "ephemeral", "ttl": "1h"},
                }
            ]
        headers = {
            "anthropic-version": "2023-06-01",
            "accept": "application/json",
            "X-Api-Key": self.multiapikeycurrent["SECRET_KEY"],
        }

        usingstream = self.config["流式输出"]
        data = dict(
            model=self.config["model"],
            messages=messages,
            system=sysprompt,
            max_tokens=self.config["max_tokens"],
            stream=usingstream,
        )
        if self.config.get("Temperature.use", True):
            data.update(temperature=self.config["Temperature"])
        headers.update(extraheader)
        data.update(extrabody)
        response = self.proxysession.post(
            "https://api.anthropic.com/v1/messages",
            headers=headers,
            json=data,
            stream=usingstream,
        )
        return response
