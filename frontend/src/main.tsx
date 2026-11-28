import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import { sectorTerrain } from './features/map/mocks/sector-terrain';
import { mockIslandStatus, mockPeriodState } from './features/sector-status/mocks/sector-status';
import { mockReservationCommands } from './features/command-reservation/mocks/command-reservation';
import {
    GameSessionProvider,
    fetchPeriodState,
    fetchSectorMap,
    fetchSectorOverview,
    saveSectorCommands,
} from './features/game-session';
import { App } from './App';

const CLASSIC_REALM_ID = 8520;
const DEV_PERIOD_NO = 1;
const DEV_SECTOR_ID = 1;

const rootElement = document.getElementById('root');
if (!rootElement) throw new Error('ルート要素(#root)が見つかりません');

const root = createRoot(rootElement);

async function bootstrap() {
    if (import.meta.env.VITE_USE_MOCK === 'true') {
        root.render(
            <StrictMode>
                <GameSessionProvider
                    initialSector={sectorTerrain}
                    initialIslandStatus={mockIslandStatus}
                    initialPeriodState={mockPeriodState}
                    initialCommands={mockReservationCommands}
                >
                    <App />
                </GameSessionProvider>
            </StrictMode>
        );
        return;
    }

    const [period, overview, sectorMap] = await Promise.all([
        fetchPeriodState(CLASSIC_REALM_ID, DEV_PERIOD_NO),
        fetchSectorOverview(CLASSIC_REALM_ID, DEV_SECTOR_ID),
        fetchSectorMap(CLASSIC_REALM_ID, DEV_SECTOR_ID),
    ]);

    root.render(
        <StrictMode>
            <GameSessionProvider
                initialSector={sectorMap}
                initialIslandStatus={overview.status}
                initialPeriodState={period}
                initialCommands={overview.commands}
                onSaveCommands={async (commands) => {
                    await saveSectorCommands(CLASSIC_REALM_ID, DEV_SECTOR_ID, commands);
                }}
            >
                <App />
            </GameSessionProvider>
        </StrictMode>
    );
}

void bootstrap();
