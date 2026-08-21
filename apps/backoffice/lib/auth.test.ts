import { describe, expect, it } from "vitest";
import { can } from "./auth";

describe("permission helper", () => {
  it("allows matching permission codes", () => {
    expect(
      can({ id: "1", email: "a", full_name: "A", roles: ["TECHNICIAN"], permissions: ["tickets.update_assigned"] }, "tickets.update_assigned"),
    ).toBe(true);
    expect(can(null, "tickets.update_assigned")).toBe(false);
  });
});
