"""Re-export shim: the implementation lives in `app.services.clinical.substance_use` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.substance_use` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import substance_use as _impl

_sys.modules[__name__] = _impl
