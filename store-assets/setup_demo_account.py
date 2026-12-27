#!/usr/bin/env python3
"""Create the App Review demo account and fill it with sample data.

Usage: python3 setup_demo_account.py you@example.com

You type the password yourself. It is sent only to Supabase sign-in and is
never printed or saved. A second "flatmate" account is created so the sample
crib has someone to split with; its random password is thrown away.
"""
import datetime as dt
import getpass
import json
import os
import secrets
import sys
import urllib.error
import urllib.request

URL = os.environ.get("SUPABASE_URL", "https://lymcqjdclcqrdmdamxna.supabase.co")
KEY = "sb_publishable_DAGtAFWaC1Id7k01uhH5Ag_bBh9UXoJ"  # public client key


class ApiError(Exception):
    def __init__(self, status, body):
        self.status, self.body = status, body
        message = body.get("msg") or body.get("message") or body.get("error_description") or str(body)
        super().__init__(f"{status}: {message}")


def call(method, path, body=None, token=None):
    headers = {"apikey": KEY, "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as error:
        raw = error.read()
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {"message": "unexpected server reply"}
        raise ApiError(error.code, parsed) from None
    return json.loads(raw) if raw else None


def open_account(email, password, name):
    """Sign up, or sign in when the account already exists."""
    try:
        reply = call("POST", "/auth/v1/signup",
                     {"email": email, "password": password, "data": {"display_name": name}})
    except ApiError as error:
        if error.body.get("error_code") != "user_already_exists":
            raise
        reply = None
    if not reply or not reply.get("access_token"):
        reply = call("POST", "/auth/v1/token?grant_type=password",
                     {"email": email, "password": password})
    return reply["access_token"], reply["user"]["id"]


def rpc(name, token, **params):
    return call("POST", f"/rest/v1/rpc/{name}", params, token)


def main():
    if len(sys.argv) != 2 or "@" not in sys.argv[1]:
        sys.exit("Usage: python3 setup_demo_account.py you@example.com")
    email = sys.argv[1].strip().lower()
    print(f"Demo account: {email}")
    password = getpass.getpass("Choose a NEW password (8+ characters, typing stays hidden): ")
    if len(password) < 8:
        sys.exit("Too short. Nothing was created. Run it again.")
    if getpass.getpass("Type it again: ") != password:
        sys.exit("The two did not match. Nothing was created. Run it again.")

    demo, demo_id = open_account(email, password, "Riya Demo")
    print("Signed in to the demo account.")
    if call("GET", "/rest/v1/cribs?select=id&deleted_at=is.null", token=demo):
        print("It already has a crib, so no sample data was added. Done.")
        return

    local, domain = email.split("@", 1)
    mate_email = f"{local.split('+')[0]}+tabbbmate{secrets.token_hex(3)}@{domain}"
    mate, mate_id = open_account(mate_email, secrets.token_urlsafe(24), "Kabir Demo")

    crib = rpc("create_crib", demo, crib_name="Sunny Flat 402", crib_currency="INR",
               crib_categories=["food", "transport", "rent", "groceries", "other"])
    invite = secrets.token_urlsafe(24)
    expires = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)
    rpc("create_invitation", demo, target_crib_id=crib["id"], invitation_token=invite,
        invitation_expires_at=expires.isoformat())
    rpc("accept_invitation", mate, invitation_token=invite)

    # payer token, description, total in paise, category, days ago
    for payer, title, total, category, days in [
        (demo, "Monthly rent", 2400000, "rent", 12),
        (mate, "Wi-Fi bill", 99900, "other", 9),
        (mate, "Weekly groceries", 184000, "groceries", 5),
        (demo, "Cab to the airport", 76000, "transport", 3),
        (mate, "Friday dinner", 142000, "food", 1),
    ]:
        half = total // 2
        rpc("create_expense", payer, target_crib_id=crib["id"], expense_description=title,
            expense_total_minor=total, expense_currency="INR", expense_category=category,
            expense_occurred_on=(dt.date.today() - dt.timedelta(days=days)).isoformat(),
            expense_shares=[{"user_id": demo_id, "share_minor": total - half},
                            {"user_id": mate_id, "share_minor": half}])

    seen = call("GET", f"/rest/v1/expenses?select=id&crib_id=eq.{crib['id']}", token=demo)
    print(f"Created the crib 'Sunny Flat 402' with 2 members and {len(seen)} expenses.")
    print("DONE. Now type this email and your password into App Store Connect.")


if __name__ == "__main__":
    try:
        main()
    except ApiError as error:
        sys.exit(f"Server refused: {error}")
    except urllib.error.URLError as error:
        sys.exit(f"Could not reach the server: {error.reason}")
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nStopped.")
