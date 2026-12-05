"""Compatibility shim for VobizFrameSerializer."""

from pipecat.serializers.base_serializer import FrameSerializer


class VobizFrameSerializer(FrameSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__()

    async def serialize(self, frame):
        return None

    async def deserialize(self, data):
        return None
