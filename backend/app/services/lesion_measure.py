"""Re-export shim: the implementation lives in `app.services.clinical.lesion_measure` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.lesion_measure` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import lesion_measure as _impl

_sys.modules[__name__] = _impl
