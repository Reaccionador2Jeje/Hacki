"""Small decoder-only Transformer implemented for Hacki training experiments."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class ModelConfig:
    vocab_size: int = 259
    context_size: int = 256
    embedding_dim: int = 128
    heads: int = 4
    layers: int = 2
    dropout: float = 0.1

    def validate(self) -> None:
        if self.embedding_dim % self.heads:
            raise ValueError("embedding_dim must be divisible by heads")
        if min(self.context_size, self.embedding_dim, self.heads, self.layers) < 1:
            raise ValueError("model dimensions must be positive")

    def to_dict(self) -> dict:
        return asdict(self)


class CausalBlock(nn.Module):
    def __init__(self, config: ModelConfig):
        super().__init__()
        self.norm1 = nn.LayerNorm(config.embedding_dim)
        self.attention = nn.MultiheadAttention(
            config.embedding_dim, config.heads,
            dropout=config.dropout, batch_first=True,
        )
        self.norm2 = nn.LayerNorm(config.embedding_dim)
        self.feed_forward = nn.Sequential(
            nn.Linear(config.embedding_dim, config.embedding_dim * 4),
            nn.GELU(),
            nn.Linear(config.embedding_dim * 4, config.embedding_dim),
            nn.Dropout(config.dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        length = x.size(1)
        mask = torch.triu(
            torch.ones(length, length, device=x.device, dtype=torch.bool), diagonal=1
        )
        normalized = self.norm1(x)
        attended, _ = self.attention(
            normalized, normalized, normalized, attn_mask=mask, need_weights=False
        )
        x = x + attended
        return x + self.feed_forward(self.norm2(x))


class HackiLanguageModel(nn.Module):
    def __init__(self, config: ModelConfig | None = None):
        super().__init__()
        self.config = config or ModelConfig()
        self.config.validate()
        self.token_embedding = nn.Embedding(self.config.vocab_size, self.config.embedding_dim)
        self.position_embedding = nn.Embedding(self.config.context_size, self.config.embedding_dim)
        self.blocks = nn.ModuleList(
            CausalBlock(self.config) for _ in range(self.config.layers)
        )
        self.final_norm = nn.LayerNorm(self.config.embedding_dim)
        self.output = nn.Linear(self.config.embedding_dim, self.config.vocab_size, bias=False)
        self.output.weight = self.token_embedding.weight

    def forward(self, tokens: torch.Tensor, targets: torch.Tensor | None = None):
        batch, length = tokens.shape
        if length > self.config.context_size:
            raise ValueError("input exceeds model context size")
        positions = torch.arange(length, device=tokens.device)
        x = self.token_embedding(tokens) + self.position_embedding(positions)[None, :, :]
        for block in self.blocks:
            x = block(x)
        logits = self.output(self.final_norm(x))
        loss = None
        if targets is not None:
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), targets.reshape(-1))
        return logits, loss

    @torch.inference_mode()
    def generate(self, tokens: torch.Tensor, max_new_tokens: int = 160,
                 temperature: float = 0.85, top_k: int = 32) -> torch.Tensor:
        if not 0.1 <= temperature <= 2.0:
            raise ValueError("temperature must be between 0.1 and 2.0")
        self.eval()
        for _ in range(max_new_tokens):
            window = tokens[:, -self.config.context_size:]
            logits, _ = self(window)
            logits = logits[:, -1, :] / temperature
            if top_k > 0:
                values, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                logits[logits < values[:, [-1]]] = -float("inf")
            probabilities = F.softmax(logits, dim=-1)
            next_token = torch.multinomial(probabilities, num_samples=1)
            tokens = torch.cat((tokens, next_token), dim=1)
            if next_token.item() == 2:
                break
        return tokens
