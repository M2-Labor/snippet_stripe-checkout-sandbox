# ADR-0001 — `allowed_payment_method_types` em vez de `payment_method_types`

- **Status:** Aceito
- **Data:** 2026-12-27
- **Contexto:** na API Stripe `2026-09-30` o parâmetro `payment_method_types` foi
  removido da criação de Checkout Session (`InvalidRequestError` em runtime);
  `stripe-python` 17.2.0 fixa a versão de API `2026-12-16.endive`.

## Decisão

- Usar `allowed_payment_method_types=["card"]` em `checkout_session.py`.
- Pinar `stripe>=17.2` em `requirements.txt` e a versão exata em `requirements.lock`.
- Validar `session.url` antes de montar a resposta (`ValueError` se ausente).

## Consequências

- Sessões restritas a cartão como antes da mudança de API.
- `checkout_session.py` testado com mock da API (parâmetro enviado + URL ausente).
- Mudança de API documentada no README (limitações).
