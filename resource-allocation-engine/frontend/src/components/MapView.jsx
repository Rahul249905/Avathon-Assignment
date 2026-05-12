import { useMemo } from "react";
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Polyline,
  Tooltip,
} from "react-leaflet";
import L from "leaflet";

// Fix default marker icons broken by Vite bundling
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({ iconUrl: "", shadowUrl: "" });

const ALGO_COLORS = {
  greedy:   { stroke: "#60a5fa", dash: "8 4",  weight: 2.5 },
  hungarian:{ stroke: "#fbbf24", dash: null,   weight: 2.5 },
  regret:   { stroke: "#34d399", dash: "3 5",  weight: 2.5 },
};

const PRIORITY_FILL = {
  high:   "#f87171",
  medium: "#fb923c",
  low:    "#a3e635",
};

const CHICAGO_CENTER = [41.875, -87.735];

// Custom Leaflet divIcon for trucks
function truckDivIcon(isAssigned) {
  const col = isAssigned ? "#93c5fd" : "#60a5fa";
  const glow = isAssigned ? `box-shadow:0 0 10px ${col}80;` : "";
  return L.divIcon({
    html: `
      <div style="
        width:30px;height:30px;border-radius:50%;
        border:2px solid ${col};
        background:${col}22;
        display:flex;align-items:center;justify-content:center;
        color:${col};${glow}
      ">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <rect x="1" y="3" width="15" height="13"/>
          <polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/>
          <circle cx="5.5" cy="18.5" r="2.5"/>
          <circle cx="18.5" cy="18.5" r="2.5"/>
        </svg>
      </div>`,
    className: "",
    iconSize: [30, 30],
    iconAnchor: [15, 15],
  });
}

export default function MapView({ trucks, orders, results, activeAlgos }) {
  // Build truck/order lookup maps
  const truckMap = useMemo(
    () => Object.fromEntries(trucks.map((t) => [t.id, t])),
    [trucks]
  );
  const orderMap = useMemo(
    () => Object.fromEntries(orders.map((o) => [o.id, o])),
    [orders]
  );

  // Which trucks/orders appear in any algorithm result
  const assignedTruckIds = useMemo(() => {
    const s = new Set();
    if (results)
      Object.values(results).forEach((r) => r.assignments.forEach((a) => s.add(a.truck_id)));
    return s;
  }, [results]);

  // Build polylines per algorithm
  const algoLines = useMemo(() => {
    if (!results) return {};
    const out = {};
    Object.entries(results).forEach(([algo, result]) => {
      if (!activeAlgos[algo]) return;
      out[algo] = result.assignments
        .map((a) => {
          const truck = truckMap[a.truck_id];
          const order = orderMap[a.order_id];
          if (!truck || !order) return null;
          return {
            from: [truck.location.lat, truck.location.lng],
            to: [order.pickup_location.lat, order.pickup_location.lng],
            explanation: a.explanation,
            distKm: a.distance_km,
            truckName: truck.name,
            orderDesc: order.description,
            orderId: order.id,
          };
        })
        .filter(Boolean);
    });
    return out;
  }, [results, activeAlgos, truckMap, orderMap]);

  return (
    <MapContainer
      center={CHICAGO_CENTER}
      zoom={12}
      style={{ height: "100%", width: "100%", background: "#070b12" }}
      zoomControl={true}
    >
      <TileLayer
        url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        attribution='© <a href="https://carto.com/">CARTO</a> · © <a href="https://www.openstreetmap.org/copyright">OSM</a>'
        subdomains="abcd"
        maxZoom={19}
      />

      {/* ── Trucks ── */}
      {trucks.map((truck) => (
        <CircleMarker
          key={truck.id}
          center={[truck.location.lat, truck.location.lng]}
          radius={12}
          pathOptions={{
            color: "#60a5fa",
            fillColor: assignedTruckIds.has(truck.id) ? "#60a5fa" : "#60a5fa22",
            fillOpacity: assignedTruckIds.has(truck.id) ? 0.35 : 0.15,
            weight: 2,
          }}
        >
          <Tooltip direction="top" offset={[0, -10]} opacity={1}>
            <div className="tt">
              <strong>{truck.name}</strong>
              <div>Cap: {truck.capacity_kg} kg</div>
              <div>{assignedTruckIds.has(truck.id) ? "✓ Assigned" : "◦ Available"}</div>
            </div>
          </Tooltip>
        </CircleMarker>
      ))}

      {/* Truck label dots */}
      {trucks.map((truck) => (
        <CircleMarker
          key={`lbl-${truck.id}`}
          center={[truck.location.lat, truck.location.lng]}
          radius={3}
          pathOptions={{ color: "#60a5fa", fillColor: "#60a5fa", fillOpacity: 1, weight: 0 }}
        />
      ))}

      {/* ── Orders ── */}
      {orders.map((order) => (
        <CircleMarker
          key={order.id}
          center={[order.pickup_location.lat, order.pickup_location.lng]}
          radius={6}
          pathOptions={{
            color: PRIORITY_FILL[order.priority],
            fillColor: PRIORITY_FILL[order.priority],
            fillOpacity: 0.85,
            weight: 1.5,
          }}
        >
          <Tooltip direction="top" offset={[0, -8]} opacity={1}>
            <div className="tt">
              <strong>{order.description}</strong>
              <div>{order.weight_kg} kg · {order.priority} priority</div>
              <div>{order.time_window_start}–{order.time_window_end}</div>
            </div>
          </Tooltip>
        </CircleMarker>
      ))}

      {/* ── Assignment lines ── */}
      {Object.entries(algoLines).map(([algo, lines]) => {
        const cfg = ALGO_COLORS[algo];
        return lines.map((line, i) => (
          <Polyline
            key={`${algo}-${i}`}
            positions={[line.from, line.to]}
            pathOptions={{
              color: cfg.stroke,
              weight: cfg.weight,
              opacity: 0.72,
              dashArray: cfg.dash || undefined,
            }}
          >
            <Tooltip sticky opacity={1}>
              <div className="tt">
                <strong style={{ color: cfg.stroke }}>
                  {algo.charAt(0).toUpperCase() + algo.slice(1)}
                </strong>
                <div>{line.truckName} → {line.orderDesc}</div>
                <div>{line.distKm.toFixed(1)} km</div>
                <div className="tt-explain">{line.explanation}</div>
              </div>
            </Tooltip>
          </Polyline>
        ));
      })}
    </MapContainer>
  );
}
