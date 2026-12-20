import { CATALOG, TOOL_CAP, buildCart, canonicalCart, sha256Hex, usdc } from './catalog.mjs';
import { planPurchase as defaultPlanPurchase } from './planner.mjs';

function rejection(orderId, reason, detail, extra = {}) {
  return {
    orderId,
    status: 'REJECTED',
    reason,
    detail,
    ...extra,
    guardrail: { checked: false, pqVerified: false, policyTx: null, ...(extra.guardrail || {}) },
    settlement: { tx: null, asset: 'native XLM on testnet', rail: 'none', label: 'No settlement submitted', ...(extra.settlement || {}) },
  };
}

function policyReason(output = '') {
  if (/Contract, #10/.test(output)) return 'missing PQ key';
  if (/Contract, #9/.test(output)) return 'invalid amount';
  if (/Contract, #8/.test(output)) return 'daily cap exceeded';
  if (/Contract, #7/.test(output)) return 'per-call cap exceeded';
  if (/Contract, #6/.test(output)) return 'policy expired';
  if (/Contract, #5/.test(output)) return 'policy paused';
  if (/Contract, #4/.test(output)) return 'agent revoked';
  return 'guardrail policy rejected';
}

export function createCheckoutService({
  catalog = CATALOG,
  deployed,
  store,
  authorize,
  settle,
  postEvent = async () => {},
  planPurchase = defaultPlanPurchase,
  now = () => Date.now(),
  toolCap = TOOL_CAP,
}) {
  return {
    async checkout({ message, productIds, maxAmount }) {
      const orderId = `ord_${now().toString(36)}_${Math.random().toString(36).slice(2, 6)}`;
      const plan = Array.isArray(productIds)
        ? { ids: productIds, maxAmount: maxAmount || deployed.perTxCap, planner: 'direct' }
        : await planPurchase(message, { catalog });

      const cart = buildCart(plan.ids, catalog);
      if (!cart.length) {
        const receipt = rejection(orderId, 'no_products', 'No catalog products matched the request.');
        store.set(orderId, receipt);
        return { statusCode: 400, receipt };
      }

      const total = cart.reduce((sum, product) => sum + product.price, 0);
      const cartHash = sha256Hex(canonicalCart(cart, deployed.merchantAddress));
      const shopperCap = Math.min(plan.maxAmount || deployed.perTxCap, toolCap);

      if (total > shopperCap) {
        const receipt = rejection(orderId, 'over_authorized_cap', `Cart total ${usdc(total)} exceeds shopper cap ${usdc(shopperCap)}.`, { cart, cartHash, total, shopperCap, planner: plan.planner });
        store.set(orderId, receipt);
        return { statusCode: 200, receipt };
      }

      const reference = `c${cartHash.slice(0, 8)}`;
      const auth = await authorize(total, reference);
      if (!auth.ok) {
        const reason = policyReason(auth.output);
        const receipt = rejection(orderId, 'guardrail_rejected', `Guardrail blocked the purchase: ${reason}.`, {
          cart,
          cartHash,
          total,
          shopperCap,
          planner: plan.planner,
          guardrail: { checked: true, pqVerified: auth.pqVerified ?? !/Contract, #10/.test(auth.output || ''), reference },
        });
        store.set(orderId, receipt);
        return { statusCode: 200, receipt };
      }

      const settlement = await settle(total);
      const demoMode = Boolean(auth.demoMode || settlement.demoMode);
      const receipt = {
        orderId,
        status: settlement.ok ? 'CONFIRMED' : 'AUTHORIZED_NOT_SETTLED',
        createdAt: new Date(now()).toISOString(),
        planner: plan.planner,
        demoMode,
        cart,
        total,
        totalDisplay: `${usdc(total)} demo credits`,
        shopperCap,
        cartHash,
        fulfillment: {
          service: 'Guardrail-protected AI services',
          message: 'Entitlement granted after policy authorization and testnet settlement.',
        },
        guardrail: {
          checked: true,
          pqVerified: auth.pqVerified ?? true,
          reference,
          policyTx: auth.tx,
          intentHash: auth.messageHash,
          contractId: deployed.contractId,
          explorer: auth.tx ? `https://stellar.expert/explorer/testnet/tx/${auth.tx}` : null,
        },
        settlement: {
          tx: settlement.tx,
          asset: 'native XLM on testnet',
          rail: demoMode ? 'seeded-demo' : 'demo-native-xlm',
          label: demoMode
            ? 'DEMO_MODE: seeded real testnet hashes; no new transaction submitted.'
            : 'Demo rail: native XLM testnet settlement. USDC/x402 settlement requires a funded facilitator.',
          amount: total,
          explorer: settlement.tx ? `https://stellar.expert/explorer/testnet/tx/${settlement.tx}` : null,
        },
      };
      store.set(orderId, receipt);
      await postEvent({
        kind: 'commerce',
        label: `Commerce order ${orderId} authorized: ${usdc(total)} credits`,
        amount: total,
        tx: auth.tx,
      });
      return { statusCode: 201, receipt };
    },
  };
}
