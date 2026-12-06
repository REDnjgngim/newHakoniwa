import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { CLASSIC_COMMANDS } from '@/realms/classic/commands';
import type { ReservationCommand } from '../types';
import { CommandDetailEditor } from './CommandDetailEditor';

describe('CommandDetailEditor', () => {
    it('RECRUIT の stackCount スライダー編集時に回数がそのまま格納され summaryText を上書きしない', () => {
        const onUpdate = vi.fn();
        const command: ReservationCommand = {
            id: 'cmd-recruit-1',
            commandCode: 'RECRUIT',
            commandType: 'normal',
            name: '誘致活動',
            params: { stackCount: 2 },
            estimatedTurn: 0,
            estimatedFundsDelta: 0,
        };

        render(<CommandDetailEditor command={command} onUpdate={onUpdate} commandDefinitions={CLASSIC_COMMANDS} />);

        const increaseButton = screen.getByRole('button', { name: '値を増やす' });
        fireEvent.click(increaseButton);

        expect(onUpdate).toHaveBeenCalledTimes(1);
        const updated = onUpdate.mock.calls[0][0];
        expect(updated.params).toEqual({ stackCount: 3 });
        expect(updated.summaryText).toBeUndefined();
    });
});
