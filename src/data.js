const carrierAliases = {
  peak: ["Peak Logistics", "Peak Logisitics", "PEAK", "Peak Logistics LLC"],
  heartland: ["Heartland Freight", "Heartland Frt", "HEARTLAND", "Heartland Freight Co."],
  coastal: ["Coastal Express", "Coastal Xpress", "COASTAL", "Coastal Express Inc."],
};

const peakStates = ["CO", "UT", "WY", "MT", "ID"];
const heartlandStates = ["IL", "MN", "WI", "IA", "MO", "KS", "NE"];
const coastalStates = ["CA", "OR", "WA"];

const cityByState = {
  CO: ["Denver", "Boulder", "Colorado Springs", "Fort Collins"],
  UT: ["Salt Lake City", "Provo", "Ogden"],
  WY: ["Cheyenne", "Casper", "Laramie"],
  MT: ["Billings", "Bozeman", "Missoula"],
  ID: ["Boise", "Idaho Falls", "Twin Falls"],
  IL: ["Chicago", "Peoria", "Springfield"],
  MN: ["Minneapolis", "Duluth", "Rochester"],
  WI: ["Milwaukee", "Madison", "Green Bay"],
  IA: ["Des Moines", "Cedar Rapids", "Davenport"],
  MO: ["Kansas City", "St. Louis", "Columbia"],
  KS: ["Wichita", "Topeka", "Overland Park"],
  NE: ["Omaha", "Lincoln", "Grand Island"],
  CA: ["Los Angeles", "San Diego", "Sacramento", "San Jose", "Oakland"],
  OR: ["Portland", "Eugene", "Bend"],
  WA: ["Seattle", "Tacoma", "Spokane"],
};

const distanceByState = {
  CO: 65,
  UT: 520,
  WY: 145,
  MT: 545,
  ID: 835,
  IL: 1005,
  MN: 915,
  WI: 1040,
  IA: 675,
  MO: 610,
  KS: 520,
  NE: 485,
  CA: 1030,
  OR: 1245,
  WA: 1335,
};

const heartlandZones = {
  IL: "Z4",
  MN: "Z4",
  WI: "Z4",
  IA: "Z3",
  MO: "Z2",
  KS: "Z1",
  NE: "Z1",
};

const handlingPatterns = [
  "",
  "",
  "",
  "liftgate",
  "inside delivery",
  "appointment",
  "lift gate; appointment",
  "detention",
  "redelivery",
  "oversized",
];

function seededRandom(seed) {
  let value = seed % 2147483647;
  return () => {
    value = (value * 16807) % 2147483647;
    return (value - 1) / 2147483646;
  };
}

function pick(items, rand) {
  return items[Math.floor(rand() * items.length)];
}

function buildShipment(carrier, index, rand) {
  const statePool = carrier === "peak" ? peakStates : carrier === "heartland" ? heartlandStates : coastalStates;
  const destState = pick(statePool, rand);
  const destination = pick(cityByState[destState], rand);
  const baseWeight = carrier === "heartland" ? 850 : carrier === "coastal" ? 640 : 1180;
  const weightNoise = Math.round((rand() - 0.35) * 900);
  const weight = Math.max(180, baseWeight + weightNoise + (index % 9 === 0 ? 1250 : 0));
  const units = Math.max(12, Math.round(weight / (carrier === "coastal" ? 18 : 22)));
  const miles = Math.round(distanceByState[destState] * (0.92 + rand() * 0.2));
  const residential = carrier === "coastal" && rand() > 0.62;
  const serviceNames = ["Standard", "LTL", "Economy", "Freight Saver", "Palletized"];

  return {
    id: `APR-${String(index + 1).padStart(4, "0")}`,
    shipDate: `2026-04-${String((index % 22) + 1).padStart(2, "0")}`,
    origin: "Denver, CO",
    destination: `${destination}, ${destState}`,
    destState,
    carrierName: pick(carrierAliases[carrier], rand),
    carrierHint: carrier,
    serviceLevel: pick(serviceNames, rand),
    weightLbs: index % 37 === 0 ? null : weight,
    units,
    miles: carrier === "peak" && index % 41 === 0 ? null : miles,
    zone: carrier === "heartland" && index % 29 === 0 ? "" : heartlandZones[destState] || "",
    destinationRegion: carrier === "coastal" && index % 31 === 0 ? "" : "",
    residential,
    specialHandling: pick(handlingPatterns, rand),
  };
}

function buildShipments() {
  const rand = seededRandom(4262026);
  const pattern = [
    ...Array(54).fill("peak"),
    ...Array(55).fill("heartland"),
    ...Array(51).fill("coastal"),
  ];

  return pattern.map((carrier, index) => buildShipment(carrier, index, rand));
}

export const shipments = buildShipments();

export const rateCards = {
  peak: {
    carrierLabel: "Peak Logistics",
    fuelSurchargePct: 0.14,
    weightTiers: [
      { id: "under_500", label: "Under 500 lbs", min: 0, max: 499.99, ratePerMile: 1.88 },
      { id: "500_2000", label: "500-2,000 lbs", min: 500, max: 2000, ratePerMile: 1.58 },
      { id: "over_2000", label: "Over 2,000 lbs", min: 2000.01, max: Infinity, ratePerMile: 1.34 },
    ],
  },
  heartland: {
    carrierLabel: "Heartland Freight",
    quarterlyResetMonth: "2026-04",
    zoneRates: { Z1: 285, Z2: 315, Z3: 352, Z4: 388 },
    discountTiers: [
      { thresholdLbs: 0, discountPct: 0 },
      { thresholdLbs: 20000, discountPct: 0.03 },
      { thresholdLbs: 50000, discountPct: 0.05 },
    ],
  },
  coastal: {
    carrierLabel: "Coastal Express",
    residentialSurcharge: 8.75,
    regionRates: {
      NORCAL: 0.41,
      SOCAL: 0.38,
      PNW: 0.45,
    },
  },
};

export const accessorialFees = {
  liftgate: 75,
  "lift gate": 75,
  "inside delivery": 95,
  appointment: 55,
  redelivery: 85,
  detention: 65,
  hazmat: 150,
  oversized: 90,
};

export const historicalAccuracy = {
  peak: { residualPct: 0.072, residualDollars: 3600 },
  heartland: { residualPct: 0.058, residualDollars: 2100 },
  coastal: { residualPct: 0.081, residualDollars: 2500 },
};

export const deniseBaselineApril = {
  peak: 42900,
  heartland: 25200,
  coastal: 20350,
};

export const actualInvoiceModel = {
  peak: { driftPct: 0.021, adjustment: 760 },
  heartland: { driftPct: -0.012, adjustment: 980 },
  coastal: { driftPct: 0.027, adjustment: 420 },
};
