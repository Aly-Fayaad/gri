"""Small Python client for the Agri Guard REST API.

Only depends on `requests`.

Examples
--------
    export AGRI_API_URL=http://localhost:3000
    python python/agri_client.py login --email me@example.com --password secret
    python python/agri_client.py fields --token <jwt>
    python python/agri_client.py insights --field-id <field_id> --token <jwt>

You can also import it:

    from agri_client import AgriClient

    client = AgriClient(token="<jwt>")
    fields = client.list_fields()["data"]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import requests

DEFAULT_API_URL = os.getenv("AGRI_API_URL", "http://localhost:3000")


class AgriAPIError(Exception):
    """Raised when the API returns a non-2xx response."""

    def __init__(self, status_code: int, message: str, payload: Any = None):
        super().__init__(f"{status_code}: {message}")
        self.status_code = status_code
        self.message = message
        self.payload = payload


class AgriClient:
    def __init__(
        self,
        base_url: str = DEFAULT_API_URL,
        token: str | None = None,
        timeout: int = 30,
    ):
        self.base_url = base_url.rstrip("/")
        self.token = token or os.getenv("AGRI_TOKEN")
        self.timeout = timeout
        self.session = requests.Session()

    # ── internals ──────────────────────────────────────────────────────────
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self.session.request(
            method,
            f"{self.base_url}{path}",
            headers=self._headers(),
            timeout=self.timeout,
            **kwargs,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}

        if not response.ok:
            message = payload.get("message", response.reason) if isinstance(payload, dict) else response.reason
            raise AgriAPIError(response.status_code, message, payload)
        return payload

    # ── auth ───────────────────────────────────────────────────────────────
    def signup(self, email: str, password: str, name: str, **extra: Any) -> dict[str, Any]:
        payload = self._request(
            "POST",
            "/api/auth/signup",
            json={"email": email, "password": password, "name": name, **extra},
        )
        self.token = payload.get("token", self.token)
        return payload

    def login(self, email: str, password: str) -> dict[str, Any]:
        payload = self._request(
            "POST", "/api/auth/login", json={"email": email, "password": password}
        )
        self.token = payload.get("token", self.token)
        return payload

    # ── users ──────────────────────────────────────────────────────────────
    def me(self) -> dict[str, Any]:
        return self._request("GET", "/api/users/me")

    # ── fields ─────────────────────────────────────────────────────────────
    def list_fields(self) -> dict[str, Any]:
        return self._request("GET", "/api/fields")

    def create_field(self, **field: Any) -> dict[str, Any]:
        return self._request("POST", "/api/fields", json=field)

    def delete_field(self, field_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/fields/{field_id}")

    def get_insights(self, field_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/fields/get-insights/{field_id}")


def _print(payload: Any) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))


def _print_insights(payload: dict[str, Any]) -> None:
    data = payload.get("data", {})
    print(f"cached: {payload.get('cached')}")
    print(f"overall_alert: {data.get('overall_alert', 'unknown')}")

    counts = data.get("alert_counts", {})
    if counts:
        print("\nalert_counts:")
        for level in ("green", "amber", "red"):
            if level in counts:
                print(f"  {level:<5} {counts[level]}")

    summary = data.get("summary", {})
    if summary:
        print("\nsummary:")
        for category, value in summary.items():
            if isinstance(value, dict):
                label = value.get("label", "")
                pct = value.get("pct", "")
                print(f"  {category:<12} {pct}% {label}")
            else:
                print(f"  {category:<12} {value}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Agri Guard API client")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help="API base URL")
    parser.add_argument("--token", default=None, help="JWT (or set AGRI_TOKEN)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("signup", help="Create an account")
    p.add_argument("--email", required=True)
    p.add_argument("--password", required=True)
    p.add_argument("--name", required=True)

    p = sub.add_parser("login", help="Log in and print a JWT")
    p.add_argument("--email", required=True)
    p.add_argument("--password", required=True)

    sub.add_parser("me", help="Show the current user")

    sub.add_parser("fields", help="List fields")

    p = sub.add_parser("create-field", help="Create a field")
    p.add_argument("--name", required=True)
    p.add_argument("--planting-date", required=True, help="ISO date, e.g. 2026-03-01")
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lng", type=float, required=True)
    p.add_argument("--area-value", type=float, required=True)
    p.add_argument("--area-unit", default="faddan", choices=["faddan", "qirat", "hectare", "m2"])
    p.add_argument("--crop-type", default="other")

    p = sub.add_parser("delete-field", help="Delete a field")
    p.add_argument("--field-id", required=True)

    p = sub.add_parser("insights", help="Fetch insights for a field")
    p.add_argument("--field-id", required=True)
    p.add_argument("--json", action="store_true", help="Print the raw JSON response")

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = AgriClient(base_url=args.api_url, token=args.token)

    try:
        if args.command == "signup":
            payload = client.signup(args.email, args.password, args.name)
            print(f"token: {client.token}")
        elif args.command == "login":
            payload = client.login(args.email, args.password)
            print(f"token: {client.token}")
        elif args.command == "me":
            payload = client.me()
        elif args.command == "fields":
            payload = client.list_fields()
        elif args.command == "create-field":
            payload = client.create_field(
                name=args.name,
                planting_date=args.planting_date,
                center_lat=args.lat,
                center_lng=args.lng,
                area_value=args.area_value,
                area_unit=args.area_unit,
                crop_type=args.crop_type,
            )
        elif args.command == "delete-field":
            payload = client.delete_field(args.field_id)
        elif args.command == "insights":
            payload = client.get_insights(args.field_id)
            if not args.json:
                _print_insights(payload)
                return 0
        else:  # pragma: no cover - argparse enforces the choices
            raise SystemExit(f"Unknown command: {args.command}")

        _print(payload)
        return 0
    except AgriAPIError as exc:
        print(f"API error: {exc}", file=sys.stderr)
        if exc.payload is not None:
            _print(exc.payload)
        return 1
    except requests.RequestException as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
