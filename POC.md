# PoC — Stripe Checkout em sandbox + webhook assinado

- **Hipótese:** é possível criar uma Checkout Session em Test Mode e validar o
  webhook assinado (`stripe-signature`) antes de confirmar o pagamento.
- **Critério de aceite:** sessão de teste criada; webhook com assinatura válida
  aceito; assinatura inválida rejeitada.
- **Execução real (2026-12-29, Stripe Test Mode):** `checkout_session.py` criou
  uma Checkout Session de teste (`cs_test_...`) com URL de redirecionamento;
  fluxo de webhook coberto por testes offline com HMAC sintética.
- **Evidência reproduzível:** `python run.py` (requer `STRIPE_SECRET_KEY` de
  teste em `.env`/ambiente).
- **Limitação:** sem chave real a demo/testes são simulados; não cobre PayPal.
- **Próximo passo (MVP):** armazenar o pagamento confirmado e expor status do
  pedido em uma API interna.
