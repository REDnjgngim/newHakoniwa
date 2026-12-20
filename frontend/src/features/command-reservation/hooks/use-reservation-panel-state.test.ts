import { describe, it, expect } from 'vitest';
import { reducer } from './use-reservation-panel-state';
import type { PanelState, PanelAction } from './use-reservation-panel-state';

const initial: PanelState = {
    activeTab: 'reservation',
    focusedId: null,
    expandedIds: new Set(),
    toastMessage: '',
    isToastVisible: false,
};

describe('use-reservation-panel-state reducer', () => {
    it('CHANGE_TAB でタブを切り替える', () => {
        const s = reducer(initial, { type: 'CHANGE_TAB', tab: 'reservation' } as PanelAction);
        expect(s.activeTab).toBe('reservation');
    });
    it('SELECT_COMMAND で null を指定すると選択解除する', () => {
        const s = reducer({ ...initial, focusedId: 'x' }, { type: 'SELECT_COMMAND', id: null });
        expect(s.focusedId).toBeNull();
    });
    it('TOGGLE_EXPAND で展開対象を追加・削除する', () => {
        const s1 = reducer(initial, { type: 'TOGGLE_EXPAND', id: 'a' });
        expect(s1.expandedIds.has('a')).toBe(true);
        const s2 = reducer(s1, { type: 'TOGGLE_EXPAND', id: 'a' });
        expect(s2.expandedIds.has('a')).toBe(false);
    });
    it('TOGGLE_ALL_EXPAND で全件の展開・折りたたみを切り替える', () => {
        const s1 = reducer(initial, { type: 'TOGGLE_ALL_EXPAND', commandIds: ['a', 'b'] });
        expect(s1.expandedIds.size).toBe(2);
        const s2 = reducer(s1, { type: 'TOGGLE_ALL_EXPAND', commandIds: ['a', 'b'] });
        expect(s2.expandedIds.size).toBe(0);
    });
    it('SHOW_TOAST / HIDE_TOAST でトーストの表示状態を切り替える', () => {
        const s1 = reducer(initial, { type: 'SHOW_TOAST', message: 'hi' });
        expect(s1.toastMessage).toBe('hi');
        expect(s1.isToastVisible).toBe(true);
        const s2 = reducer(s1, { type: 'HIDE_TOAST' });
        expect(s2.isToastVisible).toBe(false);
    });
});
