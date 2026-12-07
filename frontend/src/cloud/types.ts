export type Range = "1h" | "24h" | "7d";
export type DeviceStatus = "online" | "offline" | "unknown";

export interface CloudFarm {
	farm_id: string;
	name: string;
	crop: string;
	lat: number;
	lon: number;
}

export interface CloudReading {
	device_id: string;
	farm_id: string;
	ts: string;
	soil_moisture_pct: number;
	temperature_c: number;
	humidity_pct: number;
	quality: "ok" | "suspect";
	source: "simulated";
}

export interface LatestDevice {
	device_id: string;
	field: string | null;
	last_seen: string | null;
	status: DeviceStatus;
	reading: CloudReading | null;
}

export interface Bucket {
	ts: string;
	soil_moisture_pct: number;
	temperature_c: number;
	humidity_pct: number;
	n: number;
}

export interface CloudAlert {
	alert_id: string;
	rule: string;
	severity: "warning" | "critical";
	device_id: string;
	message: string;
	ts: string;
	acknowledged: boolean;
}
