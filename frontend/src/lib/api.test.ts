import { afterEach, describe, expect, it, vi } from "vitest";
import { api, APIError, setUnauthorizedHandler } from "./api";

function stubFetch(status: number, body: unknown) {
  // A Response body can be read once, so every call gets a fresh one.
  const fetchMock = vi.fn().mockImplementation(
    async () => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }),
  );
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

afterEach(() => {
  setUnauthorizedHandler(null);
  vi.unstubAllGlobals();
});

describe("api request", () => {
  it("reports a rejected token to the unauthorized handler", async () => {
    stubFetch(401, { detail: "Invalid credentials" });
    const handler = vi.fn();
    setUnauthorizedHandler(handler);

    await expect(api.me("old-token")).rejects.toMatchObject({ status: 401, message: "Invalid credentials" });
    expect(handler).toHaveBeenCalledWith("old-token");
  });

  it("does not treat a failed login as an expired session", async () => {
    stubFetch(401, { detail: "Invalid username or password" });
    const handler = vi.fn();
    setUnauthorizedHandler(handler);

    await expect(api.login("joost", "wrong")).rejects.toBeInstanceOf(APIError);
    expect(handler).not.toHaveBeenCalled();
  });

  it("leaves other errors to the caller", async () => {
    stubFetch(403, { detail: "Round is locked" });
    const handler = vi.fn();
    setUnauthorizedHandler(handler);

    await expect(api.me("token")).rejects.toMatchObject({ status: 403, message: "Round is locked" });
    expect(handler).not.toHaveBeenCalled();
  });

  it("asks for a forced tournament delete only when told to", async () => {
    const fetchMock = stubFetch(200, { status: "ok" });

    await api.deleteTournament("t1", "token");
    await api.deleteTournament("t1", "token", true);

    expect(fetchMock.mock.calls[0][0]).toBe("/api/admin/tournaments/t1");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/admin/tournaments/t1?force=true");
  });
});
