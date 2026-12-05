"""Compatibility shim for Dograh's SilenceAudioMixer."""

from pipecat.audio.mixers.base_audio_mixer import BaseAudioMixer


class SilenceAudioMixer(BaseAudioMixer):
    def __init__(self, *args, **kwargs):
        super().__init__()
        self._sample_rate = kwargs.get("sample_rate", 16000)

    async def start(self, sample_rate: int):
        self._sample_rate = sample_rate

    async def stop(self):
        return None

    async def process_frame(self, frame):
        return None

    async def mix(self, audio: bytes) -> bytes:
        return audio
