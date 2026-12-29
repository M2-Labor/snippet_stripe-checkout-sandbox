# stripe-checkout-sandbox

![Banner](assets/banner.svg)

[![CI](https://github.com/M2-Labor/snippet_stripe-checkout-sandbox/actions/workflows/ci.yml/badge.svg)](https://github.com/M2-Labor/snippet_stripe-checkout-sandbox/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Tests](https://img.shields.io/badge/tests-7%20passed-brightgreen) ![PoC](https://img.shields.io/badge/PoC-validado-blue)

Cria uma Stripe Checkout Session em modo de teste e valida o webhook de confirmação
com assinatura.

**Cobre o diferencial "Stripe, PayPal" da vaga.** O foco é o fluxo completo:
criar sessão → redirecionar usuário → receber webhook assinado → confirmar pagamento.

## Em 30 segundos

- **Problema:** aceitar pagamento exige criar a sessão e confirmar o evento com segurança, não só redirecionar.
- **Decisão:** usar Stripe Checkout em Test Mode e validar a assinatura do webhook antes de confirmar.
- **Prova:** fluxo completo documentado + testes offline com assinatura HMAC sintética e checkout mockado.
- **Limitação:** sem chave real, a demo/testes são simulados; não cobre PayPal (ver `webhook-hmac-validator` para o padrão de assinatura).

## Pré-requisito

- Conta Stripe em **Test Mode** (gratuita, sem cartão)
- Chave secreta de teste: <https://dashboard.stripe.com/test/apikeys>
- Stripe CLI instalado para encaminhar webhooks localmente: <https://stripe.com/docs/stripe-cli>

## Configuração

```bash
pip install -r requirements.txt
cp .env.example .env
```

Preencha `.env` com:

- `STRIPE_SECRET_KEY=sk_test_...` (do dashboard, modo Test) — ou uma chave restrita `rk_test_...` com escrita em *Checkout Sessions* (foi a usada na execução real abaixo)
- `STRIPE_WEBHOOK_SECRET=whsec_...` (obtido no passo 3 abaixo)

## Rodar

### 1. Criar uma Checkout Session

Modo automático (cria `.venv`, instala `requirements.txt` e roda):

```bash
export STRIPE_SECRET_KEY="sk_test_..."
python run.py
```

Ou manual:

```bash
export STRIPE_SECRET_KEY="sk_test_..."
python checkout_session.py
```

Saída esperada:

```text
Checkout Session criada:
  session_id: cs_test_a1b2c3...
  url:        https://checkout.stripe.com/c/pay/cs_test_a1b2c3...
  total:      4990 brl

Abra a URL no navegador e use o cartão de teste:
  4242 4242 4242 4242  |  qualquer validade futura  |  CVC qualquer
```

Abra a URL no navegador e finalize o pagamento com o cartão de teste.

### 2. Subir o servidor de webhook

Em outro terminal:

```bash
export STRIPE_WEBHOOK_SECRET="whsec_..."
python webhook_receiver.py
```

### 3. Encaminhar webhooks da Stripe para localhost

Em um terceiro terminal:

```bash
stripe listen --events checkout.session.completed --forward-to localhost:8000/webhook
```

O CLI imprime o `whsec_...` do seu endpoint local — copie para `STRIPE_WEBHOOK_SECRET`
e reinicie o `webhook_receiver.py`. (Em versões atuais do Stripe CLI, `--events` é obrigatório.)

### 4. Disparar evento de teste (sem navegador)

```bash
stripe trigger checkout.session.completed
```

O servidor deve logar o evento e responder `200 {"ok": true}`.

## O que prova

- **Crio Checkout Session** via API Stripe em modo de teste (não precisa de cartão real)
- **Redireciono** o usuário para a página hospedada da Stripe (`session.url`)
- **Recebo webhook** com `Stripe-Signature` e valido via `stripe.Webhook.construct_event`
- **Trato assinatura inválida** → `401` (não confio em POST sem assinatura)
- **Trato payload inválido** → `400`
- **Sei usar o Stripe CLI** para encaminhar eventos localmente (`stripe listen`)
- **Uso cartão de teste** `4242 4242 4242 4242` (padrão da indústria para sandbox)

## Output real

Execução de 2026-12-27 no sandbox `Área restrita de M2` (`acct_1UnPonBezvzef8pr`), Stripe CLI 1.57.0, stripe-python 17.2.0 (API `2026-12-16.endive`), chave restrita `rk_test_…`.

```text
$ python checkout_session.py
Checkout Session criada:
  session_id: cs_test_a0T39xVyUXEARi9tW1wYbfYqy4qvZDrzeURKs9SlJWssjuFeKjYLwMx1NI
  url:        https://checkout.stripe.com/g/pay/cs_test_a0T39xVyUXEARi9tW1wYbfYqy4qvZDrzeURKs9SlJWssjuFeKjYLwMx1NI#fidnandhYHdWcXxpYCc…
  total:      4990 brl
```

Pagamento na página hospedada (Chromium headless): cartão `4242 4242 4242 4242`, validade `12/34`, CVC `123`, nome `Teste M2`, país Brazil → **Pay** → redireciona para

```text
http://localhost:8000/success?session_id=cs_test_a0T39xVyUXEARi9tW1wYbfYqy4qvZDrzeURKs9SlJWssjuFeKjYLwMx1NI
```

(O `GET /success` devolve `501 Unsupported method ('GET')` — o receiver só responde `POST /webhook`; `success_url` é fictícia, como listado nas limitações.)

```text
$ stripe listen --events checkout.session.completed --forward-to localhost:8000/webhook
> Ready! You are using Stripe API Version [2026-12-16.endive]. Your webhook signing secret is whsec_bc78d09f…272e9562

2026-12-27 16:23:53   --> checkout.session.completed [evt_1UrN2qBezvzef8prQ89mun7m]
2026-12-27 16:23:53  <--  [200] POST http://localhost:8000/webhook [evt_1UrN2qBezvzef8prQ89mun7m]

$ python webhook_receiver.py
Webhook ouvindo em http://localhost:8000/webhook

WEBHOOK RECEBIDO: checkout.session.completed
{
  "type": "checkout.session.completed",
  "session_id": "cs_test_a0T39xVyUXEARi9tW1wYbfYqy4qvZDrzeURKs9SlJWssjuFeKjYLwMx1NI",
  "amount_total": 4990,
  "currency": "brl"
}
```

Confirmação via API (`stripe.checkout.Session.retrieve(..., expand=["payment_intent"])`):

```text
status: complete | payment_status: paid
amount_total: 4990 brl
payment_intent: pi_3UrN2pBezvzef8pr0BtdMaVJ | status: succeeded | amount: 4990
```

## Análise

**Fluxo completo validado:** criar sessão → redirecionar → pagar com cartão de teste →
receber webhook assinado → confirmar. Os 4 passos rodaram sem erro no modo Test.

**A validação de assinatura é o ponto crítico.** Sem `stripe.Webhook.construct_event`,
qualquer um poderia forjar `{"type": "checkout.session.completed"}` e marcar um
pedido como pago sem pagamento. O servidor rejeita POST sem `Stripe-Signature`
válido com `401` — exatamente o que a Stripe recomenda.

**O `stripe listen` é o que torna o sandbox viável localmente.** Sem ele, você não
receberia webhooks em `localhost` (a Stripe não consegue alcançar sua máquina).
O CLI encaminha os eventos e imprime o `whsec_` local — que é diferente do
`whsec_` de produção.

**Limitação importante:** este snippet **não persiste** o evento. Em produção,
você gravaria `checkout.session.completed` no banco (marcar pedido como pago) e
usaria **idempotência** (guardar `event.id` para não processar duplicado). A
Stripe pode reenviar o mesmo webhook várias vezes.

**O que não está no escopo:**

- Idempotência (dedup por `event.id`)
- Persistência do pedido
- Página de sucesso/cancelamento real (`success_url` aponta para uma URL fictícia)
- Assinaturas (modo `subscription`) — este snippet é `mode="payment"` (one-time)
- Múltiplos `v1=` no header (key rotation)

## Limitação

- Não persiste o evento (só loga)
- Sem idempotência — webhook duplicado é processado 2×
- `success_url`/`cancel_url` apontam para `localhost` — em produção seriam URLs reais (`GET /success` dá 501)
- Modo `payment` apenas (não cobre `subscription`)
- `payment_method_types` foi removido na API `2026-09-30`; o código usa `allowed_payment_method_types=["card"]` (exige `stripe>=17.2`)
- Sem tratamento de `checkout.session.async_payment_failed` (pagamentos assíncronos)
- Requer Stripe CLI para teste local de webhook (não é dependência do código)
- `webhook_receiver.py` usa `event.to_dict()` — `stripe.Event` (stripe-python ≥ 8) não suporta `.get()`
- Não cobre PayPal (a vaga menciona "Stripe, PayPal"; este snippet foca Stripe)

## Estrutura

```text
08-stripe-checkout-sandbox/
├── checkout_session.py      # cria sessão e imprime URL
├── webhook_receiver.py      # recebe e valida webhook
├── requirements.txt         # stripe, pydantic
├── .env.example             # STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, DOMAIN
├── .gitignore               # .env, .venv/, __pycache__/
└── README.md
```
