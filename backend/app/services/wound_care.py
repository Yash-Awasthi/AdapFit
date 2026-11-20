"""Re-export shim: the implementation lives in `app.services.clinical.wound_care` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.wound_care` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import wound_care as _impl

_sys.modules[__name__] = _impl
