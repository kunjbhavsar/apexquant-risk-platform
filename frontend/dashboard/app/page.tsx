"use client";

import { useEffect, useState } from "react";

type LatestState = {
  driver: string;
  session_id: string;
  event_time: string;
  asset_health_score: number;
  engine_stress_index: number;
  throttle_aggression_score: number;
  brake_intensity_score: number;
  speed_volatility: number;
};

type PitWindowResponse = {
  driver: string;
  pit_now_probability: number;
  expected_net_gain_seconds: number;
  decision: string;
  model_version: string;
};

type DnfRiskResponse = {
  driver: string;
  dnf_risk_probability: number;
  risk_band: string;
  model_version: string;
};

export default function Home() {
  const [state, setState] = useState<LatestState | null>(null);
  const [loadingState, setLoadingState] = useState(true);

  const [pitResult, setPitResult] = useState<PitWindowResponse | null>(null);
  const [dnfResult, setDnfResult] = useState<DnfRiskResponse | null>(null);

  const [pitLoading, setPitLoading] = useState(false);
  const [dnfLoading, setDnfLoading] = useState(false);

  const [driver, setDriver] = useState("VER");

  async function fetchLatestState() {
    try {
      setLoadingState(true);
      const res = await fetch(`http://localhost:8000/state/latest?driver=${driver}`, {
        cache: "no-store",
      });
      const data = await res.json();
      setState(data);
    } catch (error) {
      console.error("Failed to fetch latest state:", error);
    } finally {
      setLoadingState(false);
    }
  }

  async function runPitWindow() {
    try {
      setPitLoading(true);
      const res = await fetch("http://localhost:8000/risk/pit-window", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          driver,
          current_tyre_age: 18,
          laps_remaining: 22,
          pit_loss_seconds: 19.5,
          avg_degradation_per_lap: 0.85,
          traffic_penalty_seconds: 1.8,
        }),
      });

      const data = await res.json();
      setPitResult(data);
    } catch (error) {
      console.error("Failed to run pit window model:", error);
    } finally {
      setPitLoading(false);
    }
  }

  async function runDnfRisk() {
    if (!state) return;

    try {
      setDnfLoading(true);
      const res = await fetch("http://127.0.0.1:8000/risk/dnf", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          driver: state.driver,
          engine_stress_index: state.engine_stress_index,
          rpm_volatility: 18.0,
          brake_intensity_score: state.brake_intensity_score,
          asset_health_score: state.asset_health_score,
        }),
      });

      const data = await res.json();
      setDnfResult(data);
    } catch (error) {
      console.error("Failed to run dnf risk model:", error);
    } finally {
      setDnfLoading(false);
    }
  }

  useEffect(() => {
    fetchLatestState();

    const interval = setInterval(() => {
      fetchLatestState();
    }, 5000);

    return () => clearInterval(interval);
  }, [driver]);

  return (
    <main className="min-h-screen bg-black text-green-400 p-6 font-mono">
      <div className="mx-auto max-w-7xl">
        <header className="mb-8 border-b border-green-900 pb-4">
          <h1 className="text-3xl font-bold tracking-wide text-green-300">
            APEXQUANT RISK TERMINAL
          </h1>
          <div className="mt-4 rounded border border-cyan-900 bg-cyan-950 px-4 py-2 text-sm text-cyan-300">
            LIVE FEED • Driver {driver} • Updating every 5s
          </div>
          <div className="mt-4">
            <label className="mr-2 text-sm text-green-600">Driver:</label>
            <select
              value={driver}
              onChange={(e) => setDriver(e.target.value)}
              className="rounded border border-green-700 bg-black px-3 py-1 text-green-300"
            >
              <option value="VER">VER</option>
              <option value="HAM">HAM</option>
              <option value="LEC">LEC</option>
              <option value="ALO">ALO</option>
            </select>
          </div>
          <p className="mt-2 text-sm text-green-600">
            Formula 1 telemetry modeled as a banking-grade risk system
          </p>
        </header>

        <div className="grid gap-6 lg:grid-cols-3">
          <section className="lg:col-span-2 rounded border border-green-900 bg-zinc-950 p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-xl font-semibold text-green-300">
                LIVE DRIVER STATE
              </h2>
              <button
                onClick={fetchLatestState}
                className="rounded border border-green-700 px-3 py-1 text-sm text-green-300 hover:bg-green-950"
              >
                Refresh
              </button>
            </div>

            {loadingState ? (
              <p className="text-green-600">Loading live state...</p>
            ) : state ? (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                <MetricCard label="Driver" value={state.driver} />
                <MetricCard label="Session" value={state.session_id} />
                <MetricCard label="Event Time" value={state.event_time} />
                <MetricCard
                  label="Asset Health"
                  value={state.asset_health_score.toFixed(3)}
                  tone={
                    state.asset_health_score > 75
                      ? "green"
                      : state.asset_health_score > 50
                        ? "yellow"
                        : "red"
                  }
                />
                <MetricCard
                  label="Engine Stress"
                  value={state.engine_stress_index.toFixed(3)}
                  tone={
                    state.engine_stress_index < 60
                      ? "green"
                      : state.engine_stress_index < 80
                        ? "yellow"
                        : "red"
                  }
                />
                <MetricCard
                  label="Throttle Aggression"
                  value={state.throttle_aggression_score.toFixed(3)}
                />
                <MetricCard
                  label="Brake Intensity"
                  value={state.brake_intensity_score.toFixed(3)}
                />
                <MetricCard
                  label="Speed Volatility"
                  value={state.speed_volatility.toFixed(3)}
                />
              </div>
            ) : (
              <p className="text-yellow-400">
                No live data available for this driver yet.
              </p>
            )}
          </section>

          <section className="rounded border border-green-900 bg-zinc-950 p-5">
            <h2 className="mb-4 text-xl font-semibold text-green-300">
              STRATEGY ACTIONS
            </h2>

            <div className="space-y-4">
              <button
                onClick={runPitWindow}
                disabled={pitLoading}
                className="w-full rounded border border-cyan-700 px-4 py-2 text-cyan-300 hover:bg-cyan-950 disabled:opacity-50"
              >
                {pitLoading ? "Running Pit Window..." : "Run Pit Window Model"}
              </button>

              <button
                onClick={runDnfRisk}
                disabled={dnfLoading || !state}
                className="w-full rounded border border-yellow-700 px-4 py-2 text-yellow-300 hover:bg-yellow-950 disabled:opacity-50"
              >
                {dnfLoading ? "Running DNF Risk..." : "Run DNF Risk Model"}
              </button>
            </div>

            <div className="mt-6 space-y-4">
              <div className="rounded border border-green-900 p-4">
                <h3 className="mb-2 text-sm font-bold text-cyan-300">
                  PIT WINDOW OUTPUT
                </h3>
                {pitResult ? (
                  <div className="space-y-1 text-sm">
                    <p>Driver: {pitResult.driver}</p>
                    <p>
                      Probability: {pitResult.pit_now_probability.toFixed(4)}
                    </p>
                    <p>
                      Net Gain: {pitResult.expected_net_gain_seconds.toFixed(4)}
                    </p>
                    <p
                      className={
                        pitResult.decision === "PIT_NOW"
                          ? "text-green-400 font-bold"
                          : pitResult.decision === "MARGINAL"
                            ? "text-yellow-400 font-bold"
                            : "text-red-400 font-bold"
                      }
                    >
                      Decision: {pitResult.decision}
                    </p>
                    <p className="text-green-700">
                      {pitResult.model_version}
                    </p>
                  </div>
                ) : (
                  <p className="text-green-700 text-sm">
                    No pit window result yet.
                  </p>
                )}
              </div>

              <div className="rounded border border-green-900 p-4">
                <h3 className="mb-2 text-sm font-bold text-yellow-300">
                  DNF RISK OUTPUT
                </h3>
                {dnfResult ? (
                  <div className="space-y-1 text-sm">
                    <p>Driver: {dnfResult.driver}</p>
                    <p>
                      Probability: {dnfResult.dnf_risk_probability.toFixed(4)}
                    </p>
                    <p
                      className={
                        dnfResult.risk_band === "HIGH"
                          ? "text-red-400 font-bold"
                          : dnfResult.risk_band === "MEDIUM"
                            ? "text-yellow-400 font-bold"
                            : "text-green-400 font-bold"
                      }
                    >
                      Risk Band: {dnfResult.risk_band}
                    </p>
                    <p className="text-green-700">{dnfResult.model_version}</p>
                  </div>
                ) : (
                  <p className="text-green-700 text-sm">
                    No DNF risk result yet.
                  </p>
                )}
              </div>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}

function MetricCard({
  label,
  value,
  tone = "green",
}: {
  label: string;
  value: string;
  tone?: "green" | "yellow" | "red" | "cyan";
}) {
  const toneMap = {
    green: "text-green-300 border-green-900",
    yellow: "text-yellow-300 border-yellow-900",
    red: "text-red-300 border-red-900",
    cyan: "text-cyan-300 border-cyan-900",
  };

  return (
    <div className={`rounded border bg-black p-4 ${toneMap[tone]}`}>
      <p className="text-xs uppercase tracking-widest text-green-700">
        {label}
      </p>
      <p className="mt-2 text-lg font-semibold break-words">
        {value}
      </p>
    </div>
  );
}