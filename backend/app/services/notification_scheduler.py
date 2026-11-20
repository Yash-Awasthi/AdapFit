"""Re-export shim: the implementation lives in `app.services.platform.notification_scheduler` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.notification_scheduler` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.platform import notification_scheduler as _impl

_sys.modules[__name__] = _impl
