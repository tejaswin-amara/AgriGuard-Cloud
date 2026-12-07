import { rangeWindow } from "./format";
import type {
	Bucket,
	CloudAlert,
	CloudFarm,
	LatestDevice,
	Range,
} from "./types";

const BASE = "/api/v1";

async function get<T>(path: string): Promise<T> {
	const res = await fetch(`${BASE}${path}`, {
		headers: { Accept: "application/json" },
	});
	if (!res.ok) {
		const body = await res.json().catch(() => null);
		throw new Error(body?.error?.message ?? `Request failed (${res.status})`);
	}
	return res.json() as Promise<T>;
}

export const cloudApi = {
	farms: () => get<{ farms: CloudFarm[] }>("/farms").then((r) => r.farms),
	latest: (farmId: string) =>
		get<{ devices: LatestDevice[] }>(`/farms/${farmId}/latest`).then(
			(r) => r.devices,
		),
	series: (farmId: string, range: Range) => {
		const w = rangeWindow(range);
		const q = new URLSearchParams({
			from: w.from,
			to: w.to,
			interval: w.interval,
		});
		return get<{ buckets: Bucket[] }>(
			`/farms/${farmId}/readings?${q.toString()}`,
		).then((r) => r.buckets);
	},
	alerts: (farmId: string) =>
		get<{ alerts: CloudAlert[] }>(`/farms/${farmId}/alerts?status=open`).then(
			(r) => r.alerts,
		),
	ack: async (farmId: string, alertId: string) => {
		const res = await fetch(
			`${BASE}/farms/${farmId}/alerts/${encodeURIComponent(alertId)}/ack`,
			{ method: "POST" },
		);
		if (!res.ok) throw new Error(`Acknowledge failed (${res.status})`);
	},
};
