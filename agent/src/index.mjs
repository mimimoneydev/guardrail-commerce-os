import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { env, stellar, extractTx, postEvent, agentIdentity } from './lib.mjs';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const resolveRepoPath = (value) => (value && !value.startsWith('/') ? resolve(REPO_ROOT, value) : value);

const amount = Number(process.argv.find((a) => a.startsWith('--amount='))?.split('=')[1] || 10_000_000);
const refArg = process.argv.find((a) => a.startsWith('--ref='))?.split('=')[1];
const reference = (refArg || `r${Date.now() % 100000}`).slice(0, 9);
const simulate = process.argv.includes('--simulate');
const pq = process.argv.includes('--pq');
const contractId = process.env.GUARDRAIL_CONTRACT_ID;
const agent = process.env.AGENT_ADDRESS;
const merchant = process.env.MERCHANT_ADDRESS;

if (!contractId || !agent || !merchant) {
  console.error('Missing contract/address config. Copy .env.example to .env first.');
  process.exit(1);
}

function findHash(output) {
  const match = output.match(/\b[0-9a-f]{64}\b/);
  if (!match) throw new Error(`Could not parse hash from: ${output.slice(-500)}`);
  return match[0];
}

function getIntentHash() {
  const result = stellar([
    'contract', 'invoke',
    '--contract-id', contractId,
    '--source-account', agentIdentity(),
    '--network', 'testnet',
    '--send', 'no',
    '--', 'intent_hash',
    '--agent', agent,
    '--merchant', merchant,
    '--amount', String(amount),
    '--reference', reference,
  ]);
  if (result.status !== 0) throw new Error(`intent_hash failed: ${result.output.slice(-800)}`);
  return findHash(result.output);
}

function signWithMlDsa65(messageHex) {
  const seedFile = resolveRepoPath(process.env.PQ_SEED_FILE) || join(REPO_ROOT, '.guardrail/pq_secret.hex');
  const signerBin = resolveRepoPath(process.env.PQ_SIGNER_BIN) || join(REPO_ROOT, 'tools/pq-signer/target/release/pq-signer');
  const tmp = mkdtempSync(join(tmpdir(), 'guardrail-pq-'));
  const sigHexFile = join(tmp, 'signature.hex');
  const result = spawnSync(signerBin, ['sign', readFileSync(seedFile, 'utf8').trim(), messageHex, sigHexFile], { encoding: 'utf8' });
  if (result.status !== 0) throw new Error(`ML-DSA signing failed: ${result.stderr || result.stdout}`);
  return readFileSync(sigHexFile, 'utf8').trim();
}

console.log(`Guardrail agent | reference=${reference} amount=${amount} (${amount / 10_000_000} USDC)${pq ? ' | PQ ML-DSA-65' : ''}`);

let signatureHex;
if (pq) {
  const messageHash = getIntentHash();
  console.log(`Intent hash: ${messageHash}`);
  signatureHex = signWithMlDsa65(messageHash);
  console.log('ML-DSA-65 signature created.');
}

const authArgs = [
  'contract', 'invoke',
  '--contract-id', contractId,
  '--source-account', agentIdentity(),
  '--network', 'testnet',
  '--',
];

if (pq) {
  authArgs.push(
    'authorize_payment_pq',
    '--agent', agent,
    '--merchant', merchant,
    '--amount', String(amount),
    '--reference', reference,
    '--signature', signatureHex,
  );
} else {
  authArgs.push(
    'authorize_payment',
    '--agent', agent,
    '--merchant', merchant,
    '--amount', String(amount),
    '--reference', reference,
  );
}

const auth = stellar(authArgs);

if (auth.status !== 0 || auth.output.includes('simulation failed')) {
  const reason = /Contract, #10/.test(auth.output)
    ? 'missing PQ key'
    : /Contract, #8/.test(auth.output)
      ? 'daily cap'
      : /Contract, #4/.test(auth.output)
        ? 'revoked agent'
        : /Contract, #7/.test(auth.output)
          ? 'per-transaction cap'
          : 'policy check';
  console.log(`BLOCKED on-chain by ${reason}.`);
  await postEvent({
    kind: 'blocked',
    label: `Agent request ${reference} blocked: ${reason}`,
    amount,
    tx: null,
  });
  process.exit(0);
}

const tx = extractTx(auth.output);
console.log(`Authorized on-chain: ${tx || 'no hash found'}`);
await postEvent({
  kind: pq ? 'pq_auth' : 'auth',
  label: `${pq ? 'PQ-verified' : 'Agent paid'} API request ${reference}`,
  amount,
  tx,
});

if (simulate) {
  console.log('Dry run complete. Skipping x402 request.');
  process.exit(0);
}

const apiUrl = process.env.API_URL || 'http://localhost:4000';
let fetcher = fetch;
if (process.env.X402_ENABLED === 'true') {
  const [{ wrapFetchWithPaymentFromConfig }, { createEd25519Signer }, { ExactStellarScheme }] =
    await Promise.all([
      import('@x402/fetch'),
      import('@x402/stellar'),
      import('@x402/stellar/exact/client'),
    ]);

  const secretResult = process.env.AGENT_SECRET
    ? { status: 0, stdout: process.env.AGENT_SECRET.trim() }
    : spawnSync('stellar', ['keys', 'secret', agentIdentity()], {
        encoding: 'utf8',
        env: { ...process.env, PATH: `${process.env.HOME}/.local/bin:${process.env.PATH || ''}` },
      });

  if (secretResult.status !== 0) {
    console.error('Could not load agent signing key.');
    process.exit(1);
  }

  const signer = createEd25519Signer(secretResult.stdout.trim(), 'stellar:testnet');
  const fetchWithPayment = wrapFetchWithPaymentFromConfig(fetch, {
    schemes: [{ network: 'stellar:*', client: new ExactStellarScheme(signer) }],
  });
  fetcher = fetchWithPayment;
}

const response = await fetcher(`${env.API_URL || apiUrl}/api/premium`, { method: 'GET' });
const body = await response.text();
console.log(`Paid API status: ${response.status}`);
console.log(body.slice(0, 500));
