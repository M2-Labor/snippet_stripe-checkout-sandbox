"""Cria uma Stripe Checkout Session em modo de teste e imprime a URL."""

from __future__ import annotations

import os
import sys

import stripe
from pydantic import BaseModel, Field


class CheckoutRequest(BaseModel):
    """Payload para criar uma sessão de checkout."""

    product_name: str = Field(..., min_length=1, max_length=120)
    amount_cents: int = Field(..., gt=0, description="Valor em centavos (ex.: 1000 = R$ 10,00)")
    currency: str = Field(default="brl", min_length=3, max_length=3)
    quantity: int = Field(default=1, gt=0)


class CheckoutResponse(BaseModel):
    """Resposta com os dados da sessão criada."""

    session_id: str
    url: str
    amount_total: int
    currency: str


def criar_checkout_session(req: CheckoutRequest) -> CheckoutResponse:
    """Cria uma Checkout Session e retorna ID + URL.

    Raises:
        stripe.StripeError: Em falha de API (chave inválida, valor inválido, etc.).
    """
    stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
    domain = os.environ.get("DOMAIN", "http://localhost:8000")

    session = stripe.checkout.Session.create(
        mode="payment",
        # API 2026-09-30+ removeu payment_method_types; allowed_payment_method_types filtra os métodos
        allowed_payment_method_types=["card"],
        line_items=[
            {
                "price_data": {
                    "currency": req.currency,
                    "product_data": {"name": req.product_name},
                    "unit_amount": req.amount_cents,
                },
                "quantity": req.quantity,
            }
        ],
        success_url=f"{domain}/success?session_id={{CHECKOUT_SESSION_ID}}",
        cancel_url=f"{domain}/cancel",
    )

    if not session.url:
        raise ValueError("Stripe não retornou a URL da Checkout Session")

    return CheckoutResponse(
        session_id=session.id,
        url=session.url,
        amount_total=session.amount_total or 0,
        currency=session.currency or req.currency,
    )


def main() -> None:
    """Demo: cria uma sessão de R$ 49,90 e imprime a URL."""
    if not os.environ.get("STRIPE_SECRET_KEY"):
        sys.exit("Defina STRIPE_SECRET_KEY no ambiente (veja .env.example)")

    req = CheckoutRequest(
        product_name="Plano Pro (demo)",
        amount_cents=4990,
        currency="brl",
    )
    resp = criar_checkout_session(req)

    print("Checkout Session criada:")
    print(f"  session_id: {resp.session_id}")
    print(f"  url:        {resp.url}")
    print(f"  total:      {resp.amount_total} {resp.currency}")
    print()
    print("Abra a URL no navegador e use o cartão de teste:")
    print("  4242 4242 4242 4242  |  qualquer validade futura  |  CVC qualquer")


if __name__ == "__main__":
    main()