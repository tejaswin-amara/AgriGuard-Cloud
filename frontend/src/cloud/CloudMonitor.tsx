import {
	QueryClient,
	QueryClientProvider,
	useMutation,
	useQuery,
	useQueryClient,
} from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";
import type React from "react";
import { useState } from "react";
import {
	CartesianGrid,
	Line,
	LineChart,
	ResponsiveContainer,
	Tooltip,
	XAxis,
	YAxis,
} from "recharts";
import { cloudApi } from "./api";
import { fmt, statusTone } from "./format";
import type { Bucket, CloudAlert, LatestDevice, Range } from "./types";

const POLL_MS = 10_000;

const SimulatedBadge: React.FC = () => (
	<span
		className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border bg-amber-50 text-amber-800 border-amber-300"
		title="Every value on this page is simulated, not a field observation"
	>
		SIMULATED
	</span>
);

const DeviceTile: React.FC<{ d: LatestDevice }> = ({ d }) => (
	<div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
		<div className="flex items-center justify-between mb-3">
			<div>
				<p className="font-semibold text-gray-900">{d.device_id}</p>
				<p className="text-xs text-gray-500">Field {d.field ?? "–"}</p>
			</div>
			<span
				className={`px-2 py-0.5 rounded-full text-xs font-semibold border ${statusTone(d.status)}`}
			>
				{d.status.toUpperCase()}
			</span>
		</div>
		{d.reading ? (
			<dl className="grid grid-cols-3 gap-2 text-center">
				<div>
					<dt className="text-xs text-gray-500">Soil moisture</dt>
					<dd className="text-lg font-bold">
						{fmt(d.reading.soil_moisture_pct, "%")}
					</dd>
				</div>
				<div>
					<dt className="text-xs text-gray-500">Temperature</dt>
					<dd className="text-lg font-bold">
						{fmt(d.reading.temperature_c, " °C")}
					</dd>
				</div>
				<div>
					<dt className="text-xs text-gray-500">Humidity</dt>
					<dd className="text-lg font-bold">
						{fmt(d.reading.humidity_pct, "%")}
					</dd>
				</div>
			</dl>
		) : (
			<p className="text-sm text-gray-500">No readings yet</p>
		)}
		<div className="mt-3 flex items-center justify-between text-xs text-gray-500">
			<SimulatedBadge />
			<span>
				{d.last_seen
					? `${formatDistanceToNow(new Date(d.last_seen))} ago`
					: "never seen"}
			</span>
		</div>
	</div>
);

const Trend: React.FC<{
	title: string;
	data: Bucket[];
	field: keyof Bucket;
	color: string;
}> = ({ title, data, field, color }) => (
	<div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
		<h3 className="text-sm font-semibold text-gray-700 mb-2">{title}</h3>
		<div className="h-44">
			<ResponsiveContainer width="100%" height="100%">
				<LineChart data={data}>
					<CartesianGrid strokeDasharray="3 3" />
					<XAxis
						dataKey="ts"
						tickFormatter={(v: string) => new Date(v).toLocaleTimeString()}
						minTickGap={40}
						fontSize={11}
					/>
					<YAxis fontSize={11} domain={["auto", "auto"]} />
					<Tooltip
						labelFormatter={(v) => new Date(String(v)).toLocaleString()}
					/>
					<Line
						type="monotone"
						dataKey={field}
						stroke={color}
						dot={false}
						isAnimationActive={false}
					/>
				</LineChart>
			</ResponsiveContainer>
		</div>
	</div>
);

const Alerts: React.FC<{ farmId: string; alerts: CloudAlert[] }> = ({
	farmId,
	alerts,
}) => {
	const qc = useQueryClient();
	const ack = useMutation({
		mutationFn: (id: string) => cloudApi.ack(farmId, id),
		onSuccess: () => qc.invalidateQueries({ queryKey: ["alerts", farmId] }),
	});
	if (alerts.length === 0)
		return <p className="text-sm text-gray-500">No open alerts.</p>;
	return (
		<ul className="space-y-2">
			{alerts.map((a) => (
				<li
					key={a.alert_id}
					className={`flex items-center justify-between rounded-lg border p-3 text-sm ${a.severity === "critical" ? "border-rose-300 bg-rose-50" : "border-amber-300 bg-amber-50"}`}
				>
					<div>
						<p className="font-semibold">
							{a.rule.replaceAll("_", " ")} · {a.device_id}
						</p>
						<p className="text-gray-700">{a.message}</p>
					</div>
					<button
						type="button"
						className="px-3 py-1 rounded-md border border-gray-300 bg-white hover:bg-gray-50"
						onClick={() => ack.mutate(a.alert_id)}
						disabled={ack.isPending}
					>
						Acknowledge
					</button>
				</li>
			))}
		</ul>
	);
};

