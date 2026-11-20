"""Re-export shim: the implementation lives in `app.services.fitness.sleep_audio_analyzer` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.sleep_audio_analyzer` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import sleep_audio_analyzer as _impl

_sys.modules[__name__] = _impl
