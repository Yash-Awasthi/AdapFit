"""Re-export shim: the implementation lives in `app.services.clinical.openfda_client` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.openfda_client` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.clinical import openfda_client as _impl

_sys.modules[__name__] = _impl
