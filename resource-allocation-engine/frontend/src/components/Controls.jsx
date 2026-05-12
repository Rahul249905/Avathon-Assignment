import { Shuffle, RefreshCw, Play, Truck, Package, Layers } from "lucide-react";

const ALGO_CONFIG = {
  greedy:   { label: "Greedy",    color: "#60a5fa", dash: "solid" },
  hungarian:{ label: "Hungarian", color: "#fbbf24", dash: "━━" },
  regret:   { label: "Regret",    color: "#34d399", dash: "· ·" },
};

export default function Controls({
  nTrucks, nOrders,
  onNTrucksChange, onNOrdersChange,
  onRandomize, onRegenerate, onRunAlgorithms,
  isLoading, hasData,
  activeAlgos, onToggleAlgo,
}) {
  return (
    <div className="controls">

      {/* ── Scenario ── */}
      <section className="ctrl-section">
        <h3 className="ctrl-heading">SCENARIO</h3>

        <div className="slider-row">
          <label className="slider-label">
            <Truck size={12} />
            <span>Trucks</span>
          </label>
          <span className="slider-val">{nTrucks}</span>
        </div>
        <input
          type="range" min={3} max={15} value={nTrucks}
          onChange={(e) => onNTrucksChange(Number(e.target.value))}
          className="slider"
        />

        <div className="slider-row">
          <label className="slider-label">
            <Package size={12} />
            <span>Orders</span>
          </label>
          <span className="slider-val">{nOrders}</span>
        </div>
        <input
          type="range" min={4} max={20} value={nOrders}
          onChange={(e) => onNOrdersChange(Number(e.target.value))}
          className="slider"
        />

        <div className="btn-row">
          <button className="btn btn-ghost" onClick={onRandomize} disabled={isLoading}>
            <Shuffle size={13} /> Randomize
          </button>
          <button className="btn btn-ghost" onClick={onRegenerate} disabled={isLoading}>
            <RefreshCw size={13} className={isLoading ? "spin" : ""} /> Regen
          </button>
        </div>
      </section>

      {/* ── Map Layers ── */}
      <section className="ctrl-section">
        <h3 className="ctrl-heading">
          <Layers size={11} style={{ marginRight: 5 }} />
          MAP LAYERS
        </h3>
        {Object.entries(ALGO_CONFIG).map(([key, cfg]) => (
          <button
            key={key}
            className={`algo-toggle ${activeAlgos[key] ? "on" : "off"}`}
            style={{ "--ac": cfg.color }}
            onClick={() => onToggleAlgo(key)}
          >
            <span className="algo-swatch" />
            <span className="algo-lbl">{cfg.label}</span>
            <span className="algo-check">{activeAlgos[key] ? "●" : "○"}</span>
          </button>
        ))}
      </section>

      {/* ── Legend ── */}
      <section className="ctrl-section">
        <h3 className="ctrl-heading">LEGEND</h3>
        <div className="legend-grid">
          <div className="leg-item">
            <span className="leg-dot" style={{ background: "#60a5fa", border: "2px solid #60a5fa" }} />
            <span>Truck</span>
          </div>
          <div className="leg-item">
            <span className="leg-dot" style={{ background: "#f87171" }} />
            <span>High priority</span>
          </div>
          <div className="leg-item">
            <span className="leg-dot" style={{ background: "#fb923c" }} />
            <span>Medium priority</span>
          </div>
          <div className="leg-item">
            <span className="leg-dot" style={{ background: "#a3e635" }} />
            <span>Low priority</span>
          </div>
        </div>
      </section>

      {/* ── Run ── */}
      <div className="run-block">
        <button
          className="btn btn-primary"
          onClick={onRunAlgorithms}
          disabled={isLoading || !hasData}
        >
          <Play size={14} />
          {isLoading ? "Running…" : "Run All Algorithms"}
        </button>
      </div>
    </div>
  );
}
