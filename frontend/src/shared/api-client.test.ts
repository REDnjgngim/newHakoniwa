import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, requestJson } from './api-client';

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

    it('統一エラー形式を受信したときは ApiError を投げる（details.index あり）', async () => {
        fetchMock.mockResolvedValue(
            new Response(
                JSON.stringify({
                    error: {
                        code: 'COORDINATE_REQUIRED',
                        message: '座標の指定が必要です',
                        details: { index: 1 },
                    },
                }),
                {
                    status: 422,
                    statusText: 'Unprocessable Entity',
                }
            )
        );

        await expect(requestJson('/api/commands')).rejects.toMatchObject({
            name: 'ApiError',
            status: 422,
            code: 'COORDINATE_REQUIRED',
            message: '座標の指定が必要です',
            details: { index: 1 },
            index: 1,
        });
    });

    it('統一エラー形式で details が省略されたときは error.index が undefined になる', async () => {
        fetchMock.mockResolvedValue(
            new Response(
                JSON.stringify({
                    error: {
                        code: 'NOT_FOUND',
                        message: 'セクターが見つかりません',
                    },
                }),
                {
                    status: 404,
                    statusText: 'Not Found',
                }
            )
        );

        let caught: unknown;
        try {
            await requestJson('/api/missing');
        } catch (error) {
            caught = error;
        }

        expect(caught).toBeInstanceOf(ApiError);
        if (caught instanceof ApiError) {
            expect(caught.status).toBe(404);
            expect(caught.code).toBe('NOT_FOUND');
            expect(caught.message).toBe('セクターが見つかりません');
            expect(caught.details).toBeUndefined();
            expect(caught.index).toBeUndefined();
        }
    });

    it('旧形式や非 JSON のエラーレスポンスは HTTP_ERROR の ApiError にフォールバックする', async () => {
        fetchMock.mockResolvedValueOnce(
            new Response(JSON.stringify({ detail: 'not found' }), {
                status: 404,
                statusText: 'Not Found',
            })
        );

        await expect(requestJson('/api/legacy-error')).rejects.toMatchObject({
            name: 'ApiError',
            status: 404,
            code: 'HTTP_ERROR',
            message: 'APIリクエストに失敗しました (404 Not Found)',
        });

        fetchMock.mockResolvedValueOnce(
            new Response('Bad Gateway', {
                status: 502,
                statusText: 'Bad Gateway',
            })
        );

        await expect(requestJson('/api/proxy-error')).rejects.toMatchObject({
            name: 'ApiError',
            status: 502,
            code: 'HTTP_ERROR',
            message: 'APIリクエストに失敗しました (502 Bad Gateway)',
        });
    });
});
