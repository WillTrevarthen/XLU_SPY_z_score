import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import Plot from "react-plotly.js";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Gauge,
  Info,
  PanelLeftOpen,
  RefreshCw,
  SlidersHorizontal,
  X,
} from "lucide-react";
import "./styles.css";

const API_URL = import.meta.env.VITE_API_URL ?? "";
const REFRESH_MS = 15 * 60 * 1000;
const ETF_PRESETS = ["XLU", "XLP", "XLV", "XLE", "XLF", "XLI", "XLK", "XLY", "XLB", "XLRE", "XLC", "IYR", "TLT", "GLD"];

const DEFAULTS = {
  compare: "XLU",
  start: "1998-01-01",
  end: new Date().toISOString().slice(0, 10),
  zWindow: 252,
  smoothingWindow: 21,
  riskOff: 0.75,
  riskOn: -0.75,
};

function fmtNumber(value, digits = 2, prefix = "") {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "N/A";
  return `${prefix}${Number(value).toLocaleString(undefined, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })}`;
}

function buildQuery(settings, refreshToken) {
  const params = new URLSearchParams({
    compare: settings.compare,
    start: settings.start,
    end: settings.end,
    z_window: settings.zWindow,
    smoothing_window: settings.smoothingWindow,
    risk_off: settings.riskOff,
    risk_on: settings.riskOn,
    refresh_token: refreshToken,
  });
  return `${API_URL}/api/market-data?${params.toString()}`;
}

function useMarketData(settings) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshToken, setRefreshToken] = useState(0);

  const refresh = useCallback(() => setRefreshToken(Date.now()), []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError("");

    fetch(buildQuery(settings, refreshToken), { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return response.json();
      })
      .then(setData)
      .catch((err) => {
        if (err.name !== "AbortError") setError(err.message || "Unable to load data");
      })
      .finally(() => setLoading(false));

    return () => controller.abort();
  }, [settings, refreshToken]);

  useEffect(() => {
    const interval = window.setInterval(refresh, REFRESH_MS);
    return () => window.clearInterval(interval);
  }, [refresh]);

  return { data, error, loading, refresh };
}

function StatusRail({ open, latest, updatedAt, onClose, compareTicker }) {
  const cards = [
    ["SPY", fmtNumber(latest?.spyAdjClose, 2, "$")],
    [compareTicker, fmtNumber(latest?.compareAdjClose, 2, "$")],
    ["Rel Index", fmtNumber(latest?.relativeRatio, 4)],
    ["Z Smooth", fmtNumber(latest?.smoothedZScore, 2)],
    ["Regime", latest?.regime ?? "N/A"],
    ["Updated", updatedAt ?? "N/A"],
  ];

  return (
    <aside className={`status-rail ${open ? "open" : ""}`} aria-hidden={!open}>
      <div className="rail-title">
        <span>
          <Gauge size={16} />
          Live State
        </span>
        <button className="panel-close" type="button" onClick={onClose} aria-label="Close status panel">
          <X size={16} />
        </button>
      </div>
      {cards.map(([label, value]) => (
        <div className="metric" key={label}>
          <span>{label}</span>
          <strong>{value}</strong>
        </div>
      ))}
    </aside>
  );
}

