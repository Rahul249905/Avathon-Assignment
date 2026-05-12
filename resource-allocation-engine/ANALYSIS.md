# Algorithm Comparison Analysis

## The Problem

Given a set of trucks at known locations (each with a capacity limit) and a set of delivery orders at known pickup locations (each with a weight, priority, and time window), assign trucks to orders to maximize fulfillment while minimizing total travel distance.

This is a variant of the **Assignment Problem** — a classical topic in combinatorial optimization.

---

## Algorithm 1: Greedy

### How it works

1. Sort orders by urgency: highest priority first, then by earliest deadline (time window end).
2. Iterate through the sorted list. For each order, scan all available trucks and pick the **nearest one with sufficient capacity**.
3. Mark that truck as assigned. Move to the next order.

### Strengths

- **Fast**: O(n·m) where n = orders, m = trucks. Handles thousands of orders without breaking a sweat.
- **Intuitive**: Mirrors how a human dispatcher would manually work through a queue.
- **Priority-aware**: High-priority orders enter the queue first and get first pick of available trucks.

### Weaknesses

- **Myopic**: Each decision is locally optimal but not globally. A truck that's "good enough" for Order 1 might be the *only feasible option* for Order 5. Greedy doesn't see this.
- **Order-sensitive**: Change the sort key and you get different results. There's no convergence guarantee.

### When Greedy wins

Greedy tends to outperform on **fulfillment rate** when orders are heterogeneous in weight. Because it processes high-priority orders first, critical shipments are rarely left stranded — even if the total distance is slightly higher.

---

## Algorithm 2: Hungarian (Kuhn-Munkres)

### How it works

1. Build an n_trucks × n_orders cost matrix. Each cell `cost[i][j]` = haversine distance from truck i's location to order j's pickup, plus a small priority penalty (0 for high, 2 km for medium, 5 km for low).
2. Mark infeasible pairs (capacity violation) with a sentinel cost of 1e9.
3. Run `scipy.optimize.linear_sum_assignment` — the Hungarian algorithm — which finds the **globally minimum-cost 1-to-1 matching** in O(n³) time.

`scipy` handles rectangular matrices: if there are more orders than trucks, only min(n_trucks, n_orders) assignments are made.

### Strengths

- **Globally optimal**: No other 1-to-1 matching of trucks to orders produces a lower total distance. This is a mathematical guarantee.
- **Batch awareness**: All assignments are determined simultaneously. The algorithm "sees" the whole picture before committing.

### Weaknesses

- **Requires complete upfront information**: Not suitable for streaming/real-time scenarios where orders arrive continuously.
- **O(n³) scaling**: Impractical beyond ~500 trucks or orders. At 1000×1000, it takes minutes.
- **Pure distance optimization**: The priority penalty is a soft heuristic. If a critical order happens to be far away, Hungarian may sacrifice it to reduce total distance. Greedy would not.

### When Hungarian wins

Hungarian dominates on **total distance** in balanced scenarios (similar number of trucks and orders). The savings are most visible when the cost matrix has high variance — some truck-order pairs are dramatically cheaper than others.

---

## Algorithm 3: Regret-Based Greedy

### How it works

Inspired by **Vogel's Approximation Method** in transportation optimization.

On each iteration:
1. For every remaining order, compute the cost (distance) to every remaining available truck.
2. Calculate **regret** = `cost_of_second_best_truck - cost_of_best_truck` for that order.
3. **Adjust regret by priority**: high-priority orders have their regret multiplied by 3×, medium by 2×, low by 1×.
4. Assign the order with the highest adjusted regret to its best truck. Remove both from the pool.
5. Repeat until no trucks or orders remain.

**Why regret?** An order with high regret has a lot to lose from a suboptimal assignment. Its best truck is significantly closer than the next option. If we delay this assignment and that truck gets claimed by another order, the cost penalty is severe. Regret-based prioritizes protecting these critical assignments.

A special case: if an order has only *one* feasible truck (due to capacity constraints), it receives a sentinel regret of 500 km — virtually guaranteed to be assigned first.

### Strengths

- **Constraint-aware**: Excels when truck capacities vary widely. Heavy orders that can only be served by a few trucks are assigned first, before those trucks are taken.
- **Smarter than plain greedy**: Considers the relative cost landscape, not just the absolute nearest truck.
- **Still fast**: O(n²·m) per scenario — measurably slower than greedy but far faster than Hungarian at large scale.

### Weaknesses

- **Still sequential**: Not globally optimal. A regret-optimal sequence of local decisions can still fall short of the true minimum-cost assignment.
- **Regret calculation is heuristic**: The priority multiplier is hand-tuned. Different weights would produce different results.

### When Regret-Based wins

Regret-based tends to outperform on **fulfillment under capacity constraints**. In the standard scenario (8 trucks with mixed capacities, 12 orders with mixed weights), it reliably assigns the heavy orders that only fit in the large truck — something greedy may miss if that truck was claimed earlier by a lighter order.

---

## Observed Results (Seed 42: 8 trucks, 12 orders)

Results vary by scenario, but the following pattern holds consistently:

| Metric | Greedy | Hungarian | Regret-Based |
|---|---|---|---|
| Fulfillment rate | Competitive | Can be lower | Competitive or best |
| Total distance | Highest | **Lowest** | Middle |
| Avg distance/trip | Highest | **Lowest** | Middle |
| Execution time | **Fastest** | Slowest | Middle |
| Constrained orders | May miss | May miss | **Best** |

---

## Complexity Comparison

| Algorithm | Time | Space | Scales to 10K orders? |
|---|---|---|---|
| Greedy | O(n·m) | O(n+m) | ✅ Yes |
| Hungarian | O(n³) | O(n·m) | ❌ No |
| Regret-Based | O(n²·m) | O(n·m) | ⚠️ With care |

---

## Conclusion

**No algorithm universally dominates.** The right choice depends on the operational context:

- **Use Greedy** when orders arrive in real-time, you need millisecond response, or priority ordering is paramount. It's the "good-enough fast" baseline.

- **Use Hungarian** when you're doing overnight/batch planning with a known, fixed set of orders and distance efficiency is the primary goal. Accept that it won't scale.

- **Use Regret-Based** when you have heterogeneous resources (mixed-capacity trucks) and can't afford to waste the few trucks capable of serving heavy orders. It's the "smart greedy" — more thoughtful about the order in which it makes decisions.

In a production fleet management system, the right approach would likely be a **time-horizon hybrid**: Hungarian for the known-order batch at the start of each day, Greedy for real-time additions during the day, and Regret-Based as a fallback when capacity constraints are tight.
