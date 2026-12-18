"""Module d'extraction structurée depuis des messages textuels du SAV."""

from retours_platform.extraction.text_parser import (
    ExtractedReturnInfo,
    parse_batch_texts,
    parse_return_text,
)

__all__ = [
    "ExtractedReturnInfo",
    "parse_batch_texts",
    "parse_return_text",
]
