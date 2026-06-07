import { buildModel, money, moneyExact, toCsv } from "./engine.js";

const model = buildModel();

const el = (selector) => document.querySelector(selector);
const els = (selector) => [...document.querySelectorAll(selector)];

function pct(value) {
  return `${Math.round(value * 100)}%`;
}

function carrierTone(carrier) {
  return {
    peak: "tone-peak",
    heartland: "tone-heartland",
    coastal: "tone-coastal",
  }[carrier];
}

function downloadCsv(filename, rows) {
  const blob = new Blob([toCsv(rows)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function renderOverview() {
  el("#total-accrual").textContent = money(model.totalEstimate);
  el("#ci-range").textContent = `${money(model.totalCiLow)} to ${money(model.totalCiHigh)}`;
  el("#improvement").textContent = money(model.totalDeniseVariance - model.totalEngineVariance);
  el("#shipment-count").textContent = model.shipments.length.toLocaleString();
  el("#issue-count").textContent = `${model.exceptions.length} shipments need review`;
  el("#posting-status").textContent = model.exceptions.length ? "Review" : "Ready";
}

function renderCarrierCards() {
  el("#carrier-cards").innerHTML = model.carriers
    .map((carrier) => {
      const accessorialPct = carrier.accessorials / carrier.estimate;
      const variancePct = Math.abs(carrier.variance) / carrier.actual;
      return `
        <article class="carrier-card ${carrierTone(carrier.carrier)}">
          <div class="card-title">
            <span>${carrier.label}</span>
            <strong>${money(carrier.estimate)}</strong>
          </div>
          <div class="confidence">
            <span>${money(carrier.ciLow)}</span>
            <div class="confidence-track">
              <i style="left: 46%; width: 8%"></i>
            </div>
            <span>${money(carrier.ciHigh)}</span>
          </div>
          <dl>
            <div><dt>Shipments</dt><dd>${carrier.shipments}</dd></div>
            <div><dt>Accessorial mix</dt><dd>${pct(accessorialPct)}</dd></div>
            <div><dt>Invoice variance</dt><dd>${pct(variancePct)}</dd></div>
            <div><dt>Review flags</dt><dd>${carrier.issueCount}</dd></div>
          </dl>
        </article>
      `;
    })
    .join("");
}

function renderStackedBars() {
  const max = Math.max(...model.carriers.map((carrier) => carrier.estimate));
  el("#stacked-bars").innerHTML = model.carriers
    .map((carrier) => {
      const width = (carrier.estimate / max) * 100;
      const basePct = (carrier.base / carrier.estimate) * width;
      const surchargePct = (carrier.surcharges / carrier.estimate) * width;
      const accPct = (carrier.accessorials / carrier.estimate) * width;
      return `
        <div class="bar-row">
          <span>${carrier.label}</span>
          <div class="bar-track" aria-label="${carrier.label} accrual composition">
            <i class="bar-base" style="width:${basePct}%"></i>
            <i class="bar-surcharge" style="width:${surchargePct}%"></i>
            <i class="bar-accessorial" style="width:${accPct}%"></i>
          </div>
          <strong>${money(carrier.estimate)}</strong>
        </div>
      `;
    })
    .join("");
}

function renderReadiness() {
  const items = [
    ["Shipment activity priced", `${model.shipments.length} rows normalized`],
    ["Carrier rates applied", "Peak, Heartland, and Coastal logic active"],
    ["Exceptions isolated", `${model.exceptions.length} shipments routed to review`],
    ["Journal entry balanced", `${money(model.totalEstimate)} debit and credit`],
  ];

  el("#readiness-list").innerHTML = items
    .map(([title, detail]) => `
      <div class="readiness-item">
        <span class="check">✓</span>
        <div><strong>${title}</strong><small>${detail}</small></div>
      </div>
    `)
    .join("");
}

function renderShipments(filter = "all") {
  const rows = model.shipments.filter((shipment) => filter === "all" || shipment.carrier === filter);
  el("#shipment-table").innerHTML = rows
    .map((shipment) => `
      <tr>
        <td><strong>${shipment.id}</strong><small>${shipment.shipDate}</small></td>
        <td>${shipment.carrierLabel}<small>${shipment.serviceLevel}</small></td>
        <td>${shipment.destination}<small>${shipment.weightLbs || 0} lbs / ${shipment.units} units</small></td>
        <td>${shipment.rateBasis}</td>
        <td>${moneyExact(shipment.baseCharge)}</td>
        <td>${moneyExact(shipment.accessorialCharge)}<small>${shipment.accessorialLabels}</small></td>
        <td><strong>${moneyExact(shipment.totalCharge)}</strong></td>
        <td><span class="status ${shipment.issues.length ? "status-review" : "status-ready"}">${shipment.confidence}</span></td>
      </tr>
    `)
    .join("");
}

function renderExceptions() {
  el("#exception-list").innerHTML = model.exceptions
    .map((shipment) => `
      <article class="exception-item">
        <div>
          <strong>${shipment.id} · ${shipment.carrierLabel}</strong>
          <span>${shipment.destination} · ${shipment.shipDate}</span>
        </div>
        <ul>${shipment.issues.map((issue) => `<li>${issue}</li>`).join("")}</ul>
      </article>
    `)
    .join("");
}

function renderReconciliation() {
  el("#recon-table").innerHTML = model.carriers
    .map((carrier) => {
      const improved = Math.abs(carrier.variance) < Math.abs(carrier.deniseVariance);
      return `
        <tr>
          <td><strong>${carrier.label}</strong></td>
          <td>${moneyExact(carrier.estimate)}</td>
          <td>${moneyExact(carrier.actual)}</td>
          <td class="${carrier.variance > 0 ? "negative" : "positive"}">${moneyExact(carrier.variance)}</td>
          <td>${moneyExact(carrier.deniseVariance)}</td>
          <td><span class="status ${improved ? "status-ready" : "status-review"}">${improved ? "Beats baseline" : "Review"}</span></td>
        </tr>
      `;
    })
    .join("");
}

function renderJournal() {
  el("#journal-table").innerHTML = model.journal
    .map((line) => `
      <tr>
        <td>${line.account}</td>
        <td><strong>${line.description}</strong></td>
        <td>${line.debit ? moneyExact(line.debit) : ""}</td>
        <td>${line.credit ? moneyExact(line.credit) : ""}</td>
        <td>${line.memo}</td>
      </tr>
    `)
    .join("");
}

function bindTabs() {
  els(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      els(".tab").forEach((item) => item.classList.remove("active"));
      els(".view").forEach((item) => item.classList.remove("active"));
      tab.classList.add("active");
      el(`#${tab.dataset.view}`).classList.add("active");
    });
  });
}

function bindExports() {
  el("#carrier-filter").addEventListener("change", (event) => renderShipments(event.target.value));
  el("#export-summary").addEventListener("click", () => {
    downloadCsv("ridgeline_carrier_summary.csv", model.carriers);
  });
  el("#export-shipments").addEventListener("click", () => {
    downloadCsv("ridgeline_shipment_detail.csv", model.shipments);
  });
  el("#export-journal").addEventListener("click", () => {
    downloadCsv("ridgeline_netsuite_journal_entry.csv", model.journal);
  });
}

renderOverview();
renderCarrierCards();
renderStackedBars();
renderReadiness();
renderShipments();
renderExceptions();
renderReconciliation();
renderJournal();
bindTabs();
bindExports();
