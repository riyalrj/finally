import { test, expect } from '@playwright/test';

test.describe('SSE price stream', () => {
  test('GET /api/stream/prices returns event-stream with valid data', async () => {
    const controller = new AbortController();
    const response = await fetch('http://localhost:8000/api/stream/prices', {
      signal: controller.signal,
    });
    expect(response.status).toBe(200);
    const contentType = response.headers.get('content-type');
    expect(contentType).toContain('text/event-stream');

    // Also verify we can read at least one data event
    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let found = false;

    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      while (!found) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const dataMatch = buffer.match(/data: (\[.+\])\n/);
        if (dataMatch) {
          const parsed = JSON.parse(dataMatch[1]);
          expect(Array.isArray(parsed)).toBe(true);
          found = true;
        }
      }
    } finally {
      clearTimeout(timeout);
      controller.abort();
    }
    expect(found).toBe(true);
  });

  test('SSE stream contains expected tickers with price fields', async () => {
    const data = await new Promise<string>((resolve, reject) => {
      const timeout = setTimeout(
        () => reject(new Error('Timed out waiting for SSE data')),
        15000
      );

      fetch('http://localhost:8000/api/stream/prices').then(async (response) => {
        const reader = response.body?.getReader();
        if (!reader) {
          clearTimeout(timeout);
          reject(new Error('No readable stream'));
          return;
        }

        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });

          const dataMatch = buffer.match(/data: (\[.+\])\n/);
          if (dataMatch) {
            clearTimeout(timeout);
            reader.cancel();
            resolve(dataMatch[1]);
            return;
          }
        }
      }).catch((err) => {
        clearTimeout(timeout);
        reject(err);
      });
    });

    const parsed = JSON.parse(data);
    expect(Array.isArray(parsed)).toBe(true);
    expect(parsed.length).toBeGreaterThan(0);

    const first = parsed[0];
    expect(first).toHaveProperty('ticker');
    expect(first).toHaveProperty('price');
    expect(typeof first.price).toBe('number');
    expect(first.price).toBeGreaterThan(0);
    expect(first).toHaveProperty('direction');
  });
});
