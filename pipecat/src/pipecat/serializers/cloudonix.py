"""Compatibility shim for CloudonixFrameSerializer."""

from pipecat.serializers.base_serializer import FrameSerializer, FrameSerializerType


class CloudonixFrameSerializer(FrameSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__()

    @property
    def type(self) -> FrameSerializerType:
        return FrameSerializerType.TEXT

    async def serialize(self, frame):
        return None

    async def deserialize(self, data):
        return None
