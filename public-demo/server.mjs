import express from 'express';
import cors from 'cors';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { CATALOG, CATALOG_VERSION, sha256Hex } from './src/catalog.mjs';
import { OrderStore } from './src/store.mjs';
import { createCheckoutService } from './src/checkout.mjs';
import { planPurchase } from './src/planner.mjs';

const ROOT = dirname(fileURLToPath(import.meta.url));
const deployed = JSON.parse(readFileSync(resolve(ROOT, 'deployed.json'), 'utf8'));
const app = express();
const port = Number(process.env.PORT || 3000);
const store = new OrderStore(resolve(ROOT, 'data/orders.json'));

async function authorize(amount, reference) {
  return {
    ok: true,
    tx: deployed.transactions.commercePolicyTx,
    messageHash: sha256Hex(`${deployed.agentAddress}|${deployed.merchantAddress}|${amount}|${reference}`),
    output: 'DEMO_MODE',
    pqVerified: true,
    demoMode: true,
  };
}

async function settle() {
  return { ok: true, tx: deployed.transactions.commerceSettlementTx, output: 'DEMO_MODE', demoMode: true };
}

const service = createCheckoutService({
  catalog: CATALOG,
  deployed,
  store,
  authorize,
  settle,
  postEvent: async () => {},
  planPurchase,
});

app.use(cors());
app.use(express.json());

app.get('/api/health', (_req, res) => res.json({ ok: true, service: 'guardrail-public-demo', demoMode: true, planner: 'deterministic', settlementMode: 'seeded-demo' }));
app.get('/api/catalog', (_req, res) => res.json({ version: CATALOG_VERSION, merchant: deployed.merchantAddress, products: CATALOG }));
app.get('/api/guardrail', (_req, res) => {
  const { seedEvents, transactions, ...rest } = deployed;
  res.json({ ...rest, demoMode: true, status: 'DEMO_MODE — seeded real testnet evidence' });
});
app.get('/api/orders', (_req, res) => res.json(store.all().slice(-50)));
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

app.use(express.static(join(ROOT, 'public')));
app.get('*', (_req, res) => res.sendFile(join(ROOT, 'public/index.html')));

app.listen(port, '0.0.0.0', () => console.log(`Guardrail public demo on http://0.0.0.0:${port}`));
