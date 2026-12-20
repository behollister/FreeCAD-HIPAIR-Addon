# -*- coding: utf-8 -*-
# cspace_core — vendored exact c-space geometry core for the importer addon.
# SPDX-License-Identifier: LGPL-2.1-or-later
# A Python port of the HIPAIR geometry core. The original algorithm and its C++
# implementation are by Elisha Sacks and Leo Joskowicz
# (https://www.cs.purdue.edu/archives/2008/eps/hipair.html).
# Port (c) 2026 Brad Eric Hollister. Released under the LGPL-2.1-or-later with
# Elisha Sacks's permission (2026-12-15).
#
# This is a byte-for-byte copy of py_v2/shared/ (the validated line-for-line
# Python port of the original hipair C++ geometry: point/arrange/region/cs/
# mtriangulate/system).  It is vendored because the importer addon is a
# standalone FreeCAD package and cannot import across submodule repos at
# runtime.  Keep it in sync with py_v2/shared/ when the port changes
# (tools/cspace_check.py asserts parity).
#
# This is the EXACT arrangement-of-algebraic-curves configuration space:
# contact curves -> planar sweep (arrange) -> free/blocked Regions, with NO
# grid sampling.  It reproduces what hipair itself computes (system.C /
# js_v2 / py_v2), not a sampled approximation.

from .point import Point, Angle, Triangle, signed_area
from .arrange import Segment, arrange
from .region import Region
from .cs import (Feature, ContactFunction, boundary_contacts, form_curves,
                 form_curves_bbox, fillet, EPSILON, BIGNUMBER, M_PI)
from .mtriangulate import triangulate
from .system import (Reader, System, Part, Pair, Slice, glRegion,
                     form_pair, intersection, complement, overlap, contains,
                     move_boundary, MINAREA)

__all__ = [
    "Point", "Angle", "Triangle", "signed_area",
    "Segment", "arrange", "Region",
    "Feature", "ContactFunction", "boundary_contacts", "form_curves",
    "form_curves_bbox", "fillet", "EPSILON", "BIGNUMBER", "M_PI",
    "triangulate",
    "Reader", "System", "Part", "Pair", "Slice", "glRegion",
    "form_pair", "intersection", "complement", "overlap", "contains",
    "move_boundary", "MINAREA",
]