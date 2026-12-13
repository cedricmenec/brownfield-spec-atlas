"""Synthetic stale contract intentionally conflicts with cancel_order."""

from orders import cancel_order


def test_repeated_cancel_was_idempotent():
    order = {"sku": "demo", "quantity": 1, "state": "cancelled"}
    assert cancel_order({"demo": 10}, order, owner=True) == 204