export const CloudMonitorView: React.FC = () => {
	const [farmId, setFarmId] = useState<string>("");
	const [range, setRange] = useState<Range>("24h");

	const farms = useQuery({ queryKey: ["farms"], queryFn: cloudApi.farms });
	const active = farmId || farms.data?.[0]?.farm_id || "";
	const latest = useQuery({
		queryKey: ["latest", active],
		queryFn: () => cloudApi.latest(active),
		enabled: !!active,
		refetchInterval: POLL_MS,
	});
	const series = useQuery({
		queryKey: ["series", active, range],
		queryFn: () => cloudApi.series(active, range),
		enabled: !!active,
		refetchInterval: POLL_MS * 3,
	});
	const alerts = useQuery({
		queryKey: ["alerts", active],
		queryFn: () => cloudApi.alerts(active),
		enabled: !!active,
		refetchInterval: POLL_MS,
	});

	if (farms.isError)
		return (
			<p role="alert" className="text-rose-700">
				Could not load farms: {farms.error.message}
			</p>
		);
	if (farms.isSuccess && farms.data.length === 0)
		return (
			<p className="text-gray-600">
				No farms yet. Register one with the admin API, then start the simulator.
			</p>
		);

	return (
		<div className="space-y-6">
			<div className="flex flex-wrap items-center gap-3">
				<h1 className="text-2xl font-bold text-gray-900">Field monitor</h1>
				<SimulatedBadge />
				<select
					aria-label="Farm"
					className="border border-gray-300 rounded-md px-2 py-1"
					value={active}
					onChange={(e) => setFarmId(e.target.value)}
				>
					{farms.data?.map((f) => (
						<option key={f.farm_id} value={f.farm_id}>
							{f.name} ({f.crop})
						</option>
					))}
				</select>
				<div className="inline-flex rounded-md border border-gray-300 overflow-hidden">
					{(["1h", "24h", "7d"] as Range[]).map((r) => (
						<button
							key={r}
							type="button"
							aria-pressed={range === r}
							onClick={() => setRange(r)}
							className={`px-3 py-1 text-sm ${range === r ? "bg-emerald-700 text-white" : "bg-white"}`}
						>
							{r}
						</button>
					))}
				</div>
			</div>

			<section
				aria-label="Latest readings"
				className="grid gap-4 md:grid-cols-2 lg:grid-cols-3"
			>
				{latest.isLoading && <p className="text-gray-500">Loading…</p>}
				{latest.isError && (
					<p role="alert" className="text-rose-700">
						{latest.error.message}
					</p>
				)}
				{latest.data?.map((d) => (
					<DeviceTile key={d.device_id} d={d} />
				))}
			</section>

			<section aria-label="Trends" className="grid gap-4 lg:grid-cols-3">
				<Trend
					title="Soil moisture (%)"
					data={series.data ?? []}
					field="soil_moisture_pct"
					color="#047857"
				/>
				<Trend
					title="Temperature (°C)"
					data={series.data ?? []}
					field="temperature_c"
					color="#b45309"
				/>
				<Trend
					title="Humidity (%)"
					data={series.data ?? []}
					field="humidity_pct"
					color="#0369a1"
				/>
			</section>

			<section aria-label="Alerts">
				<h2 className="text-lg font-semibold mb-2">Open alerts</h2>
				<Alerts farmId={active} alerts={alerts.data ?? []} />
			</section>
		</div>
	);
};

const newClient = () =>
	new QueryClient({
		defaultOptions: { queries: { retry: 1, staleTime: 5_000 } },
	});

export const CloudMonitor: React.FC<{ client?: QueryClient }> = ({
	client,
}) => {
	const [own] = useState(newClient);
	return (
		<QueryClientProvider client={client ?? own}>
			<CloudMonitorView />
		</QueryClientProvider>
	);
};

export default CloudMonitor;
