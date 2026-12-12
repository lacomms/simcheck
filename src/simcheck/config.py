"""Every tunable number lives here (decisions D5, D6, D7, D8 in docs/decisions.md)."""

DEFAULT_N = 5  # placeholder from Figure 10; calibration decides the real value
DEFAULT_W = 4  # placeholder from Figure 10; calibration decides the real value
HASH_BYTES = 8  # D8: 64-bit n-gram hashes
TOKEN_SEP = "\x1f"  # D8: separator between tokens before hashing
BAND_F1_RATIO = 0.90  # D5: borderline walks down while F1 >= ratio * best F1
BAND_MIN_WIDTH = 0.05  # D5: minimum band width when the walk stops at once
BOILER_RATIO = 0.5  # D6: df/N at or above this means boilerplate
MIN_FILES_FOR_BREAKDOWN = 10  # D6: below this, show "breakdown unreliable"
MIN_COMPARABLE_FILES = 2  # D10: need at least two comparable files
