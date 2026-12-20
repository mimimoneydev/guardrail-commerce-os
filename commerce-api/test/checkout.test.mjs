import test from 'node:test';
import assert from 'node:assert/strict';
import { CATALOG, buildCart, canonicalCart, sha256Hex } from '../src/catalog.mjs';
import { OrderStore } from '../src/store.mjs';
import { createCheckoutService } from '../src/checkout.mjs';
import { sanitizePlan } from '../src/planner.mjs';

const DEPLOYED = {
  merchantAddress: 'GMERCHANT',
  agentAddress: 'GAGENT',
  perTxCap: 20_000_000,
  contractId: 'CCONTRACT',
  transactions: {
    commercePolicyTx: 'a'.repeat(64),
    commerceSettlementTx: 'b'.repeat(64),
  },
};

function setup(overrides = {}) {
  const store = new OrderStore(null);
  const calls = { auth: 0, settle: 0 };
  const service = createCheckoutService({
    catalog: CATALOG,
    deployed: DEPLOYED,
    store,
    authorize: async () => {
      calls.auth += 1;
      return { ok: true, tx: 'c'.repeat(64), messageHash: 'd'.repeat(64), pqVerified: true };
    },
    settle: async () => {
      calls.settle += 1;
      return { ok: true, tx: 'e'.repeat(64) };
    },
    postEvent: async () => {},
    planPurchase: async () => ({ ids: ['oracle-feed'], maxAmount: 5_000_000, planner: 'deterministic' }),
    now: () => 1_700_000_000_000,
    ...overrides,
  });
  return { service, store, calls };
}

test('allowed purchase: authorizes and settles', async () => {
  const { service, store, calls } = setup();
  const { statusCode, receipt } = await service.checkout({ message: 'buy oracle feed under 0.5 USDC' });
  assert.equal(statusCode, 201);
  assert.equal(receipt.status, 'CONFIRMED');
  assert.equal(receipt.total, 1_000_000);
  assert.equal(receipt.guardrail.pqVerified, true);
  assert.equal(calls.auth, 1);
  assert.equal(calls.settle, 1);
  assert.ok(store.get(receipt.orderId));
});

test('host cap rejection happens before authorization', async () => {
  const { service, store, calls } = setup({
    planPurchase: async () => ({ ids: ['oracle-feed'], maxAmount: 500_000, planner: 'deterministic' }),
  });
  const { receipt } = await service.checkout({ message: 'buy oracle feed under 0.05 USDC' });
  assert.equal(receipt.status, 'REJECTED');
  assert.equal(receipt.reason, 'over_authorized_cap');
  assert.equal(receipt.guardrail.checked, false);
  assert.equal(calls.auth, 0);
  assert.equal(calls.settle, 0);
  assert.ok(store.get(receipt.orderId));
});

test('on-chain per-call cap rejection is mapped correctly', async () => {
  const { service } = setup({
    authorize: async () => ({ ok: false, output: 'HostError: Error(Contract, #7)', tx: null, pqVerified: true }),
  });
  const { receipt } = await service.checkout({ productIds: Array(7).fill('audit-lite'), maxAmount: 50_000_000 });
  assert.equal(receipt.status, 'REJECTED');
  assert.equal(receipt.reason, 'guardrail_rejected');
  assert.match(receipt.detail, /per-call cap exceeded/);
  assert.equal(receipt.guardrail.checked, true);
});

test('expired policy rejection is mapped correctly', async () => {
  const { service } = setup({
    authorize: async () => ({ ok: false, output: 'HostError: Error(Contract, #6)', tx: null, pqVerified: true }),
  });
  const { receipt } = await service.checkout({ message: 'buy oracle feed under 0.5 USDC' });
  assert.match(receipt.detail, /policy expired/);
});

test('revoked agent rejection is mapped correctly', async () => {
  const { service } = setup({
    authorize: async () => ({ ok: false, output: 'HostError: Error(Contract, #4)', tx: null, pqVerified: true }),
  });
  const { receipt } = await service.checkout({ message: 'buy oracle feed under 0.5 USDC' });
  assert.match(receipt.detail, /agent revoked/);
});

test('tampered cart changes the cart hash and client price is ignored', async () => {
  const cart = buildCart(['oracle-feed']);
  const original = sha256Hex(canonicalCart(cart, DEPLOYED.merchantAddress));
  const tampered = sha256Hex(canonicalCart([{ ...cart[0], price: 1 }], DEPLOYED.merchantAddress));
  assert.notEqual(original, tampered);

  const { service } = setup();
  const { receipt } = await service.checkout({ productIds: ['oracle-feed'], maxAmount: 5_000_000, price: 1 });
  assert.equal(receipt.total, 1_000_000);
  assert.equal(receipt.cart[0].price, 1_000_000);
});

test('planner sanitizer drops unknown products and clamps cap', () => {
  const plan = sanitizePlan({ product_ids: ['oracle-feed', 'fake-product'], max_amount: 999_000_000 });
  assert.deepEqual(plan.ids, ['oracle-feed']);
  assert.equal(plan.maxAmount, 50_000_000);
});
