# CrewAI x402 pre-pay check

A read-only CrewAI example that inspects an x402 endpoint before payment.
Nothing is paid, signed, or sent with a payment header. No wallet or
RPC is needed. The CLI runs once per tool instance; repeated agent
calls reuse the result. Only the exact operator-approved HTTPS URL
is allowed, including for local tests.

## Install

Use Python 3.10–3.13 and Node 18+ (for npx).

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The default CrewAI model is `gpt-4o-mini` (requires OPENAI_API_KEY).
Set CREWAI_MODEL to select another supported model. The --check-only
option skips the LLM entirely. The npm CLI is pinned to 0.15.6.

## Live endpoint

```sh
python main.py https://agent402-tx-receipts.agent402-ebc.workers.dev/x402/receipts
```

The expected result for a healthy endpoint is its listed price,
fixes: 0, and a passed preflight. A pass does not authorize payment.
The endpoint is external and its price or availability may change.

## Broken local HTTPS endpoint

Create a temporary self-signed TLS certificate for local testing
only (requires OpenSSL with -addext support):

```sh
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout localhost-key.pem -out localhost.pem \
  -subj /CN=localhost -addext "subjectAltName=DNS:localhost,IP:127.0.0.1"
python local_broken402.py
```

In a second terminal, from the same example directory:

```sh
NODE_EXTRA_CA_CERTS="$PWD/localhost.pem" python main.py https://localhost:8402/paid
```

Expected: fixes: 1, an undecodable payment header, and Will not pay.
The local certificate is trusted explicitly; TLS verification is
not disabled. Remove the temporary certificate and key after testing.
These are TLS test credentials, not payment or wallet keys.

## Tool output

The CLI JSON includes fixes (count), findings (severity, code,
message, including price and smallest-unit amount when available),
and signedOrPaid (false). Invalid URLs and failed or inconsistent
reports fail closed. No CLI process starts for a non-HTTPS URL.
The deterministic verdict is authoritative over any LLM explanation.

## Offline regression tests

```sh
python -m unittest -v test_tool
```

These mock the CLI and cover refusal before subprocess launch,
single invocation, clean and broken reports, and failure handling.
They do not demonstrate real CLI or model connectivity.

## Verification status

Dependencies are pinned in requirements.txt. The example targets
CrewAI 1.15.50, Pydantic 2.12.5 and pay-server 0.15.6. The default
model is gpt-4o-mini. Live endpoint and LLM runs have not been
verified for this practice revision. This is not a new bounty claim.
