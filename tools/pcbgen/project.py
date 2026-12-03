"""The .kicad_pro file: board design rules and net classes shared by the schematic and the board."""

from __future__ import annotations

import json

# Conservative limits that the usual prototype fabs accept without surcharge (values in mm).
BASE_RULES = {
    "max_error": 0.005,
    "min_clearance": 0.15,
    "min_connection": 0.15,
    "min_copper_edge_clearance": 0.3,
    "min_groove_width": 0.0,
    "min_hole_clearance": 0.25,
    "min_hole_to_hole": 0.5,
    "min_microvia_diameter": 0.2,
    "min_microvia_drill": 0.1,
    "min_resolved_spokes": 1,
    "min_silk_clearance": 0.0,
    "min_text_height": 0.6,
    "min_text_thickness": 0.08,
    "min_through_hole_diameter": 0.3,
    "min_track_width": 0.15,
    "min_via_annular_width": 0.13,
    "min_via_diameter": 0.5,
    "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True,
}


def netclass(name, clearance, track, via, drill, priority=0):
    return {
        "bus_width": 12,
        "clearance": clearance,
        "diff_pair_gap": 0.25,
        "diff_pair_via_gap": 0.25,
        "diff_pair_width": 0.2,
        "line_style": 0,
        "microvia_diameter": 0.3,
        "microvia_drill": 0.1,
        "name": name,
        "pcb_color": "rgba(0, 0, 0, 0.000)",
        "priority": 2147483647 if name == "Default" else priority,
        "schematic_color": "rgba(0, 0, 0, 0.000)",
        "track_width": track,
        "via_diameter": via,
        "via_drill": drill,
        "wire_width": 6,
    }


def kicad_pro(name: str, board: dict | None = None) -> str:
    """`board` = {"classes": [netclass(...)], "patterns": [(pattern, class)], "rules": {...}, "severities": {...}}."""
    board = board or {}
    classes = board.get("classes") or [netclass("Default", 0.2, 0.25, 0.6, 0.3)]
    rules = dict(BASE_RULES)
    rules.update(board.get("rules", {}))
    design = {
        "defaults": {"zones": {"min_clearance": 0.3}},
        "rule_severities": board.get("severities", {}),
        "rules": rules,
        "track_widths": [0.0] + sorted({c["track_width"] for c in classes}),
        "via_dimensions": [{"diameter": 0.0, "drill": 0.0}]
        + [{"diameter": d, "drill": h} for d, h in sorted({(c["via_diameter"], c["via_drill"]) for c in classes})],
    }
    return json.dumps(
        {
            "board": {"design_settings": design},
            "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
            "meta": {"filename": f"{name}.kicad_pro", "version": 3},
            "net_settings": {
                "classes": classes,
                "meta": {"version": 4},
                "net_colors": None,
                "netclass_assignments": None,
                "netclass_patterns": [{"netclass": c, "pattern": p} for p, c in board.get("patterns", [])],
            },
            "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
            "sheets": [],
            "text_variables": {},
        },
        indent=2,
    ) + "\n"
