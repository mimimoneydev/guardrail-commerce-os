# Guardrail

**Agent spend control on Stellar, with ML-DSA-65 post-quantum hybrid authorization and a governed Commerce OS.** A human gives an AI agent a scoped spending policy; the agent pays allowlisted merchants within per-call and daily caps, until expiry — and the human can revoke it instantly.

Built for **Stellar Hacks: Full Orbit**. The contract is deployed on **Stellar testnet** with real transaction hashes. Licensed under [MIT](./LICENSE).

**Public repo:** https://github.com/mimimoneydev/guardrail-commerce-os

**Live public demo:** https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3 — `DEMO_MODE` storefront using seeded real testnet hashes from `deployed.json`.

**Videos**

- **Combined 1080p demo:** [`video2/Guardrail-Commerce-Demo.mp4`](./video2/Guardrail-Commerce-Demo.mp4) — 2:05 motion demo of Guardrail + Commerce OS with narration, captions and on-screen action transcript. Transcript: [`video2/transcript.txt`](./video2/transcript.txt). Subtitles: [`video2/subtitles.srt`](./video2/subtitles.srt).
- **Original demo:** [`video/Guardrail-Demo.mp4`](./video/Guardrail-Demo.mp4) — 97-second motion demo with narration and captions.

---

## Guardrail Commerce OS

The platform that makes Guardrail visibly perform is included in this repo:

- Public demo: https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3 (`public-demo/`, DEMO_MODE)
- Storefront: `http://localhost:5174` (`commerce/`)
- Commerce API: `http://localhost:4100` (`commerce-api/`)
- Guardrail event API: `http://localhost:4000` (`api/`)

It follows the strongest pattern from the PayPal Commerce AI Agent OS, but replaces PayPal with Guardrail: the model supplies only product IDs and a maximum amount; the host owns catalog truth, pricing and provenance; Guardrail owns spend authority, ML-DSA-65 verification and revocation.

