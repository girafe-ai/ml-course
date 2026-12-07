"""Corpus and model configuration shared by the student notebook and the instructor check."""

import hashlib
import random
import re
import unicodedata
from collections import Counter
from pathlib import Path

SEED = 2026
CONTEXT = 64
PAD, UNK, BOS, EOS = "<pad>", "<unk>", "<bos>", "<eos>"
SPECIAL = [PAD, UNK, BOS, EOS]
TOKEN = re.compile(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*|\d+|\n|[^\w\s]", re.UNICODE)


def tokenize(text):
    return TOKEN.findall(unicodedata.normalize("NFC", text).lower())


def read_documents(path):
    """Blank-line-separated works, or stanzas in the single-work demo."""
    text = Path(path).read_text(encoding="utf-8-sig")
    documents = {}
    for block in re.split(r"\n[ \t]*\n(?:[ \t]*\n)*", text.strip()):
        lines = [" ".join(line.split()) for line in block.splitlines() if line.strip()]
        if len(lines) < 2:
            continue
        tokens = tokenize("\n".join(lines))
        key = hashlib.sha256(" ".join(tokens).encode("utf-8")).hexdigest()
        documents[key] = tokens
    if len(documents) < 3:
        raise ValueError("Provide at least three distinct multiline works separated by blank lines.")
    return documents


def split_documents(documents, seed=SEED):
    keys = sorted(documents)
    random.Random(seed).shuffle(keys)
    held_out = max(1, len(keys) // 10)
    return dict(train=keys[2 * held_out:], validation=keys[:held_out],
                test=keys[held_out:2 * held_out])


def vocabulary(train_documents):
    counts = Counter(token for doc in train_documents for token in doc)
    kept = sorted(token for token, count in counts.items() if count >= 2 or token == "\n")
    return {token: index for index, token in enumerate(SPECIAL + kept)}


def encode(tokens, vocab):
    return [vocab.get(token, vocab[UNK]) for token in tokens]


def line_key(line):
    """Case-insensitive sequence of words/numbers, ignoring spacing and punctuation."""
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", line).lower()))


def train_line_keys(train_documents):
    return {key for doc in train_documents for line in " ".join(doc).split("\n")
            if (key := line_key(line))}


def blocks(document, vocab, context=CONTEXT):
    """Nonoverlapping target ranges. Each target, including EOS, occurs exactly once."""
    if context < 1:
        raise ValueError("context must be positive")
    ids = [vocab[BOS], *encode(document, vocab), vocab[EOS]]
    for start in range(0, len(ids) - 1, context):
        stop = min(start + context, len(ids) - 1)
        yield ids[start:stop], ids[start + 1:stop + 1]


def llama_config(vocab_size, preset="colab"):
    from transformers import LlamaConfig

    width, hidden, layers, heads = {"colab": (256, 768, 4, 8), "small": (96, 256, 2, 4)}[preset]
    pad, _, bos, eos = range(len(SPECIAL))
    return LlamaConfig(
        vocab_size=vocab_size, hidden_size=width, intermediate_size=hidden,
        num_hidden_layers=layers, num_attention_heads=heads, num_key_value_heads=heads // 2,
        max_position_embeddings=CONTEXT, tie_word_embeddings=True,
        pad_token_id=pad, bos_token_id=bos, eos_token_id=eos,
    )


def limit_cuda_allocator(device):
    """Leave headroom within the course's decimal 10 GB per-process VRAM budget."""
    import torch

    index = device.index if device.index is not None else torch.cuda.current_device()
    total = torch.cuda.get_device_properties(index).total_memory
    torch.cuda.set_per_process_memory_fraction(min(0.9, 8_000_000_000 / total), index)
