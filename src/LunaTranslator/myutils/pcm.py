import struct


class PCMStreamHeader(bytes):
    """WAV header for streaming consumers. The player takes PCM directly."""

    def __new__(cls, rate, channels):
        if not 8000 <= rate <= 192000 or channels not in (1, 2):
            raise ValueError("Unsupported PCM sample rate or channel count")
        frame = channels * 2
        header = struct.pack(
            "<4sI8sIHHIIHH4sI",
            b"RIFF", 0xFFFFFFFF, b"WAVEfmt ", 16, 1, channels,
            rate, rate * frame, frame, 16, b"data", 0xFFFFFFFF,
        )
        self = super().__new__(cls, header)
        self.rate = rate
        self.channels = channels
        return self

    def finalize(self, wav):
        struct.pack_into("<I", wav, 4, len(wav) - 8)
        struct.pack_into("<I", wav, 40, len(wav) - len(self))
        return bytes(wav)
