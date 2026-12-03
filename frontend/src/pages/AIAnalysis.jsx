
import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  Brain,
  CheckCircle2,
  Database,
  RefreshCw,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Minus,
  Clock3,
} from "lucide-react";
import api from "../services/api";

function ForecastChart({ values, minutes }) {
  if (!values?.length) {
    return <div className="ai-empty">Generate a forecast to see the analysis chart.</div>;
  }

  const width = 700;
  const height = 250;
  const left = 45;
  const right = 675;
  const top = 25;
  const bottom = 205;

  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = values.map((value, index) => ({
    x: left + (index / Math.max(values.length - 1, 1)) * (right - left),
    y: bottom - ((value - min) / range) * (bottom - top),
    value,
  }));

  const line = points.map((point) => `${point.x},${point.y}`).join(" ");

  return (
    <div className="ai-chart-wrap">
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="LSTM glucose forecast chart">
        {[0, 1, 2, 3].map((item) => {
          const y = top + item * ((bottom - top) / 3);
          return (
            <line
              key={item}
              x1={left}
              y1={y}
              x2={right}
              y2={y}
              stroke="#e6edf1"
              strokeDasharray="5 5"
            />
          );
        })}

        <polyline
          points={line}
          fill="none"
          stroke="#159b93"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {points.map((point, index) => (
          <circle
            key={index}
            cx={point.x}
            cy={point.y}
            r="4"
            fill="white"
            stroke="#159b93"
            strokeWidth="2"
          >
            <title>
              {`+${minutes[index]} minutes: ${point.value.toFixed(2)}`}
            </title>
          </circle>
        ))}

        <text x={left} y="235" fontSize="12" fill="#718096">+5 min</text>
        <text x="350" y="235" fontSize="12" fill="#718096" textAnchor="middle">+30 min</text>
        <text x={right} y="235" fontSize="12" fill="#718096" textAnchor="end">+60 min</text>
      </svg>
    </div>
  );
}

function StatCard({ label, value, caption, icon: Icon }) {
  return (
    <div className="ai-stat-card">
      <div className="ai-stat-icon"><Icon size={20} /></div>
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{caption}</small>
    </div>
  );
}

