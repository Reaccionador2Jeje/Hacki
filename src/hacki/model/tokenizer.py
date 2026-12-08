"""A deterministic UTF-8 byte tokenizer with three structural tokens."""

class ByteTokenizer:
    PAD = 0
    BOS = 1
    EOS = 2
    BYTE_OFFSET = 3
    VOCAB_SIZE = 259

    def encode(self, text: str, *, add_bos: bool = True, add_eos: bool = False) -> list[int]:
        ids = [byte + self.BYTE_OFFSET for byte in text.encode("utf-8")]
        if add_bos:
            ids.insert(0, self.BOS)
        if add_eos:
            ids.append(self.EOS)
        return ids

    def decode(self, ids: list[int]) -> str:
        raw = bytes(token - self.BYTE_OFFSET for token in ids
                    if self.BYTE_OFFSET <= token < self.VOCAB_SIZE)
        return raw.decode("utf-8", errors="replace")
