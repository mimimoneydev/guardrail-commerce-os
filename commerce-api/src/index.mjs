import express from 'express';
import cors from 'cors';
import { CATALOG, CATALOG_VERSION } from './catalog.mjs';
import { OrderStore } from './store.mjs';
import { planPurchase } from './planner.mjs';
import { createCheckoutService } from './checkout.mjs';
import {
  deployed,
  resolveRepoPath,
  authorizeWithGuardrail,
  settleNative,
  postGuardrailEvent,
  sha256Hex,
} from './lib.mjs';

const app = express();
const port = Number(process.env.COMMERCE_API_PORT || 4100);
const demoMode = process.env.DEMO_MODE === 'true';
const store = new OrderStore(resolveRepoPath('commerce-api/data/orders.json'));

async function authorize(amount, reference) {
  if (!demoMode) return authorizeWithGuardrail(amount, reference);
  return {
    ok: true,
    tx: deployed.transactions.commercePolicyTx,
    messageHash: sha256Hex(`${deployed.agentAddress}|${deployed.merchantAddress}|${amount}|${reference}`),
    output: 'DEMO_MODE',
    pqVerified: true,
    demoMode: true,
  };
}

async function settle(amount) {
  if (!demoMode) return settleNative(amount);
  return { ok: true, tx: deployed.transactions.commerceSettlementTx, output: 'DEMO_MODE', demoMode: true };
}

const service = createCheckoutService({
  catalog: CATALOG,
  deployed,
  store,
  authorize,
  settle,
  postEvent: postGuardrailEvent,
  planPurchase,
});

app.use(cors());
app.use(express.json());

app.get('/api/health', (_req, res) => {
  res.json({
    ok: true,
    service: 'guardrail-commerce-api',
    demoMode,
    planner: process.env.LLM_API_KEY && process.env.LLM_BASE_URL ? 'llm-with-deterministic-fallback' : 'deterministic',
    settlementMode: demoMode ? 'seeded-demo' : 'demo-native-xlm',
  });
});

app.get('/api/catalog', (_req, res) => {
  res.json({ version: CATALOG_VERSION, merchant: deployed.merchantAddress, products: CATALOG });
});

app.get('/api/guardrail', (_req, res) => {
  const { seedEvents, transactions, ...rest } = deployed;
  res.json({ ...rest, demoMode, status: demoMode ? 'DEMO_MODE — seeded real testnet evidence' : 'active policy on testnet' });
});

app.get('/api/orders', (_req, res) => {
  res.json(store.all().slice(-50));
});

app.get('/api/orders/:id', (req, res) => {
  const order = store.get(req.params.id);
  if (!order) return res.status(404).json({ error: 'order not found' });
  res.json(order);
});

app.post('/api/checkout', async (req, res) => {
  try {
    const result = await service.checkout(req.body || {});
    res.status(result.statusCode).json(result.receipt);
  } catch (error) {
    res.status(500).json({ status: 'ERROR', reason: 'checkout_failed', detail: error.message });
  }
});

app.listen(port, () => {
  console.log(`Guardrail Commerce API listening on http://localhost:${port}`);
  console.log(`mode: ${demoMode ? 'DEMO_MODE (seeded real testnet hashes)' : 'live testnet'}`);
});
