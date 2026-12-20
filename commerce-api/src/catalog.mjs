import { createHash } from 'node:crypto';

export const CATALOG = [
  { id: 'oracle-feed', name: 'Reflector price feed', category: 'Data', price: 1_000_000, description: 'Live oracle subscription for lending apps.' },
  { id: 'risk-scan', name: 'Contract risk scan', category: 'Security', price: 2_000_000, description: 'Fast Soroban contract risk report.' },
  { id: 'dex-router', name: 'DeFi route optimizer', category: 'DeFi', price: 1_500_000, description: 'Finds the best Stellar swap route.' },
  { id: 'audit-lite', name: 'Audit lite', category: 'Security', price: 3_000_000, description: 'Automated audit checklist for a contract.' },
  { id: 'market-brief', name: 'Market brief', category: 'Research', price: 500_000, description: 'Concise Stellar market intelligence.' },
  { id: 'webhook-relay', name: 'Webhook relay', category: 'Infrastructure', price: 1_200_000, description: 'Reliable event delivery for agents.' },
];

export const CATALOG_VERSION = createHash('sha256').update(JSON.stringify(CATALOG)).digest('hex');
export const TOOL_CAP = 50_000_000;

export function sha256Hex(value) {
  return createHash('sha256').update(value).digest('hex');
}

export function buildCart(productIds, catalog = CATALOG) {
  const byId = new Map(catalog.map((product) => [product.id, product]));
  return productIds.map((id) => byId.get(id)).filter(Boolean);
}

export function canonicalCart(cart, merchant) {
  return JSON.stringify({
    merchant,
    items: cart.map((item) => ({ id: item.id, name: item.name, price: item.price })),
    total: cart.reduce((sum, item) => sum + item.price, 0),
  });
}

export function parseIntent(message, catalog = CATALOG) {
  const text = (message || '').toLowerCase();
  const ids = catalog
    .filter((product) => text.includes(product.id.replace(/-/g, ' ')) || text.includes(product.name.toLowerCase()))
    .map((product) => product.id);
  const match = text.match(/under\s+([0-9]+(?:\.[0-9]+)?)/);
  const maxAmount = match ? Math.round(parseFloat(match[1]) * 10_000_000) : TOOL_CAP;
  return { ids, maxAmount: Math.min(maxAmount, TOOL_CAP), planner: 'deterministic' };
}

export function usdc(stroops) {
  return (stroops / 10_000_000).toFixed(2);
}
