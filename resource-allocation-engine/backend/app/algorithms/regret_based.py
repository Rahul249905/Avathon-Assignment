"""
Regret-Based Greedy Allocation Algorithm
=========================================
Strategy: On each iteration, compute the "regret" for every unassigned order —
defined as the cost difference between its best and second-best available truck.

An order with HIGH regret has much to lose from a bad assignment: its best truck
is significantly closer/cheaper than any alternative. We assign the highest-regret
order first, to its best truck, then repeat.

This is inspired by Vogel's Approximation Method in transportation optimization.

Priority multiplier: High-priority orders get their regret amplified, so they
compete aggressively even when the raw cost gap is small.

Pros: Smarter than plain greedy — protects "critical" assignments (constrained orders,
      limited truck options). Often beats greedy on fulfillment when truck capacities vary.
Cons: More expensive than greedy (O(n²·m) per scenario); still sequential, so not
      globally optimal like Hungarian.
"""

import time
from typing import List, Optional, Tuple

from ..models import Truck, Order, Assignment, AlgorithmResult
from .base import haversine, priority_weight


def regret_allocate(trucks: List[Truck], orders: List[Order]) -> AlgorithmResult:
    start = time.perf_counter()

    # Work with IDs to avoid mutation
    available_truck_ids: set = {t.id for t in trucks}
    remaining_order_ids: list = [o.id for o in orders]

    truck_map = {t.id: t for t in trucks}
    order_map = {o.id: o for o in orders}

    assignments: List[Assignment] = []

    while remaining_order_ids and available_truck_ids:
        order_regrets: List[Tuple[float, float, str, str, float]] = []
        # tuple: (adjusted_regret, raw_regret, order_id, best_truck_id, best_dist)

        for oid in remaining_order_ids:
            order = order_map[oid]
            feasible: List[Tuple[float, str]] = []  # (dist, truck_id)

            for tid in available_truck_ids:
                truck = truck_map[tid]
                if truck.capacity_kg >= order.weight_kg:
                    dist = haversine(truck.location, order.pickup_location)
                    feasible.append((dist, tid))

            if not feasible:
                continue  # No truck can serve this order

            feasible.sort(key=lambda x: x[0])
            best_dist, best_tid = feasible[0]

            if len(feasible) == 1:
                # Only one option — maximum urgency (large sentinel regret)
                raw_regret = 500.0
            else:
                raw_regret = feasible[1][0] - best_dist

            # Amplify regret by priority so high-priority orders compete harder
            adjusted_regret = raw_regret * priority_weight(order.priority)
            order_regrets.append((adjusted_regret, raw_regret, oid, best_tid, best_dist))

        if not order_regrets:
            break  # No feasible assignments remaining

        # Assign the order with the highest adjusted regret
        order_regrets.sort(key=lambda x: -x[0])
        adj_r, raw_r, chosen_oid, chosen_tid, dist = order_regrets[0]

        order = order_map[chosen_oid]
        truck = truck_map[chosen_tid]
        cap_pct = round(order.weight_kg / truck.capacity_kg * 100, 1)

        regret_label = "single option" if raw_r >= 499 else f"{raw_r:.1f} km cost gap vs. 2nd-best"

        assignments.append(
            Assignment(
                truck_id=chosen_tid,
                order_id=chosen_oid,
                distance_km=round(dist, 3),
                explanation=(
                    f"Regret: {regret_label}. "
                    f"Best truck {dist:.1f} km away. "
                    f"Load: {order.weight_kg} kg / {truck.capacity_kg} kg ({cap_pct}%). "
                    f"Priority multiplier: {priority_weight(order.priority):.0f}×."
                ),
                score=round(priority_weight(order.priority) * 1000 / (dist + 1), 2),
            )
        )

        available_truck_ids.discard(chosen_tid)
        remaining_order_ids.remove(chosen_oid)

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
