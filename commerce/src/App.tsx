import { useEffect, useState } from 'react';

type Product = {
  id: string;
  name: string;
  category: string;
  price: number;
  description: string;
};

type Receipt = {
  orderId: string;
  status: string;
  reason?: string;
  detail?: string;
  total?: number;
  totalDisplay?: string;
  shopperCap?: number;
  cartHash?: string;
  cart?: Product[];
  demoMode?: boolean;
  planner?: string;
  guardrail: {
    checked: boolean;
    pqVerified: boolean;
    policyTx?: string | null;
    intentHash?: string;
    reference?: string;
    explorer?: string | null;
  };
  settlement: {
    tx?: string | null;
    asset?: string;
    rail?: string;
    label?: string;
    explorer?: string | null;
  };
};

type Message = { role: 'user' | 'agent'; text: string };

const usdc = (value?: number) => value ? (value / 10_000_000).toFixed(2) : '0.00';

const SUGGESTIONS = [
  'Buy oracle feed under 0.5 USDC',
  'Buy risk scan and market brief under 1 USDC',
  'Buy audit lite under 5 USDC',
];

export default function App() {
  const [products, setProducts] = useState<Product[]>([]);
  const [messages, setMessages] = useState<Message[]>([
    { role: 'agent', text: 'Tell me what you need and your maximum spend. I will only use catalog products and Guardrail will enforce the cap.' },
  ]);
  const [input, setInput] = useState('');
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [loading, setLoading] = useState(false);
  const [listening, setListening] = useState(false);
  const [guardrail, setGuardrail] = useState<any>(null);

  useEffect(() => {
    fetch('/api/catalog').then((r) => r.json()).then((d) => setProducts(d.products)).catch(() => {});
    fetch('/api/guardrail').then((r) => r.json()).then(setGuardrail).catch(() => {});
  }, []);

  async function checkout(message: string) {
    if (!message.trim() || loading) return;
    setMessages((m) => [...m, { role: 'user', text: message }]);
    setInput('');
    setLoading(true);
    try {
      const response = await fetch('/api/checkout', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ message }),
      });
      const body: Receipt = await response.json();
      setReceipt(body);
      setMessages((m) => [
        ...m,
        {
          role: 'agent',
          text: body.status === 'CONFIRMED'
            ? `${body.demoMode ? 'Demo mode: ' : ''}Order ${body.orderId} confirmed for ${body.totalDisplay}. Guardrail verified the intent with ML-DSA-65 and ${body.demoMode ? 'returned seeded real testnet evidence' : 'settled on testnet'}.`
            : `Order ${body.orderId} was rejected: ${body.detail || body.reason || 'policy check failed'}. No payment authority was granted.`,
        },
      ]);
    } catch (error) {
      setMessages((m) => [...m, { role: 'agent', text: `Checkout unavailable: ${String(error)}` }]);
    } finally {
      setLoading(false);
    }
  }

  function startVoice() {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setMessages((m) => [...m, { role: 'agent', text: 'Voice input is not supported in this browser. Type your request instead.' }]);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.onstart = () => setListening(true);
    recognition.onend = () => setListening(false);
    recognition.onresult = (event: any) => {
      const text = event.results[0][0].transcript;
      setInput(text);
      checkout(text);
    };
    recognition.start();
  }

  return (
    <main>
      <header>
        <div>
          <p className="eyebrow">Stellar Hacks · Full Orbit</p>
          <h1>Guardrail Commerce OS</h1>
          <p className="tagline">An agentic checkout where the wallet — not the model — owns payment authority.</p>
        </div>
        <div className="status-stack">
          <span className={`status ${guardrail?.demoMode ? 'demo' : 'good'}`}>{guardrail?.demoMode ? 'DEMO_MODE' : 'Policy active'}</span>
          <span className="status pq">ML-DSA-65 · Protocol 30</span>
          <span className="status mono-small">{guardrail?.contractId?.slice(0, 12) || 'CC2CMN7RZUX…'}…</span>
        </div>
      </header>

      <section className="boundary">
        <div><b>Model gets</b><span>product IDs + max amount</span></div>
        <div><b>Host owns</b><span>catalog, pricing, provenance, cart hash</span></div>
        <div><b>Guardrail enforces</b><span>caps, allowlist, expiry, PQ signature, revoke</span></div>
      </section>

      <div className="grid">
        <section className="panel chat">
          <h2>Shopping agent</h2>
          <div className="messages">
            {messages.map((message, i) => (
              <div key={i} className={`message ${message.role}`}>{message.text}</div>
            ))}
            {loading && <div className="message agent">Checking catalog and asking Guardrail…</div>}
          </div>
          <div className="suggestions">
            {SUGGESTIONS.map((suggestion) => (
              <button key={suggestion} onClick={() => setInput(suggestion)}>{suggestion}</button>
            ))}
          </div>
          <div className="composer">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && checkout(input)}
              placeholder="Buy risk scan under 1 USDC"
            />
            <button className="voice" onClick={startVoice}>{listening ? 'Listening…' : 'Speak'}</button>
            <button className="send" onClick={() => checkout(input)}>Send</button>
          </div>
        </section>

        <div className="right-column">
          <section className="panel">
            <h2>Catalog <small>host-owned truth</small></h2>
            <div className="products">
              {products.map((product) => (
                <article key={product.id}>
                  <div className="product-top">
                    <b>{product.name}</b>
                    <span>{usdc(product.price)}</span>
                  </div>
                  <p>{product.description}</p>
                  <button onClick={() => setInput(`Buy ${product.name.toLowerCase()} under 1 USDC`)}>Add to request</button>
                </article>
              ))}
            </div>
          </section>

          {receipt && (
            <section className={`panel receipt ${receipt.status === 'CONFIRMED' ? 'ok' : 'bad'}`}>
              <div className="receipt-head">
                <h2>{receipt.status === 'CONFIRMED' ? 'Purchase confirmed' : 'Purchase rejected'}</h2>
                <span>{receipt.orderId}</span>
              </div>
              {receipt.reason && <p className="reason">{receipt.detail || receipt.reason}</p>}
              {receipt.cart && (
                <ul className="cart">
                  {receipt.cart.map((item) => <li key={item.id}><span>{item.name}</span><b>{usdc(item.price)}</b></li>)}
                  <li className="total"><span>Total</span><b>{usdc(receipt.total)}</b></li>
                </ul>
              )}
              <dl>
                <dt>Planner</dt><dd>{receipt.planner || 'deterministic'}{receipt.demoMode ? ' · DEMO_MODE' : ''}</dd>
                <dt>Cart hash</dt><dd className="mono">{receipt.cartHash?.slice(0, 24)}…</dd>
                <dt>Intent hash</dt><dd className="mono">{receipt.guardrail.intentHash?.slice(0, 24)}…</dd>
                <dt>PQ verification</dt><dd>{receipt.guardrail.pqVerified ? 'ML-DSA-65 verified' : 'Not reached'}</dd>
                <dt>Policy tx</dt><dd>{receipt.guardrail.explorer ? <a href={receipt.guardrail.explorer} target="_blank" rel="noreferrer">view on explorer ↗</a> : '—'}</dd>
                <dt>Settlement</dt><dd>{receipt.settlement.explorer ? <a href={receipt.settlement.explorer} target="_blank" rel="noreferrer">view payment ↗</a> : '—'} {receipt.settlement.rail ? `· ${receipt.settlement.rail}` : ''}</dd>
                {receipt.settlement.label && <><dt>Rail note</dt><dd>{receipt.settlement.label}</dd></>}
              </dl>
            </section>
          )}
        </div>
      </div>
    </main>
  );
}
