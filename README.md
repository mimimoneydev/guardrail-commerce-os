<p align="center">
  <img src="docs/assets/banner.svg" alt="Guardrail Commerce OS banner" width="100%">
</p>

<h1 align="center">Guardrail Commerce OS</h1>

<p align="center">
  <b>Agent spend control on Stellar — capped, ML-DSA-65 verified, instantly revocable, and visibly performing in a governed agentic checkout.</b>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-22c55e?style=flat-square"></a>
  <img alt="Stellar Protocol 30" src="https://img.shields.io/badge/Stellar-Protocol%2030-38bdf8?style=flat-square">
  <img alt="ML-DSA-65" src="https://img.shields.io/badge/ML--DSA--65-FIPS%20204-a78bfa?style=flat-square">
  <img alt="Tests" src="https://img.shields.io/badge/tests-17%20passing-34d399?style=flat-square">
  <a href="https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3"><img alt="Live demo" src="https://img.shields.io/badge/live%20demo-DEMO__MODE-fbbf24?style=flat-square"></a>
</p>

<p align="center">
  <b>License:</b> MIT — see <a href="LICENSE">LICENSE</a> · <b>Public repo:</b> <a href="https://github.com/mimimoneydev/guardrail-commerce-os">mimimoneydev/guardrail-commerce-os</a>
</p>

---

## What is Guardrail?

Guardrail gives an AI agent a scoped spending policy enforced by a Soroban contract on Stellar. A human sets a daily cap, a per-call cap, an allowlisted merchant and an expiry; the owner can revoke the agent instantly. In hybrid mode the agent signs a canonical on-chain intent hash with **ML-DSA-65 (FIPS 204, Protocol 30)**, so the authorization is post-quantum verified on-chain while Stellar transaction signatures remain Ed25519.

**Guardrail Commerce OS** turns that wallet into a working product. A shopper speaks or types a request; the model supplies only product IDs and a maximum amount; the host owns catalog truth, pricing, provenance and cart hashing; Guardrail enforces caps and the kill switch before any payment.

## Who it is for / applicability

| User | What Guardrail gives them |
|---|---|
| **AI agent developers** | A wallet authority layer that limits what an autonomous agent can spend, where, and for how long. |
| **Commerce platforms** | A governed checkout where the model never holds prices, credentials or capture authority. |
| **Marketplaces and API sellers** | x402-compatible paid resources with per-call limits and an instant kill switch. |
| **Treasury / ops teams** | Revocable delegated spend with on-chain events and explorer-verifiable receipts. |
| **Wallet and smart-account builders** | A reference pattern for ML-DSA-65 hybrid authorization on Soroban. |

## Features

- **On-chain policy:** daily cap, per-call cap, UTC rollover, merchant allowlist, expiry, pause and revoke.
- **ML-DSA-65 hybrid mode:** canonical on-chain `intent_hash` + FIPS 204 signature verification inside the contract.
- **Governed Commerce OS:** host-owned catalog and pricing, provenance gate, immutable cart hash, shopper cap checks, optional LLM planner, JSON order persistence and receipts.
- **Three cap layers:** tool clamp, host shopper cap, and contract per-call/daily caps.
- **Kill switch:** owner `revoke` blocks every later payment immediately.
- **Verifiable receipts:** cart hash, intent hash, PQ verification, policy transaction and settlement transaction with explorer links.
- **Judge-runnable:** `npm run judge:setup` creates fresh testnet identities, funds them, deploys the contract and registers the PQ key.
- **No-key fallback:** `DEMO_MODE=true` runs the UI with seeded real testnet hashes, explicitly labeled `DEMO_MODE / seeded-demo`.

---

## Live demo and screenshots

**Live public demo:** https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3

> The public link runs in `DEMO_MODE` with seeded real testnet transaction hashes. For live transactions, run `npm run judge:setup` locally.

### Storefront

![Guardrail Commerce OS live storefront](docs/assets/screenshots/live-home.png)

### Confirmed purchase with verifiable receipt

![Guardrail Commerce OS confirmed receipt](docs/assets/screenshots/live-receipt.png)

### Host cap rejection

![Guardrail Commerce OS rejected purchase](docs/assets/screenshots/live-rejected.png)

---

## System architecture

The animated diagram shows the authority boundary: the model only emits `product_ids` and `max_amount`; the host owns prices, provenance and the cart; Guardrail owns money authority on Stellar.

![Guardrail system architecture animation](docs/assets/architecture.gif)

<details>
<summary>Static SVG version</summary>

![Guardrail system architecture](docs/assets/architecture.svg)

</details>

---

## Data flow

One purchase moves from shopper intent to a verifiable on-chain receipt.

![Guardrail data flow animation](docs/assets/data-flow.gif)

<details>
<summary>Static SVG version</summary>

![Guardrail data flow](docs/assets/data-flow.svg)

</details>

---

## Languages and stack

<p>
  <img alt="Rust" src="https://img.shields.io/badge/Rust-contract%20%2B%20PQ%20signer-dea584?style=flat-square&logo=rust&logoColor=white">
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-dashboard%20%2B%20storefront-3178c6?style=flat-square&logo=typescript&logoColor=white">
  <img alt="JavaScript" src="https://img.shields.io/badge/JavaScript-API%20%2B%20agent%20%2B%20scripts-f7df1e?style=flat-square&logo=javascript&logoColor=black">
  <img alt="Python" src="https://img.shields.io/badge/Python-video%20%2B%20asset%20pipeline-3776ab?style=flat-square&logo=python&logoColor=white">
  <img alt="CSS" src="https://img.shields.io/badge/CSS-UI%20styling-1572b6?style=flat-square&logo=css3&logoColor=white">
  <img alt="HTML" src="https://img.shields.io/badge/HTML-entry%20pages-e34f26?style=flat-square&logo=html5&logoColor=white">
  <img alt="Shell" src="https://img.shields.io/badge/Shell-setup%20%2B%20smoke-4eaa25?style=flat-square&logo=gnubash&logoColor=white">
