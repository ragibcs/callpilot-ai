"""Compatibility shim for CloudonixFrameSerializer."""

from pipecat.serializers.base_serializer import FrameSerializer


class CloudonixFrameSerializer(FrameSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__()

    async def serialize(self, frame):
        return None

    async def deserialize(self, data):
        return None
