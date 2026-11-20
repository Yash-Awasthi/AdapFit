"""Re-export shim: the implementation lives in `app.services.ai.vector_store` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.vector_store` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.ai import vector_store as _impl

_sys.modules[__name__] = _impl
