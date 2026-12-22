import { test, expect } from '@playwright/test';
import { waitForPrices } from './helpers';

test.describe('Chat API (LLM mock mode)', () => {
  test.beforeAll(async ({ request }) => {
    await waitForPrices(request);
  });

  test('POST /api/chat returns a message', async ({ request }) => {
    const res = await request.post('/api/chat', {
      data: { message: 'How is my portfolio doing?' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body).toHaveProperty('message');
    expect(typeof body.message).toBe('string');
    expect(body.message.length).toBeGreaterThan(0);
    expect(body).toHaveProperty('trades_executed');
    expect(body).toHaveProperty('watchlist_changes');
  });

  test('asking to buy triggers a trade', async ({ request }) => {
    const res = await request.post('/api/chat', {
      data: { message: 'buy 2 AAPL' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.trades_executed.length).toBeGreaterThan(0);
    const trade = body.trades_executed[0];
    expect(trade.ticker).toBe('AAPL');
    expect(trade.side).toBe('buy');
    expect(trade.status).toBe('success');

    // Cleanup: sell back
    await request.post('/api/chat', {
      data: { message: 'sell 2 AAPL' },
    });
  });

  test('asking to sell triggers a sell trade', async ({ request }) => {
    // Setup: buy first
    await request.post('/api/chat', {
      data: { message: 'buy 3 MSFT' },
    });

    const res = await request.post('/api/chat', {
      data: { message: 'sell 3 MSFT' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.trades_executed.length).toBeGreaterThan(0);
    const trade = body.trades_executed[0];
    expect(trade.ticker).toBe('MSFT');
    expect(trade.side).toBe('sell');
  });

  test('asking to add ticker triggers watchlist change', async ({ request }) => {
    const res = await request.post('/api/chat', {
      data: { message: 'add PYPL to my watchlist' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.watchlist_changes.length).toBeGreaterThan(0);
    const change = body.watchlist_changes[0];
    expect(change.ticker).toBe('PYPL');
    expect(change.action).toBe('add');

    // Verify it was actually added
    const listRes = await request.get('/api/watchlist');
    const listBody = await listRes.json();
    const tickers = listBody.tickers.map((t: { ticker: string }) => t.ticker);
    expect(tickers).toContain('PYPL');

    // Cleanup
    await request.delete('/api/watchlist/PYPL');
  });

  test('generic message returns analysis without trades', async ({ request }) => {
    const res = await request.post('/api/chat', {
      data: { message: 'What do you think about the market today?' },
    });
    expect(res.status()).toBe(200);
    const body = await res.json();
    expect(body.message.length).toBeGreaterThan(0);
    expect(body.trades_executed).toHaveLength(0);
    expect(body.watchlist_changes).toHaveLength(0);
  });
});
