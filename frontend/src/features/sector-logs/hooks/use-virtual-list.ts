import { useCallback, useEffect, useMemo, useRef, useState } from 'react';

export type UseVirtualListOptions = {
    itemCount: number;
    getItemKey: (index: number) => string | number;
    estimateItemHeight: (index: number) => number;
    overscan?: number;
    fallbackViewportHeight?: number;
};

export type VirtualListItem = {
    index: number;
    key: string | number;
    offsetTop: number;
};

type VirtualListLayout = {
    offsets: number[];
    keys: Array<string | number>;
    totalHeight: number;
};

export type UseVirtualListResult = {
    scrollRef: (element: HTMLDivElement | null) => void;
    totalHeight: number;
    virtualItems: VirtualListItem[];
    measureItem: (key: string | number, element: HTMLElement | null) => void;
    handleScroll: () => void;
};

const DEFAULT_OVERSCAN = 6;
const DEFAULT_FALLBACK_VIEWPORT_HEIGHT = 400;
const HEIGHT_CHANGE_THRESHOLD = 0.5;

function readEntryHeight(entry: ResizeObserverEntry): number {
    const borderBox = entry.borderBoxSize;
    if (borderBox && borderBox.length > 0 && borderBox[0].blockSize > 0) {
        return borderBox[0].blockSize;
    }
    if (entry.contentRect.height > 0) {
        return entry.contentRect.height;
    }
    if (entry.target instanceof HTMLElement) {
        return entry.target.getBoundingClientRect().height;
    }
    return 0;
}

function findStartIndex(offsets: readonly number[], scrollTop: number, itemCount: number): number {
    let low = 0;
    let high = itemCount - 1;
    while (low < high) {
        const mid = Math.floor((low + high) / 2);
        if (offsets[mid + 1] <= scrollTop) {
            low = mid + 1;
        } else {
            high = mid;
        }
    }
    return low;
}

function findEndIndex(
    offsets: readonly number[],
    viewportBottom: number,
    startIndex: number,
    itemCount: number
): number {
    let low = startIndex;
    let high = itemCount - 1;
    while (low < high) {
        const mid = Math.floor((low + high) / 2);
        if (offsets[mid + 1] < viewportBottom) {
            low = mid + 1;
        } else {
            high = mid;
        }
    }
    return low;
}

/**
 * 可変高さの項目に対応する軽量仮想スクロールフック。
 * 外部ライブラリを使わず、実測高さキャッシュと二分探索で表示範囲のみを算出する。
 */
