"""Re-export shim: the implementation lives in `app.services.clinical.indian_medicines` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.indian_medicines` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import indian_medicines as _impl

_sys.modules[__name__] = _impl
