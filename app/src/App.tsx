import { useEffect, useState } from 'react';

type Deployment = {
  contractId: string;
  ownerAddress: string;
  agentAddress: string;
  merchantAddress: string;
  dailyCap: number;
  perTxCap: number;
  expiresAt: number;
  pqAlgorithm: string;
  pqPublicKeyFile: string;
};

type GuardEvent = {
  kind: 'policy' | 'auth' | 'pqset' | 'pq_auth' | 'blocked' | 'revoke';
  label: string;
  amount: number;
  tx: string | null;
  time: string;
};

const usdc = (stroops: number) => (stroops / 10_000_000).toFixed(2);

export default function App() {
  const [deployment, setDeployment] = useState<Deployment | null>(null);
  const [events, setEvents] = useState<GuardEvent[]>([]);
  const [revokeResult, setRevokeResult] = useState<string>('');

  async function load() {
    try {
      const [d, e] = await Promise.all([
        fetch('/api/deployment').then((r) => r.json()),
        fetch('/api/events').then((r) => r.json()),
      ]);
      setDeployment(d);
      setEvents(e);
    } catch {
      // API not running yet; seeded values still render below.
    }
  }

  useEffect(() => {
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  const spent = events
    .filter((e) => e.kind === 'auth' || e.kind === 'pq_auth')
    .reduce((sum, e) => sum + e.amount, 0);
  const revoked = events.some((e) => e.kind === 'revoke');
  const cap = deployment?.dailyCap || 50_000_000;
  const percent = Math.min(100, (spent / cap) * 100);

  async function revoke() {
    setRevokeResult('Submitting revocation…');
    try {
      const response = await fetch('/api/revoke', { method: 'POST' });
      const body = await response.json();
      setRevokeResult(response.ok ? `Revoked. Tx: ${body.tx || 'see CLI output'}` : `Failed: ${body.error}`);
      load();
    } catch (error) {
      setRevokeResult(`Failed: ${String(error)}`);
    }
  }

  return (
    <main>
      <header>
        <div>
          <p className="eyebrow">Stellar Hacks · Full Orbit</p>
          <h1>Guardrail</h1>
          <p className="tagline">Agent spend control that can be proven on-chain and revoked in one click.</p>
        </div>
        <div className="status-stack">
          <span className={`status ${revoked ? 'danger' : 'good'}`}>
            {revoked ? 'Agent revoked' : 'Agent active'}
          </span>
          <span className="status pq">Post-quantum: ML-DSA-65</span>
        </div>
      </header>

      <section className="metrics">
        <article>
          <p className="label">Daily cap</p>
          <p className="value">{usdc(cap)} <small>USDC</small></p>
        </article>
        <article>
          <p className="label">Spent today</p>
          <p className="value">{usdc(spent)} <small>USDC</small></p>
        </article>
        <article>
          <p className="label">Per-call cap</p>
          <p className="value">{usdc(deployment?.perTxCap || 20_000_000)} <small>USDC</small></p>
        </article>
        <article>
          <p className="label">Decisions logged</p>
          <p className="value">{events.length}</p>
        </article>
      </section>

      <section className="budget">
        <div className="budget-head">
          <span>Budget used</span>
          <span>{usdc(spent)} / {usdc(cap)} USDC</span>
        </div>
        <div className="bar"><div className="fill" style={{ width: `${percent}%` }} /></div>
      </section>

      <div className="grid">
        <section className="panel">
          <h2>On-chain deployment</h2>
          <dl>
            <dt>Contract</dt>
            <dd className="mono">{deployment?.contractId || 'CCLXXDKTTCUDB3K4IYPUSWNPRLKBF6VJO7FGTP7FE2GZEKCCDMAVSHPX'}</dd>
            <dt>Owner</dt>
            <dd className="mono">{deployment?.ownerAddress || '—'}</dd>
            <dt>Agent</dt>
            <dd className="mono">{deployment?.agentAddress || '—'}</dd>
            <dt>Merchant</dt>
            <dd className="mono">{deployment?.merchantAddress || '—'}</dd>
            <dt>Post-quantum</dt>
            <dd>{deployment?.pqAlgorithm || 'ML-DSA-65 (FIPS 204)'}</dd>
            <dt>Network</dt>
            <dd>Stellar testnet · Protocol 30</dd>
          </dl>
          <button onClick={revoke}>Revoke agent now</button>
          {revokeResult && <p className="result">{revokeResult}</p>}
        </section>

        <section className="panel">
          <h2>Decision log</h2>
          <ol className="timeline">
            {events.map((event, i) => (
              <li key={`${event.label}-${i}`} className={event.kind}>
                <div className="event-label">{event.label}</div>
                <div className="event-meta">
                  {event.amount > 0 && <span>{usdc(event.amount)} USDC</span>}
                  {event.tx && (
                    <a
                      href={`https://stellar.expert/explorer/testnet/tx/${event.tx}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {event.tx.slice(0, 12)}… ↗
                    </a>
                  )}
                  {!event.tx && <span>blocked before submission</span>}
                </div>
              </li>
            ))}
          </ol>
        </section>
      </div>

      <section className="panel commands">
        <h2>Reproduce the demo</h2>
        <pre>{`npm run setup
cp .env.example .env
npm run api
node agent/src/index.mjs --ref=pq1 --amount=1000000 --pq --simulate
npm run dashboard`}</pre>
        <p className="note">
          Add <code>--pq</code> to enable the ML-DSA-65 hybrid authorization path. The deployed policy is
          currently revoked to prove the kill switch; run <code>npm run restore</code> to grant a fresh
          policy before trying another paid request.
        </p>
      </section>
    </main>
  );
}
