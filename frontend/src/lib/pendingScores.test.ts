import { beforeEach, describe, expect, it, vi } from "vitest";
import { APIError } from "./api";
import { flushPendingScores, isRetryableSaveError, pendingScoresFor, queueScore } from "./pendingScores";
import type { ScorecardResponse } from "./types";

function memoryStorage() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => void data.set(key, value),
    removeItem: (key: string) => void data.delete(key),
  };
}

const response = { holes: [] } as unknown as ScorecardResponse;
let storage: ReturnType<typeof memoryStorage>;

beforeEach(() => {
  storage = memoryStorage();
});

describe("queueScore", () => {
  it("keeps scores per round and per user", () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);
    queueScore({ roundId: "r2", userId: "u1", holeId: "h1", strokes: 5 }, storage);
    queueScore({ roundId: "r1", userId: "u2", holeId: "h1", strokes: 6 }, storage);

    expect(pendingScoresFor("r1", "u1", storage).map((item) => item.strokes)).toEqual([4]);
    expect(pendingScoresFor("r2", "u1", storage).map((item) => item.strokes)).toEqual([5]);
  });

  it("replaces an older score for the same hole", () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 7 }, storage);

    expect(pendingScoresFor("r1", "u1", storage).map((item) => item.strokes)).toEqual([7]);
  });

  it("ignores unreadable stored data", () => {
    storage.setItem("dbo-pending-scores", "{not json");
    expect(pendingScoresFor("r1", "u1", storage)).toEqual([]);

    storage.setItem("dbo-pending-scores", JSON.stringify([{ roundId: "r1" }, "junk"]));
    expect(pendingScoresFor("r1", "u1", storage)).toEqual([]);
  });
});

describe("flushPendingScores", () => {
  it("does not call the server when nothing is queued", async () => {
    const send = vi.fn();
    expect(await flushPendingScores("r1", "u1", send, storage)).toEqual({ status: "empty" });
    expect(send).not.toHaveBeenCalled();
  });

  it("sends all queued scores of the round in one request and clears them", async () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);
    queueScore({ roundId: "r1", userId: "u1", holeId: "h2", strokes: 5 }, storage);
    queueScore({ roundId: "r2", userId: "u1", holeId: "h9", strokes: 3 }, storage);
    const send = vi.fn().mockResolvedValue(response);

    const result = await flushPendingScores("r1", "u1", send, storage);

    expect(result).toEqual({ status: "sent", response });
    expect(send).toHaveBeenCalledTimes(1);
    expect(send).toHaveBeenCalledWith([
      { hole_id: "h1", strokes: 4 },
      { hole_id: "h2", strokes: 5 },
    ]);
    expect(pendingScoresFor("r1", "u1", storage)).toEqual([]);
    expect(pendingScoresFor("r2", "u1", storage)).toHaveLength(1);
  });

  it("keeps the scores when there is no connection", async () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);
    const send = vi.fn().mockRejectedValue(new TypeError("Failed to fetch"));

    expect(await flushPendingScores("r1", "u1", send, storage)).toEqual({ status: "offline" });
    expect(pendingScoresFor("r1", "u1", storage)).toHaveLength(1);
  });

  it("keeps the scores when the server is down or the login expired", async () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);

    for (const status of [500, 502, 401]) {
      const send = vi.fn().mockRejectedValue(new APIError(status, "nope"));
      expect(await flushPendingScores("r1", "u1", send, storage)).toEqual({ status: "offline" });
    }
    expect(pendingScoresFor("r1", "u1", storage)).toHaveLength(1);
  });

  it("drops the scores and reports why when the server refuses them", async () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage);
    const send = vi.fn().mockRejectedValue(new APIError(403, "Round is locked"));

    expect(await flushPendingScores("r1", "u1", send, storage)).toEqual({
      status: "rejected",
      message: "Round is locked",
    });
    expect(pendingScoresFor("r1", "u1", storage)).toEqual([]);
  });

  it("keeps a score that was changed while the request was in flight", async () => {
    queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 4 }, storage, 1000);
    const send = vi.fn().mockImplementation(async () => {
      queueScore({ roundId: "r1", userId: "u1", holeId: "h1", strokes: 6 }, storage, 2000);
      return response;
    });

    await flushPendingScores("r1", "u1", send, storage);

    expect(pendingScoresFor("r1", "u1", storage).map((item) => item.strokes)).toEqual([6]);
  });
});

describe("isRetryableSaveError", () => {
  it("treats network errors and 5xx as retryable, 4xx as final", () => {
    expect(isRetryableSaveError(new TypeError("Failed to fetch"))).toBe(true);
    expect(isRetryableSaveError(new APIError(503, "down"))).toBe(true);
    expect(isRetryableSaveError(new APIError(403, "locked"))).toBe(false);
    expect(isRetryableSaveError(new APIError(422, "bad hole"))).toBe(false);
  });
});
