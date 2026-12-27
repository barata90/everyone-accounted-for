"""Small groups are never shown. This is the one place where that rule is written down."""

from __future__ import annotations

from .paths import SMALLEST


def hide(values: dict[str, int], smallest: int = SMALLEST) -> tuple[dict[str, int], int]:
    """Put small numbers of people together in one line, so that a reason never points to a few persons.

    Returns the numbers that may be shown, and the sum of the ones that may not. The total stays exact.
    If only one number is small, its sum would give it away. Then the next smallest number is hidden with it.
    """
    small = [k for k, v in values.items() if 0 < abs(v) < smallest]
    if len(small) == 1:
        rest = sorted((k for k, v in values.items() if abs(v) >= smallest), key=lambda k: abs(values[k]))
        small += rest[:1]
    shown = {k: v for k, v in values.items() if k not in small}
    return shown, sum(values[k] for k in small)


def or_few(n: int, smallest: int = SMALLEST) -> int | None:
    """A single number, or nothing when it stands for a small group."""
    return None if 0 < n < smallest else n
