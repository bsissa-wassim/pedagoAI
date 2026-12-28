"""Local E5 embeddings with normalized pooling and bounded token windows."""

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Any

from backend.rag.metadata_enricher import EnrichedChunk

_MODEL_LOCK = Lock()


@dataclass(frozen=True)
class EmbeddingConfig:
    model_id: str
    revision: str
    model_path: Path
    dimension: int
    device: str
    cpu_threads: int
    max_tokens: int
    window_overlap_tokens: int
    passage_prefix: str
    query_prefix: str
    text_version: int
    batch_size: int

    @property
    def signature(self) -> str:
        values = asdict(self)
        for key in ("model_path", "device", "cpu_threads", "batch_size"):
            values.pop(key)
        values["pooling"] = "masked_mean_normalized_weighted_windows_v1"
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode("utf-8")).hexdigest()


def download_model(config: EmbeddingConfig) -> None:
    """Explicitly download only tokenizer/config/safetensors for the chosen model."""
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("HF_HOME", str(config.model_path / ".hf_cache"))
    os.environ.setdefault("HF_XET_CACHE", str(config.model_path / ".hf_cache" / "xet"))
    from huggingface_hub import snapshot_download

    config.model_path.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=config.model_id, revision=config.revision,
        local_dir=str(config.model_path), token=False, max_workers=2,
        allow_patterns=[
            "config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
            "special_tokens_map.json", "sentencepiece.bpe.model", "vocab.txt",
        ],
    )
    manifest = {"model_id": config.model_id, "revision": config.revision}
    (config.model_path / "pedagoai_model.json").write_text(json.dumps(manifest), encoding="utf-8")


@lru_cache(maxsize=None)
def _load_model(path: str, revision: str, device: str, cpu_threads: int) -> tuple[Any, Any]:
    import torch
    from transformers import AutoModel, AutoTokenizer

    if device == "cpu":
        torch.set_num_threads(cpu_threads)
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True, trust_remote_code=False)
    model = AutoModel.from_pretrained(
        path, local_files_only=True, trust_remote_code=False, use_safetensors=True,
    ).to(device)
    model.eval()
    return tokenizer, model


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def document_text(record: EnrichedChunk) -> str:
    """Put the semantic payload first and omit hashed navigation identifiers."""
    content = json.loads(record.chunk.content)
    fields = (
        "title", "title_ar", "title_fr", "label", "label_ar", "label_fr",
        "description", "description_ar", "domain_competency", "terminal_competency",
        "competency_component", "area", "expected_performance",
    )
    parents = [
        {key: parent["context"][key] for key in fields if key in parent["context"]}
        for parent in content["context"]["parents"]
    ]
    return json.dumps(
        {"title": record.chunk.title, "data": content["data"], "parent_context": parents},
        ensure_ascii=False, separators=(",", ":"),
    )


class LocalEmbeddings:
    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self.encoded_chunks = 0
        self.encoded_windows = 0
        self._runtime: tuple[Any, Any] | None = None

    def _components(self) -> tuple[Any, Any]:
        if self._runtime is not None:
            return self._runtime
        manifest = json.loads((self.config.model_path / "pedagoai_model.json").read_text(encoding="utf-8"))
        if manifest != {"model_id": self.config.model_id, "revision": self.config.revision}:
            raise ValueError("Local model revision does not match the embedding configuration.")
        with _MODEL_LOCK:
            tokenizer, model = _load_model(
                str(self.config.model_path), self.config.revision,
                self.config.device, self.config.cpu_threads,
            )
        if model.config.hidden_size != self.config.dimension:
            raise ValueError("Unexpected embedding dimension.")
        if self.config.max_tokens > model.config.max_position_embeddings:
            raise ValueError("Configured token window exceeds the model context.")
        self._runtime = tokenizer, model
        return self._runtime

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts, self.config.passage_prefix)

    def embed_queries(self, texts: list[str]) -> list[list[float]]:
        """Prefix-compatible encoding only; this method performs no retrieval."""
        return self._encode(texts, self.config.query_prefix)

    def _encode(self, texts: list[str], prefix: str) -> list[list[float]]:
        if not texts:
            return []
        import torch
        import torch.nn.functional as functional

        tokenizer, model = self._components()
        prefix_ids = tokenizer.encode(prefix, add_special_tokens=False)
        capacity = self.config.max_tokens - tokenizer.num_special_tokens_to_add(pair=False) - len(prefix_ids)
        if not 0 <= self.config.window_overlap_tokens < capacity:
            raise ValueError("Invalid embedding window overlap.")
        windows: list[tuple[int, list[int], int]] = []
        for index, text in enumerate(texts):
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Embedding inputs must be nonempty strings.")
            tokens = tokenizer.encode(text, add_special_tokens=False, truncation=False, verbose=False)
            start = 0
            while True:
                part = tokens[start:start + capacity]
                content_ids = prefix_ids + part
                if hasattr(tokenizer, "build_inputs_with_special_tokens"):
                    ids = tokenizer.build_inputs_with_special_tokens(content_ids)
                else:
                    # Transformers 5 removed this compatibility method from
                    # XLM-R. XLM-R uses the class/SEP token pair.
                    cls_id = tokenizer.cls_token_id
                    sep_id = tokenizer.sep_token_id
                    if cls_id is None or sep_id is None:
                        raise ValueError("XLM-R special tokens are unavailable.")
                    ids = [cls_id] + content_ids + [sep_id]
                windows.append((index, ids, max(1, len(part))))
                if start + capacity >= len(tokens):
                    break
                start += capacity - self.config.window_overlap_tokens

        sums = torch.zeros((len(texts), self.config.dimension), dtype=torch.float32)
        with torch.inference_mode():
            for start in range(0, len(windows), self.config.batch_size):
                batch = windows[start:start + self.config.batch_size]
                inputs = tokenizer.pad(
                    [{"input_ids": ids, "attention_mask": [1] * len(ids)} for _, ids, _ in batch],
                    padding=True, return_tensors="pt",
                ).to(self.config.device)
                hidden = model(**inputs).last_hidden_state
                mask = inputs["attention_mask"].unsqueeze(-1).to(hidden.dtype)
                pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)
                vectors = functional.normalize(pooled, p=2, dim=1).cpu()
                for row, (index, _, weight) in enumerate(batch):
                    sums[index] += vectors[row] * weight
        vectors = functional.normalize(sums, p=2, dim=1)
        if not torch.isfinite(vectors).all():
            raise ValueError("Embedding model returned non-finite values.")
        self.encoded_chunks += len(texts)
        self.encoded_windows += len(windows)
        return vectors.tolist()
