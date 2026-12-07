import type { DeviceStatus, Range } from "./types";

const WINDOWS: Record<Range, { ms: number; interval: "1m" | "5m" | "1h" }> = {
	"1h": { ms: 3_600_000, interval: "1m" },
	"24h": { ms: 86_400_000, interval: "5m" },
	"7d": { ms: 7 * 86_400_000, interval: "1h" },
};

export function rangeWindow(range: Range, now: Date = new Date()) {
	const w = WINDOWS[range];
	return {
		from: new Date(now.getTime() - w.ms).toISOString(),
		to: now.toISOString(),
		interval: w.interval,
	};
}

export function statusTone(status: DeviceStatus): string {
	switch (status) {
		case "online":
			return "bg-emerald-100 text-emerald-800 border-emerald-300";
		case "offline":
			return "bg-rose-100 text-rose-800 border-rose-300";
		default:
			return "bg-gray-100 text-gray-700 border-gray-300";
	}
}

export function fmt(value: number | null | undefined, unit: string): string {
	return value === null || value === undefined
		? "–"
		: `${value.toFixed(1)}${unit}`;
}
