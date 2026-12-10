export async function runTransferRequests(payloads, send, onUpdate) {
  let rows = payloads.map((payload, index) => ({ number: index + 1, payload, state: 'waiting' }));
  const update = (index, changes) => {
    rows = rows.map((row, i) => i === index ? { ...row, ...changes } : row);
    onUpdate(rows);
  };
  onUpdate(rows);
  for (let index = 0; index < payloads.length; index++) {
    const start = performance.now();
    update(index, { state: 'sending' });
    let response;
    try {
      response = await send(payloads[index]);
    } catch (error) {
      update(index, {
        state: error.response ? 'failed' : 'unknown',
        httpStatus: error.response?.status,
        result: error.response?.data,
        error: error.response?.data?.message || error.response?.data?.detail || error.message,
        elapsed: performance.now() - start
      });
      continue;
    }
    update(index, {
      state: 'received', httpStatus: response.status, result: response.data,
      elapsed: performance.now() - start
    });
  }
  return rows;
}
