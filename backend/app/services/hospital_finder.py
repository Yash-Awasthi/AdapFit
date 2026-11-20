"""Re-export shim: the implementation lives in `app.services.clinical.hospital_finder` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.hospital_finder` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import hospital_finder as _impl

_sys.modules[__name__] = _impl
