import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useOutletContext } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { t } from "../lib/i18n";
import { isClosed, winnersOf } from "../lib/winners";
import { LEADERBOARD_REFRESH_MS, usePolling } from "../lib/usePolling";
import type {
  LeaderboardEntry,
  LeaderboardResponse,
  NavigationTournament,
  TournamentOverviewResponse,
} from "../lib/types";
import { LeaderboardTable } from "../components/LeaderboardTable";
import { PlayerCardModal } from "../components/PlayerCardModal";
import { ScorecardModal } from "../components/ScorecardModal";
import { RoundProgressChart } from "../components/RoundProgressChart";

function initials(name: string) {
  return name.split(" ").map((p) => p[0] ?? "").join("").slice(0, 2).toUpperCase();
}

function FeaturedLeader({ entry, winners = [], onPlayerClick }: { entry?: LeaderboardEntry; winners?: LeaderboardEntry[]; onPlayerClick: (id: string) => void }) {
  if (!entry) return null;
  return (
    <section className="featured-leader">
      <div className="featured-leader__media">
        {entry.feature_photo_url ? (
          <img alt={entry.player_name} src={entry.feature_photo_url} onClick={() => onPlayerClick(entry.player_id)} style={{ cursor: "pointer" }} />
        ) : (
          <div className="featured-leader__placeholder" onClick={() => onPlayerClick(entry.player_id)} style={{ cursor: "pointer" }}>{entry.player_name.slice(0, 1)}</div>
        )}
      </div>
      <div className="featured-leader__copy">
        <p className="eyebrow">{winners.length > 1 ? t('leaderboard.sharedWinners') : winners.length === 1 ? t('leaderboard.winner') : t('leaderboard.currentLeader')}</p>
        <h2>{winners.length > 1 ? winners.map((item) => item.player_name).join(" & ") : entry.player_name}</h2>
        <div className="featured-leader__stats">
          <span>{t('leaderboard.gross')} {entry.gross_strokes}</span>
          <span>{t('leaderboard.net')} {entry.net_strokes}</span>
          <span>{t('leaderboard.official')} {entry.official_stableford}</span>
          <span>{t('leaderboard.bonus')} {entry.bonus_points}</span>
        </div>
      </div>
    </section>
  );
}

function displayRoundName(round: { round_number: number; name?: string | null }) {
  return round.name?.trim() || `Round ${round.round_number}`;
}

