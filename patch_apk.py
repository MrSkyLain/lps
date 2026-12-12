"""Reassemble the signed APK from the previous release and a compressed binary delta."""
import lzma
from pathlib import Path


def apply_delta(previous, path):
    with lzma.open(path) as patch:
        result = bytearray()
        while header := patch.readline():
            start, size, changed = map(int, header.split())
            block = previous[start:start+size]
            if changed:
                block = bytes(a ^ b for a, b in zip(block, patch.read(size)))
            result.extend(block)
    return result
