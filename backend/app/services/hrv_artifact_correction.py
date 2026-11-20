"""Re-export shim: the implementation lives in `app.services.fitness.hrv_artifact_correction` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.hrv_artifact_correction` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import hrv_artifact_correction as _impl

_sys.modules[__name__] = _impl