function RoundMatrix({ overview, mode, onPlayerClick, onScoreClick }: { overview: TournamentOverviewResponse; mode: "official" | "bonus"; onPlayerClick: (id: string) => void; onScoreClick: (playerId: string, roundId: string) => void }) {
  const title = `${t('nav.board')} — ${mode === "official" ? "Stableford" : "Bonus"}`;
  if (overview.rounds.length === 0) {
    return (
      <section className="detail-panel">
        <p className="eyebrow">{title}</p>
        <p style={{ margin: "0.5rem 0 0", color: "var(--text-muted, #8899aa)" }}>
          {t('leaderboard.noRoundsYet')}
        </p>
      </section>
    );
  }
  if (overview.entries.length === 0) {
    return (
      <section className="detail-panel">
        <p className="eyebrow">{title}</p>
        <p style={{ margin: "0.5rem 0 0", color: "var(--text-muted, #8899aa)" }}>
          {t('leaderboard.noPlayersYet')}
        </p>
      </section>
    );
  }
  return (
    <section className="detail-panel">
      <p className="eyebrow">{title}</p>
      <div style={{ overflowX: "auto" }}>
        <table className="round-matrix__table">
          <thead>
            <tr>
              <th style={{ textAlign: "left", paddingLeft: "0.25rem" }}>#</th>
              <th className="round-matrix__player-col">{t('leaderboard.player')}</th>
              {overview.rounds.map((r) => (
                <th key={r.id}>
                  {displayRoundName(r)}
                  <br />
                  <small>{r.course_name}</small>
                </th>
              ))}
              <th>{t('leaderboard.total')}</th>
            </tr>
          </thead>
          <tbody>
            {overview.entries.map((entry, pos) => (
              <tr key={entry.player_id}>
                <td style={{ textAlign: "center", color: "var(--text-muted, #8899aa)", fontSize: "0.8rem" }}>
                  {pos + 1}
                </td>
                <td className="round-matrix__player-col">
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
                    {entry.avatar_url ? (
                      <img alt={entry.player_name} className="leaderboard-avatar" src={entry.avatar_url} style={{ width: 28, height: 28, cursor: "pointer" }} onClick={() => onPlayerClick(entry.player_id)} />
                    ) : (
                      <div className="leaderboard-avatar leaderboard-avatar--fallback" style={{ width: 28, height: 28, fontSize: "0.65rem", cursor: "pointer" }} onClick={() => onPlayerClick(entry.player_id)}>
                        {initials(entry.player_name)}
                      </div>
                    )}
                    <span>{entry.player_name}</span>
                  </div>
                </td>
                {entry.round_results.map((result) => (
                  <td key={result.round_id} style={{ textAlign: "center" }}>
                    {result.holes_played === 0 ? (
                      <span style={{ color: "var(--text-muted, #8899aa)" }}>—</span>
                    ) : (
                      <button
                        type="button"
                        className="round-matrix__score-btn"
                        onClick={() => onScoreClick(entry.player_id, result.round_id)}
                      >
                        {result.stableford}
                      </button>
                    )}
                  </td>
                ))}
                <td style={{ textAlign: "center" }}>
                  <strong>{entry.total_stableford || "—"}</strong>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function LeaderboardIndexPage() {
  const { token } = useAuth();
  const { navigation } = useOutletContext<{ navigation: NavigationTournament[] }>();
  const [selectedId, setSelectedId] = useState("");
  const [overview, setOverview] = useState<TournamentOverviewResponse | null>(null);
  const [overviewLoading, setOverviewLoading] = useState(false);
  const [data, setData] = useState<LeaderboardResponse | null>(null);
  const [mode, setMode] = useState<"official" | "bonus">("official");
  const [activePlayerId, setActivePlayerId] = useState<string | null>(null);
  const [scorecardTarget, setScorecardTarget] = useState<{ playerId: string; roundId: string } | null>(null);
  const [chartOpen, setChartOpen] = useState(false);

  // Auto-select the first (latest) tournament once navigation loads
  useEffect(() => {
    if (navigation.length > 0 && !selectedId) {
      setSelectedId(navigation[0].id);
    }
  }, [navigation, selectedId]);

  // Each load gets a number; an answer is used only if no newer load started
  // since, so a slow response for a previous tournament cannot overwrite this one.
  const loadIdRef = useRef(0);
  const load = useCallback((reset: boolean) => {
    if (!token || !selectedId) return;
    const loadId = ++loadIdRef.current;
    const isCurrent = () => loadIdRef.current === loadId;
    if (reset) {
      setOverview(null);
      setData(null);
      setOverviewLoading(true);
    }
    api.tournamentOverview(selectedId, token)
      .then((next) => isCurrent() && setOverview(next))
      .catch(() => undefined)
      .finally(() => isCurrent() && setOverviewLoading(false));
    api.tournamentLeaderboard(selectedId, token)
      .then((next) => isCurrent() && setData(next))
      .catch(() => undefined);
  }, [selectedId, token]);

  useEffect(() => {
    load(true);
  }, [load]);

  // Keep standings live for spectators without a manual reload.
  usePolling(() => load(false), LEADERBOARD_REFRESH_MS, Boolean(token && selectedId));

  const entries = mode === "official" ? data?.official_entries ?? [] : data?.bonus_entries ?? [];
  const leader = useMemo(() => entries[0], [entries]);
  // Once every round is locked the leader is the winner.
  const winners = overview && isClosed(overview.rounds) ? winnersOf(entries, mode) : [];
  const selectedTournament = navigation.find((t) => t.id === selectedId);

  return (
    <div className="stack-layout">
      <PlayerCardModal playerId={activePlayerId} onClose={() => setActivePlayerId(null)} />
      <ScorecardModal
        roundId={scorecardTarget?.roundId ?? null}
        playerId={scorecardTarget?.playerId ?? null}
        onClose={() => setScorecardTarget(null)}
      />
      <section className="masthead-panel">
        <div>
          <p className="eyebrow">{t('leaderboard.tournamentLeaderboard')}</p>
          <div className="masthead-tournament-picker">
            <span className="masthead-tournament-picker__name">
              {overview?.tournament_name ?? selectedTournament?.name ?? "Leaderboard"}
            </span>
            <span className="masthead-tournament-picker__arrow">▾</span>
            <select
              className="masthead-tournament-picker__select"
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              aria-label={t('leaderboard.selectEvent')}
            >
              {navigation.length === 0 && <option value="">{t('leaderboard.noTournaments')}</option>}
              {navigation.map((item) => (
                <option key={item.id} value={item.id}>{item.name}</option>
              ))}
            </select>
          </div>
        </div>
        <div className="leaderboard-masthead-controls">
          <div className="segmented-control">
            <button
              className={mode === "official" ? "is-active" : ""}
              onClick={() => setMode("official")}
              type="button"
            >
              Stableford
            </button>
            <button
              className={mode === "bonus" ? "is-active" : ""}
              onClick={() => setMode("bonus")}
              type="button"
            >
              Bonus
            </button>
          </div>
          {entries.length > 0 && overview && overview.rounds.length > 0 && (
            <button
              type="button"
              className="button-secondary icon-button progress-chart-trigger"
              aria-label="Show STB progression chart"
              title="STB progression"
              onClick={() => setChartOpen(true)}
            >
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="3 17 9 11 13 15 21 7" />
                <polyline points="14 7 21 7 21 14" />
              </svg>
            </button>
          )}
        </div>
      </section>
      {chartOpen && token && overview && overview.rounds.length > 0 && (
        <RoundProgressChart
          rounds={overview.rounds.map((r) => ({
            id: r.id,
            label: (r.name?.trim() || `Round ${r.round_number}`) + ` · ${r.course_name}`,
          }))}
          token={token}
          entries={entries}
          onClose={() => setChartOpen(false)}
        />
      )}

      {!selectedId ? (
        <section className="detail-panel">
          <p style={{ margin: 0, color: "var(--text-muted, #8899aa)" }}>
            {t('leaderboard.selectToView')}
          </p>
        </section>
      ) : overviewLoading ? (
        <section className="detail-panel">
          <p style={{ margin: 0, color: "var(--text-muted, #8899aa)" }}>{t('leaderboard.loading')}</p>
        </section>
      ) : overview ? (
        <>
          <RoundMatrix overview={overview} mode={mode} onPlayerClick={setActivePlayerId} onScoreClick={(playerId, roundId) => setScorecardTarget({ playerId, roundId })} />
          {entries.length > 0 && (
            <>
              <FeaturedLeader entry={leader} winners={winners} onPlayerClick={setActivePlayerId} />
              <LeaderboardTable entries={entries} mode={mode} onPlayerClick={setActivePlayerId} />
            </>
          )}
        </>
      ) : (
        <section className="detail-panel">
          <p style={{ margin: 0, color: "var(--text-muted, #8899aa)" }}>
            {t('leaderboard.loadError')}
          </p>
        </section>
      )}
    </div>
  );
}
