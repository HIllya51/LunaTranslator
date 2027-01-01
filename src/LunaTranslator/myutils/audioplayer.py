import time
from traceback import print_exc
from myutils.config import globalconfig
from myutils.wrapper import threader
from myutils.pcm import PCMStreamHeader
import threading, types
import NativeUtils


class playonce:
    @threader
    def ___push_data_thread(self, data: "types.GeneratorType[bytes]", volume):
        push = NativeUtils.bass_stream_push_data
        try:
            first = next(data, None)
            if not first or self.cancelled:
                return
            if isinstance(first, PCMStreamHeader):
                push = NativeUtils.bass_pcm_push
                self.handle = NativeUtils.bass_pcm_create(first.rate, first.channels)
                chunk = next(data, None)
                if not chunk or not push(self.handle, chunk, len(chunk)):
                    return
            else:
                self.handle = NativeUtils.bass_stream_handle_create(first, len(first))
            if self.cancelled or not NativeUtils.bass_handle_play(self.handle, volume):
                return
            self.idle = False
            for chunk in data:
                if self.cancelled or not push(self.handle, chunk, len(chunk)):
                    break
        finally:
            if self.handle:
                push(self.handle, None, 0)
            self.idle = False

    def __init__(self, fileormem, volume) -> None:
        self.handle = 0
        self.idle = True
        self.cancelled = False
        self.__play(fileormem, volume)

    def __del__(self):
        self.stop()

    def stop(self):
        self.cancelled = True
        _ = self.handle
        self.handle = 0
        NativeUtils.bass_handle_free(_)

    @property
    def isplaying(self):
        return NativeUtils.bass_handle_isplaying(self.handle)

    @threader
    def __play(self, data: "bytes | str | types.GeneratorType[bytes]", volume):
        if isinstance(data, (bytes, str)):
            self.handle = NativeUtils.bass_handle_create(
                data, len(data), isinstance(data, bytes)
            )
            if self.cancelled or not NativeUtils.bass_handle_play(self.handle, volume):
                return
            self.idle = False
        elif isinstance(data, types.GeneratorType):
            self.___push_data_thread(data, volume)


def bass_code_cast(bs, fr="mp3"):
    # fr没啥用，仅用来给出编码失败时的用来占位的后缀，以少写代码
    to = globalconfig.get("audioformat", "mp3")
    ret = NativeUtils.bass_code_cast(
        bs, to, globalconfig.get("mp3kbps", 64), globalconfig.get("opusbitrate", 10)
    )
    if not ret:
        return bs, fr
    ext = {"mp3": "mp3", "opus": "ogg"}[to]
    return ret, ext


class series_audioplayer:
    def __init__(self, playovercallback=None):
        self.i = 0
        self.playovercallback = playovercallback
        self.lastfile = None
        self.tasks = None
        self.lock = threading.Lock()
        self.lock.acquire()
        self.timestamp = None
        self.lastcontext = None
        self.__dotasks()

    def stop(self):
        self.timestamp = None
        try:
            self.tasks = (None, 0, True)
            self.lock.release()
        except:
            pass

    def play(self, binary, volume=100, force=False, timestamp=None):
        if timestamp and (timestamp != self.timestamp):
            return
        self.timestamp = timestamp
        try:
            self.tasks = (binary, volume, force)
            self.lock.release()
        except:
            pass

    @threader
    def __dotasks(self):
        try:
            while True:
                self.lock.acquire()
                task = self.tasks
                self.tasks = None
                if task is None:
                    continue
                binary, volume, force = task
                _playonce = None
                if not binary:
                    continue
                _playonce = playonce(binary, volume)
                while _playonce.idle and not self.tasks:
                    time.sleep(0.1)
                if _playonce.idle:
                    _playonce.stop()
                    continue
                while _playonce.isplaying:
                    time.sleep(0.1)
                    if self.tasks and not (
                        globalconfig.get("ttsnointerrupt", False)
                        and (not self.tasks[-1])
                    ):
                        _playonce.stop()
                        break
                else:
                    if self.playovercallback:
                        self.playovercallback(force)
        except:
            print_exc()
