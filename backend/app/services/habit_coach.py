"""Re-export shim: the implementation lives in `app.services.platform.habit_coach` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.habit_coach` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.platform import habit_coach as _impl

_sys.modules[__name__] = _impl
