"""Compatibility shim for Dograh's SpokenTextTransform and SpokenTextSanitizer."""


class SpokenTextSanitizer:
    def __init__(self, *args, **kwargs):
        pass

    def sanitize(self, text: str) -> str:
        return text

    def __call__(self, text: str) -> str:
        return text


class SpokenTextTransform:
    def __init__(self, *args, **kwargs):
        pass

    def transform(self, text: str) -> str:
        return text

    def __call__(self, text: str) -> str:
        return text
