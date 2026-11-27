"""Reserved image-provider boundary, deliberately not a simulated generator.

A future provider must return validated bytes and actual dimensions, keep keys
server-side, and use the job/atomic-publication infrastructure. Nothing in local
vector generation sends paper text to an image service.
"""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ImageRequest:
    prompt: str
    width: int
    height: int
    reference_image: bytes | None = None
    edit_instruction: str = ""


@dataclass(frozen=True)
class ImageResult:
    content: bytes
    mime_type: str
    width: int
    height: int
    model: str


class ImageProvider(Protocol):
    def generate(self, request: ImageRequest) -> ImageResult: ...


def get_image_provider() -> ImageProvider:
    raise NotImplementedError("图片服务尚未接入；请使用本地矢量图或导出提示词。")
