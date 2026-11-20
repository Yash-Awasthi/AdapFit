"""Re-export shim: the implementation lives in `app.services.social.health_chat_moderation` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.health_chat_moderation` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.social import health_chat_moderation as _impl

_sys.modules[__name__] = _impl
