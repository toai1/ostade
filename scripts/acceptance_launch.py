"""Acceptance matrix for an online (supervised) Ostade deployment.

Runs a second copy of the backend from source, in production mode, on a spare
port with a throwaway database, so the desktop app on :9876 is never touched.
Nothing here is wired into CI yet — run it before inviting pilot members:

    python scripts/acceptance_launch.py

Exit code 0 means every check passed.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
PORT = "9899"
BASE = f"http://127.0.0.1:{PORT}"
SECRET = "V" * 48
RESULTS: list[tuple[bool, str, object]] = []


def record(name: str, ok: bool, detail: object = "") -> None:
    RESULTS.append((bool(ok), name, detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f" — {detail}" if detail != "" else ""))


def call(method, path, data=None, token=None, raw=None, ctype=None, origin=None, headers=None):
    request = urllib.request.Request(BASE + path, method=method)
    if raw is not None:
        request.data = raw
        request.add_header("Content-Type", ctype)
    elif data is not None:
        request.data = json.dumps(data).encode()
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    if origin:
        request.add_header("Origin", origin)
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
            try:
                parsed = json.loads(body)
            except ValueError:
                parsed = body
            return response.status, parsed, {k.lower(): v for k, v in response.headers.items()}
    except urllib.error.HTTPError as error:
        body = error.read()
        try:
            parsed = json.loads(body)
        except ValueError:
            parsed = body
        return error.code, parsed, {k.lower(): v for k, v in error.headers.items()}


def multipart(fields, files=()):
    boundary = "----OstadeAcceptanceBoundary"
    body = b""
    for key, value in fields.items():
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
    for name, filename, content_type, payload in files:
        body += (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
            f'filename="{filename}"\r\nContent-Type: {content_type}\r\n\r\n'
        ).encode() + payload + b"\r\n"
    body += f"--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def wait_for_health(process, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            output = ""
            try:
                output = (process.stdout.read() or "")[-1500:]
            except Exception:
                pass
            print("server exited before becoming healthy:\n" + output)
            return False
        try:
            with urllib.request.urlopen(BASE + "/health", timeout=2) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def start(env, extra=None):
    process = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=BACKEND_DIR,
        env={**env, **(extra or {})},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if not wait_for_health(process):
        raise SystemExit("could not start the verification server")
    return process


def stop(process):
    process.terminate()
    try:
        process.wait(timeout=25)
    except Exception:
        process.kill()


def b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def forge(secret: str, subject: str) -> str:
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = b64(json.dumps({"sub": subject, "exp": 1900000000}, separators=(",", ":")).encode())
    signature = b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    return f"{header}.{payload}.{signature}"


def main() -> int:
    workdir = tempfile.mkdtemp(prefix="ostade-acceptance-")
    env = {
        **os.environ,
        "ENVIRONMENT": "production",
        "SECRET_KEY": SECRET,
        "PUBLIC_ORIGIN": "https://ostade.example.dz",
        "ADMIN_EMAILS": "admin@ostade.example.dz",
        "REGISTRATION_OPEN": "true",
        "VERIFY_LAWYERS": "true",
        "BIND_HOST": "127.0.0.1",
        "PORT": PORT,
        "IS_DESKTOP": "false",
        "DATABASE_URL": f"sqlite+aiosqlite:///{workdir}/acceptance.db",
        "UPLOAD_DIR": f"{workdir}/uploads",
        "PROCESSED_DIR": f"{workdir}/processed",
        "FRONTEND_DIR": "",
    }

    # 1 — a documented secret must stop a production boot
    weak = subprocess.run(
        [sys.executable, "-c", "from app.core.config import settings; print('booted')"],
        cwd=BACKEND_DIR,
        env={**env, "SECRET_KEY": "change-this-secret-key-in-production"},
        capture_output=True,
        text=True,
        timeout=180,
    )
    tail = (weak.stderr or weak.stdout).strip().splitlines()
    record(
        "1  production refuses a documented SECRET_KEY",
        weak.returncode != 0 and "Refusing to start" in (weak.stderr + weak.stdout),
        tail[-1][:110] if tail else "no output",
    )

    server = start(env)
    try:
        status, body, headers = call("GET", "/health")
        record("   server boots in production mode", status == 200 and body.get("desktop") is False, body)
        record(
            "   security headers on every response",
            headers.get("x-content-type-options") == "nosniff" and headers.get("x-frame-options") == "DENY",
            {"nosniff": headers.get("x-content-type-options"), "frame": headers.get("x-frame-options")},
        )
        record("   HSTS with an HTTPS public origin", "strict-transport-security" in headers,
               headers.get("strict-transport-security"))

        _, _, headers = call("OPTIONS", "/api/auth/login", origin="https://evil.example",
                             headers={"Access-Control-Request-Method": "POST"})
        record("2  foreign origin gets no CORS grant",
               headers.get("access-control-allow-origin") not in ("*", "https://evil.example"),
               headers.get("access-control-allow-origin"))
        _, _, headers = call("OPTIONS", "/api/auth/login", origin="https://ostade.example.dz",
                             headers={"Access-Control-Request-Method": "POST"})
        record("   allowed origin is echoed back",
               headers.get("access-control-allow-origin") == "https://ostade.example.dz",
               headers.get("access-control-allow-origin"))

        status, admin, _ = call("POST", "/api/auth/register", {
            "email": "admin@ostade.example.dz", "username": "baradmin", "password": "Bar-Admin-2026!",
            "account_type": "lawyer", "full_name": "Bar Admin", "bar_number": "BA-1",
            "jurisdiction": "Algeria",
        })
        record("   bar administrator registers", status == 200, status)
        admin_token = admin["access_token"]

        status, member, _ = call("POST", "/api/auth/register", {
            "email": "member@ostade.example.dz", "username": "memberlaw", "password": "Member-Pass-2026!",
            "account_type": "lawyer", "full_name": "Member Lawyer", "bar_number": "MZ-77",
            "jurisdiction": "Algeria",
        })
        record("5  lawyer registers as unverified",
               status == 200 and member["user"]["is_verified"] is False,
               member["user"].get("is_verified") if status == 200 else member)
        member_token = member["access_token"]
        member_id = member["user"]["id"]

        raw, ctype = multipart({"body": "Posting before bar approval must be rejected"})
        status, body, _ = call("POST", "/api/feed", raw=raw, ctype=ctype, token=member_token)
        record("6  unverified lawyer cannot post", status == 403 and "verif" in str(body).lower(), body)

        status, body, _ = call("GET", "/api/admin/verifications?status=pending", token=admin_token)
        pending = [item["id"] for item in body.get("members", [])] if status == 200 else []
        record("   admin sees the pending queue", status == 200 and member_id in pending, pending)

        status, body, _ = call("POST", f"/api/admin/verifications/{member_id}?decision=approve",
                               token=admin_token)
        record("7  admin approves the lawyer", status == 200 and body["member"]["is_verified"] is True, status)

        raw, ctype = multipart({"body": "Approved lawyer publishing a legal update"})
        status, _, _ = call("POST", "/api/feed", raw=raw, ctype=ctype, token=member_token)
        record("   approved lawyer can post", status == 200, status)

        status, _, _ = call("POST", f"/api/admin/verifications/{member_id}?decision=approve",
                            token=member_token)
        record("   a member cannot approve anyone", status == 403, status)

        status, guest, _ = call("POST", "/api/auth/register", {
            "email": "guest@ostade.example.dz", "username": "guestone", "password": "Guest-Pass-2026!",
            "account_type": "guest", "full_name": "Guest One",
        })
        guest_token = guest["access_token"] if status == 200 else None
        raw, ctype = multipart({"body": "guest post attempt"})
        record("8  guest cannot post",
               call("POST", "/api/feed", raw=raw, ctype=ctype, token=guest_token)[0] == 403)
        record("   guest cannot open the schedule",
               call("GET", "/api/schedule/meta", token=guest_token)[0] == 403)

        record("3  token forged with the shipped desktop secret is rejected",
               call("GET", "/api/auth/me", token=forge("mizan-desktop-local-secret-key-2026", "admin@ostade.example.dz"))[0] == 401)
        record("   control: a token signed with the real secret works",
               call("GET", "/api/auth/me", token=forge(SECRET, "admin@ostade.example.dz"))[0] == 200)

        for path in ("/api/files/delete/..%5C..%5Cacceptance.db", "/api/files/download/..%5C..%5Cacceptance.db"):
            method = "DELETE" if "delete" in path else "GET"
            status, _, _ = call(method, path, token=member_token)
            record("9  traversal blocked (" + method + " files)", status in (400, 404)
                   and os.path.isfile(f"{workdir}/acceptance.db"), status)

        codes = [call("POST", "/api/auth/login",
                      {"email": "member@ostade.example.dz", "password": "wrong-password"})[0] for _ in range(14)]
        status, _, headers = call("POST", "/api/auth/login",
                                  {"email": "member@ostade.example.dz", "password": "Member-Pass-2026!"})
        hit = codes.index(429) + 1 if 429 in codes else None
        record("4  login is rate limited", 429 in codes and status == 429 and "retry-after" in headers,
               f"first 429 at attempt {hit}, retry-after={headers.get('retry-after')}")
    finally:
        stop(server)

    # 10 — invitations only
    closed = start(env, {"REGISTRATION_OPEN": "false"})
    try:
        status, body, _ = call("POST", "/api/auth/register", {
            "email": "late@ostade.example.dz", "username": "latecomer", "password": "Late-Pass-2026!",
            "account_type": "guest",
        })
        record("10 signup refused when REGISTRATION_OPEN=false",
               status == 403 and "closed" in str(body).lower(), body)
    finally:
        stop(closed)

    shutil.rmtree(workdir, ignore_errors=True)

    failed = [item for item in RESULTS if not item[0]]
    print(f"\n==== {len(RESULTS) - len(failed)}/{len(RESULTS)} checks passed ====")
    for _, name, detail in failed:
        print("  FAILED:", name, detail)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
