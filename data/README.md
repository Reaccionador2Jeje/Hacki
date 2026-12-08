# Hacki training data

Place a UTF-8 JSON Lines file at `data/train.jsonl`. Each line must be a JSON object with a non-empty `text` field:

```json
{"text":"<|user|>\nHola.\n<|assistant|>\n¡Hola! Soy Hacki, una asistente virtual de IA.\n"}
```

Use text you wrote, public-domain material, or datasets whose licenses explicitly allow the intended training and redistribution. Keep personal data, private conversations, credentials, and copyrighted books or datasets without training permission out of the corpus.

A tiny byte-level model is an experiment, not a capable general-purpose chatbot. Quality depends heavily on the size, diversity, and quality of the training corpus.
