"""Re-export shim: the implementation lives in `app.services.fitness.biosignal_analysis` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.biosignal_analysis` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import biosignal_analysis as _impl

_sys.modules[__name__] = _impl
