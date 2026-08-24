#!/usr/bin/env python3
"""Generate the Rev A mechanical, flex-concept, and ZMK layout artifacts."""

from __future__ import annotations

import csv
import html
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPEC = json.loads((HERE / "design_spec.json").read_text())


@dataclass(frozen=True)
class Key:
    key_id: str
    side: str
    group: str
    physical_row: int
    physical_column: int
    matrix_row: int
    matrix_column: int
    logical_position: int
    x: float
    z: float
    rotation: float


def rotate_point(x: float, z: float, angle_degrees: float) -> tuple[float, float]:
    angle = math.radians(angle_degrees)
    return (
        x * math.cos(angle) - z * math.sin(angle),
        x * math.sin(angle) + z * math.cos(angle),
    )


def square_corners(
    x: float, z: float, size: float, rotation: float
) -> list[tuple[float, float]]:
    half = size / 2
    points = [(-half, -half), (half, -half), (half, half), (-half, half)]
    return [
        tuple(a + b for a, b in zip(rotate_point(px, pz, rotation), (x, z)))
        for px, pz in points
    ]


def polygon_bounds(polygons: Iterable[list[tuple[float, float]]]) -> tuple[float, ...]:
    points = [point for polygon in polygons for point in polygon]
    return (
        min(point[0] for point in points),
        min(point[1] for point in points),
        max(point[0] for point in points),
        max(point[1] for point in points),
    )


def rounded_rectangle_points(
    x_min: float,
    z_min: float,
    x_max: float,
    z_max: float,
    radius: float,
    segments_per_corner: int = 8,
) -> list[tuple[float, float]]:
    points = []
    for center_x, center_z, start_angle in [
        (x_max - radius, z_min + radius, -90),
        (x_max - radius, z_max - radius, 0),
        (x_min + radius, z_max - radius, 90),
        (x_min + radius, z_min + radius, 180),
    ]:
        for step in range(segments_per_corner + 1):
            angle = math.radians(start_angle + 90 * step / segments_per_corner)
            points.append(
                (center_x + radius * math.cos(angle), center_z + radius * math.sin(angle))
            )
    return points


def build_keys() -> list[Key]:
    layout = SPEC["layout"]
    bay = SPEC["keyboard_bay"]
    scale = layout["pitch"] / 19.05
    splay = layout["half_splay_degrees"]
    keepout = layout["mechanism_keepout"]

    # Left-half source coordinates are Corne outer-to-inner. The v4 outer thumb
    # is 1.5u; Rev A retains its center/angle but uses a donor 1u keycap.
    source: list[tuple[str, str, int, int, float, float, float]] = []
    offsets = layout["main_column_top_offsets_at_19_05_pitch"]
    for row in range(3):
        for column in range(6):
            source.append(
                (
                    f"L{row}{column}",
                    "main",
                    row,
                    column,
                    column * 19.05 * scale,
                    (offsets[column] + row * 19.05) * scale,
                    0.0,
                )
            )
    for column, thumb in enumerate(layout["thumbs_at_19_05_pitch"]):
        source.append(
            (
                f"LT{column}",
                "thumb",
                3,
                column,
                thumb["x"] * scale,
                thumb["z"] * scale,
                thumb["rotation"],
            )
        )

    rotated = []
    for key_id, group, row, column, x, z, key_rotation in source:
        x, z = rotate_point(x, z, -splay)
        rotated.append(
            (key_id, group, row, column, x, z, key_rotation - splay)
        )

    rightmost = max(
        point[0]
        for _, _, _, _, x, z, rotation in rotated
        for point in square_corners(x, z, keepout, rotation)
    )
    left_x_shift = -layout["center_web"] / 2 - rightmost

    left_precenter = [
        (
            key_id,
            group,
            row,
            column,
            x + left_x_shift,
            z,
            rotation,
        )
        for key_id, group, row, column, x, z, rotation in rotated
    ]
    both_precenter = left_precenter + [
        (
            key_id.replace("L", "R", 1),
            group,
            row,
            column,
            -x,
            z,
            -rotation,
        )
        for key_id, group, row, column, x, z, rotation in left_precenter
    ]
    precenter_bounds = polygon_bounds(
        square_corners(x, z, keepout, rotation)
        for _, _, _, _, x, z, rotation in both_precenter
    )
    bay_z_center = (bay["z_min"] + bay["z_max"]) / 2
    layout_z_center = (precenter_bounds[1] + precenter_bounds[3]) / 2
    z_shift = bay_z_center - layout_z_center

    provisional = []
    for key_id, group, row, column, x, z, rotation in both_precenter:
        side = key_id[0]
        if group == "main":
            matrix_row = row if side == "L" else row + 3
            matrix_column = column if side == "L" else 5 - column
        else:
            matrix_row = 6
            matrix_column = column if side == "L" else 5 - column
        provisional.append(
            {
                "key_id": key_id,
                "side": side,
                "group": group,
                "physical_row": row,
                "physical_column": column,
                "matrix_row": matrix_row,
                "matrix_column": matrix_column,
                "x": x,
                "z": z + z_shift,
                "rotation": rotation,
            }
        )

    logical_ids = []
    for row in range(3):
        logical_ids.extend([f"L{row}{column}" for column in range(6)])
        logical_ids.extend([f"R{row}{column}" for column in reversed(range(6))])
    logical_ids.extend(["LT0", "LT1", "LT2", "RT2", "RT1", "RT0"])
    logical_position = {key_id: position for position, key_id in enumerate(logical_ids)}

    return sorted(
        (Key(logical_position=logical_position[item["key_id"]], **item) for item in provisional),
        key=lambda key: key.logical_position,
    )


