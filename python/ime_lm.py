#!/usr/bin/env python3
"""Minimal loader and scorer for chinese-ime-lm sentence-model.safetensors."""

from __future__ import annotations

import json
import math
import struct
from pathlib import Path

import numpy as np

PAD, UNK, BOS = 0, 1, 2
EPS = 1e-5


def _load_safetensors(path: Path):
    raw = path.read_bytes()
    header_len = struct.unpack_from("<Q", raw, 0)[0]
    header = json.loads(raw[8 : 8 + header_len])
    meta = header.pop("__metadata__")
    data = memoryview(raw)[8 + header_len :]
    tensors = {}
    for name, info in header.items():
        start, end = info["data_offsets"]
        buf = data[start:end]
        dtype = info["dtype"]
        shape = tuple(info["shape"])
        if dtype == "F32":
            arr = np.frombuffer(buf, dtype="<f4").reshape(shape).copy()
        elif dtype == "I8":
            arr = np.frombuffer(buf, dtype=np.int8).reshape(shape).copy()
        elif dtype == "F16":
            arr = np.frombuffer(buf, dtype="<f2").astype(np.float32).reshape(shape)
        else:
            raise ValueError(f"unsupported dtype {dtype} for {name}")
        tensors[name] = arr
    return meta, tensors


def _dequant(tensors, name):
    weight = tensors[name]
    scale_name = name + ".scale"
    if scale_name in tensors:
        scale = tensors[scale_name].astype(np.float32)
        return weight.astype(np.float32) * scale[:, None]
    return weight.astype(np.float32)


class SentenceModel:
    def __init__(self, path: str | Path):
        meta, tensors = _load_safetensors(Path(path))
        self.meta = meta
        cfg = json.loads(meta["config"])
        self.n_layer = cfg["n_layer"]
        self.n_head = cfg["n_head"]
        self.n_embd = cfg["n_embd"]
        self.context = cfg["context"]
        self.head_dim = self.n_embd // self.n_head
        vocab = json.loads(meta["vocab"])
        self.char_to_id = {
            tok: i for i, tok in enumerate(vocab) if isinstance(tok, str) and len(tok) == 1
        }
        self.tok = _dequant(tensors, "tok.weight")
        self.pos = tensors["pos.weight"].astype(np.float32)
        self.ln_f_w = tensors["ln_f.weight"].astype(np.float32)
        self.ln_f_b = tensors["ln_f.bias"].astype(np.float32)
        self.blocks = []
        for i in range(self.n_layer):
            prefix = f"blocks.{i}."
            self.blocks.append(
                {
                    "ln1_w": tensors[prefix + "ln1.weight"].astype(np.float32),
                    "ln1_b": tensors[prefix + "ln1.bias"].astype(np.float32),
                    "qkv_w": _dequant(tensors, prefix + "qkv.weight"),
                    "qkv_b": tensors[prefix + "qkv.bias"].astype(np.float32),
                    "proj_w": _dequant(tensors, prefix + "proj.weight"),
                    "proj_b": tensors[prefix + "proj.bias"].astype(np.float32),
                    "ln2_w": tensors[prefix + "ln2.weight"].astype(np.float32),
                    "ln2_b": tensors[prefix + "ln2.bias"].astype(np.float32),
                    "fc_w": _dequant(tensors, prefix + "fc.weight"),
                    "fc_b": tensors[prefix + "fc.bias"].astype(np.float32),
                    "out_w": _dequant(tensors, prefix + "out.weight"),
                    "out_b": tensors[prefix + "out.bias"].astype(np.float32),
                }
            )

    def encode(self, text: str) -> list[int]:
        return [self.char_to_id.get(ch, UNK) for ch in text]

    def _ln(self, x, w, b):
        mean = x.mean(axis=-1, keepdims=True)
        var = x.var(axis=-1, keepdims=True)
        return (x - mean) / np.sqrt(var + EPS) * w + b

    def _gelu(self, x):
        return 0.5 * x * (1.0 + np.vectorize(math.erf)(x / math.sqrt(2.0)))

    def hidden(self, ids: list[int]) -> np.ndarray:
        if not ids:
            ids = [BOS]
        ids = ids[-self.context :]
        t = len(ids)
        x = self.tok[ids] + self.pos[:t]
        for blk in self.blocks:
            y = self._ln(x, blk["ln1_w"], blk["ln1_b"])
            qkv = y @ blk["qkv_w"].T + blk["qkv_b"]
            q, k, v = np.split(qkv, 3, axis=-1)
            q = q.reshape(t, self.n_head, self.head_dim).transpose(1, 0, 2)
            k = k.reshape(t, self.n_head, self.head_dim).transpose(1, 0, 2)
            v = v.reshape(t, self.n_head, self.head_dim).transpose(1, 0, 2)
            scale = 1.0 / math.sqrt(self.head_dim)
            att = np.matmul(q, np.transpose(k, (0, 2, 1))) * scale
            causal = np.triu(np.ones((t, t), dtype=bool), 1)
            att = np.where(causal, -1e9, att)
            att = att - att.max(axis=-1, keepdims=True)
            weights = np.exp(att)
            weights = weights / weights.sum(axis=-1, keepdims=True)
            y = np.matmul(weights, v).transpose(1, 0, 2).reshape(t, self.n_embd)
            x = x + (y @ blk["proj_w"].T + blk["proj_b"])
            y = self._ln(x, blk["ln2_w"], blk["ln2_b"])
            y = self._gelu(y @ blk["fc_w"].T + blk["fc_b"])
            x = x + (y @ blk["out_w"].T + blk["out_b"])
        return self._ln(x, self.ln_f_w, self.ln_f_b)

    def logits_at(self, hidden_row: np.ndarray) -> np.ndarray:
        return hidden_row @ self.tok.T

    def score(self, context: str, candidate: str) -> float:
        if not candidate:
            return float("-inf")
        prefix_ids = [BOS] + self.encode(context)
        cand_ids = self.encode(candidate)
        keep = max(1, self.context - len(cand_ids))
        prefix_ids = prefix_ids[-keep:]
        ids = prefix_ids + cand_ids
        hidden = self.hidden(ids)
        logps = []
        start = len(prefix_ids) - 1
        for j, tok in enumerate(cand_ids):
            logits = self.logits_at(hidden[start + j])
            logits = logits - logits.max()
            log_z = math.log(np.exp(logits).sum())
            logps.append(float(logits[tok] - log_z))
        return sum(logps) / len(logps)

    def rank(self, context: str, candidates: list[str]) -> list[tuple[str, float]]:
        scored = [(c, self.score(context, c)) for c in candidates]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored
