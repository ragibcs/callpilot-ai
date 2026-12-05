"""Compatibility shim for Dograh's HangupStrategy and TransferStrategy."""

from abc import ABC, abstractmethod


class HangupStrategy(ABC):
    @abstractmethod
    async def hangup(self, *args, **kwargs):
        raise NotImplementedError


class TransferStrategy(ABC):
    @abstractmethod
    async def transfer(self, *args, **kwargs):
        raise NotImplementedError