The Commerce API also supports an **optional LLM planner** (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`) that is only allowed to return `{ product_ids, max_amount }`. The host validates those IDs against the catalog, re-prices the cart and enforces every cap. Without an LLM key, a deterministic parser is used.

---

## Judge quick start

### Prerequisites

- Node.js 22.12+
- Rust + Cargo
- Stellar CLI 30.0.1
- `wasm32v1-none` Rust target

### Fastest path — fresh testnet deployment

```bash
npm run setup
npm run judge:setup
```

`judge:setup` does the full setup on your machine:

1. Generates fresh Stellar identities: `guardrail-judge-owner`, `guardrail-judge-agent`, `guardrail-judge-merchant`.
2. Funds them from Friendbot.
3. Builds the ML-DSA-65 signer.
4. Generates a fresh ML-DSA-65 keypair in `.guardrail/`.
5. Builds and deploys the policy contract to testnet.
6. Calls `set_policy` and `set_pq_key`.
7. Writes `.env` and `.guardrail/deployment.json`.

Then start the demo:

```bash
npm run api
npm run commerce-api
npm run commerce
```

Open `http://localhost:5174` and try:

```text
Buy oracle feed under 0.5 USDC
```

### Fastest path — no keys, seeded demo mode

If you only want to inspect the UI without generating keys:

```bash
npm run setup
DEMO_MODE=true npm run commerce-api
npm run commerce
```

`DEMO_MODE=true` uses the seeded real testnet transaction hashes from `deployed.json`. The receipt is explicitly labeled `DEMO_MODE` and `seeded-demo`; no new transaction is submitted.

### Manual local demo

```bash
npm run api
npm run commerce-api
npm run commerce
npm run dashboard
node agent/src/index.mjs --ref=pq1 --amount=1000000 --pq --simulate
```

### Tests and smoke checks

```bash
npm test               # 10 contract tests + 7 commerce integration tests
npm run smoke          # one-command commerce test suite
npm run contract:test
npm run build
npm run smoke:live     # checks running API endpoints; runs a demo checkout if DEMO_MODE=true
```

---

## What is implemented

1. **Soroban policy contract** (`contracts/policy`) — per-call cap, daily cap with rollover, merchant allowlist, expiry, pause, revoke, and ML-DSA-65 verification.
2. **ML-DSA-65 hybrid mode** — the agent signs a canonical payment intent hash with FIPS 204 ML-DSA-65 before the contract authorizes the payment. Network transaction signatures remain Ed25519; the contract adds a quantum-resistant authorization layer.
3. **PQ signer helper** (`tools/pq-signer`) — Rust CLI for key generation and deterministic ML-DSA-65 signing.
4. **Paid API** (`api`) — Express endpoint protected by real x402 middleware (`@x402/express` + `@x402/stellar`), event feed, and revoke endpoint.
5. **Agent CLI** (`agent`) — obtains the on-chain intent hash, signs it with ML-DSA-65, calls `authorize_payment_pq`, then calls the paid API.
6. **Dashboard** (`app`) — metrics, PQ status, decision timeline with explorer links, and a working revoke button.
7. **Commerce OS** (`commerce/` + `commerce-api/`) — governed checkout, host-owned pricing, provenance gate, immutable cart hash, optional LLM planner, JSON order persistence, receipts and settlement.
8. **Tests** — 10 contract tests and 7 commerce integration tests.

---

## Settlement rail — honest labeling

The Commerce OS default rail is **native XLM on Stellar testnet**, labeled `demo-native-xlm`. This is a real testnet payment used to demonstrate the end-to-end flow.

It is **not** USDC or x402 settlement. A separate x402 paid API exists in `api/` and is enabled with `X402_ENABLED=true` once you provide a funded facilitator and `FACILITATOR_API_KEY`. The UI and receipt clearly state which rail was used.

---

## Post-quantum design

Protocol 30 (Bell) added Soroban host functions for FIPS 204 ML-DSA verification. Guardrail uses **ML-DSA-65**:

- Public key: 1,952 bytes (`BytesN<1952>`)
- Signature: 3,309 bytes (`BytesN<3309>`)
- Context: `guardrail-v1`
- Contract method: `ml_dsa_65_verify`

The canonical intent is produced **on-chain** by `intent_hash(agent, merchant, amount, reference, expiry, contract_id)` so the signature cannot be replayed for a different payment. The agent fetches that hash, signs it, and submits the signature with `authorize_payment_pq`.

**Honest scope:** this is a post-quantum *authorization* layer, not a post-quantum Stellar account. Network-level transaction signatures remain Ed25519, as documented by the Protocol 30 upgrade guide.

---

## Security and threat model

| Threat | Mitigation |
|---|---|
| **Replay** | `intent_hash` binds agent, merchant, amount, reference, policy expiry and contract ID. A signature for one payment cannot authorize another. |
| **Tampered cart** | The host re-prices from its own catalog and hashes the frozen cart. Client-supplied prices are ignored. |
| **Prompt-injected SKU** | The provenance gate accepts only product IDs present in the current catalog. Unknown IDs are dropped. |
| **Over-cap purchase** | Three layers: tool-level clamp, host shopper cap, and on-chain per-call/daily caps. |
| **Wrong merchant** | The contract compares the merchant against the policy allowlist. |
| **Expired policy** | The contract checks `ledger.timestamp() < expires_at`. |
| **Revoked agent** | Owner calls `revoke`; all subsequent `authorize_payment` and `authorize_payment_pq` calls fail with `Error #4`. |
| **PQ key missing** | `authorize_payment_pq` returns `Error #10`; the classic path does not verify a PQ signature. |
| **Model holding credentials** | The model never receives prices, payment credentials, or signing keys. Only product IDs and `max_amount` cross the boundary. |
| **Duplicate checkout retries** | Order IDs are unique and persisted; the demo does not yet implement full idempotency keys — see limitations. |

Known limitations: testnet only, `ml-dsa` crate is not independently audited, the demo catalog is not a live merchant catalog, and the Commerce OS does not yet implement PayPal-style webhook reconciliation or multi-tenant isolation.

---

## Live testnet deployment

| Item | Value |
|---|---|
| Network | Stellar testnet, Protocol 30 |
| Contract ID | `CC2CMN7RZUXMYT4T5TVGDQY7KOOVAVJHQKWGFC2MKMUXKLDDD5DPK34C` |
| WASM hash | `7ce4fcefdde55a70548689f399a84db00711fd1ab66db9431214e5d38c480ff5` |
| Owner | `GC4RX2NBSWN7DKGUFQVJDS4BTA247H4J22K6NTHEZDNZ2CIB7LDNGT3N` |
| Agent | `GDC5V4VR7CXNUSYCSB4WXVUOY6YHTXKY5TLXBI6Z7EXPFGBHBTRJWUHP` |
| Merchant | `GBBXU6LS4IT3G6VETLG5ZF7VUQYW2T3KTZCQMK5OCNLQ5HWRF6V5J4KR` |
| PQ public key | [`pq-public.hex`](./pq-public.hex) (public data only) |
| Policy | 5 credits/day, 2 credits per call, expires 2026-12-25 |

Representative transactions:

| Action | Hash |
|---|---|
| Deploy | [`8798143d…`](https://stellar.expert/explorer/testnet/tx/8798143d8c1f99cce907589ea9bac0b6f8a97d1845fd82aaa9cf01b439e8fe25) |
| Set policy | [`5b766767…`](https://stellar.expert/explorer/testnet/tx/5b766767053a50b4fad85ac678a5d70c99c8c63247e5140363df1aef677a2684) |
| Register PQ key | [`8b1af085…`](https://stellar.expert/explorer/testnet/tx/8b1af08589caab562d44baf589bc11458a874432ddb8fa51ca93064cfa056368) |
| PQ-verified payment | [`de93d143…`](https://stellar.expert/explorer/testnet/tx/de93d143207228641441347d28c6a66b0e492149cd508949e6c3c29f9f2c57de) |
| Commerce policy tx | [`56094737…`](https://stellar.expert/explorer/testnet/tx/5609473715175fab88482d5a33e78bc4e2cc9b357c873f0fdb44c94de76fed70) |
| Commerce settlement | [`25029d39…`](https://stellar.expert/explorer/testnet/tx/25029d3976644c09f7c137fe004d64ba2cdef37e277a698a31a2136d3050843d) |

All IDs and hashes are in [`deployed.json`](./deployed.json).

---

## Architecture

```
Owner CLI ──set_policy / set_pq_key / revoke──▶ GuardrailPolicy contract
                                                   │ events
                                                   ▼
Commerce OS ──intent_hash──▶ sign ML-DSA-65 ──▶ authorize_payment_pq
     │                                             │
     ├── host pricing / provenance / cart hash     ├── policy tx
     └── testnet settlement (demo-native-xlm) ─────┘
```

---

## Judging map

| Criterion | How this addresses it |
|---|---|
| Working product (30) | Deployed contract, 17 automated tests, judge:setup, API, agent CLI, dashboard, Commerce OS, real tx hashes |
| Innovation (25) | Protocol 30 ML-DSA-65 hybrid agent authorization with on-chain intent hash |
| Market fit (25) | Real risk: AI agents with payment authority need caps, provenance and kill switches |
| Code quality (20) | Small auditable contract, explicit errors, events, threat model, tests, docs, no secrets |

## Submission checklist

- [x] Full source and README
- [x] MIT license
- [x] `judge:setup` for a fresh testnet deployment
- [x] `DEMO_MODE=true` fallback with seeded real testnet hashes
- [x] Commerce integration tests and one-command smoke test
- [x] Security and threat-model section
- [x] Narrated motion demo with captions and transcript
- [x] Public repo push
- [x] Public live URL
- [ ] DoraHacks submission
