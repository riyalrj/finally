import { test, expect } from '@playwright/test';

const DEFAULT_TICKERS = [
  'AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA',
  'NVDA', 'META', 'JPM', 'V', 'NFLX',
];

test.describe('Watchlist API', () => {
  test('GET /api/watchlist returns default 10 tickers', async ({ request }) => {
    const res = await request.get('/api/watchlist');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.tickers).toHaveLength(10);
    const tickers = body.tickers.map((t: { ticker: string }) => t.ticker);
    for (const dt of DEFAULT_TICKERS) {
      expect(tickers).toContain(dt);
    }
  });

  test('each ticker entry has expected fields', async ({ request }) => {
    const res = await request.get('/api/watchlist');
    const body = await res.json();
    const entry = body.tickers[0];
    expect(entry).toHaveProperty('ticker');
    expect(entry).toHaveProperty('direction');
  });

  test('POST /api/watchlist adds a new ticker', async ({ request }) => {
    const res = await request.post('/api/watchlist', {
      data: { ticker: 'PYPL' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.success).toBe(true);
    expect(body.ticker).toBe('PYPL');

    const listRes = await request.get('/api/watchlist');
    const listBody = await listRes.json();
    const tickers = listBody.tickers.map((t: { ticker: string }) => t.ticker);
    expect(tickers).toContain('PYPL');

    // Cleanup
    await request.delete('/api/watchlist/PYPL');
  });

  test('POST /api/watchlist uppercases ticker', async ({ request }) => {
    const res = await request.post('/api/watchlist', {
      data: { ticker: 'dis' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.ticker).toBe('DIS');

    await request.delete('/api/watchlist/DIS');
  });

  test('DELETE /api/watchlist/{ticker} removes a ticker', async ({ request }) => {
    await request.post('/api/watchlist', { data: { ticker: 'SQ' } });

    const res = await request.delete('/api/watchlist/SQ');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.success).toBe(true);

    const listRes = await request.get('/api/watchlist');
    const listBody = await listRes.json();
    const tickers = listBody.tickers.map((t: { ticker: string }) => t.ticker);
    expect(tickers).not.toContain('SQ');
  });

  test('DELETE non-existent ticker still returns success', async ({ request }) => {
    const res = await request.delete('/api/watchlist/ZZZZZZ');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.success).toBe(true);
  });
});
