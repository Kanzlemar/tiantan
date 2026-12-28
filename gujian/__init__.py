"""Gujian · Chinese architectural components in metres, with named connection frames."""

from .assembly import Assembly, Component, Instance, Joint, Pose
from .dougong import BracketPiece, HallBracket
from .mesh import PALETTE, Mesh
from .output import save
from .parameters import schema
from .project import Bay, Pavilion, load
from .roof import Boards, Finial, Profile, Rafters, Roof
from .timber import Beam, Column, Dougong, Footing, Frieze, Platform, Railing

__all__ = [
    "PALETTE",
    "Assembly",
    "Bay",
    "Beam",
    "Boards",
    "BracketPiece",
    "Column",
    "Component",
    "Dougong",
    "Finial",
    "Footing",
    "Frieze",
    "HallBracket",
    "Instance",
    "Joint",
    "Mesh",
    "Pavilion",
    "Platform",
    "Pose",
    "Profile",
    "Rafters",
    "Railing",
    "Roof",
    "load",
    "save",
    "schema",
]
