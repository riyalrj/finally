import { APIRequestContext, expect } from '@playwright/test';

export async function waitForPrices(request: APIRequestContext): Promise<void> {
  for (let i = 0; i < 20; i++) {
    const res = await request.get('/api/watchlist');
    const data = await res.json();
    const hasPrice = data.tickers?.some(
      (t: { price: number | null }) => t.price !== null
    );
    if (hasPrice) return;
    await new Promise((r) => setTimeout(r, 500));
  }
  throw new Error('Timed out waiting for prices to appear in cache');
}

export async function getPortfolio(request: APIRequestContext) {
  const res = await request.get('/api/portfolio');
  expect(res.ok()).toBeTruthy();
  return res.json();
}

export async function executeTrade(
  request: APIRequestContext,
  ticker: string,
  quantity: number,
  side: 'buy' | 'sell'
) {
  const res = await request.post('/api/portfolio/trade', {
    data: { ticker, quantity, side },
  });
  expect(res.ok()).toBeTruthy();
  return res.json();
}
