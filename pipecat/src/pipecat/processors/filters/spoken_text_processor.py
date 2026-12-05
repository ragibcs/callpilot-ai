"""Compatibility shim for Dograh's SpokenTextProcessor."""

from pipecat.frames.frames import Frame
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor


class SpokenTextProcessor(FrameProcessor):
    def __init__(self, *args, **kwargs):
        super().__init__()

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        await self.push_frame(frame, direction)
