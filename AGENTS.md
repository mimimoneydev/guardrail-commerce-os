# Guardrail — agent notes

A Stellar testnet demo where an AI agent spends only under a revocable, capped, ML-DSA-65-verified policy, plus a governed Commerce OS.

## Judge quick start

```bash
npm run setup
npm run judge:setup
npm run api
npm run commerce-api
npm run commerce
```

Open `http://localhost:5174`. `judge:setup` generates fresh testnet identities, funds them, builds the PQ signer, deploys the contract, sets the policy and registers the ML-DSA-65 key, then writes `.env`.

No-key UI demo:

```bash
DEMO_MODE=true npm run commerce-api
npm run commerce
```

`DEMO_MODE=true` uses seeded real testnet hashes from `deployed.json` and labels the receipt `DEMO_MODE / seeded-demo`.

## Commands

```bash
npm test
npm run smoke
npm run contract:test
npm run contract:build
npm run build
node agent/src/index.mjs --ref=pq1 --amount=1000000 --pq --simulate
npm run smoke:live
```

## Environment

Copy `.env.example` to `.env`, or let `judge:setup` write it. Never commit `.env`, `.guardrail/`, or facilitator keys.

- `GUARDRAIL_CONTRACT_ID`, `OWNER_ADDRESS`, `AGENT_ADDRESS`, `MERCHANT_ADDRESS`
- `STELLAR_OWNER_IDENTITY`, `STELLAR_AGENT_IDENTITY`
- `PQ_SEED_FILE`, `PQ_SIGNER_BIN` — relative paths resolve from the repo root
- `DEMO_MODE` — `true` for seeded UI fallback, `false` for live testnet
- `SETTLEMENT_MODE=demo-xlm` — native XLM testnet demo rail; USDC/x402 needs a facilitator
- `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` — optional planner that returns only `product_ids` and `max_amount`
- `X402_ENABLED`, `FACILITATOR_URL`, `FACILITATOR_API_KEY` — optional live x402 API

## On-chain evidence

Contract IDs, addresses, PQ public key reference and transaction hashes live in `deployed.json`. Read from that file; do not retype.

## Limitations

- Testnet only. Stellar network signatures remain Ed25519; the PQ layer verifies the payment intent inside the contract.
- `ml-dsa` crate is not independently audited.
- Commerce settlement is labeled `demo-native-xlm`, not USDC/x402.
- Orders persist to `commerce-api/data/orders.json`; there is no multi-tenant isolation yet.
