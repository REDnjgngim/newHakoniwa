export type InspectorType = 'map' | 'command-list' | 'sector-info' | 'log';

export type InspectorProps = {
    id: string;
    type: InspectorType;
};