function ControlDrawer({ open, settings, setSettings, onRefresh, onClose }) {
  const setField = (field, value) => {
    setSettings((current) => ({ ...current, [field]: value }));
  };

  return (
    <aside className={`control-drawer ${open ? "open" : ""}`} aria-hidden={!open}>
      <div className="drawer-title">
        <span>
          <SlidersHorizontal size={16} />
          Parameters
        </span>
        <button className="panel-close" type="button" onClick={onClose} aria-label="Close controls panel">
          <X size={16} />
        </button>
      </div>
      <label>
        <span>Start date</span>
        <input type="date" value={settings.start} onChange={(event) => setField("start", event.target.value)} />
      </label>
      <label>
        <span>Comparison ETF</span>
        <select value={settings.compare} onChange={(event) => setField("compare", event.target.value)}>
          {ETF_PRESETS.map((ticker) => (
            <option value={ticker} key={ticker}>
              {ticker}/SPY
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>Custom ticker</span>
        <input
          type="text"
          value={settings.compare}
          onChange={(event) => setField("compare", event.target.value.toUpperCase())}
          maxLength="12"
          placeholder="XLU"
        />
      </label>
      <label>
        <span>End date</span>
        <input type="date" value={settings.end} onChange={(event) => setField("end", event.target.value)} />
      </label>
      <label>
        <span>Z-score window</span>
        <input
          type="number"
          min="2"
          max="1000"
          value={settings.zWindow}
          onChange={(event) => setField("zWindow", Number(event.target.value))}
        />
      </label>
      <label>
        <span>Smoothing window</span>
        <input
          type="number"
          min="1"
          max="252"
          value={settings.smoothingWindow}
          onChange={(event) => setField("smoothingWindow", Number(event.target.value))}
        />
      </label>
      <label>
        <span>Risk-Off threshold</span>
        <input
          type="number"
          step="0.05"
          value={settings.riskOff}
          onChange={(event) => setField("riskOff", Number(event.target.value))}
        />
      </label>
      <label>
        <span>Risk-On threshold</span>
        <input
          type="number"
          step="0.05"
          value={settings.riskOn}
          onChange={(event) => setField("riskOn", Number(event.target.value))}
        />
      </label>
      <button className="drawer-refresh" type="button" onClick={onRefresh}>
        <RefreshCw size={15} />
        Refresh now
      </button>
      <p className="drawer-note">Prices refresh automatically every 15 minutes.</p>
    </aside>
  );
}

function regimeShapes(records, y0, y1) {
  const shapes = [];
  let current = null;

  records.forEach((row, index) => {
    const color =
      row.regime === "Risk-On"
        ? "rgba(39, 126, 193, 0.13)"
        : row.regime === "Risk-Off"
          ? "rgba(215, 115, 48, 0.13)"
          : null;
    if (color && !current) current = { start: row.date, color };
    const next = records[index + 1];
    if (current && (!next || next.regime !== row.regime)) {
      shapes.push({
        type: "rect",
        xref: "x",
        yref: "y",
        x0: current.start,
        x1: row.date,
        y0,
        y1,
        fillcolor: current.color,
        line: { width: 0 },
        layer: "below",
      });
      current = null;
    }
  });
  return shapes;
}

function fillTraces(records, threshold, direction, color) {
  const traces = [];
  let segment = [];

  const flush = () => {
    if (segment.length === 0) return;
    traces.push({
      x: [...segment.map((row) => row.date), ...segment.map((row) => row.date).reverse()],
      y: [...segment.map((row) => row.smoothedZScore), ...segment.map(() => threshold).reverse()],
      type: "scatter",
      mode: "lines",
      fill: "toself",
      fillcolor: color,
      line: { width: 0 },
      hoverinfo: "skip",
      showlegend: false,
    });
    segment = [];
  };

  records.forEach((row) => {
    const value = row.smoothedZScore;
    const active =
      value !== null && (direction === "above" ? value >= threshold : value <= threshold);
    if (!active) {
      flush();
      return;
    }
    segment.push(row);
  });
  flush();
  return traces;
}

function QuantChart({ id, title, records, yKey, yTitle, range, onRange, traces = [], shapes = [] }) {
  const x = records.map((row) => row.date);
  const y = records.map((row) => row[yKey]);
  const layout = {
    autosize: true,
    height: 250,
    margin: { l: 58, r: 26, t: 38, b: 30 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "#fbfcfd",
    title: { text: title, x: 0, xanchor: "left", font: { size: 13, color: "#27313d" } },
    xaxis: {
      range: range ?? undefined,
      showgrid: true,
      gridcolor: "#e6ebef",
      zeroline: false,
      rangeslider: { visible: false },
    },
    yaxis: {
      title: { text: yTitle, font: { size: 11, color: "#758092" } },
      showgrid: true,
      gridcolor: "#e6ebef",
      zeroline: false,
    },
    hovermode: "x unified",
    showlegend: false,
    shapes,
  };

  return (
    <section className="chart-shell">
      <Plot
        divId={id}
        data={[
          ...traces,
          {
            x,
            y,
            type: "scatter",
            mode: "lines",
            line: { color: "#103f46", width: 1.8 },
            name: title,
          },
        ]}
        layout={layout}
        config={{ displaylogo: false, responsive: true, scrollZoom: true }}
        useResizeHandler
        className="chart"
        onRelayout={(event) => {
          const nextRange =
            event["xaxis.range[0]"] && event["xaxis.range[1]"]
              ? [event["xaxis.range[0]"], event["xaxis.range[1]"]]
              : event["xaxis.autorange"]
                ? null
                : undefined;
          if (nextRange !== undefined) onRange(nextRange);
        }}
      />
    </section>
  );
}

function App() {
  const [settings, setSettings] = useState(DEFAULTS);
  const [controlsOpen, setControlsOpen] = useState(false);
  const [statusOpen, setStatusOpen] = useState(false);
  const [range, setRange] = useState(null);
  const rangeRef = useRef(null);
  const { data, error, loading, refresh } = useMarketData(settings);

  const records = data?.records ?? [];
  const compareTicker = data?.comparison?.compare ?? settings.compare.toUpperCase();
  const closePanels = useCallback(() => {
    setControlsOpen(false);
    setStatusOpen(false);
  }, []);

  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key === "Escape") closePanels();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [closePanels]);

  const syncRange = useCallback((nextRange) => {
    const key = JSON.stringify(nextRange);
    if (rangeRef.current === key) return;
    rangeRef.current = key;
    setRange(nextRange);
  }, []);

  const zShapes = useMemo(
    () => [
      { type: "line", xref: "paper", x0: 0, x1: 1, y0: 0, y1: 0, line: { color: "#8b96a8", width: 1, dash: "dot" } },
      { type: "line", xref: "paper", x0: 0, x1: 1, y0: settings.riskOff, y1: settings.riskOff, line: { color: "#d77330", width: 1.3, dash: "dash" } },
      { type: "line", xref: "paper", x0: 0, x1: 1, y0: settings.riskOn, y1: settings.riskOn, line: { color: "#277ec1", width: 1.3, dash: "dash" } },
    ],
    [settings.riskOff, settings.riskOn],
  );

  const zFillTraces = useMemo(
    () => [
      ...fillTraces(records, settings.riskOff, "above", "rgba(215, 115, 48, 0.25)"),
      ...fillTraces(records, settings.riskOn, "below", "rgba(39, 126, 193, 0.22)"),
    ],
    [records, settings.riskOff, settings.riskOn],
  );

  return (
    <main className="terminal">
      {(controlsOpen || statusOpen) && (
        <button
          className="panel-backdrop"
          type="button"
          aria-label="Close panels"
          onClick={closePanels}
        />
      )}
      <ControlDrawer
        open={controlsOpen}
        settings={settings}
        setSettings={setSettings}
        onRefresh={refresh}
        onClose={() => setControlsOpen(false)}
      />
      <StatusRail
        open={statusOpen}
        latest={data?.latest}
        updatedAt={data?.updatedAt}
        compareTicker={compareTicker}
        onClose={() => setStatusOpen(false)}
      />

      <header className="topbar">
        <button
          className="icon-button"
          type="button"
          onClick={() => setControlsOpen((value) => !value)}
          aria-label={controlsOpen ? "Close controls" : "Open controls"}
          aria-expanded={controlsOpen}
        >
          {controlsOpen ? <ChevronLeft size={18} /> : <PanelLeftOpen size={18} />}
        </button>
        <div>
          <p className="eyebrow">Relative Strength Monitor</p>
          <h1>{compareTicker}/SPY Quarterly Rebalanced Z-Score</h1>
        </div>
        <div className="topbar-actions">
          <span className="refresh-pill">
            <Clock3 size={14} />
            15m refresh
          </span>
          <button className="icon-button" type="button" onClick={refresh} aria-label="Refresh market data">
            <RefreshCw size={17} />
          </button>
          <button
            className="status-button"
            type="button"
            onClick={() => setStatusOpen((value) => !value)}
            aria-expanded={statusOpen}
          >
            <Activity size={16} />
            Status
            {statusOpen ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>
      </header>

      <section className="context-strip">
        <div>
          <span>Calculation</span>
          <strong>{compareTicker}/SPY chained quarterly relative index</strong>
        </div>
        <div>
          <span>Window</span>
          <strong>{settings.zWindow}d z-score / {settings.smoothingWindow}d smoothing</strong>
        </div>
        <div>
          <span>Thresholds</span>
          <strong>{settings.riskOn.toFixed(2)} / {settings.riskOff.toFixed(2)}</strong>
        </div>
        <div>
          <span>Range Sync</span>
          <strong>{range ? "Filtered" : "Full history"}</strong>
        </div>
      </section>

      {error && (
        <div className="notice error">
          <Info size={16} />
          {error}
        </div>
      )}
      {loading && <div className="notice">Loading latest XLU/SPY market data...</div>}

      {records.length > 0 && (
        <div className="chart-stack">
          <QuantChart
            id="spy-chart"
            title="SPY adjusted close"
            records={records}
            yKey="spyAdjClose"
            yTitle="Price"
            range={range}
            onRange={syncRange}
            shapes={regimeShapes(records, Math.min(...records.map((row) => row.spyAdjClose)), Math.max(...records.map((row) => row.spyAdjClose)))}
          />
          <QuantChart
            id="relative-chart"
            title={`Chained ${compareTicker}/SPY relative index`}
            records={records}
            yKey="relativeRatio"
            yTitle="Index"
            range={range}
            onRange={syncRange}
          />
          <QuantChart
            id="z-chart"
            title={`Smoothed ${compareTicker}/SPY z-score`}
            records={records}
            yKey="smoothedZScore"
            yTitle="Z-score"
            range={range}
            onRange={syncRange}
            traces={zFillTraces}
            shapes={zShapes}
          />
        </div>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
