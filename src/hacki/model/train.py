"""Train and evaluate Hacki's small language model from a curated JSONL corpus."""

from __future__ import annotations

import argparse
import json
import random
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


@torch.inference_mode()
def evaluate(model, loader, device: torch.device) -> float:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    for inputs, targets in loader:
        inputs, targets = inputs.to(device), targets.to(device)
        _, loss = model(inputs, targets)
        count = targets.numel()
        total_loss += loss.item() * count
        total_tokens += count
    if total_tokens == 0:
        raise SystemExit("Evaluation split produced no tokens.")
    return total_loss / total_tokens


def load_records(path: Path) -> list[str]:
    if not path.exists():
        raise SystemExit(f"Training corpus not found: {path}")
    texts = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"Invalid JSON on line {line_number}: {exc}") from exc
        text = record.get("text") if isinstance(record, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise SystemExit(f"Invalid text field on line {line_number}")
        texts.append(text)
    if len(texts) < 2:
        raise SystemExit("At least two records are required for train/validation split.")
    return texts


def main():
    parser = argparse.ArgumentParser(description="Train and evaluate Hacki AI from scratch.")
    parser.add_argument("--data", default="data/train.jsonl")
    parser.add_argument("--output", default="artifacts/hacki.pt")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--context", type=int, default=256)
    parser.add_argument("--embedding", type=int, default=128)
    parser.add_argument("--layers", type=int, default=2)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--validation-fraction", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.steps < 1:
        raise SystemExit("--steps must be at least 1.")
    if not 0.05 <= args.validation_fraction <= 0.5:
        raise SystemExit("--validation-fraction must be between 0.05 and 0.5.")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    records = load_records(Path(args.data))
    random.Random(args.seed).shuffle(records)
    validation_count = max(1, round(len(records) * args.validation_fraction))
    validation_texts = records[:validation_count]
    training_texts = records[validation_count:]

    config = ModelConfig(
        context_size=args.context, embedding_dim=args.embedding,
        layers=args.layers, heads=args.heads,
    )
    train_dataset = TokenWindows(training_texts, config.context_size)
    validation_dataset = TokenWindows(validation_texts, config.context_size)
    if not len(train_dataset) or not len(validation_dataset):
        raise SystemExit("Corpus is too small for the selected context size and split.")

    generator = torch.Generator().manual_seed(args.seed)
    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=True,
        drop_last=False, generator=generator,
    )
    validation_loader = DataLoader(
        validation_dataset, batch_size=args.batch_size, shuffle=False,
        drop_last=False,
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = HackiLanguageModel(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)

    print(
        f"records={len(records)} train_records={len(training_texts)} "
        f"validation_records={len(validation_texts)} seed={args.seed}"
    )
    initial_validation_loss = evaluate(model, validation_loader, device)
    print(f"validation_loss_before={initial_validation_loss:.4f}")

    step = 0
    while step < args.steps:
        model.train()
        for inputs, targets in train_loader:
            inputs, targets = inputs.to(device), targets.to(device)
            _, loss = model(inputs, targets)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            step += 1
            if step % 50 == 0 or step == 1:
                print(f"step={step} train_loss={loss.item():.4f}")
            if step >= args.steps:
                break

    train_eval_loader = DataLoader(
        train_dataset, batch_size=args.batch_size, shuffle=False,
    )
    final_train_loss = evaluate(model, train_eval_loader, device)
    final_validation_loss = evaluate(model, validation_loader, device)
    print(f"train_loss_final={final_train_loss:.4f}")
    print(f"validation_loss_after={final_validation_loss:.4f}")

    metrics = {
        "seed": args.seed,
        "steps": args.steps,
        "records": len(records),
        "train_records": len(training_texts),
        "validation_records": len(validation_texts),
        "initial_validation_loss": initial_validation_loss,
        "final_train_loss": final_train_loss,
        "final_validation_loss": final_validation_loss,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "config": config.to_dict(),
        "state_dict": model.cpu().state_dict(),
        "metrics": metrics,
    }, output)
    print(f"Saved Hacki checkpoint: {output}")


if __name__ == "__main__":
    main()
