# Fleet Allocator — Resource Allocation Engine

A logistics optimization system that benchmarks three allocation algorithms for assigning delivery trucks to orders across Chicago's metro area.

Built as a technical assessment submission: React frontend + FastAPI backend, interactive map visualization, real-time algorithm comparison.

---

## Algorithms

| Algorithm | Strategy | Complexity |
|---|---|---|
| **Greedy** | Sort orders by priority + deadline; assign nearest feasible truck in sequence | O(n·m) |
| **Hungarian** | Build full cost matrix; solve globally via Kuhn-Munkres (`scipy.optimize.linear_sum_assignment`) | O(n³) |
| **Regret-Based** | Compute per-order "regret" (cost gap between best/2nd-best truck); assign highest-regret order first | O(n²·m) |

See `ANALYSIS.md` for a detailed comparison of when each algorithm wins and why.

---

## Project Structure

```
resource-allocation-engine/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + CORS + two endpoints
│   │   ├── models.py            # Pydantic models: Truck, Order, Assignment, etc.
│   │   ├── generator.py         # Random scenario generator (Chicago bbox, seeded)
│   │   ├── metrics.py           # compute_metrics() shared by all algorithms
│   │   └── algorithms/
│   │       ├── base.py          # Haversine, time_to_minutes, priority_weight
│   │       ├── greedy.py
│   │       ├── hungarian.py
│   │       └── regret_based.py
│   ├── tests/
│   │   └── test_algorithms.py   # 30 tests (capacity, correctness, edge cases)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # State management, auto-run on load
│   │   ├── api.js               # axios: generateScenario(), runAllocation()
│   │   ├── index.css            # Industrial dark design system
│   │   └── components/
│   │       ├── MapView.jsx      # react-leaflet map, markers, assignment lines
│   │       ├── Controls.jsx     # Sliders, Randomize/Regen/Run buttons
│   │       └── MetricsPanel.jsx # 3 algo cards, ★ best-in-category badges
│   ├── index.html
│   └── package.json
├── README.md
└── ANALYSIS.md
```

---

## Prerequisites

- Python 3.10+
- Node.js 18+

---

## Setup

### 1. Backend

```bash
cd backend

# Create and activate virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the API server
uvicorn app.main:app --reload --port 8000
```

Backend runs at **http://localhost:8000**
Interactive API docs at **http://localhost:8000/docs**

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at **http://localhost:5173**

Start the backend first — the frontend calls it on load to auto-generate a scenario.

### 3. Tests

```bash
cd backend
pytest tests/ -v
```

All 30 tests should pass.

---

## API Reference

### `POST /api/scenario/generate`

Generate a random delivery fleet scenario.

**Request body:**
```json
{
  "n_trucks": 8,
  "n_orders": 12,
  "seed": 42
}
```

**Response:** `{ trucks: [...], orders: [...] }`

Each truck has: `id`, `name`, `location` (lat/lng), `capacity_kg`, `available_from`, `available_until`

Each order has: `id`, `description`, `pickup_location`, `delivery_location`, `weight_kg`, `priority` (high/medium/low), `time_window_start/end`

---

### `POST /api/allocate`

Run all three algorithms on a given scenario.

**Request body:**
```json
{
  "trucks": [...],
  "orders": [...]
}
```

**Response:**
```json
{
  "greedy": {
    "assignments": [
      {
        "truck_id": "truck_01",
        "order_id": "order_03",
        "distance_km": 4.21,
        "explanation": "Nearest available truck (4.2 km). Load: 200 kg / 1000 kg (20%). Priority: high.",
        "score": 712.5
      }
    ],
    "unassigned_order_ids": ["order_09", "order_11"],
    "metrics": {
      "total_orders": 12,
      "assigned_orders": 8,
      "unassigned_orders": 4,
      "fulfillment_rate_pct": 66.7,
      "total_distance_km": 42.15,
      "avg_distance_km": 5.27,
      "trucks_utilized": 8,
      "truck_utilization_pct": 18.3,
      "execution_time_ms": 0.421
    },
    "execution_time_ms": 0.421
  },
  "hungarian": { ... },
  "regret": { ... }
}
```

---

## Map Guide

The map shows Chicago's metro area using CartoDB dark tiles (free, no API key required).

| Symbol | Meaning |
|---|---|
| Blue circle | Truck (brighter = assigned) |
| Red dot | High-priority order pickup |
| Orange dot | Medium-priority order pickup |
| Green dot | Low-priority order pickup |
| Blue solid line | Greedy assignment |
| Amber solid line | Hungarian assignment |
| Green dashed line | Regret-based assignment |

Hover any marker or line for detailed tooltip. Toggle algorithm layers with the sidebar checkboxes.

---

## No External APIs

This project runs entirely locally:
- Map tiles: CartoDB basemaps (`basemaps.cartocdn.com`) — free, no API key, no account
- All algorithms: pure Python/scipy, no ML APIs
- No database, no auth, no paid services
