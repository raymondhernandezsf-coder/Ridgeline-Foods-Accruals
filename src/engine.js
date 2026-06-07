import {
  accessorialFees,
  actualInvoiceModel,
  deniseBaselineApril,
  historicalAccuracy,
  rateCards,
  shipments,
} from "./data.js";

export function money(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

export function moneyExact(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value || 0);
}

function normalizeCarrier(name) {
  const raw = String(name || "").toLowerCase();
  if (raw.includes("peak")) return "peak";
  if (raw.includes("heartland")) return "heartland";
  if (raw.includes("coastal")) return "coastal";
  return "unknown";
}

function destinationRegion(shipment) {
  if (shipment.destinationRegion) return shipment.destinationRegion.toUpperCase();
  if (shipment.destState === "OR" || shipment.destState === "WA") return "PNW";
  if (shipment.destState !== "CA") return "NORCAL";
  const city = shipment.destination.toLowerCase();
  if (city.includes("los angeles") || city.includes("san diego")) return "SOCAL";
  return "NORCAL";
}

function accessorials(raw) {
  const text = String(raw || "").toLowerCase();
  const matches = [];
  let total = 0;

  for (const [key, fee] of Object.entries(accessorialFees)) {
    if (text.includes(key) && !matches.some((item) => item.fee === fee && item.label.includes("Liftgate"))) {
      matches.push({ label: key.replace(/\b\w/g, (letter) => letter.toUpperCase()), fee });
      total += fee;
    }
  }

  return {
    total,
    labels: matches.length ? matches.map((item) => item.label).join(", ") : "None",
  };
}

function peakCharge(shipment, issues) {
  const card = rateCards.peak;
  const weight = shipment.weightLbs || 0;
  const miles = shipment.miles || 0;
  const tier = card.weightTiers.find((item) => weight >= item.min && weight <= item.max) || card.weightTiers[1];
  const base = tier.ratePerMile * miles;
  const fuel = base * card.fuelSurchargePct;

  if (!shipment.miles) issues.push("Missing miles; priced at $0 base until lane distance is confirmed");
  if (!shipment.weightLbs) issues.push("Missing weight; defaulted to middle Peak tier review");

  return {
    base,
    surcharge: fuel,
    basis: `${tier.label} at ${moneyExact(tier.ratePerMile)}/mile + 14% fuel`,
  };
}

function heartlandDiscount(cumulativeWeight) {
  const tiers = [...rateCards.heartland.discountTiers].sort((a, b) => a.thresholdLbs - b.thresholdLbs);
  return tiers.reduce((discount, tier) => (cumulativeWeight >= tier.thresholdLbs ? tier.discountPct : discount), 0);
}

function heartlandCharge(shipment, context, issues) {
  const zone = shipment.zone || "Z2";
  const baseRate = rateCards.heartland.zoneRates[zone] || rateCards.heartland.zoneRates.Z2;
  const discountPct = heartlandDiscount(context.heartlandWeight);
  const discount = baseRate * discountPct;

  if (!shipment.zone) issues.push("Missing Heartland zone; defaulted to Z2");

  context.heartlandWeight += shipment.weightLbs || 0;

  return {
    base: baseRate - discount,
    surcharge: 0,
    basis: `${zone} flat rate less ${(discountPct * 100).toFixed(0)}% Q2 volume discount`,
  };
}

function coastalCharge(shipment, issues) {
  const region = destinationRegion(shipment);
  const weight = shipment.weightLbs || 0;
  const rate = rateCards.coastal.regionRates[region] || rateCards.coastal.regionRates.NORCAL;
  const residential = shipment.residential ? rateCards.coastal.residentialSurcharge : 0;

  if (!shipment.destinationRegion && shipment.destState === "CA") {
    issues.push("Coastal CA region inferred from city");
  }
  if (!shipment.weightLbs) issues.push("Missing weight; Coastal per-pound base priced at $0");

  return {
    base: weight * rate,
    surcharge: residential,
    basis: `${region} at ${moneyExact(rate)}/lb${shipment.residential ? " + residential" : ""}`,
  };
}

