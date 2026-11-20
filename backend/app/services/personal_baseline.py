"""Re-export shim: the implementation lives in `app.services.fitness.personal_baseline` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.personal_baseline` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import personal_baseline as _impl

_sys.modules[__name__] = _impl
