from tts.basettsclass import TTSbase, SpeechParam, TTSResult
from myutils.pcm import PCMStreamHeader
from myutils.utils import APIType, common_list_models
from myutils.proxy import getproxy
import base64, ctypes, json
from urllib.parse import urlsplit
from gui.customparams import getcustombodyheaders, customparams


def list_models(typename, regist):
    return common_list_models(
        getproxy(("reader", typename)),
        APIType(regist["API接口地址"]()),
        regist["SECRET_KEY"]().split("|")[0],
        checkend="/audio/speech",
    )


def _sse_events(response):
    # Both WinHTTP and libcurl yield immediately when chunk_size is None.
    event = ""
    lines = []
    for raw in response.iter_lines(chunk_size=None):
        line = raw.decode("utf-8-sig")
        if not line:
            if lines:
                yield event, "\n".join(lines)
            event = ""
            lines = []
            continue
        field, _, value = line.partition(":")
        if field == "event":
            event = value.strip()
        elif field == "data":
            lines.append(value.lstrip(" "))
    if lines:
        yield event, "\n".join(lines)


def _pcm_params(headers, request, moss_raw):
    # MOSS Playground uses 48 kHz mono PCM16 for raw streams without headers.
    params = {}
    for item in headers.get("Content-Type", "").split(";")[1:]:
        key, _, value = item.partition("=")
        params[key.strip().lower().replace("-", "_")] = value.strip().strip('"')

    def number(*values):
        for value in values:
            if value and str(value).isdigit() and int(value) > 0:
                return int(value)

    if number(headers.get("X-Bit-Depth"), params.get("bit_depth"), 16) != 16:
        raise ValueError("TTS playback requires 16-bit PCM")
    return {
        "sample_rate": number(
            headers.get("X-Sample-Rate"),
            headers.get("X-Audio-Sample-Rate"),
            headers.get("X-PCM-Sample-Rate"),
            params.get("rate"),
            params.get("sample_rate"),
            request.get("sample_rate"),
            48000 if moss_raw else 24000,
        ),
        "channels": number(
            headers.get("X-Channels"),
            headers.get("X-Audio-Channels"),
            headers.get("X-PCM-Channels"),
            params.get("channels"),
            1,
        ),
    }


def _sse_audio(response, pcm):
    received = False
    for event, payload in _sse_events(response):
        if payload.strip() == "[DONE]":
            break
        if not payload.strip() or event == "ping":
            continue
        obj = json.loads(payload)
        kind = obj.get("type") or event
        if kind in ("error", "speech.error", "speech.failed") or obj.get("error"):
            error = obj.get("error") or obj
            if isinstance(error, dict):
                error = error.get("message") or error.get("code") or "TTS stream failed"
            raise ValueError(error)
        if kind in ("speech.audio.done", "speech.done", "audio.done", "done"):
            break
        if pcm and not received:
            for info in (obj, obj.get("audio"), obj.get("audio_format")):
                if isinstance(info, dict):
                    for key in pcm:
                        if info.get(key):
                            pcm[key] = int(info[key])
        if kind not in ("", "message", "speech.audio.delta", "audio.delta", "audio"):
            continue
        audio = (
            obj.get("audio")
            or obj.get("delta")
            or obj.get("audio_base64")
            or obj.get("audio_data")
            or obj.get("data")
        )
        if isinstance(audio, dict):
            audio = audio.get("data") or audio.get("audio") or audio.get("delta")
        if not audio:
            continue
        chunk = base64.b64decode(audio.strip(), validate=True)
        if chunk:
            received = True
            yield chunk
    if not received:
        raise ValueError("No audio in TTS event stream")


def _pcm_audio(chunks, pcm):
    started = False
    header = None
    pending = b""
    for chunk in chunks:
        if header is None:
            header = PCMStreamHeader(pcm["sample_rate"], pcm["channels"])
            frame = header.channels * 2
        chunk = pending + chunk
        end = len(chunk) - len(chunk) % frame
        pending = chunk[end:]
        if end:
            if not started:
                yield header
                started = True
            yield chunk[:end]
    if pending or not started:
        raise ValueError("Incomplete PCM audio stream")


