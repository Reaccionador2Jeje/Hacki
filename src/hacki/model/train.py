"""Train Hacki's small language model from a user-curated JSONL corpus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset

from .tokenizer import ByteTokenizer
from .transformer import HackiLanguageModel, ModelConfig


class TokenWindows(Dataset):
    def __init__(self, texts: list[str], context_size: int):
        tokenizer = ByteTokenizer()
        tokens: list[int] = []
        for text in texts:
            tokens.extend(tokenizer.encode(text, add_bos=True, add_eos=True))
        self.windows = [
            torch.tensor(tokens[i:i + context_size + 1], dtype=torch.long)
            for i in range(max(0, len(tokens) - context_size))
        ]

    def __len__(self):
        return len(self.windows)

    def __getitem__(self, index):
        chunk = self.windows[index]
        return chunk[:-1], chunk[1:]


def main():
    parser = argparse.ArgumentParser(description="Train Hacki AI from scratch.")
    parser.add_argument("--data", default="data/train.jsonl")
    parser.add_argument("--output", default="artifacts/hacki.pt")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--context", type=int, default=256)
    parser.add_argument("--embedding", type=int, default=128)
    parser.add_argument("--layers", type=int, default=2)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    args = parser.parse_args()

    data_path = Path(args.data)
    if not data_path.exists():
        raise SystemExit(f"Training corpus not found: {data_path}")
    texts = []
    for line_number, line in enumerate(data_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        record = json.loads(line)
        text = record.get("text")
        if not isinstance(text, str) or not text.strip():
            raise SystemExit(f"Invalid text field on line {line_number}")
        texts.append(text)
    if not texts:
        raise SystemExit("Training corpus is empty.")

    config = ModelConfig(
        context_size=args.context, embedding_dim=args.embedding,
        layers=args.layers, heads=args.heads,
    )
    dataset = TokenWindows(texts, config.context_size)
    if not len(dataset):
        raise SystemExit("Corpus is too small for the selected context size.")
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, drop_last=False)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = HackiLanguageModel(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)
    step = 0
    while step < args.steps:
        for inputs, targets in loader:
            inputs, targets = inputs.to(device), targets.to(device)
            _, loss = model(inputs, targets)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            step += 1
            if step % 50 == 0 or step == 1:
                print(f"step={step} loss={loss.item():.4f}")
            if step >= args.steps:
                break

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"config": config.to_dict(), "state_dict": model.cpu().state_dict()}, output)
    print(f"Saved Hacki checkpoint: {output}")


if __name__ == "__main__":
    main()
