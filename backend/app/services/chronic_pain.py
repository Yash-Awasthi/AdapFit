"""Re-export shim: the implementation lives in `app.services.clinical.chronic_pain` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.chronic_pain` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import chronic_pain as _impl

_sys.modules[__name__] = _impl
