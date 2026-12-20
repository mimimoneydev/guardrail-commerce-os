import { spawnSync } from 'node:child_process';
import dotenv from 'dotenv';

dotenv.config({ path: new URL('../../.env', import.meta.url) });

export const env = process.env;

export function stellar(args) {
  const binPath = `${process.env.HOME}/.local/bin:${process.env.PATH || ''}`;
  const result = spawnSync('stellar', args, { encoding: 'utf8', env: { ...process.env, PATH: binPath } });
  const output = `${result.stdout || ''}${result.stderr || ''}`;
  return { status: result.status, output };
}

export function extractTx(output) {
  return output.match(/\b[0-9a-f]{64}\b/)?.[0] || null;
}

export async function postEvent(event) {
  const url = `${process.env.API_URL || 'http://localhost:4000'}/api/events`;
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(event),
    });
    if (!response.ok) console.warn(`Event log unavailable: HTTP ${response.status}`);
  } catch (error) {
    console.warn(`Event log unavailable: ${error.message}`);
  }
}

export function agentIdentity() {
  return process.env.STELLAR_AGENT_IDENTITY || 'guardrail-agent';
}

export function ownerIdentity() {
  return process.env.STELLAR_OWNER_IDENTITY || 'guardrail-owner';
}
