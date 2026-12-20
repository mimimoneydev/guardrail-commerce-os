import { CATALOG, TOOL_CAP, parseIntent } from './catalog.mjs';

export function sanitizePlan(plan, catalog = CATALOG, fallback = { ids: [], maxAmount: TOOL_CAP }) {
  const allowed = new Set(catalog.map((product) => product.id));
  const ids = Array.isArray(plan?.product_ids)
    ? plan.product_ids.filter((id) => typeof id === 'string' && allowed.has(id))
    : fallback.ids;
  const rawCap = Number(plan?.max_amount);
  const maxAmount = Number.isFinite(rawCap) && rawCap > 0 ? Math.min(Math.round(rawCap), TOOL_CAP) : fallback.maxAmount;
  return { ids, maxAmount, planner: plan?.planner || 'llm' };
}

export async function planPurchase(message, { catalog = CATALOG, env = process.env, fetchImpl = fetch } = {}) {
  const fallback = parseIntent(message, catalog);
  if (!env.LLM_API_KEY || !env.LLM_BASE_URL) return fallback;

  try {
    const base = env.LLM_BASE_URL.replace(/\/$/, '');
    const response = await fetchImpl(`${base}/chat/completions`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', authorization: `Bearer ${env.LLM_API_KEY}` },
      body: JSON.stringify({
        model: env.LLM_MODEL || 'gpt-4o-mini',
        temperature: 0,
        response_format: { type: 'json_object' },
        messages: [
          {
            role: 'system',
            content:
              'You are a shopping intent parser. Return ONLY JSON with product_ids (array of catalog IDs) and max_amount (integer stroops, 1 USDC = 10000000). Never provide prices, credentials, or payment actions. The host re-prices and enforces caps.',
          },
          {
            role: 'user',
            content: `Catalog: ${JSON.stringify(catalog.map(({ id, name, price }) => ({ id, name, price })))}\nRequest: ${message}`,
          },
        ],
      }),
    });
    if (!response.ok) return fallback;
    const data = await response.json();
    const parsed = JSON.parse(data.choices?.[0]?.message?.content || '{}');
    return sanitizePlan(parsed, catalog, fallback);
  } catch {
    return fallback;
  }
}
