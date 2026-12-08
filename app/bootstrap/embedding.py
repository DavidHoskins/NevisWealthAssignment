from dataclasses import dataclass
from typing import Literal

EmbeddingModel = Literal["minilm", "bge-m3"]


@dataclass(frozen=True)
class EmbeddingProfile:
    model: EmbeddingModel
    dimension: int
    suffix: str
    remote: bool


MINILM = EmbeddingProfile("minilm", 384, "", remote=False)
BGE_M3 = EmbeddingProfile("bge-m3", 1024, "-bge-m3", remote=True)
PROFILES: dict[EmbeddingModel, EmbeddingProfile] = {
    profile.model: profile for profile in (MINILM, BGE_M3)
}
