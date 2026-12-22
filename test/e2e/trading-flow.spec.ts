import { test, expect } from '@playwright/test';
import { waitForPrices, getPortfolio, executeTrade } from './helpers';

test.describe('Full trading flow', () => {
  test.beforeAll(async ({ request }) => {
    await waitForPrices(request);
  });

  test('buy then sell round-trip preserves portfolio integrity', async ({ request }) => {
    const initial = await getPortfolio(request);
    const initialCash = initial.cash;

    // Buy 5 shares of GOOGL
    const buyResult = await executeTrade(request, 'GOOGL', 5, 'buy');
    expect(buyResult.trade.side).toBe('buy');
    expect(buyResult.trade.quantity).toBe(5);
    const buyPrice = buyResult.trade.price;

    // Check portfolio after buy
    const afterBuy = await getPortfolio(request);
    expect(afterBuy.cash).toBeLessThan(initialCash);
    const googlPos = afterBuy.positions.find(
      (p: { ticker: string }) => p.ticker === 'GOOGL'
    );
    expect(googlPos).toBeTruthy();
    expect(googlPos.quantity).toBe(5);
    expect(googlPos.avg_cost).toBeCloseTo(buyPrice, 0);

    // Sell all 5 shares
    const sellResult = await executeTrade(request, 'GOOGL', 5, 'sell');
    expect(sellResult.trade.side).toBe('sell');

    // Check portfolio after sell -- position should be gone
    const afterSell = await getPortfolio(request);
    const googlAfterSell = afterSell.positions.find(
      (p: { ticker: string }) => p.ticker === 'GOOGL'
    );
    expect(googlAfterSell).toBeUndefined();

    // Cash should be close to initial (may differ slightly due to price movement)
    expect(afterSell.cash).toBeGreaterThan(initialCash * 0.9);
    expect(afterSell.cash).toBeLessThan(initialCash * 1.1);
  });

  test('trade generates portfolio snapshot', async ({ request }) => {
    const histBefore = await request.get('/api/portfolio/history');
    const beforeBody = await histBefore.json();
    const countBefore = beforeBody.snapshots.length;

    await executeTrade(request, 'TSLA', 1, 'buy');

    const histAfter = await request.get('/api/portfolio/history');
    const afterBody = await histAfter.json();
    expect(afterBody.snapshots.length).toBeGreaterThan(countBefore);

    // Cleanup
    await executeTrade(request, 'TSLA', 1, 'sell');
  });

  test('partial sell keeps remaining position', async ({ request }) => {
    await executeTrade(request, 'NVDA', 10, 'buy');

    const sellResult = await executeTrade(request, 'NVDA', 4, 'sell');
    const nvdaPos = sellResult.portfolio.positions.find(
      (p: { ticker: string }) => p.ticker === 'NVDA'
    );
    expect(nvdaPos).toBeTruthy();
    expect(nvdaPos.quantity).toBe(6);

    // Cleanup
    await executeTrade(request, 'NVDA', 6, 'sell');
  });
});
