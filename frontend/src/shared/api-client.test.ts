import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { requestJson } from './api-client';

describe('requestJson', () => {
    const fetchMock = vi.fn<typeof fetch>();

    beforeEach(() => {
        fetchMock.mockReset();
        vi.stubGlobal('fetch', fetchMock);
    });

    afterEach(() => {
        vi.unstubAllGlobals();
    });

    it('body なしの GET リクエストでは Content-Type を付与せず JSON を返す', async () => {
        const payload = { ok: true, items: [1, 2] };
        fetchMock.mockResolvedValue(
            new Response(JSON.stringify(payload), {
                status: 200,
                headers: { 'Content-Type': 'application/json' },
            })
        );

        const result = await requestJson('/api/test');

        expect(result).toEqual(payload);
        expect(fetchMock).toHaveBeenCalledTimes(1);
        const [url, init] = fetchMock.mock.calls[0];
        expect(url).toBe('/api/test');
        const headers = new Headers(init?.headers);
        expect(headers.has('Content-Type')).toBe(false);
    });

    it('body ありで Content-Type 未指定のときは application/json を自動付与する', async () => {
        fetchMock.mockResolvedValue(new Response(JSON.stringify({ saved: true }), { status: 200 }));

        const result = await requestJson('/api/test', {
            method: 'PUT',
            body: JSON.stringify({ name: 'test' }),
        });

        expect(result).toEqual({ saved: true });
        const [, init] = fetchMock.mock.calls[0];
        expect(init?.method).toBe('PUT');
        const headers = new Headers(init?.headers);
        expect(headers.get('Content-Type')).toBe('application/json');
    });

    it('body が空文字でも Content-Type が未指定なら application/json を付与する', async () => {
        fetchMock.mockResolvedValue(new Response(JSON.stringify({}), { status: 200 }));

        await requestJson('/api/test', {
            method: 'POST',
            body: '',
        });

        const [, init] = fetchMock.mock.calls[0];
        const headers = new Headers(init?.headers);
        expect(headers.get('Content-Type')).toBe('application/json');
    });

    it('すでに Content-Type が指定されている場合は上書きしない', async () => {
        fetchMock.mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));

        await requestJson('/api/test', {
            method: 'POST',
            headers: {
                'content-type': 'text/plain',
                'X-Custom': 'value',
            },
            body: 'plain text',
        });

        const [, init] = fetchMock.mock.calls[0];
        const headers = new Headers(init?.headers);
        expect(headers.get('Content-Type')).toBe('text/plain');
        expect(headers.get('X-Custom')).toBe('value');
    });

    it('response.ok が false のときはステータス情報を含む Error を投げる', async () => {
        fetchMock.mockResolvedValue(
            new Response(JSON.stringify({ detail: 'not found' }), {
                status: 404,
                statusText: 'Not Found',
            })
        );

        await expect(requestJson('/api/missing')).rejects.toThrow('APIリクエストに失敗しました (404 Not Found)');
    });
});
