"""Provision a dedicated dummy account without storing passwords in source control."""

import argparse
import secrets
import httpx


def create(url):
    credentials = {
        "email": "review-" + secrets.token_hex(6) + "@example.invalid",
        "password": secrets.token_urlsafe(18),
    }
    with httpx.Client(base_url=url, timeout=45, trust_env=False) as c:
        c.post(
            "/api/auth/signup",
            json={
                **credentials,
                "name": "Reviewer",
                "address": "Demo lane",
                "city": "Bengaluru",
                "diet": "veg",
                "allergens": ["peanut"],
                "budget": 800,
            },
        ).raise_for_status()
        token = (
            c.post("/api/auth/login", json=credentials)
            .raise_for_status()
            .json()["token"]
        )
        assert (
            c.get("/api/profile", headers={"Authorization": "Bearer " + token})
            .raise_for_status()
            .json()["email"]
            == credentials["email"]
        )
    return credentials


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    credentials = create(parser.parse_args().url)
    print("Verified demo login. Keep private and out of git.")
    print(credentials["email"])
    print(credentials["password"])
