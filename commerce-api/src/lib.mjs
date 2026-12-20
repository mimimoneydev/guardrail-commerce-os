import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
dotenv.config({ path: resolve(REPO_ROOT, '.env') });

const deployedPath = resolve(REPO_ROOT, 'deployed.json');
export const deployed = JSON.parse(readFileSync(deployedPath, 'utf8'));
export const resolveRepoPath = (value) => (value && !value.startsWith('/') ? resolve(REPO_ROOT, value) : value);

const BIN_PATH = `${process.env.HOME}/.local/bin:${process.env.PATH || ''}`;

export function stellar(args) {
  const result = spawnSync('stellar', args, { encoding: 'utf8', env: { ...process.env, PATH: BIN_PATH } });
  return { status: result.status, output: `${result.stdout || ''}${result.stderr || ''}` };
}

export function extractTx(output) {
  return output.match(/\b[0-9a-f]{64}\b/)?.[0] || null;
}

export function sha256Hex(value) {
  return createHash('sha256').update(value).digest('hex');
}

export function canonicalCart(cart) {
  return JSON.stringify({
    merchant: deployed.merchantAddress,
    items: cart.map((item) => ({ id: item.id, name: item.name, price: item.price })),
    total: cart.reduce((sum, item) => sum + item.price, 0),
  });
}

export function getIntentHash(agent, merchant, amount, reference) {
  const result = stellar([
    'contract', 'invoke',
    '--contract-id', deployed.contractId,
    '--source-account', process.env.STELLAR_AGENT_IDENTITY || 'guardrail-agent',
    '--network', 'testnet',
    '--send', 'no',
    '--', 'intent_hash',
    '--agent', agent,
    '--merchant', merchant,
    '--amount', String(amount),
    '--reference', reference,
  ]);
  if (result.status !== 0) throw new Error(`intent_hash failed: ${result.output.slice(-600)}`);
  const hash = extractTx(result.output);
  if (!hash) throw new Error('intent_hash returned no hash');
  return hash;
}

export function signWithMlDsa65(messageHex) {
  const seedFile = resolveRepoPath(process.env.PQ_SEED_FILE) || resolve(REPO_ROOT, '.guardrail/pq_secret.hex');
  const signerBin = resolveRepoPath(process.env.PQ_SIGNER_BIN) || resolve(REPO_ROOT, 'tools/pq-signer/target/release/pq-signer');
  const signatureFile = `/tmp/guardrail-commerce-signature.hex`;
  const result = spawnSync(signerBin, ['sign', readFileSync(seedFile, 'utf8').trim(), messageHex, signatureFile], { encoding: 'utf8' });
  if (result.status !== 0) throw new Error(`ML-DSA signing failed: ${result.stderr || result.stdout}`);
  return readFileSync(signatureFile, 'utf8').trim();
}

export function authorizeWithGuardrail(amount, reference) {
  const messageHash = getIntentHash(deployed.agentAddress, deployed.merchantAddress, amount, reference);
  const signature = signWithMlDsa65(messageHash);
  const result = stellar([
    'contract', 'invoke',
    '--contract-id', deployed.contractId,
    '--source-account', process.env.STELLAR_AGENT_IDENTITY || 'guardrail-agent',
    '--network', 'testnet',
    '--', 'authorize_payment_pq',
    '--agent', deployed.agentAddress,
    '--merchant', deployed.merchantAddress,
    '--amount', String(amount),
    '--reference', reference,
    '--signature', signature,
  ]);
  const ok = result.status === 0 && !result.output.includes('simulation failed');
  return { ok, tx: extractTx(result.output), output: result.output, messageHash, pqVerified: !/Contract, #10/.test(result.output) };
}

export function settleNative(amount) {
  const result = stellar([
    'tx', 'new', 'payment',
    '--source-account', process.env.STELLAR_AGENT_IDENTITY || 'guardrail-agent',
    '--destination', deployed.merchantAddress,
    '--amount', String(amount),
    '--asset', 'native',
    '--network', 'testnet',
  ]);
  return { ok: result.status === 0, tx: extractTx(result.output), output: result.output };
}

export async function postGuardrailEvent(event) {
  try {
    const response = await fetch(`${process.env.GUARDRAIL_API_URL || 'http://localhost:4000'}/api/events`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(event),
    });
    return response.ok;
  } catch {
    return false;
  }
}
