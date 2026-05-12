"""
Hungarian (Kuhn-Munkres) Allocation Algorithm
==============================================
Strategy: Build a complete cost matrix of (truck × order) pairs, then solve
the minimum-cost assignment problem using SciPy's implementation of the
Hungarian algorithm (linear_sum_assignment).

Considers ALL assignments simultaneously to find the globally optimal solution
that minimizes total fleet travel distance.

Pros: Provably optimal for the batch — no globally-better 1-to-1 matching exists.
Cons: Requires all orders known upfront; O(n³) complexity limits large-scale use;
      pure distance optimization can deprioritize urgency.
"""

import time
from typing import List

import numpy as np
from scipy.optimize import linear_sum_assignment

from ..models import Truck, Order, Assignment, AlgorithmResult
from .base import haversine

INFEASIBLE = 1e9  # Sentinel for impossible assignments (capacity violation)


def hungarian_allocate(trucks: List[Truck], orders: List[Order]) -> AlgorithmResult:
    start = time.perf_counter()

    n_trucks = len(trucks)
    n_orders = len(orders)

    if n_trucks == 0 or n_orders == 0:
        elapsed = (time.perf_counter() - start) * 1000
        from ..metrics import compute_metrics
        return AlgorithmResult(
            assignments=[],
            unassigned_order_ids=[o.id for o in orders],
            metrics=compute_metrics([], trucks, orders, elapsed),
            execution_time_ms=round(elapsed, 3),
        )

    # Build n_trucks × n_orders cost matrix
    cost_matrix = np.full((n_trucks, n_orders), INFEASIBLE)

    for i, truck in enumerate(trucks):
        for j, order in enumerate(orders):
            # Hard constraint: capacity check
            if truck.capacity_kg >= order.weight_kg:
                dist = haversine(truck.location, order.pickup_location)
                # Soft constraint: small bonus for high-priority orders (lower cost = preferred)
                priority_penalty = {"high": 0.0, "medium": 2.0, "low": 5.0}.get(
                    order.priority, 2.0
                )
                cost_matrix[i][j] = dist + priority_penalty

    # scipy handles rectangular matrices: assigns min(n_trucks, n_orders) pairs
    row_ind, col_ind = linear_sum_assignment(cost_matrix)

    assignments: List[Assignment] = []
    for r, c in zip(row_ind, col_ind):
        if cost_matrix[r][c] >= INFEASIBLE:
            continue  # Skip infeasible assignments
        raw_dist = haversine(trucks[r].location, orders[c].pickup_location)
        cap_pct = round(orders[c].weight_kg / trucks[r].capacity_kg * 100, 1)
        assignments.append(
            Assignment(
                truck_id=trucks[r].id,
                order_id=orders[c].id,
                distance_km=round(raw_dist, 3),
                explanation=(
                    f"Globally optimal batch assignment. "
                    f"Distance: {raw_dist:.1f} km. "
                    f"Load: {orders[c].weight_kg} kg / {trucks[r].capacity_kg} kg "
                    f"({cap_pct}% capacity)."
                ),
                score=round(1000 / (raw_dist + 1), 2),
            )
        )

    assigned_order_ids = {a.order_id for a in assignments}
    unassigned = [o.id for o in orders if o.id not in assigned_order_ids]

    elapsed_ms = (time.perf_counter() - start) * 1000

    from ..metrics import compute_metrics
    metrics = compute_metrics(assignments, trucks, orders, elapsed_ms)

    return AlgorithmResult(
        assignments=assignments,
        unassigned_order_ids=unassigned,
        metrics=metrics,
        execution_time_ms=round(elapsed_ms, 3),
    )
