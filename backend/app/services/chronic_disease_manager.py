"""Re-export shim: the implementation lives in `app.services.clinical.chronic_disease_manager` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.chronic_disease_manager` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import chronic_disease_manager as _impl

_sys.modules[__name__] = _impl
