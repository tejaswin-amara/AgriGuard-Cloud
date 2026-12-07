import { QueryClient } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { CloudMonitor } from "./CloudMonitor";

class RO {
	observe() {}
	unobserve() {}
	disconnect() {}
}

const fresh = () =>
	new QueryClient({ defaultOptions: { queries: { retry: false } } });

const json = (body: unknown, status = 200) =>
	Promise.resolve(new Response(JSON.stringify(body), { status }));

beforeEach(() => {
	vi.stubGlobal("ResizeObserver", RO);
});
afterEach(() => {
	cleanup();
	vi.unstubAllGlobals();
});

it("labels all data as simulated and renders the latest tile", async () => {
	vi.stubGlobal(
		"fetch",
		vi.fn((url: string) => {
			if (url.endsWith("/farms"))
				return json({
					farms: [
						{ farm_id: "f1", name: "North", crop: "rice", lat: 1, lon: 1 },
					],
				});
			if (url.includes("/latest"))
				return json({
					devices: [
						{
							device_id: "d001",
							field: "A1",
							last_seen: new Date().toISOString(),
							status: "online",
							reading: {
								device_id: "d001",
								farm_id: "f1",
								ts: new Date().toISOString(),
								soil_moisture_pct: 31.2,
								temperature_c: 29.5,
								humidity_pct: 58,
								quality: "ok",
								source: "simulated",
							},
						},
					],
				});
			if (url.includes("/alerts")) return json({ alerts: [] });
			return json({ buckets: [] });
		}),
	);
	render(<CloudMonitor client={fresh()} />);
	await waitFor(() => expect(screen.getByText("d001")).toBeTruthy());
	expect(screen.getAllByText("SIMULATED").length).toBeGreaterThan(0);
	expect(screen.getByText("31.2%")).toBeTruthy();
	expect(screen.getByText("No open alerts.")).toBeTruthy();
});

it("shows an empty state when no farm exists", async () => {
	vi.stubGlobal(
		"fetch",
		vi.fn(() => json({ farms: [] })),
	);
	render(<CloudMonitor client={fresh()} />);
	await waitFor(() => expect(screen.getByText(/No farms yet/)).toBeTruthy());
});

it("surfaces API errors", async () => {
	vi.stubGlobal(
		"fetch",
		vi.fn(() => json({ error: { message: "boom" } }, 500)),
	);
	render(<CloudMonitor client={fresh()} />);
	await waitFor(() =>
		expect(screen.getByRole("alert").textContent).toContain("boom"),
	);
});
