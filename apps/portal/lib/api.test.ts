import { describe, expect, it } from "vitest";
import { ApiError } from "./api";

describe("api error handling", () => {
  it("exposes a stable error code", () => {
    const error = new ApiError("DUPLICATE_REPORT", "This fault appears to have already been reported.");
    expect(error.code).toBe("DUPLICATE_REPORT");
  });
});
