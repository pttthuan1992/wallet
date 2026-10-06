// Builds n random wallet-to-wallet transfers (whole VND) plus the expected end balances.
// Each sender's total outgoing never exceeds its starting balance, so no transfer can be
// rejected for insufficient funds and the expected result is independent of processing order.
export function buildTransferPlan(balances, n, random = Math.random) {
  const w = balances.length;
  const from = new Int32Array(n);
  const to = new Int32Array(n);
  const amount = new Int32Array(n);
  const expected = balances.map((b) => Math.round(Number(b) * 100)); // cents
  if (w < 2) return { from, to, amount, expected, size: 0 };

  const budget = balances.map((b) => Math.floor(Number(b)));
  const avg = budget.reduce((s, b) => s + b, 0) / w;
  // Scale amounts down as n grows so budgets are rarely exhausted.
  const cap = Math.max(1, Math.min(500000, Math.floor(avg / ((1.5 * n) / w))));
  const eligible = budget.map((_, i) => i).filter((i) => budget[i] >= 1);

  let size = 0;
  while (size < n && eligible.length) {
    const k = Math.floor(random() * eligible.length);
    const s = eligible[k];
    let r = Math.floor(random() * (w - 1));
    if (r >= s) r++;
    const a = 1 + Math.floor(random() * Math.min(cap, budget[s]));
    budget[s] -= a;
    if (budget[s] < 1) {
      eligible[k] = eligible[eligible.length - 1];
      eligible.pop();
    }
    from[size] = s;
    to[size] = r;
    amount[size] = a;
    expected[s] -= a * 100;
    expected[r] += a * 100;
    size++;
  }
  return { from, to, amount, expected, size };
}
