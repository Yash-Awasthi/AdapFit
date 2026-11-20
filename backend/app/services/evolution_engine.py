"""Re-export shim: the implementation lives in `app.services.platform.evolution_engine` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.evolution_engine` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.platform import evolution_engine as _impl

_sys.modules[__name__] = _impl
