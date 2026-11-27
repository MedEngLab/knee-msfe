"""Minimal reader for VTK XML PolyData (.vtp) points, as shipped with OpenSim geometry.

Handles ascii and inline binary (base64) arrays, with or without vtkZLibDataCompressor,
UInt32 or UInt64 headers. Returns point coordinates only (enough for landmark extraction).
"""
from __future__ import annotations

import base64
import struct
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

import numpy as np

_DT = {"Float32": "<f4", "Float64": "<f8", "Int32": "<i4", "Int64": "<i8", "UInt32": "<u4", "UInt64": "<u8"}


def _decode_binary(text: str, dtype: str, compressed: bool, header64: bool) -> np.ndarray:
    text = "".join(text.split())
    hfmt, hsize = ("<Q", 8) if header64 else ("<I", 4)
    if not compressed:
        raw = base64.b64decode(text)
        n = struct.unpack(hfmt, raw[:hsize])[0]
        return np.frombuffer(raw[hsize:hsize + n], dtype=_DT[dtype])
    # compressed: header [nblocks, blocksize, lastsize, csize_1..csize_n] is base64-encoded on its own
    first = base64.b64decode(text[:((3 * hsize + 2) // 3) * 4 + 8])
    nblocks = struct.unpack(hfmt, first[:hsize])[0]
    hlen = (3 + nblocks) * hsize
    hchars = ((hlen + 2) // 3) * 4
    header = base64.b64decode(text[:hchars])
    vals = struct.unpack(f"<{3 + nblocks}{hfmt[1]}", header[:hlen])
    csizes = vals[3:]
    data = base64.b64decode(text[hchars:])
    out, pos = [], 0
    for cs in csizes:
        out.append(zlib.decompress(data[pos:pos + cs]))
        pos += cs
    return np.frombuffer(b"".join(out), dtype=_DT[dtype])


def read_vtp_points(path: str | Path) -> np.ndarray:
    root = ET.parse(path).getroot()
    compressed = root.get("compressor") is not None
    header64 = root.get("header_type", "UInt32") == "UInt64"
    arr = root.find(".//Points/DataArray")
    fmt = arr.get("format", "ascii")
    nc = int(arr.get("NumberOfComponents", "3"))
    if fmt == "ascii":
        v = np.array(arr.text.split(), float)
    elif fmt == "binary":
        v = _decode_binary(arr.text, arr.get("type"), compressed, header64).astype(float)
    else:
        raise ValueError(f"unsupported DataArray format {fmt}")
    return v.reshape(-1, nc)
