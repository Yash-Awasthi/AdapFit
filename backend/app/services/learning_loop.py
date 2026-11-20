"""Re-export shim: the implementation lives in `app.services.ai.learning_loop` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.learning_loop` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.ai import learning_loop as _impl

_sys.modules[__name__] = _impl
