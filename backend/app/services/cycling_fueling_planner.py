"""Re-export shim: the implementation lives in `app.services.fitness.cycling_fueling_planner` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.cycling_fueling_planner` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import cycling_fueling_planner as _impl

_sys.modules[__name__] = _impl
