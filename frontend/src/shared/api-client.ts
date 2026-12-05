function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}

type ApiErrorBody = {
    error: {
        code: string;
        message: string;
        details?: unknown;
    };
};

function isApiErrorResponse(value: unknown): value is ApiErrorBody {
    if (!isRecord(value) || !isRecord(value.error)) {
        return false;
    }
    return typeof value.error.code === 'string' && typeof value.error.message === 'string';
}

/**
 * バックエンドの統一エラーレスポンス（または HTTP エラー）を表す例外クラス。
 */
export class ApiError extends Error {
    readonly status: number;
    readonly code: string;
    readonly details?: unknown;

    constructor(status: number, code: string, message: string, details?: unknown) {
        super(message);
        this.name = 'ApiError';
        this.status = status;
        this.code = code;
        this.details = details;
    }

    /** details.index が数値であれば返す便利アクセサ */
    get index(): number | undefined {
        if (isRecord(this.details) && typeof this.details.index === 'number') {
            return this.details.index;
        }
        return undefined;
    }
}

/**
 * JSON を送受信する fetch の薄いラッパー。
 * response.ok でない場合は ApiError を投げる。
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
        let body: unknown = undefined;
        try {
            body = await response.json();
        } catch {
            // 非 JSON ボディ（プロキシエラー等）の場合はフォールバックメッセージを使うため無視する
        }

        if (isApiErrorResponse(body)) {
            throw new ApiError(response.status, body.error.code, body.error.message, body.error.details);
        }

        throw new ApiError(
            response.status,
            'HTTP_ERROR',
            `APIリクエストに失敗しました (${response.status} ${response.statusText})`
        );
    }

    return response.json();
}
