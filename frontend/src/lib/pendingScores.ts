import { APIError } from "./api";
import type { ScorecardResponse } from "./types";

/**
 * Scores that are saved on the phone but not yet confirmed by the server.
 * Every save goes through this queue, so a score entered without reception is
 * kept (also across a page reload) and sent as soon as the connection is back.
 */
export interface PendingScore {
  roundId: string;
  userId: string;
  holeId: string;
  strokes: number;
  queuedAt: number;
}

export type FlushResult =
  | { status: "empty" }
  | { status: "sent"; response: ScorecardResponse }
  | { status: "offline" }
  | { status: "rejected"; message: string };

type ScoreStorage = Pick<Storage, "getItem" | "setItem" | "removeItem">;

const STORAGE_KEY = "dbo-pending-scores";

function isPendingScore(value: unknown): value is PendingScore {
  if (!value || typeof value !== "object") return false;
  const item = value as Record<string, unknown>;
  return (
    typeof item.roundId === "string" &&
    typeof item.userId === "string" &&
    typeof item.holeId === "string" &&
    typeof item.strokes === "number" &&
    typeof item.queuedAt === "number"
  );
}

function readAll(storage: ScoreStorage): PendingScore[] {
  try {
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter(isPendingScore) : [];
  } catch {
    return [];
  }
}

function writeAll(items: PendingScore[], storage: ScoreStorage) {
  try {
    if (items.length === 0) storage.removeItem(STORAGE_KEY);
    else storage.setItem(STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Storage full or blocked: the score is still sent while the page stays open.
  }
}

export function pendingScoresFor(roundId: string, userId: string, storage: ScoreStorage = window.localStorage): PendingScore[] {
  return readAll(storage).filter((item) => item.roundId === roundId && item.userId === userId);
}

/** Adds a score; a newer score for the same hole replaces the older one. */
export function queueScore(
  score: Omit<PendingScore, "queuedAt">,
  storage: ScoreStorage = window.localStorage,
  now: number = Date.now(),
): void {
  const others = readAll(storage).filter(
    (item) => !(item.roundId === score.roundId && item.userId === score.userId && item.holeId === score.holeId),
  );
  writeAll([...others, { ...score, queuedAt: now }], storage);
}

function removeSent(sent: PendingScore[], storage: ScoreStorage) {
  // Match on queuedAt too: a score changed while the request was in flight stays queued.
  const remaining = readAll(storage).filter(
    (item) =>
      !sent.some(
        (done) =>
          done.roundId === item.roundId &&
          done.userId === item.userId &&
          done.holeId === item.holeId &&
          done.queuedAt === item.queuedAt,
      ),
  );
  writeAll(remaining, storage);
}

/** True when trying again later can succeed: no connection, server down, or login expired. */
export function isRetryableSaveError(error: unknown): boolean {
  if (!(error instanceof APIError)) return true;
  return error.status >= 500 || error.status === 401 || error.status === 408 || error.status === 429;
}

/**
 * Sends every queued score of one round in a single request.
 * - sent: the server has them; they leave the queue.
 * - offline: they stay queued for the next attempt.
 * - rejected: the server refused them for good (round locked, for example); they leave the queue.
 */
export async function flushPendingScores(
  roundId: string,
  userId: string,
  send: (scores: Array<{ hole_id: string; strokes: number }>) => Promise<ScorecardResponse>,
  storage: ScoreStorage = window.localStorage,
): Promise<FlushResult> {
  const batch = pendingScoresFor(roundId, userId, storage);
  if (batch.length === 0) return { status: "empty" };
  try {
    const response = await send(batch.map((item) => ({ hole_id: item.holeId, strokes: item.strokes })));
    removeSent(batch, storage);
    return { status: "sent", response };
  } catch (error) {
    if (isRetryableSaveError(error)) return { status: "offline" };
    removeSent(batch, storage);
    return { status: "rejected", message: error instanceof Error ? error.message : "Failed to save score" };
  }
}
