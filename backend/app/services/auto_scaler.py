"""Re-export shim: the implementation lives in `app.services.platform.auto_scaler` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.auto_scaler` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.platform import auto_scaler as _impl

_sys.modules[__name__] = _impl
