from __future__ import annotations

import copy
import json
import struct
from pathlib import Path
from typing import Any


GLB_MAGIC = 0x46546C67
GLB_VERSION = 2
CHUNK_JSON = 0x4E4F534A
CHUNK_BIN = 0x004E4942
COMPONENT_FLOAT = 5126
TYPE_COMPONENTS = {
    "SCALAR": 1,
    "VEC2": 2,
    "VEC3": 3,
    "VEC4": 4,
    "MAT4": 16,
}


def _pad4(data: bytes, pad_byte: bytes = b" ") -> bytes:
    pad = (-len(data)) % 4
    return data + pad_byte * pad


def read_glb(path: str | Path) -> tuple[dict[str, Any], bytes]:
    data = Path(path).read_bytes()
    if len(data) < 20:
        raise ValueError(f"GLB is too small: {path}")
    magic, version, total_length = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != GLB_VERSION:
        raise ValueError(f"Not a GLB v2 file: {path}")
    if total_length != len(data):
        raise ValueError(f"GLB length mismatch: {path}")

    offset = 12
    gltf: dict[str, Any] | None = None
    bin_chunk = b""
    while offset < len(data):
        chunk_length, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk = data[offset : offset + chunk_length]
        offset += chunk_length
        if chunk_type == CHUNK_JSON:
            gltf = json.loads(chunk.rstrip(b" \t\r\n\x00").decode("utf-8"))
        elif chunk_type == CHUNK_BIN:
            bin_chunk = chunk
    if gltf is None:
        raise ValueError(f"GLB has no JSON chunk: {path}")
    return gltf, bin_chunk


def write_glb(path: str | Path, gltf: dict[str, Any], bin_chunk: bytes) -> None:
    json_payload = json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    json_chunk = _pad4(json_payload, b" ")
    bin_padded = _pad4(bin_chunk, b"\x00")
    total_length = 12 + 8 + len(json_chunk)
    if bin_padded:
        total_length += 8 + len(bin_padded)
    chunks = [
        struct.pack("<III", GLB_MAGIC, GLB_VERSION, total_length),
        struct.pack("<II", len(json_chunk), CHUNK_JSON),
        json_chunk,
    ]
    if bin_padded:
        chunks.extend([struct.pack("<II", len(bin_padded), CHUNK_BIN), bin_padded])
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(b"".join(chunks))


