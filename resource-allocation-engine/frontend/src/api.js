import axios from "axios";

const BASE_URL = "http://localhost:8000";

export async function generateScenario({ n_trucks, n_orders, seed }) {
  const { data } = await axios.post(`${BASE_URL}/api/scenario/generate`, {
    n_trucks,
    n_orders,
    seed,
  });
  return data;
}

export async function runAllocation({ trucks, orders }) {
  const { data } = await axios.post(`${BASE_URL}/api/allocate`, {
    trucks,
    orders,
  });
  return data;
}
