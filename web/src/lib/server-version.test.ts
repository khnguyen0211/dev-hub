import { describe, expect, it } from "vitest";
import { formatServerVersion } from "./server-version";

describe("formatServerVersion", () => {
  it("shows the version and the commit the server was built from", () => {
    expect(formatServerVersion({ server_version: "0.3.0", commit: "c650089" }))
      .toEqual({ text: "0.3.0 · c650089", title: "Server 0.3.0, commit c650089" });
  });
  it("shows the version alone when the commit is unknown or not answered (a 0.2.0 server)", () => {
    expect(formatServerVersion({ server_version: "0.3.0", commit: null })?.text).toBe("0.3.0");
    expect(formatServerVersion({ server_version: "0.2.0" })).toEqual({ text: "0.2.0", title: "Server 0.2.0" });
  });
  it("shows nothing while the answer loads", () => {
    expect(formatServerVersion(undefined)).toBeNull();
  });
});
