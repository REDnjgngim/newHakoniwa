import { render, screen } from '@testing-library/react';
import { resolveClassicObject } from '@/realms/classic';
import type { SectorData, TerrainDefinition } from '@/shared/terrain-types';
import { TerrainIcon } from './TerrainIcon';

const terrainDefinitions: TerrainDefinition[] = [
    { type: 'plains', name: '平地', image: '/plains.gif' },
    { type: 'sea', name: '海', image: '/sea.gif' },
];

const sectorWithObjects: SectorData = {
    sectorId: 1,
    mapWidth: 2,
    mapHeight: 1,
    terrainGrid: [[{ type: 'sea' }, { type: 'plains' }]],
    objects: [
        { id: 'obj-top', coordinate: { x: 1, y: 0 }, layerId: 2, objectType: 'town', scale: 12000 },
        { id: 'obj-base', coordinate: { x: 1, y: 0 }, layerId: 1, objectType: 'woods', scale: 500 },
    ],
    units: [],
};

describe('TerrainIcon', () => {
    it('座標上の地形とオブジェクトを layerId 昇順で重ねて表示する', () => {
        const { container } = render(
            <TerrainIcon
                coordinate={{ x: 1, y: 0 }}
                terrain={sectorWithObjects}
                terrainDefinitions={terrainDefinitions}
                resolveObject={resolveClassicObject}
            />
        );

        const images = Array.from(container.querySelectorAll('img'));
        expect(images).toHaveLength(3);
        expect(images[0]).toHaveAttribute('src', '/plains.gif');
        expect(images[1]).toHaveAttribute('alt', '森');
        expect(images[2]).toHaveAttribute('alt', '都市');
        expect(screen.getByRole('img', { name: '地形:平地 / 都市' })).toBeInTheDocument();
    });

    it('オブジェクトが存在しない座標や resolveObject 未指定時は地形のみを表示する', () => {
        const { container } = render(
            <TerrainIcon
                coordinate={{ x: 0, y: 0 }}
                terrain={sectorWithObjects}
                terrainDefinitions={terrainDefinitions}
                resolveObject={resolveClassicObject}
            />
        );

        const images = Array.from(container.querySelectorAll('img'));
        expect(images).toHaveLength(1);
        expect(images[0]).toHaveAttribute('src', '/sea.gif');
    });
});
