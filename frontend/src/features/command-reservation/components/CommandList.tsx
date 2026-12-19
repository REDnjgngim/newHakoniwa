import { memo, useCallback, useRef, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react';
import type { ReservationCommand } from '../types';
import type { CommandDefinition } from '../command-definition-types';
import type { ObjectResolver, SectorData, TerrainDefinition } from '@/shared/terrain-types';
import type { SectorSearchOption } from './SectorSearchSelect';
import { CommandListItem } from './CommandListItem';
import { CommandDetailEditor } from './CommandDetailEditor';
import { mapReorderIndicesToIds } from '../command-list-reorder';
import { useCommandReorder } from '../hooks/use-command-reorder';
import { useCommandListAnimation } from '../hooks/use-command-list-animation';

export type CommandListProps = {
    commands: ReservationCommand[];
    terrain?: SectorData;
    commandDefinitions?: readonly CommandDefinition[];
    terrainDefinitions?: readonly TerrainDefinition[];
    resolveObject?: ObjectResolver;
    expandedIds: Set<string>;
    focusedId: string | null;
    sectorOptions?: SectorSearchOption[];
    renderDetail?: (command: ReservationCommand) => ReactNode;
    onToggleExpand: (id: string) => void;
    onSelectCommand: (command: ReservationCommand | null) => void;
    onUpdateCommand: (id: string, partial: Partial<ReservationCommand>) => void;
    onDeleteCommand: (id: string) => void;
    onReorderCommands: (fromId: string, toId: string | null) => void;
};

type RowDragVisualState = 'idle' | 'dragging-self' | 'settling-self' | 'dragging-other' | 'settling-other';

const ROW_DRAG_CLASS_MAP: Record<RowDragVisualState, string> = {
    idle: 'relative touch-pan-y z-10',
    'dragging-self': 'relative touch-pan-y z-20 opacity-90 shadow-xl transition-none',
    'settling-self': 'relative touch-pan-y z-20 opacity-95',
    'dragging-other': 'pointer-events-none relative touch-pan-y z-10 transition-transform duration-150 ease-out',
    'settling-other': 'relative touch-pan-y z-10 transition-transform duration-150 ease-out',
};

type CommandListRowItemProps = {
    command: ReservationCommand;
    index: number;
    rowDragState: RowDragVisualState;
    terrain?: SectorData;
    commandDefinitions?: readonly CommandDefinition[];
    terrainDefinitions?: readonly TerrainDefinition[];
    resolveObject?: ObjectResolver;
    displayOrder: number;
    isExpanded: boolean;
    isFocused: boolean;
    sectorOptions?: SectorSearchOption[];
    setRowRef: (id: string, el: HTMLDivElement | null) => void;
    setItemRef: (id: string, el: HTMLDivElement | null) => void;
    registerRow: (index: number, el: HTMLElement | null) => void;
    onRowPointerDown: (event: ReactPointerEvent<HTMLElement>, index: number) => void;
    onToggleExpand: (id: string) => void;
    onSelectCommand: (command: ReservationCommand) => void;
    onUpdateCommand: (id: string, partial: Partial<ReservationCommand>) => void;
    onDeleteCommand: (id: string) => void;
};

const CommandListRowItem = memo(function CommandListRowItem({
    command,
    index,
    rowDragState,
    terrain,
    commandDefinitions,
    terrainDefinitions,
    resolveObject,
    displayOrder,
    isExpanded,
    isFocused,
    sectorOptions,
    setRowRef,
    setItemRef,
    registerRow,
    onRowPointerDown,
    onToggleExpand,
    onSelectCommand,
    onUpdateCommand,
    onDeleteCommand,
}: CommandListRowItemProps) {
    const handleRowRef = useCallback(
        (el: HTMLDivElement | null) => {
            setRowRef(command.id, el);
            registerRow(index, el);
        },
        [command.id, index, registerRow, setRowRef]
    );

    const handleItemRef = useCallback(
        (el: HTMLDivElement | null) => {
            setItemRef(command.id, el);
        },
        [command.id, setItemRef]
    );

    const handlePointerDown = useCallback(
        (event: ReactPointerEvent<HTMLDivElement>) => {
            onRowPointerDown(event, index);
        },
        [index, onRowPointerDown]
    );

    const handleToggleExpand = useCallback(() => {
        onToggleExpand(command.id);
    }, [command.id, onToggleExpand]);

    const handleSelect = useCallback(() => {
        onSelectCommand(command);
    }, [command, onSelectCommand]);

    const handleDelete = useCallback(() => {
        onDeleteCommand(command.id);
    }, [command.id, onDeleteCommand]);

    const renderDetail = useCallback(
        (cmd: ReservationCommand) => (
            <CommandDetailEditor
                command={cmd}
                onUpdate={(updated) => onUpdateCommand(cmd.id, updated)}
                sectorOptions={sectorOptions}
                commandDefinitions={commandDefinitions}
                terrain={terrain}
                terrainDefinitions={terrainDefinitions}
                resolveObject={resolveObject}
            />
        ),
        [sectorOptions, onUpdateCommand, commandDefinitions, terrain, terrainDefinitions, resolveObject]
    );

    return (
        <div
            ref={handleRowRef}
            data-command-row-index={index}
            onPointerDown={handlePointerDown}
            className={ROW_DRAG_CLASS_MAP[rowDragState]}
        >
            <div ref={handleItemRef}>
                <CommandListItem
                    command={command}
                    terrain={terrain}
                    terrainDefinitions={terrainDefinitions}
                    resolveObject={resolveObject}
                    displayOrder={displayOrder}
                    isExpanded={isExpanded}
                    isFocused={isFocused}
                    renderDetail={renderDetail}
                    onToggleExpand={handleToggleExpand}
                    onSelect={handleSelect}
                    onDelete={handleDelete}
                />
            </div>
        </div>
    );
});

export function CommandList({
    commands,
    terrain,
    commandDefinitions,
    terrainDefinitions,
    resolveObject,
    expandedIds,
    focusedId,
    sectorOptions,
    onToggleExpand,
    onSelectCommand,
    onUpdateCommand,
    onDeleteCommand,
    onReorderCommands,
}: CommandListProps) {
    const handleReorder = useCallback(
        (fromIndex: number, toIndex: number) => {
            const result = mapReorderIndicesToIds(commands, fromIndex, toIndex);
            if (!result) return;
            onReorderCommands(result.fromId, result.toId);
        },
        [commands, onReorderCommands]
    );

    const viewportRef = useRef<HTMLDivElement | null>(null);
    const listContainerRef = useRef<HTMLDivElement | null>(null);
    const placeholderRef = useRef<HTMLDivElement | null>(null);

    const { draggingIndex, dragPhase, placeholderInitialTop, placeholderHeight, registerRow, handlePointerDown } =
        useCommandReorder({
            itemCount: commands.length,
            viewportElementRef: viewportRef,
            listContainerElementRef: listContainerRef,
            placeholderElementRef: placeholderRef,
            onReorder: handleReorder,
        });

    const isReorderActive = dragPhase !== 'idle';

    const { visibleExitingItems, minContainerHeight, setRowRef, setItemRef, setExitingRef } = useCommandListAnimation({
        commands,
        listContainerRef,
        viewportRef,
        isReorderActive,
    });

    const handleRowSelect = useCallback(
        (command: ReservationCommand) => {
            if (focusedId === command.id) {
                onSelectCommand(null);
            } else {
                onSelectCommand(command);
            }
        },
        [focusedId, onSelectCommand]
    );

    return (
        <div
            ref={viewportRef}
            data-testid="command-list-container"
            className={`flex-1 overflow-x-hidden overflow-y-auto p-2 contain-[layout_paint] select-none ${
                dragPhase === 'dragging' ? 'cursor-grabbing' : ''
            }`}
        >
            <div
                ref={listContainerRef}
                className="relative"
                style={minContainerHeight !== undefined ? { minHeight: minContainerHeight } : undefined}
            >
                {visibleExitingItems.map((item) => (
                    <div
                        key={`exiting-${item.command.id}`}
                        ref={(el) => setExitingRef(item.command.id, el)}
                        data-exiting-command-id={item.command.id}
                        className="pointer-events-none absolute inset-x-0 z-0 origin-center"
                        style={{ top: item.top, height: item.height }}
                        aria-hidden="true"
                    >
                        <CommandListItem
                            command={item.command}
                            terrain={terrain}
                            terrainDefinitions={terrainDefinitions}
                            resolveObject={resolveObject}
                            displayOrder={item.displayOrder}
                            isExpanded={false}
                            isFocused={false}
                            renderDetail={() => null}
                            onToggleExpand={() => {}}
                            onSelect={() => {}}
                            onDelete={() => {}}
                        />
                    </div>
                ))}

                {dragPhase === 'dragging' && placeholderInitialTop !== null && placeholderHeight !== null && (
                    <div
                        ref={placeholderRef}
                        data-testid="drag-target-placeholder"
                        className="pointer-events-none absolute inset-x-0 top-0 z-0 rounded border-2 border-dashed border-slate-500/50 bg-slate-900/30 transition-transform duration-150 ease-out"
                        style={{
                            height: placeholderHeight,
                            transform: `translate3d(0, ${placeholderInitialTop}px, 0)`,
                        }}
                    />
                )}

                {commands.length === 0 && visibleExitingItems.length === 0 ? (
                    <div className="py-12 text-center text-sm text-slate-400">予約されたコマンドはありません</div>
                ) : (
                    commands.map((cmd, index) => {
                        let rowDragState: RowDragVisualState = 'idle';
                        if (isReorderActive) {
                            if (index === draggingIndex) {
                                rowDragState = dragPhase === 'dragging' ? 'dragging-self' : 'settling-self';
                            } else {
                                rowDragState = dragPhase === 'dragging' ? 'dragging-other' : 'settling-other';
                            }
                        }

                        return (
                            <CommandListRowItem
                                key={cmd.id}
                                command={cmd}
                                index={index}
                                rowDragState={rowDragState}
                                terrain={terrain}
                                commandDefinitions={commandDefinitions}
                                terrainDefinitions={terrainDefinitions}
                                resolveObject={resolveObject}
                                displayOrder={index + 1}
                                isExpanded={expandedIds.has(cmd.id)}
                                isFocused={focusedId === cmd.id}
                                sectorOptions={sectorOptions}
                                setRowRef={setRowRef}
                                setItemRef={setItemRef}
                                registerRow={registerRow}
                                onRowPointerDown={handlePointerDown}
                                onToggleExpand={onToggleExpand}
                                onSelectCommand={handleRowSelect}
                                onUpdateCommand={onUpdateCommand}
                                onDeleteCommand={onDeleteCommand}
                            />
                        );
                    })
                )}
            </div>
        </div>
    );
}