def _accessor_view(gltf: dict[str, Any], accessor_index: int) -> tuple[dict[str, Any], dict[str, Any]]:
    accessor = gltf["accessors"][accessor_index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    return accessor, view


def _read_accessor_vec3(gltf: dict[str, Any], bin_chunk: bytes, accessor_index: int) -> list[tuple[float, float, float]]:
    accessor, view = _accessor_view(gltf, accessor_index)
    if accessor.get("componentType") != COMPONENT_FLOAT or accessor.get("type") != "VEC3":
        raise ValueError("Only FLOAT VEC3 POSITION accessors are supported in V0.1")
    if accessor.get("sparse"):
        raise ValueError("Sparse POSITION accessors are not supported in V0.1")
    count = int(accessor.get("count") or 0)
    base = int(view.get("byteOffset") or 0) + int(accessor.get("byteOffset") or 0)
    stride = int(view.get("byteStride") or 12)
    values: list[tuple[float, float, float]] = []
    for index in range(count):
        values.append(struct.unpack_from("<fff", bin_chunk, base + index * stride))
    return values


def collect_positions(path: str | Path) -> list[tuple[float, float, float]]:
    gltf, bin_chunk = read_glb(path)
    positions: list[tuple[float, float, float]] = []
    for mesh in gltf.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            accessor_index = (primitive.get("attributes") or {}).get("POSITION")
            if accessor_index is None:
                continue
            positions.extend(_read_accessor_vec3(gltf, bin_chunk, int(accessor_index)))
    return positions


def _color_for_position(position: tuple[float, float, float], center: tuple[float, float, float]) -> tuple[float, float, float, float]:
    x, y, z = position
    cx, cy, cz = center
    if y >= cy and z >= cz:
        return (0.95, 0.25, 0.25, 1.0)
    if y >= cy and z < cz:
        return (0.95, 0.72, 0.18, 1.0)
    if y < cy and x >= cx:
        return (0.20, 0.70, 0.45, 1.0)
    return (0.20, 0.42, 0.95, 1.0)


def _bounds_center(positions: list[tuple[float, float, float]]) -> tuple[float, float, float]:
    if not positions:
        return (0.0, 0.0, 0.0)
    mins = [min(item[i] for item in positions) for i in range(3)]
    maxs = [max(item[i] for item in positions) for i in range(3)]
    return tuple((mins[i] + maxs[i]) / 2.0 for i in range(3))  # type: ignore[return-value]


def write_vertex_color_glb(source: str | Path, destination: str | Path) -> None:
    gltf, bin_chunk = read_glb(source)
    output_gltf = copy.deepcopy(gltf)
    positions = collect_positions(source)
    center = _bounds_center(positions)
    new_bin = bytearray(bin_chunk)
    if output_gltf.get("buffers"):
        output_gltf["buffers"][0]["byteLength"] = len(new_bin)
    else:
        output_gltf["buffers"] = [{"byteLength": len(new_bin)}]
    output_gltf.setdefault("bufferViews", [])
    output_gltf.setdefault("accessors", [])

    for mesh in output_gltf.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            attributes = primitive.setdefault("attributes", {})
            position_accessor = attributes.get("POSITION")
            if position_accessor is None:
                continue
            primitive_positions = _read_accessor_vec3(gltf, bin_chunk, int(position_accessor))
            color_bytes = bytearray()
            for position in primitive_positions:
                color_bytes.extend(struct.pack("<ffff", *_color_for_position(position, center)))

            color_offset = len(new_bin)
            new_bin.extend(color_bytes)
            while len(new_bin) % 4:
                new_bin.append(0)

            buffer_view_index = len(output_gltf["bufferViews"])
            output_gltf["bufferViews"].append(
                {
                    "buffer": 0,
                    "byteOffset": color_offset,
                    "byteLength": len(color_bytes),
                    "target": 34962,
                }
            )
            accessor_index = len(output_gltf["accessors"])
            output_gltf["accessors"].append(
                {
                    "bufferView": buffer_view_index,
                    "byteOffset": 0,
                    "componentType": COMPONENT_FLOAT,
                    "count": len(primitive_positions),
                    "type": "VEC4",
                    "min": [0.0, 0.0, 0.0, 1.0],
                    "max": [1.0, 1.0, 1.0, 1.0],
                }
            )
            attributes["COLOR_0"] = accessor_index

    output_gltf["buffers"][0]["byteLength"] = len(new_bin)
    write_glb(destination, output_gltf, bytes(new_bin))


def make_minimal_glb(path: str | Path, positions: list[tuple[float, float, float]]) -> None:
    bin_chunk = bytearray()
    for position in positions:
        bin_chunk.extend(struct.pack("<fff", *position))
    gltf = {
        "asset": {"version": "2.0", "generator": "BodyPaint test fixture"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [
            {
                "primitives": [
                    {
                        "attributes": {"POSITION": 0},
                        "mode": 4,
                    }
                ]
            }
        ],
        "buffers": [{"byteLength": len(bin_chunk)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(bin_chunk), "target": 34962}],
        "accessors": [
            {
                "bufferView": 0,
                "byteOffset": 0,
                "componentType": COMPONENT_FLOAT,
                "count": len(positions),
                "type": "VEC3",
                "min": [min(item[i] for item in positions) for i in range(3)],
                "max": [max(item[i] for item in positions) for i in range(3)],
            }
        ],
    }
    write_glb(path, gltf, bytes(bin_chunk))

