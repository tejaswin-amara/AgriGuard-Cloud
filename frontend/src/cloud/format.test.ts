import { describe, expect, it } from "vitest";
import { fmt, rangeWindow, statusTone } from "./format";

describe("rangeWindow", () => {
	const now = new Date("2026-12-01T12:00:00Z");
	it("maps ranges to bucket sizes", () => {
		expect(rangeWindow("1h", now).interval).toBe("1m");
		expect(rangeWindow("24h", now).interval).toBe("5m");
		expect(rangeWindow("7d", now).interval).toBe("1h");
	});
	it("builds a window ending now", () => {
		const w = rangeWindow("24h", now);
		expect(w.to).toBe("2026-12-01T12:00:00.000Z");
		expect(w.from).toBe("2026-11-30T12:00:00.000Z");
	});
	it("keeps 7d inside the API's 31 day limit", () => {
		const w = rangeWindow("7d", now);
		expect(new Date(w.to).getTime() - new Date(w.from).getTime()).toBeLessThan(
			31 * 86_400_000,
		);
	});
});

describe("formatting", () => {
	it("formats values and missing data", () => {
		expect(fmt(27.46, "%")).toBe("27.5%");
		expect(fmt(null, "%")).toBe("–");
		expect(fmt(undefined, " °C")).toBe("–");
	});
	it("tones statuses", () => {
		expect(statusTone("online")).toContain("emerald");
		expect(statusTone("offline")).toContain("rose");
		expect(statusTone("unknown")).toContain("gray");
	});
});
