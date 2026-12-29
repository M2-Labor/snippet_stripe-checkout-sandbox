"""Testes offline do stripe-checkout-sandbox: receiver Stripe (HMAC sintética) e checkout mockado."""

import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import HTTPServer
from types import SimpleNamespace

import pytest

import checkout_session as cs
import webhook_receiver as wr

SECRET = "whsec_teste_local"

EVENTO = {
    "id": "evt_1",
    "object": "event",
    "type": "checkout.session.completed",
    "data": {
        "object": {
            "id": "cs_test_1",
            "amount_total": 4990,
            "currency": "brl",
        }
    },
}


def _assinatura(payload: bytes, secret: str = SECRET, ts: int | None = None) -> str:
    ts = int(time.time()) if ts is None else ts
    v1 = hmac.new(secret.encode(), f"{ts}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={ts},v1={v1}"


def _post(porta: int, caminho: str, corpo: bytes, sig: str) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if sig:
        headers["Stripe-Signature"] = sig
    req = urllib.request.Request(
        f"http://127.0.0.1:{porta}{caminho}", data=corpo, method="POST", headers=headers
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


@pytest.fixture()
def porta_servidor(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SECRET)
    servidor = HTTPServer(("127.0.0.1", 0), wr.StripeWebhookHandler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield servidor.server_address[1]
    servidor.shutdown()
    servidor.server_close()


def test_webhook_assinatura_valida_responde_200(porta_servidor: int) -> None:
    payload = json.dumps(EVENTO).encode()
    status, body = _post(porta_servidor, "/webhook", payload, _assinatura(payload))
    assert status == 200
    assert body == {"ok": True}


def test_webhook_assinatura_invalida_responde_401(porta_servidor: int) -> None:
    payload = json.dumps(EVENTO).encode()
    status, body = _post(porta_servidor, "/webhook", payload, "t=1,v1=deadbeef")
    assert status == 401
    assert body["erro"] == "assinatura inválida"


def test_webhook_rota_inexistente_404(porta_servidor: int) -> None:
    status, _body = _post(porta_servidor, "/outra", b"{}", "")
    assert status == 404


def test_webhook_sem_secret_500(porta_servidor: int, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("STRIPE_WEBHOOK_SECRET", raising=False)
    payload = json.dumps(EVENTO).encode()
    status, _body = _post(porta_servidor, "/webhook", payload, _assinatura(payload))
    assert status == 500


def test_webhook_payload_invalido_com_assinatura_valida_400(porta_servidor: int) -> None:
    payload = b"nao-e-json"
    status, _body = _post(porta_servidor, "/webhook", payload, _assinatura(payload))
    assert status == 400


def test_criar_checkout_session_chama_api(monkeypatch: pytest.MonkeyPatch) -> None:
    chamada: dict = {}

    def fake_create(**kwargs):
        chamada.update(kwargs)
        return SimpleNamespace(
            id="cs_test_x",
            url="https://checkout.stripe.com/pay/cs_test_x",
            amount_total=4990,
            currency="brl",
        )

    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_dummy")
    monkeypatch.setattr(cs.stripe.checkout.Session, "create", staticmethod(fake_create))
    resp = cs.criar_checkout_session(cs.CheckoutRequest(product_name="Plano Pro", amount_cents=4990))
    assert isinstance(resp, cs.CheckoutResponse)
    assert resp.session_id == "cs_test_x"
    assert resp.url.startswith("https://checkout.stripe.com/")
    assert chamada["allowed_payment_method_types"] == ["card"]
    assert chamada["mode"] == "payment"


def test_criar_checkout_session_url_none_levanta(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_dummy")
    monkeypatch.setattr(
        cs.stripe.checkout.Session,
        "create",
        staticmethod(
            lambda **kwargs: SimpleNamespace(
                id="cs_test_x", url=None, amount_total=1, currency="brl"
            )
        ),
    )
    with pytest.raises(ValueError, match="URL"):
        cs.criar_checkout_session(cs.CheckoutRequest(product_name="Plano Pro", amount_cents=100))
