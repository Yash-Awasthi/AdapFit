"""Re-export shim: the implementation lives in `app.services.ai.safety_policy` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.safety_policy` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.ai import safety_policy as _impl

_sys.modules[__name__] = _impl