def svg_polygon(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.3f},{z:.3f}" for x, z in points)


def write_layout_csv(keys: list[Key]) -> None:
    path = HERE / "fw12_corne42_layout.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "logical_position",
                "key_id",
                "side",
                "group",
                "physical_row",
                "physical_column_outer_to_inner",
                "matrix_row",
                "matrix_column",
                "x_mm",
                "z_mm",
                "rotation_degrees",
            ]
        )
        for key in keys:
            writer.writerow(
                [
                    key.logical_position,
                    key.key_id,
                    key.side,
                    key.group,
                    key.physical_row,
                    key.physical_column,
                    key.matrix_row,
                    key.matrix_column,
                    f"{key.x:.3f}",
                    f"{key.z:.3f}",
                    f"{key.rotation:.3f}",
                ]
            )


def write_layout_svg(keys: list[Key]) -> None:
    bay = SPEC["keyboard_bay"]
    layout = SPEC["layout"]
    pad = 9
    view_x = bay["x_min"] - pad
    view_z = bay["z_min"] - pad
    width = bay["x_max"] - bay["x_min"] + 2 * pad
    height = bay["z_max"] - bay["z_min"] + 2 * pad
    rows = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{view_x} {view_z} {width} {height}" width="286.54mm" height="123.8mm">',
        "<style>",
        ".bay{fill:#f7f7f7;stroke:#333;stroke-width:.45}.keepout{fill:#cfe8ff;stroke:#246;stroke-width:.3}.cap{fill:#fff;stroke:#157;stroke-width:.25}.thumb{fill:#ffe7b3}.center{stroke:#c33;stroke-width:.25;stroke-dasharray:2 1}.label{font:2.6px sans-serif;text-anchor:middle;dominant-baseline:middle}.note{font:2.4px sans-serif;fill:#333}",
        "</style>",
        f'<rect class="bay" x="{bay["x_min"]}" y="{bay["z_min"]}" width="{bay["x_max"] - bay["x_min"]}" height="{bay["z_max"] - bay["z_min"]}" rx="1.5"/>',
        f'<line class="center" x1="0" y1="{bay["z_min"]}" x2="0" y2="{bay["z_max"]}"/>',
    ]
    for key in keys:
        keepout = square_corners(
            key.x, key.z, layout["mechanism_keepout"], key.rotation
        )
        cap = square_corners(key.x, key.z, layout["keycap_size"], key.rotation)
        thumb_class = " thumb" if key.group == "thumb" else ""
        rows.append(
            f'<polygon class="keepout{thumb_class}" points="{svg_polygon(keepout)}"/>'
        )
        rows.append(f'<polygon class="cap" points="{svg_polygon(cap)}"/>')
        rows.append(
            f'<text class="label" x="{key.x:.3f}" y="{key.z:.3f}">{html.escape(key.key_id)}</text>'
        )
    rows.extend(
        [
            f'<text class="note" x="{bay["x_min"]}" y="{bay["z_min"] - 3.2}">Rev A · 42 keys · dimensions in mm · print at 100%</text>',
            f'<text class="note" x="{bay["x_min"]}" y="{bay["z_max"] + 5.2}">Bay {bay["x_max"] - bay["x_min"]:.3f} × {bay["z_max"] - bay["z_min"]:.3f}; blue = provisional 16.60 mm mechanism reservation; white = 15.76 mm cap</text>',
            "</svg>",
        ]
    )
    (HERE / "fw12_corne42_layout.svg").write_text("\n".join(rows) + "\n")


