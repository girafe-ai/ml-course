"""Measure one loaded decoder in a fresh process. Run with --help for the adapter API."""

import argparse
import importlib
import json
import os
import statistics
import threading
import time
from pathlib import Path

import psutil
import torch

from starter import SEED, limit_cuda_allocator


def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "mps":
        torch.mps.synchronize()


def request(stream, prompt, count):
    """Time prompt prefill + first token, then the remaining count - 1 tokens."""
    synchronize(prompt.device)
    start = time.perf_counter()
    tokens = iter(stream(prompt, count))
    next(tokens)
    synchronize(prompt.device)
    first = time.perf_counter()
    for _ in range(count - 1):
        next(tokens)
    synchronize(prompt.device)
    finish = time.perf_counter()
    if next(tokens, None) is not None:
        raise ValueError("Decoder returned more tokens than requested")
    return first - start, finish - first


def memory_run(stream, prompt, count):
    process = psutil.Process()
    baseline = process.memory_info().rss
    peak = baseline
    stop = threading.Event()

    def sample():
        nonlocal peak
        while not stop.wait(0.002):
            peak = max(peak, process.memory_info().rss)

    device = prompt.device
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    sampler = threading.Thread(target=sample)
    sampler.start()
    try:
        request(stream, prompt, count)
    finally:
        stop.set()
        sampler.join()
    peak = max(peak, process.memory_info().rss)
    mib = 1024 ** 2
    result = {"rss_before_mib": baseline / mib, "rss_sampled_peak_mib": peak / mib}
    if device.type == "cuda":
        result["cuda_peak_allocated_mib"] = torch.cuda.max_memory_allocated(device) / mib
        result["cuda_peak_reserved_mib"] = torch.cuda.max_memory_reserved(device) / mib
    return result


@torch.inference_mode()
def benchmark(stream, prompt, count=32, repeats=10):
    if count < 2 or repeats < 1:
        raise ValueError("Need at least two generated tokens and one timed request")
    for _ in range(2):
        torch.manual_seed(SEED)
        request(stream, prompt, count)
    trials = []
    for _ in range(repeats):
        torch.manual_seed(SEED)
        trials.append(request(stream, prompt, count))
    torch.manual_seed(SEED)
    memory = memory_run(stream, prompt, count)
    return {
        "pid": os.getpid(), "device": str(prompt.device), "prompt_tokens": prompt.numel(), "new_tokens": count,
        "requests": repeats, "ttft_ms": 1000 * statistics.median(first for first, _ in trials),
        "decode_tok_s": statistics.median((count - 1) / rest for _, rest in trials),
        "total_ms": 1000 * statistics.median(first + rest for first, rest in trials),
        **memory,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("adapter", help="Python module with load_decoder(checkpoint, device) returning "
                     "stream(prompt_ids, count). Yield one new token at a time from a fresh state.")
    cli.add_argument("checkpoint", type=Path)
    cli.add_argument("prompt", type=Path, help="JSON array of at least --length vocabulary IDs")
    cli.add_argument("--length", type=int, required=True)
    cli.add_argument("--device", default="cpu", choices=("cpu", "cuda", "mps"))
    args = cli.parse_args()
    ids = json.loads(args.prompt.read_text(encoding="utf-8"))
    if not isinstance(ids, list) or not 1 <= args.length <= len(ids):
        cli.error("--length must fit the supplied prompt")
    target = torch.device(args.device)
    if target.type == "cuda":
        limit_cuda_allocator(target)
    prompt = torch.tensor([ids[:args.length]], dtype=torch.long, device=target)
    stream = importlib.import_module(args.adapter).load_decoder(args.checkpoint, target)
    print(json.dumps(benchmark(stream, prompt), indent=2))
