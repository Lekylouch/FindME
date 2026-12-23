// Assemble l'écran : charge les données et les distribue aux composants.
import { useEffect, useState } from "react";
import { getConnectivity, getMst, getNetwork, getPath, getStations } from "./api/client";
import { Brand } from "./components/brand/Brand";
import { CommandBar } from "./components/command/CommandBar";
import { MetroMap } from "./components/map/MetroMap";
import { ModeRail } from "./components/rail/ModeRail";
import { ConnectivityPanel } from "./components/ticket/ConnectivityPanel";
import { MstPlayer } from "./components/ticket/MstPlayer";
import { RouteTicket } from "./components/ticket/RouteTicket";
import { useAsync } from "./hooks/useAsync";
import { useConnectivityWave } from "./hooks/useConnectivityWave";
import { useMstPlayback } from "./hooks/useMstPlayback";
import { useStore } from "./store/AppStore";

export function App() {
  const { state } = useStore();
  const { mode, from, to, criterion, algo } = state;

  // Chaque donnée est redemandée quand un choix de l'utilisateur change.
  const network = useAsync(getNetwork, []);
  const stations = useAsync(getStations, []);
  const path = useAsync(from === to ? null : () => getPath(from, to, criterion), [from, to, criterion]);
  const mst = useAsync(mode === "mst" ? () => getMst(algo) : null, [mode, algo]);

  // Nombre de clics sur « Vérifier la connexité » : 0 = rien à afficher.
  const [checked, setChecked] = useState(0);
  const connectivity = useAsync(checked ? getConnectivity : null, [checked]);
  const wave = useConnectivityWave(connectivity.data);
  const playback = useMstPlayback(mst.data);

  useEffect(() => {
    if (mode !== "connectivity") setChecked(0);
  }, [mode]);

  if (network.error) return <p className="message" role="alert">Impossible de charger le plan : {network.error}. Vérifiez que le serveur Python est lancé, puis rechargez la page.</p>;
  if (!network.data || !stations.data) return <p className="message">Chargement du plan…</p>;

  return (
    <div className="app">
      {/* Haut : logo et recherche */}
      <header className="header">
        <Brand />
        <CommandBar stations={stations.data} />
      </header>
      {/* Milieu : boutons de mode et plan */}
      <main className="stage">
        <ModeRail />
        <MetroMap network={network.data} path={path.data} mst={mst.data} mstStep={playback.step} connectivity={connectivity.data} wave={wave} />
      </main>
      {/* Bas : un panneau différent selon le mode */}
      <footer className="card ticket">
        {mode === "route" && <RouteTicket path={path.data} error={path.error} network={network.data} />}
        {mode === "connectivity" && <ConnectivityPanel result={connectivity.data} error={connectivity.error} started={checked > 0} onCheck={() => setChecked((n) => n + 1)} />}
        {mode === "mst" && <MstPlayer mst={mst.data} error={mst.error} stations={network.data.stations} {...playback} />}
      </footer>
    </div>
  );
}
