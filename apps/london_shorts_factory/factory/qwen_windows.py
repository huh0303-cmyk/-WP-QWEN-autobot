"""Read-only, CPU-only weight mapping for Pinokio's BF16 Qwen and F32 tokenizer.

The Windows copy-on-write mapping reserves commit for the whole checkpoint.
Keep the original weights file-backed during inference on smaller PCs.
"""
import json
import mmap
import struct
from contextlib import contextmanager
from unittest.mock import patch

import torch
from transformers import modeling_utils


class TensorView:
    def __init__(self, data, offset, spec):
        self.data = data
        self.dtype = spec["dtype"]
        self.shape = spec["shape"]
        self.start, self.end = (offset + n for n in spec["data_offsets"])

    def get_dtype(self):
        return self.dtype

    def get_shape(self):
        return self.shape

    def __getitem__(self, key):
        dtype = modeling_utils.str_to_torch_dtype[self.dtype]
        length = self.end - self.start
        if not 0 <= self.start <= self.end <= len(self.data):
            raise ValueError("Invalid local checkpoint tensor range")
        view = memoryview(self.data)[self.start:self.end]
        tensor = torch.frombuffer(view, dtype=dtype).reshape(self.shape) if length else torch.empty(self.shape, dtype=dtype)
        return tensor[key]


class ReadOnlyWeights:
    def __init__(self, filename, framework, device="cpu"):
        if framework != "pt" or str(device) != "cpu":
            raise ValueError("Expected a CPU PyTorch checkpoint")
        with open(filename, "rb") as file:
            self.data = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
        header_size = struct.unpack_from("<Q", self.data)[0]
        if not 0 < header_size <= min(100_000_000, len(self.data) - 8):
            raise ValueError("Invalid local checkpoint header")
        self.offset = 8 + header_size
        self.specs = json.loads(self.data[8:self.offset])
        self.meta = self.specs.pop("__metadata__", None)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        # Tensors retain their buffer references after the loader goes away.
        return False

    def keys(self):
        return self.specs.keys()

    def metadata(self):
        return self.meta

    def get_slice(self, key):
        return TensorView(self.data, self.offset, self.specs[key])

    def get_tensor(self, key):
        return self.get_slice(key)[...]


@contextmanager
def readonly_cpu_weights():
    with patch.object(modeling_utils, "safe_open", ReadOnlyWeights):
        yield