def dxf_line(handle, x1: float, y1: float, x2: float, y2: float, layer: str) -> None:
    handle.write(
        "0\nLINE\n8\n"
        + layer
        + f"\n10\n{x1:.6f}\n20\n{y1:.6f}\n30\n0.0\n11\n{x2:.6f}\n21\n{y2:.6f}\n31\n0.0\n"
    )


def dxf_polygon(handle, points: list[tuple[float, float]], layer: str) -> None:
    for index, point in enumerate(points):
        following = points[(index + 1) % len(points)]
        dxf_line(handle, point[0], point[1], following[0], following[1], layer)


def write_carrier_dxf(keys: list[Key]) -> None:
    bay = SPEC["keyboard_bay"]
    keepout = SPEC["layout"]["mechanism_keepout"]
    path = HERE / "fw12_corne42_carrier_concept.dxf"
    with path.open("w") as handle:
        handle.write("0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n")
        handle.write("0\nSECTION\n2\nENTITIES\n")
        outer = rounded_rectangle_points(
            bay["x_min"],
            bay["z_min"],
            bay["x_max"],
            bay["z_max"],
            SPEC["carrier"]["corner_radius"],
        )
        dxf_polygon(handle, outer, "CARRIER_OUTLINE")
        for key in keys:
            dxf_polygon(
                handle,
                square_corners(key.x, key.z, keepout, key.rotation),
                "MECHANISM_RESERVATION",
            )
        dxf_line(handle, 0, bay["z_min"], 0, bay["z_max"], "DATUM")
        handle.write("0\nENDSEC\n0\nEOF\n")


def write_carrier_step(keys: list[Key]) -> bool:
    try:
        import cadquery as cq
    except ImportError:
        return False

    bay = SPEC["keyboard_bay"]
    carrier = SPEC["carrier"]
    keepout = SPEC["layout"]["mechanism_keepout"]
    width = bay["x_max"] - bay["x_min"]
    depth = bay["z_max"] - bay["z_min"]
    center_z = (bay["z_min"] + bay["z_max"]) / 2
    model = (
        cq.Workplane("XY")
        .center(0, center_z)
        .rect(width, depth)
        .extrude(carrier["thickness"])
        .edges("|Z")
        .fillet(carrier["corner_radius"])
    )
    for key in keys:
        cutter = (
            cq.Workplane("XY")
            .center(key.x, key.z)
            .rect(keepout, keepout)
            .extrude(carrier["thickness"] + 2)
            .rotate((key.x, key.z, 0), (key.x, key.z, 1), key.rotation)
        )
        model = model.cut(cutter)
    cq.exporters.export(model, str(HERE / "fw12_corne42_carrier_concept.step"))
    cq.exporters.export(model, str(HERE / "fw12_corne42_carrier_concept.stl"))
    return True


def write_matrix_csv(keys: list[Key]) -> None:
    path = ROOT / "electrical" / "fw12_corne42_matrix.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "key_id",
                "logical_position",
                "row",
                "row_signal",
                "provisional_fpc_row_pin",
                "column",
                "column_signal",
                "provisional_fpc_column_pin",
                "diode",
                "diode_cathode",
                "x_mm",
                "z_mm",
            ]
        )
        for key in keys:
            writer.writerow(
                [
                    key.key_id,
                    key.logical_position,
                    key.matrix_row,
                    f"KSI{key.matrix_row}",
                    key.matrix_row + 1,
                    key.matrix_column,
                    f"KSO{key.matrix_column}",
                    key.matrix_column + 9,
                    f"D{key.logical_position + 1}",
                    f"KSI{key.matrix_row}",
                    f"{key.x:.3f}",
                    f"{key.z:.3f}",
                ]
            )