export default function AIAnalysis() {
  const [sample, setSample] = useState(null);
  const [sampleIndex, setSampleIndex] = useState(0);
  const [acknowledged, setAcknowledged] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState([]);

  const [loading, setLoading] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadSample(index = sampleIndex) {
    try {
      setLoading(true);
      setError("");
      setSuccess("");
      setPrediction(null);
      setAcknowledged(false);

      const response = await api.get("/api/glucose/dataset/sample", {
        params: { split: "test", index },
      });

      const data = response.data;

      if (
        !data.success ||
        !Array.isArray(data.history) ||
        data.history.length !== 144 ||
        data.history.some(
          (row) =>
            !Array.isArray(row) ||
            row.length !== 6 ||
            row.some((value) => !Number.isFinite(Number(value)))
        )
      ) {
        throw new Error("The dataset sample has an invalid format.");
      }

      setSample(data);
      setSampleIndex(index);
    } catch (err) {
      setSample(null);
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Unable to load the research sample."
      );
    } finally {
      setLoading(false);
    }
  }

  async function loadHistory() {
    try {
      const response = await api.get("/api/glucose/history");
      setHistory(response.data.history ?? []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to retrieve saved prediction history."
      );
    }
  }

  async function runAnalysis() {
    if (!sample || !acknowledged) return;

    try {
      setPredicting(true);
      setError("");
      setSuccess("");
      setPrediction(null);

      const response = await api.post("/api/glucose/predict", {
        history: sample.history,
      });

      const result = response.data;

      if (
        !Array.isArray(result.predicted_glucose) ||
        result.predicted_glucose.length !== 12 ||
        !Array.isArray(result.forecast_minutes) ||
        result.forecast_minutes.length !== 12
      ) {
        throw new Error("The LSTM returned an unexpected response.");
      }

      setPrediction(result);
      setSuccess("AI analysis completed. Forecast saved to your account.");
      await loadHistory();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Unable to complete AI analysis."
      );
    } finally {
      setPredicting(false);
    }
  }

  useEffect(() => {
    loadSample(0);
    loadHistory();
  }, []);

  const historicalGlucose = sample?.history?.map((row) => Number(row[0])) ?? [];
  const average = historicalGlucose.length
    ? historicalGlucose.reduce((sum, value) => sum + value, 0) /
      historicalGlucose.length
    : null;
  const minimum = historicalGlucose.length ? Math.min(...historicalGlucose) : null;
  const maximum = historicalGlucose.length ? Math.max(...historicalGlucose) : null;

  const forecast = prediction?.predicted_glucose ?? [];
  const firstForecast = forecast[0];
  const lastForecast = forecast[forecast.length - 1];

  const trend =
    forecast.length < 2
      ? "Not available"
      : lastForecast > firstForecast
        ? "Increasing"
        : lastForecast < firstForecast
          ? "Decreasing"
          : "Stable";

  const TrendIcon =
    trend === "Increasing"
      ? TrendingUp
      : trend === "Decreasing"
        ? TrendingDown
        : Minus;

  return (
    <main className="ai-page">
      <header className="ai-heading">
        <div>
          <span className="ai-eyebrow"><Brain size={15} /> INTELLIGENT ANALYSIS MODULE</span>
          <h1>AI Analysis</h1>
          <p>Explore historical glucose patterns and one-hour LSTM forecasts.</p>
        </div>
        <div className="ai-model-badge">
          <span />
          LSTM research model
        </div>
      </header>

      <section className="ai-research-banner">
        <Database size={22} />
        <div>
          <strong>Research dataset mode</strong>
          <p>
            This analysis uses HUPA-UCM research participant data.
            It is not your personal glucose history or a live glucose reading.
          </p>
        </div>
      </section>

      {error && (
        <div className="ai-message error">
          <AlertCircle size={18} /> {error}
        </div>
      )}

      {success && (
        <div className="ai-message success">
          <CheckCircle2 size={18} /> {success}
        </div>
      )}

      <section className="ai-panel">
        <div className="ai-panel-heading">
          <div>
            <span className="ai-step">ANALYSIS INPUT</span>
            <h2>Research sample</h2>
            <p>Select a test sample for the LSTM analysis.</p>
          </div>
          <Database size={23} />
        </div>

        <div className="ai-controls">
          <div>
            <label htmlFor="aiSampleIndex">Test sample index</label>
            <input
              id="aiSampleIndex"
              type="number"
              min="0"
              max="6997"
              value={sampleIndex}
              onChange={(event) =>
                setSampleIndex(event.target.value === "" ? "" : Number(event.target.value))
              }
            />
          </div>

          <button
            className="ai-secondary-button"
            disabled={
              loading ||
              sampleIndex === "" ||
              !Number.isInteger(sampleIndex) ||
              sampleIndex < 0 ||
              sampleIndex > 6997
            }
            onClick={() => loadSample(sampleIndex)}
          >
            <RefreshCw size={16} />
            {loading ? "Loading..." : "Load sample"}
          </button>
        </div>

        {sample && (
          <>
            <div className="ai-sample-meta">
              <span><small>DATA SOURCE</small><strong>{sample.source}</strong></span>
              <span><small>SAMPLE</small><strong>{sample.sample_index}</strong></span>
              <span><small>HISTORY</small><strong>144 records</strong></span>
              <span><small>FORECAST</small><strong>60 minutes</strong></span>
            </div>

            <label className="ai-acknowledgement">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(event) => setAcknowledged(event.target.checked)}
              />
              I understand that this is research data, not my personal glucose measurements.
            </label>

            <button
              className="ai-primary-button"
              disabled={!acknowledged || predicting}
              onClick={runAnalysis}
            >
              <Sparkles size={17} />
              {predicting ? "Analyzing..." : "Run AI Analysis"}
            </button>
          </>
        )}
      </section>

      <section className="ai-stats-grid">
        <StatCard
          label="Historical average"
          value={average === null ? "--" : average.toFixed(1)}
          caption="Dataset glucose units"
          icon={Activity}
        />
        <StatCard
          label="Historical minimum"
          value={minimum === null ? "--" : minimum.toFixed(1)}
          caption="Across 144 records"
          icon={TrendingDown}
        />
        <StatCard
          label="Historical maximum"
          value={maximum === null ? "--" : maximum.toFixed(1)}
          caption="Across 144 records"
          icon={TrendingUp}
        />
        <StatCard
          label="Saved forecasts"
          value={history.length}
          caption="In your account"
          icon={Clock3}
        />
      </section>

      <section className="ai-panel">
        <div className="ai-panel-heading">
          <div>
            <span className="ai-step">MODEL OUTPUT</span>
            <h2>One-hour glucose forecast</h2>
            <p>12 predictions, generated at five-minute intervals.</p>
          </div>
          <Activity size={23} />
        </div>

        {prediction ? (
          <>
            <div className="ai-result-summary">
              <div>
                <small>FORECAST TREND</small>
                <strong><TrendIcon size={19} /> {trend}</strong>
              </div>
              <div>
                <small>FIRST FORECAST</small>
                <strong>{firstForecast.toFixed(1)}</strong>
              </div>
              <div>
                <small>LAST FORECAST</small>
                <strong>{lastForecast.toFixed(1)}</strong>
              </div>
              <div>
                <small>FORECAST POINTS</small>
                <strong>{forecast.length}</strong>
              </div>
            </div>

            <ForecastChart
              values={forecast}
              minutes={prediction.forecast_minutes}
            />

            <div className="ai-observation">
              <Sparkles size={20} />
              <div>
                <strong>Forecast observation</strong>
                <p>
                  {trend === "Increasing"
                    ? "The model's forecast values increase from the first to the last prediction point."
                    : trend === "Decreasing"
                      ? "The model's forecast values decrease from the first to the last prediction point."
                      : "The model's first and last forecast values are equal or show no overall direction."}
                  {" "}This describes the model output only; it is not a clinical risk assessment.
                </p>
              </div>
            </div>

            <p className="ai-disclaimer">
              Research prototype only. Forecasts are not clinically validated and
              must not be used for insulin dosing, diagnosis, or treatment decisions.
            </p>
          </>
        ) : (
          <div className="ai-empty">
            <Brain size={32} />
            <h3>Analysis not generated yet</h3>
            <p>Load a sample, acknowledge its research status, and run AI Analysis.</p>
          </div>
        )}
      </section>

      <section className="ai-panel">
        <div className="ai-panel-heading">
          <div>
            <span className="ai-step">PREVIOUS RESULTS</span>
            <h2>Analysis history</h2>
            <p>Your saved LSTM forecasts.</p>
          </div>
          <Clock3 size={23} />
        </div>

        {history.length === 0 ? (
          <div className="ai-empty">No saved forecasts are available yet.</div>
        ) : (
          <div className="ai-history-list">
            {history.map((item) => (
              <div className="ai-history-row" key={item.prediction_id}>
                <div className="ai-history-icon"><Activity size={19} /></div>
                <div>
                  <strong>Research forecast</strong>
                  <small>
                    {item.created_at
                      ? new Date(item.created_at).toLocaleString("en-IN")
                      : "Date unavailable"}
                  </small>
                </div>
                <span>{item.predicted_glucose?.length ?? 0} points</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
