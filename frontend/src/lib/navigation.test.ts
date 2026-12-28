import { describe, expect, it } from "vitest";
import { playedTournaments, startPath } from "./navigation";
import type { NavigationTournament } from "./types";

function tournament(id: string, rounds: Array<[string, boolean]>): NavigationTournament {
  return {
    id,
    name: id,
    date: "2026-05-24",
    rounds: rounds.map(([roundId, is_participant], index) => ({
      id: roundId, round_number: index + 1, date: "2026-05-24", status: "open", course_name: "Course", is_participant,
    })),
  };
}

describe("startPath", () => {
  it("opens an admin who plays on their own round, not on one of others", () => {
    const navigation = [tournament("new", [["other", false]]), tournament("old", [["skipped", false], ["mine", true]])];
    expect(startPath(navigation, true)).toBe("/round/mine/entry");
  });

  it("opens an admin who does not play on the admin pages", () => {
    expect(startPath([tournament("t", [["other", false]])], true)).toBe("/admin/players");
    expect(startPath([], true)).toBe("/admin/players");
  });

  it("keeps the player start page as it was", () => {
    expect(startPath([tournament("t", [["r1", true]])], false)).toBe("/round/r1/entry");
    expect(startPath([tournament("t", [])], false)).toBe("/leaderboard/tournament/t");
    expect(startPath([], false)).toBe("/notifications");
  });
});

describe("playedTournaments", () => {
  it("leaves out rounds and tournaments the user does not play in", () => {
    const result = playedTournaments([tournament("a", [["r1", false]]), tournament("b", [["r2", true], ["r3", false]])]);
    expect(result.map((item) => [item.id, item.rounds.map((round) => round.id)])).toEqual([["b", ["r2"]]]);
  });
});
