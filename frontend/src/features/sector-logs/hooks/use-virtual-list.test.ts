import { createElement, StrictMode, type ReactNode } from 'react';
import { act, renderHook } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { useVirtualList } from './use-virtual-list';

function createSizedDiv(height: number, scrollTop = 0, clientHeight = 200): HTMLDivElement {
    const el = document.createElement('div');
    Object.defineProperty(el, 'scrollTop', {
        configurable: true,
        writable: true,
        value: scrollTop,
    });
    Object.defineProperty(el, 'clientHeight', {
        configurable: true,
        writable: true,
        value: clientHeight,
    });
    el.getBoundingClientRect = () => ({
        height,
        width: 300,
        top: 0,
        left: 0,
        right: 300,
        bottom: height,
        x: 0,
        y: 0,
        toJSON: () => ({}),
    });
    return el;
}

describe('useVirtualList', () => {
    it('renders only a subset of items when itemCount is large', () => {
        const { result } = renderHook(() =>
            useVirtualList({
                itemCount: 500,
                getItemKey: (index) => `item-${index}`,
                estimateItemHeight: () => 40,
                overscan: 2,
                fallbackViewportHeight: 200,
            })
        );

        expect(result.current.totalHeight).toBe(20000);
        expect(result.current.virtualItems.length).toBeLessThan(20);
        expect(result.current.virtualItems[0]?.index).toBe(0);
        expect(result.current.virtualItems.some((item) => item.index === 4)).toBe(true);
        expect(result.current.virtualItems.some((item) => item.index === 100)).toBe(false);
    });

    it('updates the visible slice when scrolling', () => {
        const { result } = renderHook(() =>
            useVirtualList({
                itemCount: 200,
                getItemKey: (index) => `item-${index}`,
                estimateItemHeight: () => 40,
                overscan: 1,
                fallbackViewportHeight: 200,
            })
        );

        const scrollContainer = createSizedDiv(200, 0, 200);
        act(() => {
            result.current.scrollRef(scrollContainer);
        });

        scrollContainer.scrollTop = 2000;
        act(() => {
            result.current.handleScroll();
        });

        const indices = result.current.virtualItems.map((item) => item.index);
        expect(indices).not.toContain(0);
        expect(indices).toContain(50);
        expect(indices).toContain(54);
        expect(indices).not.toContain(80);
        const item50 = result.current.virtualItems.find((item) => item.index === 50);
        expect(item50?.offsetTop).toBe(2000);
    });

    it('updates totalHeight and offsets when item heights are measured', () => {
        const { result } = renderHook(() =>
            useVirtualList({
                itemCount: 10,
                getItemKey: (index) => `item-${index}`,
                estimateItemHeight: () => 40,
                overscan: 1,
                fallbackViewportHeight: 200,
            })
        );

        act(() => {
            result.current.measureItem('item-0', createSizedDiv(100));
            result.current.measureItem('item-1', createSizedDiv(60));
        });

        // 100 + 60 + 8 * 40 = 480
        expect(result.current.totalHeight).toBe(480);
        const item1 = result.current.virtualItems.find((item) => item.index === 1);
        const item2 = result.current.virtualItems.find((item) => item.index === 2);
        expect(item1?.offsetTop).toBe(100);
        expect(item2?.offsetTop).toBe(160);
    });

    it('updates measured height when ResizeObserver reports a wrap change', () => {
        let observerCallback: ResizeObserverCallback | null = null;
        const originalResizeObserver = globalThis.ResizeObserver;

        const stubObserver: ResizeObserver = {
            observe: vi.fn(),
            unobserve: vi.fn(),
            disconnect: vi.fn(),
        };

        class MockResizeObserver implements ResizeObserver {
            constructor(callback: ResizeObserverCallback) {
                observerCallback = callback;
            }
            observe = stubObserver.observe;
            unobserve = stubObserver.unobserve;
            disconnect = stubObserver.disconnect;
        }

        Object.defineProperty(globalThis, 'ResizeObserver', {
            configurable: true,
            writable: true,
            value: MockResizeObserver,
        });

        try {
            const { result } = renderHook(() =>
                useVirtualList({
                    itemCount: 5,
                    getItemKey: (index) => `item-${index}`,
                    estimateItemHeight: () => 40,
                    overscan: 1,
                    fallbackViewportHeight: 200,
                })
            );

            const row0 = createSizedDiv(40);
            act(() => {
                result.current.measureItem('item-0', row0);
            });
            expect(result.current.totalHeight).toBe(200);

            act(() => {
                observerCallback?.(
                    [
                        {
                            target: row0,
                            contentRect: {
                                height: 92,
                                width: 300,
                                top: 0,
                                left: 0,
                                right: 300,
                                bottom: 92,
                                x: 0,
                                y: 0,
                                toJSON: () => ({}),
                            },
                            borderBoxSize: [],
                            contentBoxSize: [],
                            devicePixelContentBoxSize: [],
                        },
                    ],
                    stubObserver
                );
            });

            // 92 + 4 * 40 = 252
            expect(result.current.totalHeight).toBe(252);
            const item1 = result.current.virtualItems.find((item) => item.index === 1);
            expect(item1?.offsetTop).toBe(92);
        } finally {
            Object.defineProperty(globalThis, 'ResizeObserver', {
                configurable: true,
                writable: true,
                value: originalResizeObserver,
            });
        }
    });

    it('returns empty virtualItems and zero totalHeight when itemCount is 0', () => {
        const { result } = renderHook(() =>
            useVirtualList({
                itemCount: 0,
                getItemKey: (index) => `item-${index}`,
                estimateItemHeight: () => 40,
            })
        );

        expect(result.current.totalHeight).toBe(0);
        expect(result.current.virtualItems).toEqual([]);
    });

    it('updates the visible slice on scroll event under StrictMode', () => {
        const wrapper = ({ children }: { children: ReactNode }) => createElement(StrictMode, null, children);
        const { result } = renderHook(
            () =>
                useVirtualList({
                    itemCount: 200,
                    getItemKey: (index) => `item-${index}`,
                    estimateItemHeight: () => 40,
                    overscan: 1,
                    fallbackViewportHeight: 200,
                }),
            { wrapper }
        );

        const scrollContainer = createSizedDiv(200, 0, 200);
        act(() => {
            result.current.scrollRef(scrollContainer);
        });

        scrollContainer.scrollTop = 1600;
        act(() => {
            scrollContainer.dispatchEvent(new Event('scroll'));
        });

        const indices = result.current.virtualItems.map((item) => item.index);
        expect(indices).not.toContain(0);
        expect(indices).toContain(40);
    });

    it('does not re-run stable getItemKey or estimateItemHeight when scrolling', () => {
        const getItemKey = vi.fn((index: number) => `item-${index}`);
        const estimateItemHeight = vi.fn(() => 40);

        const { result } = renderHook(() =>
            useVirtualList({
                itemCount: 200,
                getItemKey,
                estimateItemHeight,
                overscan: 1,
                fallbackViewportHeight: 200,
            })
        );

        const scrollContainer = createSizedDiv(200, 0, 200);
        act(() => {
            result.current.scrollRef(scrollContainer);
        });

        getItemKey.mockClear();
        estimateItemHeight.mockClear();

        scrollContainer.scrollTop = 2000;
        act(() => {
            result.current.handleScroll();
        });

        expect(result.current.virtualItems.map((item) => item.index)).toContain(50);
        expect(getItemKey).not.toHaveBeenCalled();
        expect(estimateItemHeight).not.toHaveBeenCalled();
    });
});
