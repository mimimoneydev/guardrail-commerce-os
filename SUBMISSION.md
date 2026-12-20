# DoraHacks submission pack — Guardrail Commerce OS

> Prepared for submission. The DoraHacks submit action itself requires the team's logged-in account and human verification; it cannot be completed from the build environment.

## Project name

Guardrail Commerce OS

## Short tagline

Agent spend control on Stellar: capped, ML-DSA-65-verified, instantly revocable — with a governed agentic checkout that replaces PayPal-style host authority with on-chain policy.

## Description

Guardrail gives an AI agent a scoped spending policy enforced by a Soroban contract. A human sets a daily cap, a per-call cap, an allowlisted merchant and an expiry; the owner can revoke the agent instantly. In hybrid mode the agent signs a canonical on-chain intent hash with ML-DSA-65 (FIPS 204, Protocol 30), so the authorization is post-quantum verified on-chain while Stellar transaction signatures remain Ed25519.

Guardrail Commerce OS turns that wallet into a working product: a shopper speaks or types a request, the model supplies only product IDs and a maximum amount, the host owns catalog truth and pricing, provenance and cart hashing, and Guardrail enforces caps and the kill switch before any payment.

## What is real

- Soroban policy contract deployed on Stellar testnet: `CC2CMN7RZUXMYT4T5TVGDQY7KOOVAVJHQKWGFC2MKMUXKLDDD5DPK34C`
- Real policy, ML-DSA-65 key registration, PQ-verified payment, commerce authorization and settlement transactions — all listed in `deployed.json`.
- 10 contract tests + 7 commerce integration tests pass.
- `judge:setup` creates fresh testnet identities, funds them, deploys the contract, sets the policy and PQ key, and writes `.env`.
- Commerce OS checkout runs with host-owned pricing, provenance gate, cart hash, PQ verification and receipts.

## Honest scope

- Commerce settlement defaults to native XLM on testnet, labeled `demo-native-xlm` — not USDC/x402 settlement.
- `DEMO_MODE=true` uses seeded real testnet hashes and labels receipts `DEMO_MODE / seeded-demo`.
- Stellar network transaction signatures remain Ed25519; ML-DSA-65 is an authorization layer inside the contract.
- The `ml-dsa` Rust crate is not independently audited.

## Links

- Public repo: https://github.com/mimimoneydev/guardrail-commerce-os
- Live demo: https://wbapp-uuihe1hxzbznb4yhdzsw0g.apps.workbuddy.host/?sharecode=M5XMG5HBO3
- Combined 1080p video: `video2/Guardrail-Commerce-Demo.mp4`
- Original video: `video/Guardrail-Demo.mp4`
- Transcript: `video2/transcript.txt`
- Contract: `CC2CMN7RZUXMYT4T5TVGDQY7KOOVAVJHQKWGFC2MKMUXKLDDD5DPK34C`

## Representative transactions

- Deploy: `8798143d8c1f99cce907589ea9bac0b6f8a97d1845fd82aaa9cf01b439e8fe25`
- Set policy: `5b766767053a50b4fad85ac678a5d70c99c8c63247e5140363df1aef677a2684`
- Register ML-DSA-65 key: `8b1af08589caab562d44baf589bc11458a874432ddb8fa51ca93064cfa056368`
- Commerce policy authorization: `5609473715175fab88482d5a33e78bc4e2cc9b357c873f0fdb44c94de76fed70`
- Commerce settlement: `25029d3976644c09f7c137fe004d64ba2cdef37e277a698a31a2136d3050843d`

## Built with

Stellar Protocol 30, Soroban, Rust, ML-DSA-65 (FIPS 204), x402, Express, React, Vite, Node.js, Stellar CLI, Friendbot, edge-tts (demo narration), PIL/ffmpeg (motion demo).

## DoraHacks submission checklist

- [x] Public repo with full source, README, AGENTS.md, LICENSE
- [x] Live public URL
- [x] Contract ID and transaction hashes
- [x] Clear How to run + one-command `judge:setup`
- [x] `DEMO_MODE=true` fallback
- [x] Tests and smoke test
- [x] Demo video with transcript
- [ ] Paste this pack into the DoraHacks submission form while logged in as the team
- [ ] Complete team/payee details and any eligibility confirmation
- [ ] Click submit before the December 29, 2026 deadline
