import { stellar, ownerIdentity } from './lib.mjs';

const expires = Math.floor(Date.now() / 1000) + 10 * 24 * 60 * 60;
const args = [
  'contract', 'invoke',
  '--contract-id', process.env.GUARDRAIL_CONTRACT_ID,
  '--source-account', ownerIdentity(),
  '--network', 'testnet',
  '--', 'set_policy',
  '--agent', process.env.AGENT_ADDRESS,
  '--daily_cap', '50000000',
  '--per_tx_cap', '20000000',
  '--allowed_merchant', process.env.MERCHANT_ADDRESS,
  '--expires_at', String(expires),
];

const result = stellar(args);
console.log(result.output.slice(-1500));
process.exit(result.status ?? 1);
