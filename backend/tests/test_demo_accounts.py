"""A demo account is flagged and excluded from usage (plan m2.6)."""

from fastapi.testclient import TestClient

from app.core import demo_accounts
from app.main import app

c = TestClient(app)


def test_the_prefix_and_the_marker_both_flag_a_demo_account():
    demo_accounts.clear()
    assert demo_accounts.is_demo("demo-abc") is True
    demo_accounts.mark("screenshot-user")
    assert demo_accounts.is_demo("screenshot-user") is True
    assert demo_accounts.is_demo("real-user") is False
    assert demo_accounts.is_demo(None) is False


def test_the_endpoint_marks_an_account():
    demo_accounts.clear()
    body = c.post("/api/v1/admin/demo/screenshot-user").json()
    assert body["demo"] is True
    assert demo_accounts.all_demo() == ["screenshot-user"]
