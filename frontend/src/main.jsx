import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

function money(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value || 0));
}

function App() {
  const [run, setRun] = useState(null);
  const [status, setStatus] = useState("Loading demo accrual...");
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDemoRun() {
      try {
        const response = await fetch(`${API_BASE_URL}/accrual-runs`, { method: "POST" });
        if (!response.ok) {
          throw new Error(`API returned ${response.status}`);
        }
        setRun(await response.json());
        setStatus("Demo April accrual loaded from FastAPI");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Unable to load accrual run");
        setStatus("API unavailable");
      }
    }
    loadDemoRun();
  }, []);

  return (
    <main className="app-shell">
      <header className="topbar">
        <div>
          <p className="eyebrow">Ridgeline Foods</p>
          <h1>Freight Accrual Workbench</h1>
        </div>
        <span className={error ? "pill warning" : "pill"}>{status}</span>
      </header>

      {error ? (
        <section className="panel">
          <h2>Backend Not Connected</h2>
          <p>
            Start the FastAPI service, then reload this page. The local API target is
            {" "}<code>{API_BASE_URL}</code>.
          </p>
          <p className="muted">{error}</p>
        </section>
      ) : null}

      {run ? (
        <>
          <section className="metrics">
            <article>
              <span>Total accrual</span>
              <strong>{money(run.total_accrual)}</strong>
            </article>
            <article>
              <span>Confidence range</span>
              <strong>
                {money(run.confidence_low)} - {money(run.confidence_high)}
              </strong>
            </article>
            <article>
              <span>Exceptions</span>
              <strong>{run.exceptions}</strong>
            </article>
          </section>

          <section className="panel">
            <div className="panel-header">
              <div>
                <h2>Carrier Summary</h2>
                <p>Calculated by the deterministic backend engine from April shipment CSV data.</p>
              </div>
            </div>
            <table>
              <thead>
                <tr>
                  <th>Carrier</th>
                  <th>Shipments</th>
                  <th>Total</th>
                  <th>Issues</th>
                </tr>
              </thead>
              <tbody>
                {run.carrier_summaries.map((carrier) => (
                  <tr key={carrier.carrier}>
                    <td>{carrier.carrier}</td>
                    <td>{carrier.shipments}</td>
                    <td>{money(carrier.total_charge)}</td>
                    <td>{carrier.issue_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      ) : null}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