</p>

| Language / format | Used for |
|---|---|
| **Rust** | Soroban policy contract, ML-DSA-65 verification, PQ signer CLI |
| **TypeScript** | React dashboard and Commerce OS storefront |
| **JavaScript** | Guardrail API, Commerce API, agent CLI, setup and smoke scripts |
| **Python** | Demo video rendering and README asset generation |
| **CSS / HTML** | Storefront, dashboard and documentation assets |
| **Shell / Markdown / JSON / SVG** | Setup commands, docs, seeded evidence, diagrams and banners |

Core frameworks: Stellar Protocol 30, Soroban, `@x402/express`, `@x402/stellar`, Express, React, Vite, Node.js, Pillow, FFmpeg.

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

```bash
npm run setup
DEMO_MODE=true npm run commerce-api
npm run commerce
```

`DEMO_MODE=true` uses the seeded real testnet transaction hashes from `deployed.json`. Receipts are explicitly labeled `DEMO_MODE` and `seeded-demo`; no new transaction is submitted.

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

1. **Soroban policy contract** (`contracts/policy`) — per-call cap, daily cap with rollover, merchant allowlist, expiry, pause, revoke and ML-DSA-65 verification.
2. **ML-DSA-65 hybrid mode** — the agent signs a canonical payment intent hash with FIPS 204 ML-DSA-65 before the contract authorizes the payment.
3. **PQ signer helper** (`tools/pq-signer`) — Rust CLI for key generation and deterministic ML-DSA-65 signing.
4. **Paid API** (`api`) — Express endpoint protected by real x402 middleware (`@x402/express` + `@x402/stellar`), event feed and revoke endpoint.
5. **Agent CLI** (`agent`) — obtains the on-chain intent hash, signs it with ML-DSA-65, calls `authorize_payment_pq`, then calls the paid API.
6. **Dashboard** (`app`) — metrics, PQ status, decision timeline with explorer links and a working revoke button.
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
| **Replay** | `intent_hash` binds agent, merchant, amount, reference, policy expiry and contract ID. |
| **Tampered cart** | Host re-prices from its own catalog and hashes the frozen cart. Client prices are ignored. |
| **Prompt-injected SKU** | Provenance gate accepts only product IDs present in the current catalog. Unknown IDs are dropped. |
| **Over-cap purchase** | Three layers: tool clamp, host shopper cap, and on-chain per-call/daily caps. |
| **Wrong merchant** | Contract compares the merchant against the policy allowlist. |
| **Expired policy** | Contract checks `ledger.timestamp() < expires_at`. |
| **Revoked agent** | Owner `revoke` makes all later authorization calls fail with `Error #4`. |
| **PQ key missing** | `authorize_payment_pq` returns `Error #10`. |
| **Model holding credentials** | Model receives only product IDs and `max_amount`; never prices, credentials or signing keys. |

Known limitations: testnet only, `ml-dsa` crate is not independently audited, the demo catalog is not a live merchant catalog, and the Commerce OS does not yet implement PayPal-style webhook reconciliation or multi-tenant isolation.

---

## Demo videos

- **Combined 1080p demo:** [`video2/Guardrail-Commerce-Demo.mp4`](./video2/Guardrail-Commerce-Demo.mp4) — 2:05 motion demo of Guardrail + Commerce OS with narration, captions and on-screen action transcript. Transcript: [`video2/transcript.txt`](./video2/transcript.txt). Subtitles: [`video2/subtitles.srt`](./video2/subtitles.srt).
- **Original demo:** [`video/Guardrail-Demo.mp4`](./video/Guardrail-Demo.mp4) — 97-second motion demo with narration and captions.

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

## Summary — section map

<table>
  <tr>
    <td><img alt="Overview" src="https://img.shields.io/badge/OVERVIEW-38BDF8?style=for-the-badge"></td>
    <td>What Guardrail is, who it is for, and the applicability table.</td>
  </tr>
  <tr>
    <td><img alt="Architecture" src="https://img.shields.io/badge/ARCHITECTURE-A78BFA?style=for-the-badge"></td>
    <td>Animated system architecture, trust boundaries, static SVG and data flow.</td>
  </tr>
  <tr>
    <td><img alt="Live demo" src="https://img.shields.io/badge/LIVE_DEMO-FBBF24?style=for-the-badge"></td>
    <td>Public DEMO_MODE storefront, screenshots, receipt and rejection proof.</td>
  </tr>
  <tr>
    <td><img alt="Security" src="https://img.shields.io/badge/SECURITY-34D399?style=for-the-badge"></td>
    <td>Threat model, replay protection, cart tampering, caps, revoke and PQ key rules.</td>
  </tr>
  <tr>
    <td><img alt="Run" src="https://img.shields.io/badge/RUN_IT-FB7185?style=for-the-badge"></td>
    <td>Judge quick start, fresh testnet setup, DEMO_MODE and smoke tests.</td>
  </tr>
  <tr>
    <td><img alt="Proof" src="https://img.shields.io/badge/ON-CHAIN_PROOF-22C55E?style=for-the-badge"></td>
    <td>Contract ID, representative transaction hashes and explorer links.</td>
  </tr>
</table>

<p align="center">
  <b>Guardrail Commerce OS</b> · Capped · quantum-verified · revocable · built for Stellar Hacks: Full Orbit
</p>
