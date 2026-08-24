#!/usr/bin/env python3
"""Dependency-free consistency checks for the Corne 42 Rev A package."""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "mechanical" / "design_spec.json").read_text())


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def corners(x: float, z: float, size: float, angle: float) -> list[tuple[float, float]]:
    result = []
    angle = math.radians(angle)
    for px, pz in [(-size / 2, -size / 2), (size / 2, -size / 2), (size / 2, size / 2), (-size / 2, size / 2)]:
        result.append(
            (
                x + px * math.cos(angle) - pz * math.sin(angle),
                z + px * math.sin(angle) + pz * math.cos(angle),
            )
        )
    return result


def axes(polygon: list[tuple[float, float]]):
    for index, point in enumerate(polygon):
        following = polygon[(index + 1) % len(polygon)]
        edge = (following[0] - point[0], following[1] - point[1])
        length = math.hypot(*edge)
        yield (-edge[1] / length, edge[0] / length)


def overlaps(first, second, tolerance=1e-7) -> bool:
    for axis in list(axes(first)) + list(axes(second)):
        projection_a = [point[0] * axis[0] + point[1] * axis[1] for point in first]
        projection_b = [point[0] * axis[0] + point[1] * axis[1] for point in second]
        if max(projection_a) <= min(projection_b) + tolerance or max(projection_b) <= min(projection_a) + tolerance:
            return False
    return True


def count_keymap_bindings(text: str) -> list[int]:
    blocks = re.findall(r"bindings\s*=\s*<(.*?)>;", text, re.DOTALL)
    counts = []
    for block in blocks:
        # Every binding begins with &, while behavior parameters do not.
        counts.append(len(re.findall(r"&[A-Za-z_][A-Za-z0-9_]*", block)))
    return counts


def main() -> None:
    csv_path = ROOT / "mechanical" / "fw12_corne42_layout.csv"
    with csv_path.open(newline="") as handle:
        keys = list(csv.DictReader(handle))
    if len(keys) != 42:
        fail(f"expected 42 keys, found {len(keys)}")
    positions = {int(key["logical_position"]) for key in keys}
    if positions != set(range(42)):
        fail("logical positions are not exactly 0..41")
    matrix = {(int(key["matrix_row"]), int(key["matrix_column"])) for key in keys}
    if matrix != {(row, column) for row in range(7) for column in range(6)}:
        fail("matrix does not cover every 7x6 row/column pair exactly once")

    bay = SPEC["keyboard_bay"]
    size = SPEC["layout"]["mechanism_keepout"]
    polygons = {}
    for key in keys:
        polygon = corners(
            float(key["x_mm"]),
            float(key["z_mm"]),
            size,
            float(key["rotation_degrees"]),
        )
        polygons[key["key_id"]] = polygon
        for x, z in polygon:
            if not (bay["x_min"] - 0.001 <= x <= bay["x_max"] + 0.001):
                fail(f'{key["key_id"]} exceeds the bay in X')
            if not (bay["z_min"] - 0.001 <= z <= bay["z_max"] + 0.001):
                fail(f'{key["key_id"]} exceeds the bay in Z')
    key_ids = list(polygons)
    for index, key_id in enumerate(key_ids):
        for other_id in key_ids[index + 1 :]:
            if overlaps(polygons[key_id], polygons[other_id]):
                fail(f"mechanism reservations overlap: {key_id}, {other_id}")

    matrix_rows = list(
        csv.DictReader((ROOT / "electrical" / "fw12_corne42_matrix.csv").open(newline=""))
    )
    if len(matrix_rows) != 42:
        fail("electrical matrix CSV does not contain 42 keys")
    dtsi = (ROOT / "zmk" / "fw12_corne42-layouts.dtsi").read_text()
    rc_pairs = re.findall(r"RC\((\d+),(\d+)\)", dtsi)
    if len(rc_pairs) != 42 or set(rc_pairs) != {
        (str(row), str(column)) for row in range(7) for column in range(6)
    }:
        fail("ZMK transform is not a unique 7x6 allocation")
    physical_attrs = re.findall(r"&key_physical_attrs\b", dtsi)
    if len(physical_attrs) != 42:
        fail(f"expected 42 ZMK physical keys, found {len(physical_attrs)}")
    binding_counts = count_keymap_bindings(
        (ROOT / "zmk" / "fw12_corne42.keymap").read_text()
    )
    if binding_counts != [42, 42, 42]:
        fail(f"ZMK layers must each contain 42 bindings; found {binding_counts}")

    for relative_path in [
        "mechanical/fw12_corne42_layout.svg",
        "mechanical/fw12_corne42_carrier_concept.dxf",
        "electrical/fw12_corne42_flex_concept.svg",
    ]:
        path = ROOT / relative_path
        if not path.exists() or path.stat().st_size < 500:
            fail(f"missing or unexpectedly small generated file: {relative_path}")
    print("PASS: 42-key fit, non-overlap, matrix, ZMK transform, and layer counts")


if __name__ == "__main__":
    main()

