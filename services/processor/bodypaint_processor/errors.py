from __future__ import annotations


class BodyPaintError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class UnsupportedFormatError(BodyPaintError):
    pass


class BlenderUnavailableError(BodyPaintError):
    pass

