import type { NavigationTournament } from "./types";

/** The tournaments and rounds the user plays in. Admins also receive the others. */
export function playedTournaments(navigation: NavigationTournament[]): NavigationTournament[] {
  return navigation
    .map((tournament) => ({ ...tournament, rounds: tournament.rounds.filter((round) => round.is_participant) }))
    .filter((tournament) => tournament.rounds.length > 0);
}

/** Where a user lands after opening the app. Everyone starts as a player, admins included. */
export function startPath(navigation: NavigationTournament[], isAdmin: boolean): string {
  // An admin's newest tournament can be one they do not play in, so skip those.
  const latest = (isAdmin ? playedTournaments(navigation) : navigation)[0];
  if (latest?.rounds[0]) return `/round/${latest.rounds[0].id}/entry`;
  if (isAdmin) return "/admin/players";
  return latest ? `/leaderboard/tournament/${latest.id}` : "/notifications";
}
