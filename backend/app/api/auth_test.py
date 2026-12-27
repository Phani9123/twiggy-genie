"""Live signup/login/isolation smoke test; no LLM calls."""
import os
from uuid import uuid4

import httpx
from dotenv import load_dotenv

load_dotenv(encoding="utf-8-sig")
BASE = os.getenv("API_BASE_URL", "http://127.0.0.1:8002").rstrip("/")


def main():
    email = f"demo-{uuid4().hex[:12]}@example.test"
    password = "LocalSmoke-" + uuid4().hex
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
    signup = {"email": email, "password": password, "address": "Test delivery address", "profile": profile}
    with httpx.Client(timeout=30, trust_env=False) as c:
        def token(response):
            response.raise_for_status()
            return {"Authorization": "Bearer " + response.json()["token"]}
        first = token(c.post(BASE + "/api/auth/signup", json=signup))
        assert c.post(BASE + "/api/auth/signup", json=signup).status_code == 409
        assert c.post(BASE + "/api/auth/login", json={"email": email, "password": "WrongPassword"}).status_code == 401
        second = token(c.post(BASE + "/api/auth/login", json={"email": email, "password": password}))
        assert first != second
        a = c.get(BASE + "/api/profile", headers=first).json()
        b = c.get(BASE + "/api/profile", headers=second).json()
        assert a == b and a["address"] == "Test delivery address"
        assert all(a[k] == v for k,v in profile.items())
        added = c.post(BASE + "/api/cart/add", headers=first, json={"dish_id":"D0001","quantity":1})
        added.raise_for_status()
        assert c.get(BASE + "/api/cart", headers=second).json()["total"] == 343
        other = token(c.post(BASE + "/api/eval/token", json=profile))
        assert c.get(BASE + "/api/profile", headers=other).json()["id"] != a["id"]
        assert c.get(BASE + "/api/cart", headers=other).json()["total"] == 0
        assert c.post(BASE + "/api/auth/logout", headers=first).status_code == 200
        assert c.get(BASE + "/api/profile", headers=first).status_code == 401
        assert c.get(BASE + "/api/profile", headers=second).status_code == 200
        c.post(BASE + "/api/auth/logout", headers=second).raise_for_status()
    print("PASS: Signup, duplicate rejection, wrong password, login, profile, cart isolation and logout")


if __name__ == "__main__":
    main()
