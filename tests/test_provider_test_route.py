"""Le bouton « Tester » de /backend/providers dit ce que le fournisseur a répondu.

Un fournisseur qui répond par un statut HTTP d'erreur a été joint : le test ne
doit pas l'annoncer « Serveur injoignable ». Le seul cas observé était un 401
(clé refusée), lu dans les logs du serveur et non dans l'interface. Un faux
fournisseur local répond au GET /v1/models du test.
"""

import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from oceens.core import auth
from oceens.core.database import create_db_and_tables, engine, get_or_create_user
from oceens.main import create_app
from oceens.models import LLMProvider, Role

ADMIN = "provider.test.admin@epf.fr"
UNREACHABLE = "Serveur injoignable (voir les logs serveur)."


def provider_answering(status, body):
    """Démarre un faux fournisseur qui répond `status` et `body` à tout GET."""

    class _Provider(BaseHTTPRequestHandler):
        def do_GET(self):
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Provider)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def a_closed_port():
    """Une URL locale où personne n'écoute."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    return f"http://127.0.0.1:{port}"


@pytest.fixture
def admin(monkeypatch):
    """L'application, avec un administrateur connecté."""
    monkeypatch.setattr(auth, "DEV_LOGIN_KEY", None)
    create_db_and_tables()
    user = get_or_create_user(ADMIN)
    with Session(engine) as session:
        already = session.exec(
            select(Role).where(Role.user_id == user.user_id, Role.role == "admin")
        ).first()
        if not already:
            session.add(Role(user_id=user.user_id, role="admin"))
            session.commit()

    client = TestClient(create_app(), raise_server_exceptions=False)
    signed_in = client.post("/dev/login", data={"email": ADMIN}, follow_redirects=False)
    assert signed_in.status_code == 303
    return client


def a_provider_at(base_url):
    with Session(engine) as session:
        provider = LLMProvider(
            name="Faux fournisseur", api_type="openai", base_url=base_url, default_model="m"
        )
        session.add(provider)
        session.commit()
        return provider.provider_id


def test_a_key_refused_by_the_provider_is_not_reported_unreachable(admin):
    server, base_url = provider_answering(
        401,
        {"error": {"message": "Incorrect API key provided", "code": "invalid_api_key"}},
    )
    try:
        answer = admin.get(f"/backend/providers/{a_provider_at(base_url)}/test")
    finally:
        server.shutdown()
        server.server_close()

    assert answer.status_code == 200
    assert answer.json() == {
        "ok": False,
        "kind": "auth",
        "error": "Clé d'API refusée par le fournisseur (voir les logs serveur).",
    }


def test_another_error_status_is_reported_with_its_status(admin):
    server, base_url = provider_answering(500, {"error": "panne interne"})
    try:
        answer = admin.get(f"/backend/providers/{a_provider_at(base_url)}/test")
    finally:
        server.shutdown()
        server.server_close()

    assert answer.json() == {
        "ok": False,
        "error": "Le fournisseur a répondu HTTP 500 (voir les logs serveur).",
    }


def test_a_provider_nobody_answers_for_is_still_reported_unreachable(admin):
    answer = admin.get(f"/backend/providers/{a_provider_at(a_closed_port())}/test")

    assert answer.json() == {"ok": False, "error": UNREACHABLE}
