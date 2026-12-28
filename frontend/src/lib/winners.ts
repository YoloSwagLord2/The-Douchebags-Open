import type { LeaderboardEntry, RoundStatus } from "./types";

/** A tournament is closed when it has rounds and all of them are locked. */
export function isClosed(rounds: Array<{ status: RoundStatus }>): boolean {
  return rounds.length > 0 && rounds.every((round) => round.status === "locked");
}

/** Everyone in first place; more than one only on an exact tie. Players without a score cannot win. */
export function winnersOf(entries: LeaderboardEntry[], mode: "official" | "bonus"): LeaderboardEntry[] {
  return entries.filter(
    (entry) => entry.holes_played > 0 && (mode === "official" ? entry.official_position : entry.bonus_position) === 1,
  );
}
