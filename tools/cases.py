# SPDX-License-Identifier: MPL-2.0
"""Full sweep: test, working set in bytes, starting iteration count (raised until a trial lasts 0.5 s)."""
CASES = [
    ("G01", 4096, 400000), ("G02", 4096, 2048),
    ("G03", 4194304, 4), ("G04", 4194304, 4),
    ("G05", 33554432, 4), ("G06", 33554432, 4),
    ("G07", 4194304, 16), ("G07", 16777216, 16), ("G07", 33554432, 40),
    ("G08", 33554432, 1), ("G09", 4096, 256),
    ("G10", 4096, 128), ("G11", 4194304, 4), ("G12", 262144, 64),
]