class TTS(TTSbase):
    arg_support_pitch = False

    def ttscachekey(self, content, voice, param):
        # Custom voice_id and transport settings can change independently of voice.
        settings = tuple(
            (item["key"], str(item.get("value")))
            for item in self.config.get("customparams") or []
            if item.get("key") in (
                "voice_id", "stream", "stream_format", "response_format", "sample_rate"
            )
        )
        return super().ttscachekey(content, voice, param), self.config["model"], settings

    def getvoicelist(self):
        voice = self.config["voice_list"]
        return voice, voice

    def createheaders(self, apitype: APIType):
        _ = {}
        curkey = self.multiapikeycurrent["SECRET_KEY"]
        if curkey:
            # 部分白嫖接口可以不填，填了反而报错
            _.update({"Authorization": "Bearer " + curkey})
        if apitype == APIType.azure:
            _.update({"api-key": curkey})

        return _

    def speak(self, content, voice, param: SpeechParam):

        if param.speed > 0:
            speed = 1 + 3 * param.speed / 10
        else:
            speed = 1 + 0.75 * param.speed / 10

        extrabody, extraheader = getcustombodyheaders(
            self.config.get("customparams"), **locals()
        )
        apitype = APIType(self.config["API接口地址"])
        if apitype == APIType.gemini:
            return self.request_gemini(
                apitype, content, voice, speed, extrabody, extraheader
            )
        else:
            return self.requestnormal(
                apitype, content, voice, speed, extrabody, extraheader
            )

    def requestnormal(
        self, apitype: APIType, content, voice, speed, extrabody, extraheader
    ):

        json_data = {
            "model": self.config["model"],
            "input": content,
            "voice": voice,
            "speed": speed,  # 0.25 to 4.0. 1.0 is the default.
        }

        headers = self.createheaders(apitype)
        json_data.update(extrabody)
        url = apitype.finalurl("/audio/speech")
        moss = urlsplit(url).hostname == "api.moss.cn"
        if moss:
            # https://platform.moss.cn/docs/scenarios/single-voice
            json_data.setdefault("voice_id", json_data.pop("voice"))
            if "speed" not in extrabody:
                json_data.pop("speed")
            stream = json_data.get("stream", False)
            if isinstance(stream, str):
                stream = stream.strip().lower() == "true"
            if stream:
                json_data["stream"] = True
                json_data["response_format"] = "pcm"
                json_data.setdefault("stream_format", "sse")
                json_data.pop("delivery_method", None)
                json_data.pop("sample_rate", None)
            else:
                # Treat false and omitted identically, even with old SSE settings.
                json_data.pop("stream", None)
                json_data.pop("stream_format", None)
                json_data["delivery_method"] = "audio"
                if json_data.get("response_format") in (None, "", "pcm"):
                    json_data["response_format"] = "mp3"
        if json_data.get("stream_format") == "sse":
            headers["Accept"] = "text/event-stream"
        headers.update(extraheader)
        buffered = moss and not json_data.get("stream")
        if buffered:
            for name in list(headers):
                if name.lower() == "accept" and "text/event-stream" in str(headers[name]).lower():
                    del headers[name]
        response = self.proxysession.post(
            url,
            headers=headers,
            json=json_data,
            stream=not buffered,
        )
        content_type = response.headers.get("Content-Type", "")
        content_type = content_type.split(";")[0].strip().lower()
        if buffered:
            response.raise_for_status()
            if not response.content:
                raise ValueError("MOSS returned empty audio")
            if content_type.startswith("text/") or "json" in content_type:
                raise ValueError("Expected MOSS audio, received " + content_type)
            return response
        sse = content_type == "text/event-stream"
        fmt = json_data.get("response_format", "mp3")
        raw_pcm = (
            moss
            and json_data.get("stream")
            and fmt == "pcm"
            and content_type in (
                "audio/pcm", "audio/x-pcm", "application/pcm", "application/octet-stream"
            )
        )
        if not sse and not raw_pcm:
            return response
        response.raise_for_status()
        if fmt != "pcm":
            mime = {"mp3": "audio/mpeg", "opus": "audio/ogg"}.get(fmt, "audio/" + fmt)
            return TTSResult(_sse_audio(response, {}), mime)
        pcm = _pcm_params(response.headers, json_data, raw_pcm)
        chunks = _sse_audio(response, pcm) if sse else response.iter_content(None)
        return TTSResult(_pcm_audio(chunks, pcm))

    def request_gemini(
        self, apitype: APIType, content, voice, speed, extrabody, extraheader
    ):

        body = {
            "contents": [{"parts": [{"text": content}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}
                },
            },
            "model": self.config["model"],
        }
        body.update(extrabody)
        response = self.proxysession.post(
            "{}/{}:generateContent".format(apitype.url, self.config["model"]),
            params={"key": self.multiapikeycurrent["SECRET_KEY"]},
            headers=extraheader,
            json=body,
        )
        try:
            b64: str = response.json()["candidates"][0]["content"]["parts"][0][
                "inlineData"
            ]["data"]
            # https://ai.google.dev/gemini-api/docs/speech-generation
            voicebs = base64.b64decode(b64.encode())
            wavheader = (
                b"RIFF"
                + bytes(ctypes.c_int(len(voicebs) + 70))
                + b"WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\xc0]\x00\x00\x80\xbb\x00\x00\x02\x00\x10\x00LIST\x1a\x00\x00\x00INFOISFT\r\x00\x00\x00Lavf60.5.100\x00\x00data"
                + bytes(ctypes.c_int(len(voicebs)))
            )
            return wavheader + voicebs
        except:
            raise Exception(response)
