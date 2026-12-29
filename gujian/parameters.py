"""Public JSON fields for the starter recipes. Distances are in metres."""

from dataclasses import asdict
from math import isfinite

COLUMNS = ("vermilion", "timber", "oxblood")
TILES = ("green", "blue", "ochre", "charcoal")
LIMITS = {
    "sides": {"type": "integer", "enum": [4, 6, 8]},
    "radius": {"type": "number", "minimum": 1.8, "maximum": 8},
    "column_height": {"type": "number", "minimum": 1.8, "maximum": 10},
    "column_radius": {"type": "number", "minimum": 0.09, "maximum": 0.36},
    "column_finish": {"type": "string", "enum": list(COLUMNS)},
    "doukou": {"type": "number", "minimum": 0.04, "maximum": 0.12},
    "steps": {"type": "integer", "minimum": 1, "maximum": 4},
    "overhang": {"type": "number", "minimum": 0.6, "maximum": 2.4},
    "rise": {"type": "number", "minimum": 0.8, "maximum": 13.6},
    "upturn": {"type": "number", "exclusiveMinimum": 0, "maximum": 2.04},
    "tiles": {"type": "string", "enum": list(TILES)},
    "railings": {"type": "boolean"},
    "span": {"type": "number", "minimum": 1.6, "maximum": 8},
    "scale": {"type": "number", "minimum": 0.05, "maximum": 10},
}
TYPES = {"number": (int, float), "integer": (int,), "string": (str,), "boolean": (bool,)}


def validate(recipe):
    for name, value in asdict(recipe).items():
        rule = LIMITS[name]
        kind = rule["type"]
        if type(value) not in TYPES[kind]:
            raise ValueError(f"{name} must be a {kind}")
        if "enum" in rule and value not in rule["enum"]:
            raise ValueError(f"{name} must be one of {rule['enum']}")
        if "maximum" in rule:
            lower = rule.get("minimum", rule.get("exclusiveMinimum"))
            if (
                not lower <= value <= rule["maximum"]
                or not isfinite(value)
                or ("exclusiveMinimum" in rule and value == lower)
            ):
                op = "<" if "exclusiveMinimum" in rule else "<="
                raise ValueError(f"Expected {lower} {op} {name} <= {rule['maximum']}")


def schema():
    """Draft 2020-12. Joint closure and relations between dimensions are checked at build time."""
    from .project import RECIPES

    designs = []
    for key, recipe in RECIPES.items():
        properties = {k: {**LIMITS[k], "default": v} for k, v in asdict(recipe()).items()}
        designs.append(
            {
                "type": "object",
                "required": ["version", "name", "type", "parameters"],
                "additionalProperties": False,
                "properties": {
                    "$schema": {"type": "string"},
                    "version": {"const": 1},
                    "name": {"type": "string", "minLength": 1, "maxLength": 120, "pattern": r"\S"},
                    "type": {"const": key},
                    "parameters": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": properties,
                    },
                },
            }
        )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Gujian project v1",
        "oneOf": designs,
    }
