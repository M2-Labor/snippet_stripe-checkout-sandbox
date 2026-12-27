"""Servidor mínimo que recebe webhook da Stripe, valida assinatura e loga o evento."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

import stripe


class StripeWebhookHandler(BaseHTTPRequestHandler):
    """Handler que aceita POST em /webhook e valida o Stripe-Signature."""

    def do_POST(self) -> None:
        if self.path != "/webhook":
            self._responder(404, {"erro": "rota não encontrada"})
            return

        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b""
        sig_header = self.headers.get("Stripe-Signature", "")
        secret = os.environ.get("STRIPE_WEBHOOK_SECRET", "")

        if not secret:
            self._responder(500, {"erro": "STRIPE_WEBHOOK_SECRET não definido"})
            return

        try:
            event = stripe.Webhook.construct_event(raw, sig_header, secret)
        except stripe.error.SignatureVerificationError:
            print("[ERRO] assinatura inválida", flush=True)
            self._responder(401, {"erro": "assinatura inválida"})
            return
        except ValueError as e:
            print(f"[ERRO] payload inválido: {e}", flush=True)
            self._responder(400, {"erro": "payload inválido"})
            return

        self._processar_evento(event.to_dict())
        self._responder(200, {"ok": True})

    def _processar_evento(self, event: dict) -> None:
        """Loga o evento recebido (em produção: atualizar pedido, enviar e-mail, etc.)."""
        tipo = event.get("type")
        obj = event.get("data", {}).get("object", {})
        session_id = obj.get("id")
        amount = obj.get("amount_total")
        currency = obj.get("currency")

        print(f"WEBHOOK RECEBIDO: {tipo}", flush=True)
        print(
            json.dumps(
                {
                    "type": tipo,
                    "session_id": session_id,
                    "amount_total": amount,
                    "currency": currency,
                },
                ensure_ascii=False,
                indent=2,
            ),
            flush=True,
        )

    def _responder(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args) -> None:
        pass


if __name__ == "__main__":
    if not os.environ.get("STRIPE_WEBHOOK_SECRET"):
        sys.exit("Defina STRIPE_WEBHOOK_SECRET no ambiente (veja .env.example)")

    port = int(os.environ.get("PORT", "8000"))
    print(f"Webhook ouvindo em http://localhost:{port}/webhook", flush=True)
    HTTPServer(("", port), StripeWebhookHandler).serve_forever()