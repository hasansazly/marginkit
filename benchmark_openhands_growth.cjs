// Promptfoo custom assertion: exact relative cost growth per successful task.
module.exports = (_output, context) => {
  const rows = JSON.parse(context.vars.tasks);
  let baseCost = 0n, nextCost = 0n, baseWins = 0n, nextWins = 0n;
  for (const [old, wasOk, current, ok] of rows) {
    baseCost += BigInt(old);
    nextCost += BigInt(current);
    if (wasOk) baseWins++;
    if (ok) nextWins++;
  }
  if (!baseWins || !nextWins) throw new Error('Fixture must have nonzero solves');
  const allowed = 10000n + BigInt(context.vars.growth_bp);
  const pass = nextCost * baseWins * 10000n <= baseCost * nextWins * allowed;
  return { pass, score: Number(pass), reason: pass ? 'growth within limit' : 'growth exceeds limit' };
};
