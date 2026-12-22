import { test, expect } from '@playwright/test';
import { waitForPrices } from './helpers';

test.describe('Portfolio API', () => {
  test.beforeAll(async ({ request }) => {
    await waitForPrices(request);
  });

  test('GET /api/portfolio returns initial state', async ({ request }) => {
    const res = await request.get('/api/portfolio');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty('cash');
    expect(body).toHaveProperty('total_value');
    expect(body).toHaveProperty('positions');
    expect(body.cash).toBeGreaterThan(0);
  });

  test('buy trade reduces cash and creates position', async ({ request }) => {
    const beforeRes = await request.get('/api/portfolio');
    const before = await beforeRes.json();
    const cashBefore = before.cash;

    const tradeRes = await request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 2, side: 'buy' },
    });
    expect(tradeRes.status()).toBe(200);
    const tradeBody = await tradeRes.json();

    expect(tradeBody.trade).toBeTruthy();
    expect(tradeBody.trade.ticker).toBe('AAPL');
    expect(tradeBody.trade.side).toBe('buy');
    expect(tradeBody.trade.quantity).toBe(2);
    expect(tradeBody.portfolio.cash).toBeLessThan(cashBefore);

    const aaplPos = tradeBody.portfolio.positions.find(
      (p: { ticker: string }) => p.ticker === 'AAPL'
    );
    expect(aaplPos).toBeTruthy();
    expect(aaplPos.quantity).toBeGreaterThanOrEqual(2);

    // Cleanup: sell back
    await request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 2, side: 'sell' },
    });
  });

  test('sell trade increases cash and removes position', async ({ request }) => {
    // Setup: buy first
    await request.post('/api/portfolio/trade', {
      data: { ticker: 'MSFT', quantity: 3, side: 'buy' },
    });

    const beforeRes = await request.get('/api/portfolio');
    const before = await beforeRes.json();
    const cashBefore = before.cash;

    const sellRes = await request.post('/api/portfolio/trade', {
      data: { ticker: 'MSFT', quantity: 3, side: 'sell' },
    });
    expect(sellRes.status()).toBe(200);
    const sellBody = await sellRes.json();

    expect(sellBody.portfolio.cash).toBeGreaterThan(cashBefore);
    const msftPos = sellBody.portfolio.positions.find(
      (p: { ticker: string }) => p.ticker === 'MSFT'
    );
    expect(msftPos).toBeUndefined();
  });

  test('buy with insufficient cash returns error', async ({ request }) => {
    const res = await request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 999999, side: 'buy' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.error).toBeTruthy();
    expect(body.error).toContain('Insufficient cash');
  });

  test('sell without position returns error', async ({ request }) => {
    const res = await request.post('/api/portfolio/trade', {
      data: { ticker: 'AAPL', quantity: 1, side: 'sell' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.error).toBeTruthy();
  });

  test('GET /api/portfolio/history returns snapshots array', async ({ request }) => {
    const res = await request.get('/api/portfolio/history');
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty('snapshots');
    expect(Array.isArray(body.snapshots)).toBe(true);
  });
});
