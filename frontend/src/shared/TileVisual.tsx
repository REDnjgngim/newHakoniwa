import type { ObjectDisplay } from './terrain-types';

export type TileVisualProps = {
    terrainImage?: string;
    terrainName: string;
    objectDisplays?: readonly ObjectDisplay[];
    /** コンテナのサイズ・見た目用クラス（例: size-8, size-5） */
    className?: string;
};

/**
 * 背景の地形画像の上にオブジェクト画像を layerId 昇順で重ね描きする共通マス表示コンポーネント。
 * マップ Canvas の描画順と視覚表現を一致させる。
 */
export function TileVisual({ terrainImage, terrainName, objectDisplays = [], className = 'size-8' }: TileVisualProps) {
    const hasAnyVisual = Boolean(terrainImage) || objectDisplays.length > 0;
    const topObject = objectDisplays.at(-1);
    const label = topObject ? `地形:${terrainName} / ${topObject.name}` : `地形:${terrainName}`;

    if (!hasAnyVisual) {
        return (
            <div aria-label={label} className={`relative flex shrink-0 items-center justify-center ${className}`}>
                <span className="text-xs text-cyan-200/70">?</span>
            </div>
        );
    }

    const seenCounts = new Map<string, number>();

    return (
        <div role="img" aria-label={label} className={`relative shrink-0 overflow-hidden ${className}`}>
            {terrainImage && (
                <img
                    src={terrainImage}
                    alt={terrainName}
                    draggable={false}
                    className="pointer-events-none absolute inset-0 size-full object-contain [image-rendering:pixelated]"
                />
            )}
            {objectDisplays.map((obj) => {
                const count = seenCounts.get(obj.imageKey) ?? 0;
                seenCounts.set(obj.imageKey, count + 1);
                const key = count === 0 ? obj.imageKey : `${obj.imageKey}#${count}`;

                return obj.image ? (
                    <img
                        key={key}
                        src={obj.image}
                        alt={obj.name}
                        draggable={false}
                        className="pointer-events-none absolute inset-0 size-full object-contain [image-rendering:pixelated]"
                    />
                ) : (
                    <span
                        key={key}
                        className="pointer-events-none absolute inset-0.5 flex items-center justify-center border border-sky-400/80 bg-slate-900/55 text-[10px] leading-none font-bold text-sky-100"
                    >
                        {obj.shortLabel}
                    </span>
                );
            })}
        </div>
    );
}
