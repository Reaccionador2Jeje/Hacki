"""Run reproducible qualitative prompts against a trained Hacki checkpoint."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import torch

from .tokenizer import ByteTokenizer
from .transformer import HackiLanguageModel, ModelConfig


PROMPTS = [
    "¿Quién eres?",
    "¿Qué es Linux?",
    "¿Qué es una API?",
    "¿Qué haces cuando no sabes algo?",
]


def main():
    parser = argparse.ArgumentParser(description="Evaluate Hacki checkpoint with fixed prompts.")
    parser.add_argument("--checkpoint", default="artifacts/hacki.pt")
    parser.add_argument("--output", default="artifacts/evaluation-samples.json")
    parser.add_argument("--max-new-tokens", type=int, default=120)
    parser.add_argument("--seed", type=int, default=1234)
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    payload = torch.load(Path(args.checkpoint), map_location=device, weights_only=True)
    config = ModelConfig(**payload["config"])
    model = HackiLanguageModel(config).to(device)
    model.load_state_dict(payload["state_dict"])
    model.eval()

    tokenizer = ByteTokenizer()
    samples = []
    for prompt in PROMPTS:
        formatted = f"<|user|>\n{prompt}\n<|assistant|>\n"
        input_ids = torch.tensor(
            [tokenizer.encode(formatted)], dtype=torch.long, device=device
        )
        with torch.inference_mode():
            generated = model.generate(
                input_ids, max_new_tokens=args.max_new_tokens,
                temperature=0.7, top_k=20,
            )
        answer = tokenizer.decode(generated[0].tolist()[input_ids.size(1):]).strip()
        samples.append({"prompt": prompt, "reply": answer})

    result = {
        "checkpoint": str(args.checkpoint),
        "seed": args.seed,
        "samples": samples,
        "note": "Qualitative smoke test only; not a measure of general capability.",
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
