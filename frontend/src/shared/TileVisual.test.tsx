import { render, screen } from '@testing-library/react';
import { TileVisual } from './TileVisual';

describe('TileVisual', () => {
    it('背景の地形画像の上にオブジェクト画像を渡された順（layerId 昇順）で重ねて描画する', () => {
        const { container } = render(
            <TileVisual
                terrainImage="/plains.gif"
                terrainName="平地"
                objectDisplays={[
                    { imageKey: 'woods', name: '森', image: '/woods.gif', shortLabel: '森' },
                    { imageKey: 'town_city', name: '都市', image: '/city.gif', shortLabel: '都' },
                ]}
            />
        );

        const images = Array.from(container.querySelectorAll('img'));
        expect(images.map((img) => img.getAttribute('src'))).toEqual(['/plains.gif', '/woods.gif', '/city.gif']);
        expect(screen.getByRole('img', { name: '地形:平地 / 都市' })).toBeInTheDocument();
    });

    it('オブジェクトに image が無い場合は shortLabel をフォールバック表示する', () => {
        render(
            <TileVisual
                terrainImage="/sea.gif"
                terrainName="海"
                objectDisplays={[{ imageKey: 'oil_field', name: '海底油田', shortLabel: '油' }]}
            />
        );

        expect(screen.getByAltText('海')).toHaveAttribute('src', '/sea.gif');
        expect(screen.getByText('油')).toBeInTheDocument();
    });

    it('地形画像もオブジェクトも無い場合のみ ? を表示する', () => {
        render(<TileVisual terrainName="不明" />);

        expect(screen.getByText('?')).toBeInTheDocument();
    });
});