def write_flex_svg(keys: list[Key]) -> None:
    bay = SPEC["keyboard_bay"]
    path = ROOT / "electrical" / "fw12_corne42_flex_concept.svg"
    pad = 9
    rows = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="{bay["x_min"] - pad} {bay["z_min"] - pad} {bay["x_max"] - bay["x_min"] + 2 * pad} {bay["z_max"] - bay["z_min"] + 2 * pad}">',
        "<style>.outline{fill:#fff8d8;stroke:#444;stroke-width:.45}.row{stroke:#1677b8;stroke-width:.45;fill:none}.col{stroke:#d36b1f;stroke-width:.45;fill:none}.contact{fill:white;stroke:#222;stroke-width:.25}.diode{fill:#ddd;stroke:#222;stroke-width:.2}.label{font:2.3px sans-serif;text-anchor:middle;dominant-baseline:middle}.note{font:2.4px sans-serif}</style>",
        f'<rect class="outline" x="{bay["x_min"]}" y="{bay["z_min"]}" width="{bay["x_max"] - bay["x_min"]}" height="{bay["z_max"] - bay["z_min"]}" rx="1.5"/>',
    ]
    # These colored segments communicate connectivity only. They are deliberately
    # not copper routing or length/tolerance-controlled fabrication geometry.
    matrix = {(key.matrix_row, key.matrix_column): key for key in keys}
    for row in range(7):
        row_keys = sorted((key for key in keys if key.matrix_row == row), key=lambda key: key.x)
        rows.append(
            '<polyline class="row" points="'
            + " ".join(f"{key.x:.3f},{key.z + 2.2:.3f}" for key in row_keys)
            + '"/>'
        )
    for column in range(6):
        column_keys = sorted(
            (key for key in keys if key.matrix_column == column), key=lambda key: key.z
        )
        rows.append(
            '<polyline class="col" points="'
            + " ".join(f"{key.x + 2.2:.3f},{key.z:.3f}" for key in column_keys)
            + '"/>'
        )
    for key in keys:
        rows.append(f'<circle class="contact" cx="{key.x}" cy="{key.z}" r="3.0"/>')
        rows.append(
            f'<rect class="diode" x="{key.x - 2.0:.3f}" y="{key.z + 3.4:.3f}" width="4" height="1.7"/>'
        )
        rows.append(
            f'<text class="label" x="{key.x}" y="{key.z}">{key.matrix_row},{key.matrix_column}</text>'
        )
    rows.extend(
        [
            f'<text class="note" x="{bay["x_min"]}" y="{bay["z_min"] - 3.2}">Flex connectivity concept only — blue KSI rows, orange KSO columns, cathodes toward KSI</text>',
            f'<text class="note" x="{bay["x_min"]}" y="{bay["z_max"] + 5.2}">No production copper routing, tail geometry, stiffener, or scissor-contact artwork is implied</text>',
            "</svg>",
        ]
    )
    path.write_text("\n".join(rows) + "\n")


def write_zmk_layout(keys: list[Key]) -> None:
    zmk = ROOT / "zmk"
    bay = SPEC["keyboard_bay"]
    pitch = SPEC["layout"]["pitch"]
    logical = sorted(keys, key=lambda key: key.logical_position)
    lines = [
        "/* Generated by mechanical/generate_design.py. */",
        "/* SPDX-License-Identifier: MIT */",
        "#include <dt-bindings/zmk/matrix_transform.h>",
        "#include <physical_layouts.dtsi>",
        "",
        "/ {",
        "    fw12_corne42_transform: fw12_corne42_transform {",
        '        compatible = "zmk,matrix-transform";',
        "        rows = <7>;",
        "        columns = <6>;",
        "        map = <",
    ]
    for start in (0, 12, 24, 36):
        segment = logical[start : start + (12 if start < 36 else 6)]
        lines.append(
            "            "
            + " ".join(f"RC({key.matrix_row},{key.matrix_column})" for key in segment)
        )
    lines.extend(
        [
            "        >;",
            "    };",
            "",
            "    fw12_corne42_layout: fw12_corne42_layout {",
            '        compatible = "zmk,physical-layout";',
            '        display-name = "Framework 12 Corne 42";',
            "        transform = <&fw12_corne42_transform>;",
            "",
            "        keys //                    w   h    x    y      rot     rx    ry",
        ]
    )
    min_center_x = min(key.x for key in logical)
    min_center_z = min(key.z for key in logical)
    attrs = []
    for key in logical:
        center_x = round((key.x - min_center_x) / pitch * 100 + 50)
        center_z = round((key.z - min_center_z) / pitch * 100 + 50)
        rotation = round(key.rotation * 100)
        attrs.append(
            f"<&key_physical_attrs 100 100 {center_x - 50:4d} {center_z - 50:4d} "
            f"{f'({rotation})' if rotation < 0 else str(rotation):>7} {center_x:5d} {center_z:5d}>"
        )
    for index, attr in enumerate(attrs):
        operator = "=" if index == 0 else ","
        lines.append(f"            {operator} {attr}")
    lines.extend(["            ;", "    };", "};", ""])
    (zmk / "fw12_corne42-layouts.dtsi").write_text("\n".join(lines))


def main() -> None:
    keys = build_keys()
    write_layout_csv(keys)
    write_layout_svg(keys)
    write_carrier_dxf(keys)
    step_written = write_carrier_step(keys)
    write_matrix_csv(keys)
    write_flex_svg(keys)
    write_zmk_layout(keys)
    print(f"Generated artifacts for {len(keys)} keys.")
    if not step_written:
        print("CadQuery is not installed; skipped STEP and STL carrier exports.")


if __name__ == "__main__":
    main()