export function useVirtualList({
    itemCount,
    getItemKey,
    estimateItemHeight,
    overscan = DEFAULT_OVERSCAN,
    fallbackViewportHeight = DEFAULT_FALLBACK_VIEWPORT_HEIGHT,
}: UseVirtualListOptions): UseVirtualListResult {
    const [scrollTop, setScrollTop] = useState(0);
    const [viewportHeight, setViewportHeight] = useState(fallbackViewportHeight);
    const [measuredHeights, setMeasuredHeights] = useState<Map<string | number, number>>(() => new Map());
    const [scrollElement, setScrollElement] = useState<HTMLDivElement | null>(null);

    const scrollElementRef = useRef<HTMLDivElement | null>(null);
    const itemResizeObserverRef = useRef<ResizeObserver | null>(null);
    const itemElementsRef = useRef<Map<string | number, HTMLElement>>(new Map());
    const elementToKeyRef = useRef<Map<HTMLElement, string | number>>(new Map());
    const measuredHeightsRef = useRef<Map<string | number, number>>(measuredHeights);

    const updateMeasuredHeights = useCallback((updates: ReadonlyArray<readonly [string | number, number]>) => {
        if (updates.length === 0) {
            return;
        }
        const current = measuredHeightsRef.current;
        let hasChange = false;
        for (const [key, height] of updates) {
            if (!(height > 0)) {
                continue;
            }
            const prev = current.get(key);
            if (prev === undefined || Math.abs(prev - height) >= HEIGHT_CHANGE_THRESHOLD) {
                hasChange = true;
                break;
            }
        }
        if (!hasChange) {
            return;
        }

        const next = new Map(current);
        for (const [key, height] of updates) {
            if (!(height > 0)) {
                continue;
            }
            const prev = next.get(key);
            if (prev === undefined || Math.abs(prev - height) >= HEIGHT_CHANGE_THRESHOLD) {
                next.set(key, height);
            }
        }
        measuredHeightsRef.current = next;
        setMeasuredHeights(next);
    }, []);

    const getOrCreateItemResizeObserver = useCallback((): ResizeObserver | null => {
        if (typeof ResizeObserver === 'undefined') {
            return null;
        }
        if (itemResizeObserverRef.current === null) {
            itemResizeObserverRef.current = new ResizeObserver((entries) => {
                const updates: Array<[string | number, number]> = [];
                for (const entry of entries) {
                    if (!(entry.target instanceof HTMLElement)) {
                        continue;
                    }
                    const key = elementToKeyRef.current.get(entry.target);
                    if (key === undefined) {
                        continue;
                    }
                    const height = readEntryHeight(entry);
                    if (height > 0) {
                        updates.push([key, height]);
                    }
                }
                updateMeasuredHeights(updates);
            });
        }
        return itemResizeObserverRef.current;
    }, [updateMeasuredHeights]);

    const handleScroll = useCallback(() => {
        const el = scrollElementRef.current;
        if (!el) {
            return;
        }
        const nextTop = el.scrollTop;
        setScrollTop((prev) => (Math.abs(prev - nextTop) < HEIGHT_CHANGE_THRESHOLD ? prev : nextTop));
    }, []);

    const scrollRef = useCallback((element: HTMLDivElement | null) => {
        scrollElementRef.current = element;
        setScrollElement((prev) => (prev === element ? prev : element));
    }, []);

    useEffect(() => {
        if (!scrollElement) {
            return;
        }

        // StrictMode の再マウント時にも scroll リスナーと ResizeObserver が確実に再登録されるよう effect で管理する
        scrollElement.addEventListener('scroll', handleScroll, { passive: true });
        const syncScrollMetrics = () => {
            const nextTop = scrollElement.scrollTop;
            setScrollTop((prev) => (Math.abs(prev - nextTop) < HEIGHT_CHANGE_THRESHOLD ? prev : nextTop));
            const measuredViewport =
                scrollElement.clientHeight > 0 ? scrollElement.clientHeight : fallbackViewportHeight;
            setViewportHeight((prev) =>
                Math.abs(prev - measuredViewport) < HEIGHT_CHANGE_THRESHOLD ? prev : measuredViewport
            );
        };
        const rafId = typeof requestAnimationFrame !== 'undefined' ? requestAnimationFrame(syncScrollMetrics) : null;

        let observer: ResizeObserver | null = null;
        if (typeof ResizeObserver !== 'undefined') {
            observer = new ResizeObserver(() => {
                const nextHeight = scrollElement.clientHeight > 0 ? scrollElement.clientHeight : fallbackViewportHeight;
                setViewportHeight((prev) =>
                    Math.abs(prev - nextHeight) < HEIGHT_CHANGE_THRESHOLD ? prev : nextHeight
                );
            });
            observer.observe(scrollElement);
        }

        return () => {
            if (rafId !== null && typeof cancelAnimationFrame !== 'undefined') {
                cancelAnimationFrame(rafId);
            }
            scrollElement.removeEventListener('scroll', handleScroll);
            observer?.disconnect();
        };
    }, [fallbackViewportHeight, handleScroll, scrollElement]);

    const measureItem = useCallback(
        (key: string | number, element: HTMLElement | null) => {
            const observer = itemResizeObserverRef.current;
            const prevElement = itemElementsRef.current.get(key);

            if (!element) {
                if (prevElement) {
                    observer?.unobserve(prevElement);
                    elementToKeyRef.current.delete(prevElement);
                    itemElementsRef.current.delete(key);
                }
                return;
            }

            if (prevElement === element) {
                return;
            }

            if (prevElement) {
                observer?.unobserve(prevElement);
                elementToKeyRef.current.delete(prevElement);
            }

            itemElementsRef.current.set(key, element);
            elementToKeyRef.current.set(element, key);

            const rectHeight = element.getBoundingClientRect().height;
            if (rectHeight > 0) {
                updateMeasuredHeights([[key, rectHeight]]);
            }

            getOrCreateItemResizeObserver()?.observe(element);
        },
        [getOrCreateItemResizeObserver, updateMeasuredHeights]
    );

    useEffect(() => {
        const itemElements = itemElementsRef.current;
        const elementToKey = elementToKeyRef.current;
        return () => {
            itemResizeObserverRef.current?.disconnect();
            itemResizeObserverRef.current = null;
            itemElements.clear();
            elementToKey.clear();
        };
    }, []);

    // スクロールごとの全件再計算を避け、二分探索と表示範囲抽出だけを実行するようレイアウト計算と分離する
    const layout = useMemo<VirtualListLayout>(() => {
        if (itemCount <= 0) {
            return { offsets: [0], keys: [], totalHeight: 0 };
        }

        const offsets: number[] = new Array<number>(itemCount + 1);
        offsets[0] = 0;
        const keys: Array<string | number> = new Array<string | number>(itemCount);
        for (let i = 0; i < itemCount; i += 1) {
            const key = getItemKey(i);
            keys[i] = key;
            const height = measuredHeights.get(key) ?? estimateItemHeight(i);
            offsets[i + 1] = offsets[i] + Math.max(0, height);
        }

        return { offsets, keys, totalHeight: offsets[itemCount] };
    }, [estimateItemHeight, getItemKey, itemCount, measuredHeights]);

    const virtualItems = useMemo<VirtualListItem[]>(() => {
        if (itemCount <= 0) {
            return [];
        }

        const { offsets, keys, totalHeight } = layout;
        const safeScrollTop = Math.max(0, Math.min(scrollTop, Math.max(0, totalHeight - 1)));
        const effectiveViewport = viewportHeight > 0 ? viewportHeight : fallbackViewportHeight;
        const viewportBottom = safeScrollTop + effectiveViewport;

        const rawStart = findStartIndex(offsets, safeScrollTop, itemCount);
        const rawEnd = findEndIndex(offsets, viewportBottom, rawStart, itemCount);

        const safeOverscan = Math.max(0, overscan);
        const startIndex = Math.max(0, rawStart - safeOverscan);
        const endIndex = Math.min(itemCount - 1, rawEnd + safeOverscan);

        const items: VirtualListItem[] = [];
        for (let i = startIndex; i <= endIndex; i += 1) {
            items.push({
                index: i,
                key: keys[i],
                offsetTop: offsets[i],
            });
        }

        return items;
    }, [fallbackViewportHeight, itemCount, layout, overscan, scrollTop, viewportHeight]);

    return {
        scrollRef,
        totalHeight: layout.totalHeight,
        virtualItems,
        measureItem,
        handleScroll,
    };
}
