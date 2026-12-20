import dotenv from 'dotenv';
import express from 'express';
import cors from 'cors';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';

dotenv.config({ path: new URL('../../.env', import.meta.url) });

const deployed = JSON.parse(
  readFileSync(new URL('../../deployed.json', import.meta.url), 'utf8'),
);

const app = express();
const port = Number(process.env.API_PORT || 4000);
const events = [...deployed.seedEvents];

app.use(cors({ exposedHeaders: ['PAYMENT-RESPONSE'] }));
app.use(express.json());

app.get('/api/health', (_req, res) => {
  res.json({ ok: true, service: 'guardrail-api', x402: process.env.X402_ENABLED === 'true' });
});

app.get('/api/deployment', (_req, res) => {
  const { seedEvents, ...publicDeployment } = deployed;
  res.json(publicDeployment);
});

app.get('/api/events', (_req, res) => {
  res.json(events.slice(-50));
});

app.post('/api/events', (req, res) => {
  const { kind, label, amount, tx } = req.body || {};
  if (!kind || !label) return res.status(400).json({ error: 'kind and label are required' });
  const event = {
    kind,
    label,
    amount: Number(amount || 0),
    tx: tx || null,
    time: new Date().toISOString(),
  };
  events.push(event);
  res.status(201).json(event);
});

app.post('/api/revoke', (_req, res) => {
  const identity = process.env.STELLAR_OWNER_IDENTITY || 'guardrail-owner';
  const agent = process.env.AGENT_ADDRESS || deployed.agentAddress;
  const result = spawnSync(
    'stellar',
    [
      'contract', 'invoke',
      '--contract-id', deployed.contractId,
      '--source-account', identity,
      '--network', 'testnet',
      '--', 'revoke', '--agent', agent,
    ],
    { encoding: 'utf8', env: { ...process.env, PATH: `${process.env.HOME}/.local/bin:${process.env.PATH}` } },
  );
  const output = `${result.stdout || ''}${result.stderr || ''}`;
  if (result.status !== 0) {
    return res.status(500).json({ error: 'revoke failed', output: output.slice(-1000) });
  }
  const tx = output.match(/\b[0-9a-f]{64}\b/)?.[0] || null;
  events.push({
    kind: 'revoke',
    label: 'Owner revoked the agent from dashboard',
    amount: 0,
    tx,
    time: new Date().toISOString(),
  });
  res.json({ ok: true, tx });
});

let paidRouteEnabled = false;
if (process.env.X402_ENABLED === 'true') {
  try {
    const { paymentMiddleware, x402ResourceServer } = await import('@x402/express');
    const { HTTPFacilitatorClient } = await import('@x402/core/server');
    const { ExactStellarScheme } = await import('@x402/stellar/exact/server');

    const facilitatorApiKey = process.env.FACILITATOR_API_KEY;
    const facilitator = new HTTPFacilitatorClient({
      url: process.env.FACILITATOR_URL || 'https://channels.openzeppelin.com/x402/testnet',
      ...(facilitatorApiKey
        ? {
            createAuthHeaders: async () => ({
              verify: { Authorization: `Bearer ${facilitatorApiKey}` },
              settle: { Authorization: `Bearer ${facilitatorApiKey}` },
              supported: { Authorization: `Bearer ${facilitatorApiKey}` },
            }),
          }
        : {}),
    });
    const resourceServer = new x402ResourceServer(facilitator)
      .register(process.env.X402_NETWORK || 'stellar:testnet', new ExactStellarScheme());
    await resourceServer.initialize();

    app.use(
      paymentMiddleware(
        {
          'GET /api/premium': {
            accepts: [
              {
                scheme: 'exact',
                price: process.env.X402_PRICE || '$0.02',
                network: process.env.X402_NETWORK || 'stellar:testnet',
                payTo: process.env.MERCHANT_ADDRESS || deployed.merchantAddress,
              },
            ],
            description: 'Guardrail premium risk insight',
          },
        },
        resourceServer,
        undefined,
        undefined,
        false,
      ),
    );
    paidRouteEnabled = true;
  } catch (error) {
    console.error('x402 middleware failed to load:', error.message);
  }
}

app.get('/api/premium', (_req, res) => {
  res.json({
    ok: true,
    paid: paidRouteEnabled,
    insight: 'Agent spend should be capped, allowlisted, expiring, and instantly revocable.',
    generatedAt: new Date().toISOString(),
  });
});

app.listen(port, () => {
  console.log(`Guardrail API listening on http://localhost:${port}`);
  console.log(`x402 paid route: ${paidRouteEnabled ? 'enabled' : 'demo mode (set X402_ENABLED=true)'}`);
});
