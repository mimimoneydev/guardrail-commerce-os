const commerce = process.env.COMMERCE_API_URL || 'http://localhost:4100';
const guardrail = process.env.GUARDRAIL_API_URL || 'http://localhost:4000';

async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} -> HTTP ${response.status}`);
  return response.json();
}

const health = await get(`${commerce}/api/health`);
console.log('commerce health:', health);
const catalog = await get(`${commerce}/api/catalog`);
if (!catalog.products?.length) throw new Error('catalog is empty');
console.log('catalog products:', catalog.products.length);

const guardrailHealth = await get(`${guardrail}/api/health`).catch(() => null);
if (guardrailHealth) console.log('guardrail health:', guardrailHealth);

if (health.demoMode) {
  const response = await fetch(`${commerce}/api/checkout`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ message: 'Buy oracle feed under 0.5 USDC' }),
  });
  const receipt = await response.json();
  console.log('demo checkout:', receipt.status, receipt.orderId, receipt.guardrail?.policyTx?.slice(0, 12));
  if (receipt.status !== 'CONFIRMED') throw new Error('demo checkout did not confirm');
}
console.log('smoke:live OK');
