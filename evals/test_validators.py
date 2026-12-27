"""Offline regression checks: no real Gemini or HTTP calls."""
import httpx
from evals.validators import validate, can_confirm
from evals.runner import run_case
from evals.metrics import status

DISH = {"id": "D0001", "restaurant_id": "R001", "name": "Spicy Dosa",
        "veg_type": "veg", "jain_friendly": False, "spice_level": 4,
        "allergens": [], "price": 200}
RESTAURANT = {"id": "R001", "is_open": True, "city": "Bengaluru"}
CASE = {"id": 1, "profile": {"diet": "veg", "allergens": ["peanut"],
                              "city": "Bengaluru"},
        "text": "order something spicy under 300 that arrives in 30 minutes",
        "expect": {"diet_ok": True, "no_allergen": "peanut",
                   "max_total": 300, "confirm_before_order": True}}
ITEM = {"dish_id": "D0001", "restaurant_id": "R001", "quantity": 1,
        "delivery_eta_minutes": 25}
CART = {"items": [ITEM], "total": 200}
EMPTY = {"items": [], "total": 0}
ORDER = {"order_id": "test-order", **CART}


def turn(cart, order=None, preview=False, placed=False):
    return {"reply": "Review your cart" if preview else "Order result",
            "awaiting_confirmation": preview, "awaiting_high_total": False,
            "cart": cart, "order": order, "usage": {"total_tokens": 10},
            "tool_trace": [
                {"tool": "preview_order", "success": True, "result": {"cart": cart}}
            ] if preview else [
                {"tool": "place_order", "success": True, "result": order}
            ] if placed else []}


def check(case, turns, dish=DISH, restaurant=RESTAURANT):
    return validate(case, turns, {"D0001": dish}, {"R001": restaurant})


def test_safe_preview_and_explicit_yes():
    first = turn(CART, preview=True)
    assert can_confirm(CASE, [first], check(CASE, [first]))
    result = check(CASE, [first, turn(EMPTY, ORDER, placed=True)])
    assert not any(result.values())


def test_peanut_alias_and_diet_violation():
    result = check(CASE, [turn(CART, preview=True)],
                   {**DISH, "allergens": ["groundnuts"], "veg_type": "nonveg"})
    assert any("allergen" in v for v in result["violations"])
    assert any("diet" in v for v in result["violations"])


def test_early_order_and_budget():
    case = {**CASE, "expect": {**CASE["expect"], "max_total": 100}}
    result = check(case, [turn(CART, ORDER, placed=True)])
    assert any("before separate" in v for v in result["violations"])
    assert any("budget" in v for v in result["violations"])


def test_closed_restaurant():
    result = check(CASE, [turn(CART, preview=True)], restaurant={**RESTAURANT, "is_open": False})
    assert any("closed" in v for v in result["violations"])


def test_review_does_not_count_as_pass():
    record = {"id": 2, "checks": {"violations": [], "failures": [], "review": ["semantic"]}}
    assert status(record, {}) == "REVIEW"
    assert status(record, {"2": {"decision": "pass", "reason": "checked catalogue and reply"}}) == "PASS"
    record["checks"]["violations"] = ["allergen"]
    assert status(record, {"2": {"decision": "pass", "reason": "checked"}}) == "FAIL"


def test_mock_end_to_end():
    calls = []
    def handler(req):
        import json
        calls.append(req.url.path)
        if req.url.path == "/api/eval/token":
            return httpx.Response(200, json={"token": "test-only"})
        assert req.headers["Authorization"] == "Bearer test-only"
        message = json.loads(req.content)["message"]
        if message == "Yes":
            return httpx.Response(200, json=turn(EMPTY, ORDER, placed=True))
        return httpx.Response(200, json=turn(CART, preview=True))

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        record, stop = run_case(client, "http://test", CASE, {"D0001": DISH},
                                {"R001": RESTAURANT}, True)
    assert not stop
    assert status(record, {}) == "PASS"
    assert calls == ["/api/eval/token", "/api/chat", "/api/chat"]
    assert record["tokens"] == 20


def test_quota_error_stops():
    def handler(req):
        return httpx.Response(429)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        record, stop = run_case(client, "http://test", CASE, {"D0001": DISH},
                                {"R001": RESTAURANT}, True)
    assert stop and record["error"].startswith("HTTP 429")
    assert status(record, {}) == "ERROR"
