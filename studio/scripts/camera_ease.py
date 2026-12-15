"""Camera easing for build_scene.py (pure Python, no bpy).

ease_ricks_40(t) is the Ricks Clips camera velocity curve: speed starts at zero (soft ease-in), peaks at 40% of
the move and settles slowly to zero at the end. It is the integral of a Beta(2.2, 2.8) speed profile
(speed ~ t^1.2 * (1-t)^1.8, mode = 1.2/(1.2+1.8) = 0.40), tabulated once and linearly interpolated.

Note: the ease_ricks_40 in cinema_3d.py has a docstring peak of ~0.38 but its actual speed starts at full speed
and peaks at t=0.28, so it is NOT copied verbatim; this version honours the documented shape.
"""
from __future__ import annotations

PEAK = 0.40
_A, _B = 1.2, 1.8  # speed ~ t**_A * (1-t)**_B ; peak at _A / (_A + _B)
_N = 2000
_TABLE: list[float] = []


def _build() -> None:
    acc, prev = 0.0, 0.0
    _TABLE.append(0.0)
    for i in range(1, _N + 1):
        t = i / _N
        v = t ** _A * (1.0 - t) ** _B
        acc += 0.5 * (prev + v) / _N
        prev = v
        _TABLE.append(acc)
    total = _TABLE[-1]
    for i in range(_N + 1):
        _TABLE[i] /= total


def ease_ricks_40(t: float) -> float:
    """0..1 -> 0..1, monotonic, zero speed at both ends, peak speed at t = 0.40."""
    if not _TABLE:
        _build()
    t = max(0.0, min(1.0, t))
    x = t * _N
    i = min(int(x), _N - 1)
    return _TABLE[i] + (_TABLE[i + 1] - _TABLE[i]) * (x - i)
