const ALGO_META = {
  greedy: {
    label: "GREEDY",
    color: "#60a5fa",
    tagline: "Sort by urgency · assign nearest truck",
  },
  hungarian: {
    label: "HUNGARIAN",
    color: "#fbbf24",
    tagline: "Kuhn-Munkres · global batch optimum",
  },
  regret: {
    label: "REGRET",
    color: "#34d399",
    tagline: "Max-regret first · protects constrained orders",
  },
};

// Which algorithm has the best value for a given metric key?
function bestAlgo(results, key) {
  if (!results) return null;
  const higherBetter = new Set(["fulfillment_rate_pct", "assigned_orders", "trucks_utilized"]);
  const entries = Object.entries(results).map(([k, r]) => [k, r.metrics[key]]);
  if (higherBetter.has(key)) {
    return entries.reduce((a, b) => (a[1] >= b[1] ? a : b))[0];
  }
  return entries.reduce((a, b) => (a[1] <= b[1] ? a : b))[0];
}

function Metric({ label, value, unit = "", best }) {
  return (
    <div className={`metric-row ${best ? "metric-best" : ""}`}>
      <span className="metric-lbl">{label}</span>
      <span className="metric-val">
        {value}
        {unit}
        {best && <span className="star">★</span>}
      </span>
    </div>
  );
}

function AlgoCard({ algo, result, results }) {
  const meta = ALGO_META[algo];
  const m = result.metrics;

  return (
    <div className="algo-card" style={{ "--ac": meta.color }}>
      <div className="card-top">
        <div className="card-name">
          <span className="card-bar" />
          <span className="card-label">{meta.label}</span>
        </div>
        <div className="card-rate">
          <span className="rate-num">{m.fulfillment_rate_pct}</span>
          <span className="rate-pct">%</span>
        </div>
      </div>

      <p className="card-tagline">{meta.tagline}</p>

      <div className="metrics-stack">
        <Metric
          label="Assigned"
          value={`${m.assigned_orders} / ${m.total_orders}`}
          best={bestAlgo(results, "assigned_orders") === algo}
        />
        <Metric
          label="Unassigned"
          value={m.unassigned_orders}
          best={bestAlgo(results, "unassigned_orders") === algo}
        />
        <Metric
          label="Total distance"
          value={m.total_distance_km}
          unit=" km"
          best={bestAlgo(results, "total_distance_km") === algo}
        />
        <Metric
          label="Avg per trip"
          value={m.avg_distance_km}
          unit=" km"
          best={bestAlgo(results, "avg_distance_km") === algo}
        />
        <Metric
          label="Trucks used"
          value={`${m.trucks_utilized} / ${m.total_trucks}`}
          best={bestAlgo(results, "trucks_utilized") === algo}
        />
        <Metric
          label="Run time"
          value={m.execution_time_ms}
          unit=" ms"
          best={bestAlgo(results, "execution_time_ms") === algo}
        />
      </div>

      {result.unassigned_order_ids.length > 0 && (
        <div className="unassigned-row">
          <span className="unassigned-tag">Skipped:</span>
          {result.unassigned_order_ids.map((id) => (
            <span key={id} className="skip-badge">{id}</span>
          ))}
        </div>
      )}
    </div>
  );
}

export default function MetricsPanel({ results, isLoading }) {
  if (isLoading && !results) {
    return (
      <div className="metrics-panel">
        <div className="metrics-state">
          <div className="spinner-sm" />
          <span>Running algorithms…</span>
        </div>
      </div>
    );
  }

  if (!results) {
    return (
      <div className="metrics-panel">
        <div className="metrics-state muted">
          ↑ Generate a scenario then click <strong>Run All Algorithms</strong>
        </div>
      </div>
    );
  }

  return (
    <div className="metrics-panel">
      <div className="metrics-header">
        <span className="metrics-title">ALGORITHM COMPARISON</span>
        <span className="metrics-hint">★ best in category</span>
      </div>
      <div className="metrics-grid">
        {Object.entries(results).map(([algo, result]) => (
          <AlgoCard key={algo} algo={algo} result={result} results={results} />
        ))}
      </div>
    </div>
  );
}
