/**
 * JSON を送受信する fetch の薄いラッパー。
 * response.ok でない場合は Error を投げる。
 */
export async function requestJson(url: string, options?: RequestInit): Promise<unknown> {
    const headers = new Headers(options?.headers);
    if (options?.body !== undefined && !headers.has('Content-Type')) {
        headers.set('Content-Type', 'application/json');
    }

    const response = await fetch(url, {
        ...options,
        headers,
    });

    if (!response.ok) {
        throw new Error(`APIリクエストに失敗しました (${response.status} ${response.statusText})`);
    }

    return response.json();
}
