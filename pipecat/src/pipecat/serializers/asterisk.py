"""Compatibility shim for AsteriskFrameSerializer."""

from pipecat.serializers.base_serializer import FrameSerializer


class AsteriskFrameSerializer(FrameSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__()

    async def serialize(self, frame):
        return None

    async def deserialize(self, data):
        return None
