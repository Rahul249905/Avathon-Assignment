import { useState, useCallback, useEffect, useRef } from "react";
import MapView from "./components/MapView";
import Controls from "./components/Controls";
import MetricsPanel from "./components/MetricsPanel";
import { generateScenario, runAllocation } from "./api";

const DEFAULT_N_TRUCKS = 8;
const DEFAULT_N_ORDERS = 12;
const DEFAULT_SEED = 42;

export default function App() {
  const [trucks, setTrucks] = useState([]);
  const [orders, setOrders] = useState([]);
  const [results, setResults] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [nTrucks, setNTrucks] = useState(DEFAULT_N_TRUCKS);
  const [nOrders, setNOrders] = useState(DEFAULT_N_ORDERS);
  const [seed, setSeed] = useState(DEFAULT_SEED);
  const [error, setError] = useState(null);
  const [activeAlgos, setActiveAlgos] = useState({
    greedy: true,
    hungarian: true,
    regret: true,
  });
  const didMount = useRef(false);

  const runGenAndAllocate = useCallback(async (nt, no, s) => {
    setIsLoading(true);
    setError(null);
    try {
      const scenario = await generateScenario({ n_trucks: nt, n_orders: no, seed: s });
      setTrucks(scenario.trucks);
      setOrders(scenario.orders);
      const alloc = await runAllocation({ trucks: scenario.trucks, orders: scenario.orders });
      setResults(alloc);
    } catch (e) {
      setError("Cannot reach backend. Make sure the API is running on port 8000.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Auto-run on mount
  useEffect(() => {
    if (!didMount.current) {
      didMount.current = true;
      runGenAndAllocate(DEFAULT_N_TRUCKS, DEFAULT_N_ORDERS, DEFAULT_SEED);
    }
  }, [runGenAndAllocate]);

  const handleRandomize = useCallback(() => {
    const newSeed = Math.floor(Math.random() * 99999);
    setSeed(newSeed);
    runGenAndAllocate(nTrucks, nOrders, newSeed);
  }, [nTrucks, nOrders, runGenAndAllocate]);

  const handleRegenerate = useCallback(() => {
    runGenAndAllocate(nTrucks, nOrders, seed);
  }, [nTrucks, nOrders, seed, runGenAndAllocate]);

  const handleRunAlgorithms = useCallback(async () => {
    if (!trucks.length) return;
    setIsLoading(true);
    setError(null);
    try {
      const alloc = await runAllocation({ trucks, orders });
      setResults(alloc);
    } catch (e) {
      setError("Algorithm run failed. Is the backend running?");
    } finally {
      setIsLoading(false);
    }
  }, [trucks, orders]);

  const toggleAlgo = (name) =>
    setActiveAlgos((prev) => ({ ...prev, [name]: !prev[name] }));

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-left">
          <span className="header-emblem">◈</span>
          <div className="header-text">
            <h1 className="header-title">FLEET ALLOCATOR</h1>
            <p className="header-sub">
              Resource Allocation Engine — Chicago Metro Area
            </p>
          </div>
        </div>
        <div className="header-right">
          {trucks.length > 0 && (
            <span className="scenario-pill">
              {trucks.length} trucks · {orders.length} orders · seed&nbsp;
              <span className="seed-num">#{seed}</span>
            </span>
          )}
          {isLoading && <span className="loading-dot" />}
        </div>
      </header>

      <div className="app-body">
        <aside className="sidebar">
          <Controls
            nTrucks={nTrucks}
            nOrders={nOrders}
            onNTrucksChange={setNTrucks}
            onNOrdersChange={setNOrders}
            onRandomize={handleRandomize}
            onRegenerate={handleRegenerate}
            onRunAlgorithms={handleRunAlgorithms}
            isLoading={isLoading}
            hasData={trucks.length > 0}
            activeAlgos={activeAlgos}
            onToggleAlgo={toggleAlgo}
          />
        </aside>

        <main className="main-content">
          {error && <div className="error-bar">{error}</div>}
          <div className="map-wrap">
            <MapView
              trucks={trucks}
              orders={orders}
              results={results}
              activeAlgos={activeAlgos}
            />
            {isLoading && (
              <div className="map-overlay">
                <div className="spinner" />
                <span>Processing…</span>
              </div>
            )}
          </div>
          <div className="metrics-wrap">
            <MetricsPanel results={results} isLoading={isLoading} />
          </div>
        </main>
      </div>
    </div>
  );
}
