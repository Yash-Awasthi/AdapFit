"""Re-export shim: the implementation lives in `app.services.fitness.protein_recommender` (plan m3.2.3).

The module object is swapped for the real one, so `app.services.protein_recommender` keeps working
for every import that already exists and can be deleted once nothing names this path.
"""

import sys as _sys

from app.services.fitness import protein_recommender as _impl

_sys.modules[__name__] = _impl
