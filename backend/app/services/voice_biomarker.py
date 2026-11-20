"""Re-export shim: the implementation lives in `app.services.ai.voice_biomarker` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.voice_biomarker` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.ai import voice_biomarker as _impl

_sys.modules[__name__] = _impl
