"""Re-export shim: the implementation lives in `app.services.clinical.hospital_at_home` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.hospital_at_home` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import hospital_at_home as _impl

_sys.modules[__name__] = _impl
