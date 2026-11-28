import { vi } from 'vitest';
import { SectorSearchSelect } from './SectorSearchSelect';
import { render, screen, fireEvent } from '@testing-library/react';

describe('SectorSearchSelect extra', () => {
    it('value が select に反映される（null は空文字）', () => {
        render(
            <SectorSearchSelect
                value="b"
                onChange={() => {}}
                options={[
                    { value: 'a', label: '島A' },
                    { value: 'b', label: '島B' },
                ]}
                commandId="x"
            />
        );
        expect((screen.getByRole('combobox') as HTMLSelectElement).value).toBe('b');
    });
    it('選択時に onChange が呼ばれる', () => {
        const onChange = vi.fn();
        render(
            <SectorSearchSelect
                value={null}
                onChange={onChange}
                options={[{ value: 'a', label: '島A' }]}
                commandId="x"
            />
        );
        fireEvent.change(screen.getByRole('combobox'), { target: { value: 'a' } });
        expect(onChange).toHaveBeenCalledWith('a');
    });
});
