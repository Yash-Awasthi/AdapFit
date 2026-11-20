"""Re-export shim: the implementation lives in `app.services.platform.health_data_security` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.health_data_security` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.platform import health_data_security as _impl

_sys.modules[__name__] = _impl
