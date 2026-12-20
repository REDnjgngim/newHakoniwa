import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import { GameSessionProvider, apiDataSource, mockDataSource } from './features/game-session';
import { App } from './App';

const rootElement = document.getElementById('root');
if (!rootElement) throw new Error('ルート要素(#root)が見つかりません');

const root = createRoot(rootElement);
const dataSource = import.meta.env.VITE_USE_MOCK === 'true' ? mockDataSource : apiDataSource;

async function bootstrap() {
    const initialSession = await dataSource.load();

    root.render(
        <StrictMode>
            <GameSessionProvider
                initialSector={initialSession.sectorTerrain}
                initialSectorStatus={initialSession.sectorStatus}
                initialPeriodState={initialSession.periodState}
                initialCommands={initialSession.commands}
                initialSectorOptions={initialSession.sectorOptions}
                initialCommandDefinitions={initialSession.commandDefinitions}
                initialTerrainDefinitions={initialSession.terrainDefinitions}
                onSaveCommands={dataSource.saveCommands}
                onDebugAdvanceTurn={dataSource.debugAdvanceTurn}
                onDebugReset={dataSource.debugReset}
                onLoadLogs={dataSource.loadLogs}
            >
                <App />
            </GameSessionProvider>
        </StrictMode>
    );
}

void bootstrap();