function priceShipment(shipment, context) {
  const carrier = normalizeCarrier(shipment.carrierName);
  const issues = [];
  const acc = accessorials(shipment.specialHandling);
  let charge = { base: 0, surcharge: 0, basis: "Unpriced" };

  if (carrier === "peak") charge = peakCharge(shipment, issues);
  if (carrier === "heartland") charge = heartlandCharge(shipment, context, issues);
  if (carrier === "coastal") charge = coastalCharge(shipment, issues);
  if (carrier === "unknown") issues.push(`Unknown carrier name: ${shipment.carrierName}`);

  const total = charge.base + charge.surcharge + acc.total;

  return {
    ...shipment,
    carrier,
    carrierLabel: rateCards[carrier]?.carrierLabel || shipment.carrierName,
    baseCharge: charge.base,
    surchargeCharge: charge.surcharge,
    accessorialCharge: acc.total,
    accessorialLabels: acc.labels,
    totalCharge: total,
    rateBasis: charge.basis,
    issues,
    confidence: issues.length ? "Review" : "Ready",
  };
}

export function buildModel() {
  const context = { heartlandWeight: 0 };
  const pricedShipments = shipments.map((shipment) => priceShipment(shipment, context));
  const carriers = ["peak", "heartland", "coastal"].map((carrier) => {
    const rows = pricedShipments.filter((shipment) => shipment.carrier === carrier);
    const estimate = rows.reduce((sum, row) => sum + row.totalCharge, 0);
    const base = rows.reduce((sum, row) => sum + row.baseCharge, 0);
    const surcharges = rows.reduce((sum, row) => sum + row.surchargeCharge, 0);
    const accessorials = rows.reduce((sum, row) => sum + row.accessorialCharge, 0);
    const issueCount = rows.reduce((sum, row) => sum + row.issues.length, 0);
    const accuracy = historicalAccuracy[carrier];
    const band = Math.max(estimate * accuracy.residualPct, accuracy.residualDollars);
    const actualModel = actualInvoiceModel[carrier];
    const actual = estimate * (1 + actualModel.driftPct) + actualModel.adjustment;
    const denise = deniseBaselineApril[carrier];

    return {
      carrier,
      label: rateCards[carrier].carrierLabel,
      shipments: rows.length,
      weight: rows.reduce((sum, row) => sum + (row.weightLbs || 0), 0),
      base,
      surcharges,
      accessorials,
      estimate,
      ciLow: estimate - band,
      ciHigh: estimate + band,
      issueCount,
      denise,
      actual,
      variance: actual - estimate,
      deniseVariance: actual - denise,
    };
  });

  const totalEstimate = carriers.reduce((sum, row) => sum + row.estimate, 0);
  const totalActual = carriers.reduce((sum, row) => sum + row.actual, 0);
  const totalDeniseVariance = carriers.reduce((sum, row) => sum + Math.abs(row.deniseVariance), 0);
  const totalEngineVariance = carriers.reduce((sum, row) => sum + Math.abs(row.variance), 0);
  const totalBand = carriers.reduce((sum, row) => sum + (row.ciHigh - row.estimate), 0);

  const journal = [
    ...carriers.map((carrier) => ({
      account: "5210",
      description: `Freight Expense - ${carrier.label}`,
      debit: carrier.estimate,
      credit: 0,
      memo: `April 2026 accrual; ${carrier.shipments} shipments`,
    })),
    {
      account: "2120",
      description: "Accrued Freight Payable",
      debit: 0,
      credit: totalEstimate,
      memo: "Offsetting April 2026 freight accrual",
    },
  ];

  return {
    carriers,
    shipments: pricedShipments,
    exceptions: pricedShipments.filter((shipment) => shipment.issues.length),
    totalEstimate,
    totalActual,
    totalCiLow: totalEstimate - totalBand,
    totalCiHigh: totalEstimate + totalBand,
    totalEngineVariance,
    totalDeniseVariance,
    journal,
  };
}

export function toCsv(rows) {
  if (!rows.length) return "";
  const headers = Object.keys(rows[0]);
  const escape = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
  return [headers.join(","), ...rows.map((row) => headers.map((header) => escape(row[header])).join(","))].join("\n");
}
