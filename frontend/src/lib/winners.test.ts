import { describe, expect, it } from "vitest";
import type { LeaderboardEntry } from "./types";
import { isClosed, winnersOf } from "./winners";

const entry = (player_name: string, official_position: number, bonus_position: number, holes_played = 9) =>
  ({ player_name, official_position, bonus_position, holes_played }) as LeaderboardEntry;

describe("isClosed", () => {
  it("needs at least one round and all rounds locked", () => {
    expect(isClosed([])).toBe(false);
    expect(isClosed([{ status: "locked" }, { status: "open" }])).toBe(false);
    expect(isClosed([{ status: "locked" }, { status: "locked" }])).toBe(true);
  });
});

describe("winnersOf", () => {
  const names = (entries: LeaderboardEntry[], mode: "official" | "bonus") => winnersOf(entries, mode).map((item) => item.player_name);

  it("uses the position of the chosen ranking", () => {
    const entries = [entry("Sjoerd", 1, 2), entry("Tjarco", 2, 1)];
    expect(names(entries, "official")).toEqual(["Sjoerd"]);
    expect(names(entries, "bonus")).toEqual(["Tjarco"]);
  });

  it("returns everyone on an exact tie", () => {
    expect(names([entry("A", 1, 1), entry("B", 1, 1), entry("C", 3, 3)], "official")).toEqual(["A", "B"]);
  });

  it("has no winner when nobody played", () => {
    expect(names([entry("A", 1, 1, 0)], "official")).toEqual([]);
  });
});
