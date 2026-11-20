"""Re-export shim: the implementation lives in `app.services.fitness.exercise_service` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.exercise_service` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import exercise_service as _impl

_sys.modules[__name__] = _impl
