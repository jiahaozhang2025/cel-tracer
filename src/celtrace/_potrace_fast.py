"""A faster path search for potracer, with the same result.

potracer (tatarize's pure-Python port of potrace, GPLv2+) finds where each next path starts by
running np.nonzero over the whole bitmap, once per path. A line layer has thousands of paths, so
that search took about a fifth of a trace. Paths are found from the last row up, and taking a path
out (an XOR of its inside) never touches a row below the one it started on, so a row cursor that
only moves up finds the same pixel each time: the same paths come out, in the same order.

Importing this module swaps the faster search into potracer.
"""
from __future__ import annotations

import numpy as np
from potrace import potrace as _potrace


def bm_to_pathlist(bm: np.ndarray, turdsize: int = 2, turnpolicy: int = _potrace.POTRACE_TURNPOLICY_MINORITY) -> list:
    """potracer's bm_to_pathlist, with its findnext replaced by a row cursor."""
    plist = []
    original = bm.copy()
    y = bm.shape[0] - 1
    while True:
        # findnext: the first set pixel of the last row that has one.
        while y >= 0 and not bm[y].any():
            y -= 1
        if y < 0:
            break
        x = int(np.argmax(bm[y]))
        path = _potrace.findpath(bm, x, y + 1, original[y][x], turnpolicy)
        if path is None:
            raise ValueError
        _potrace.xor_path(bm, path)
        if path.area > turdsize:
            plist.append(path)
    return plist


_original_bm_to_pathlist = _potrace.bm_to_pathlist
_potrace.bm_to_pathlist = bm_to_pathlist
