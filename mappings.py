# mappings.py
"""
Mouse → channel mappings for different recording batches.
"""

# Full mapping (kept in case you need it globally)
MOUSE_MAPPINGS = {
    "4244": ["4 RP"],   # batch 1
    "4245": ["1 RP"],
    "4252": ["C14"],
    "4248": ["C110"],
    "4254": ["C102"],
    "4255": ["7 RP"],
    "4256": ["C94"],
    "4759": ["9RP"],    # batch 2
    "4763": ["5 RP"],
    "4764": ["4 RP"],
    "4765": ["C94"],
}

# Batch-specific mappings you use in the pipeline
MAP_BATCH_ONE = {
    "4244": ["4 RP"],
    "4245": ["1 RP"],
    "4252": ["C14"],
    "4248": ["C110"],
    "4254": ["C102"],
    "4255": ["7 RP"],
    "4256": ["C94"],
}

MAP_BATCH_TWO = {
    "4759": ["9RP"],
    "4763": ["5 RP"],
    "4764": ["4 RP"],
    "4765": ["C94"],
}
