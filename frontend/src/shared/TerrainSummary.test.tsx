import { render, screen } from '@testing-library/react';
import { TerrainSummary } from './TerrainSummary';

describe('TerrainSummary', () => {
    it('オブジェクト未指定時は従来通り地形名と地形画像を表示する', () => {
        render(
            <TerrainSummary
                coord={{ x: 1, y: 2 }}
                terrain={{ name: '平地', image: '/plains.gif' }}
                sectorName="テスト島"
            />
        );

        expect(screen.getByText('(1,2) 平地')).toBeInTheDocument();
        expect(screen.getByText('テスト島')).toBeInTheDocument();
        const img = screen.getByRole('img', { name: '平地' });
        expect(img).toHaveAttribute('src', '/plains.gif');
    });

    it('scaleText 付きの都市オブジェクトがある場合は都市名と規模を表示する', () => {
        render(
            <TerrainSummary
                coord={{ x: 2, y: 2 }}
                terrain={{ name: '平地', image: '/plains.gif' }}
                objectDisplay={{
                    imageKey: 'town_city',
                    name: '都市',
                    image: '/city.gif',
                    scaleText: '12,000人',
                    shortLabel: '都',
                }}
                sectorName="テスト島"
            />
        );

        expect(screen.getByText('(2,2) 都市 (12,000人)')).toBeInTheDocument();
        const img = screen.getByRole('img', { name: '都市' });
        expect(img).toHaveAttribute('src', '/city.gif');
    });

    it('scaleText 付きの森オブジェクトがある場合は森名と規模を表示する', () => {
        render(
            <TerrainSummary
                coord={{ x: 5, y: 4 }}
                terrain={{ name: '平地', image: '/plains.gif' }}
                objectDisplay={{
                    imageKey: 'woods',
                    name: '森',
                    image: '/woods.gif',
                    scaleText: '500本',
                    shortLabel: '森',
                }}
            />
        );

        expect(screen.getByText('(5,4) 森 (500本)')).toBeInTheDocument();
        expect(screen.getByText('所属不明')).toBeInTheDocument();
    });

    it('scaleText 無しの海底油田オブジェクトがある場合は規模括弧なしで表示する', () => {
        render(
            <TerrainSummary
                coord={{ x: 1, y: 2 }}
                terrain={{ name: '海', image: '/sea.gif' }}
                objectDisplay={{
                    imageKey: 'oil_field',
                    name: '海底油田',
                    image: '/oil.gif',
                    shortLabel: '油',
                }}
            />
        );

        expect(screen.getByText('(1,2) 海底油田')).toBeInTheDocument();
        const img = screen.getByRole('img', { name: '海底油田' });
        expect(img).toHaveAttribute('src', '/oil.gif');
    });

    it('objectDisplays が複数ある場合は地形の上に全レイヤーを重ね、テキストは最上位オブジェクトを表示する', () => {
        const { container } = render(
            <TerrainSummary
                coord={{ x: 3, y: 4 }}
                terrain={{ name: '平地', image: '/plains.gif' }}
                objectDisplays={[
                    {
                        imageKey: 'woods',
                        name: '森',
                        image: '/woods.gif',
                        scaleText: '500本',
                        shortLabel: '森',
                    },
                    {
                        imageKey: 'town_city',
                        name: '都市',
                        image: '/city.gif',
                        scaleText: '12,000人',
                        shortLabel: '都',
                    },
                ]}
                sectorName="テスト島"
            />
        );

        expect(screen.getByText('(3,4) 都市 (12,000人)')).toBeInTheDocument();
        const images = Array.from(container.querySelectorAll('img'));
        expect(images.map((img) => img.getAttribute('src'))).toEqual(['/plains.gif', '/woods.gif', '/city.gif']);
    });

    it('objectDisplay.image が未設定の場合は地形画像の上に shortLabel を重ねて表示する', () => {
        render(
            <TerrainSummary
                coord={{ x: 0, y: 0 }}
                terrain={{ name: '海', image: '/sea.gif' }}
                objectDisplay={{
                    imageKey: 'oil_field',
                    name: '海底油田',
                    shortLabel: '油',
                }}
            />
        );

        expect(screen.getByAltText('海')).toHaveAttribute('src', '/sea.gif');
        expect(screen.getByText('油')).toBeInTheDocument();
    });
});
