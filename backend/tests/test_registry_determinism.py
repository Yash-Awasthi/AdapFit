"""Registration does not depend on the order the filesystem lists modules.

The registry used to derive a prefix from the filename and rewrite `route.path`
in place when a router disagreed with `ROUTE_MAP`. Both made the final URL table a
function of directory order. Since every module now declares its prefix in
`ROUTE_MAP` and a disagreement raises, two shuffled registrations must produce the
same table (plan m3.2.2).
"""

from __future__ import annotations

import pkgutil

from fastapi import FastAPI

from app.core import registry


def _register(reverse: bool, monkeypatch) -> dict[tuple[str, str], str]:
    real = pkgutil.iter_modules

    def shuffled(path):
        modules = list(real(path))
        return list(reversed(modules)) if reverse else modules

    monkeypatch.setattr(registry.pkgutil, "iter_modules", shuffled)
    app = FastAPI()
    result = registry.register_endpoints(app)
    assert result["errors"] == 0, result
    return registry.route_claims(app)


def test_shuffled_module_order_produces_the_same_routes(monkeypatch):
    forward = _register(False, monkeypatch)
    backward = _register(True, monkeypatch)
    assert forward, "registration produced no routes"
    assert forward == backward


def test_a_router_without_a_route_map_entry_is_a_failure(monkeypatch):
    import app.api.v1.endpoints as endpoints_pkg

    real_import = registry.importlib.import_module

    class FakeModule:
        router = type("R", (), {"prefix": "", "routes": []})()

    def fake_import(name, *args, **kwargs):
        if name == "app.api.v1.endpoints.zz_unmapped":
            return FakeModule
        return real_import(name, *args, **kwargs)

    real_iter = pkgutil.iter_modules
    monkeypatch.setattr(
        registry.pkgutil,
        "iter_modules",
        lambda path: [*real_iter(path), (str(endpoints_pkg.__path__[0]), "zz_unmapped", False)],
    )
    monkeypatch.setattr(registry.importlib, "import_module", fake_import)
    result = registry.register_endpoints(FastAPI())
    assert result["errors"] == 1, result
    assert any("zz_unmapped" in name for name, _ in result["failures"])
