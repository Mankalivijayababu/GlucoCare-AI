
import { useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock3,
  Database,
  History,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import api from "../services/api";

function ForecastChart({ values, minutes }) {
  if (!values?.length) {
    return (
      <div className="gm-empty">
        <Activity size={30} />
        <p>Your forecast will appear here after prediction.</p>
      </div>
    );
  }

  const numeric = values.map(Number);
  const min = Math.min(...numeric);
  const max = Math.max(...numeric);
  const range = max - min || 1;

  const points = numeric.map((value, index) => ({
    x: 35 + (index / Math.max(numeric.length - 1, 1)) * 530,
    y: 150 - ((value - min) / range) * 110,
    value,
  }));

  const line = points.map((p) => `${p.x},${p.y}`).join(" ");

  return (
    <div className="gm-chart">
      <svg viewBox="0 0 600 180" role="img" aria-label="LSTM glucose forecast">
        {[40, 80, 120, 160].map((y) => (
          <line
            key={y}
            x1="35"
            y1={y}
            x2="565"
            y2={y}
            stroke="#e8eef2"
            strokeDasharray="4 5"
          />
        ))}

        <polyline
          points={line}
          fill="none"
          stroke="#159b93"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {points.map((point, index) => (
          <circle
            key={index}
            cx={point.x}
            cy={point.y}
            r="4"
            fill="#fff"
            stroke="#159b93"
            strokeWidth="2"
          >
            <title>{point.value.toFixed(2)}</title>
          </circle>
        ))}
      </svg>

      <div className="gm-chart-axis">
        <span>+5 min</span>
        <span>+30 min</span>
        <span>+60 min</span>
      </div>
      <div className="gm-prediction-grid">
        {points.map((point, index) => (
          <div key={index}>
            <strong>{point.value.toFixed(1)}</strong>
            <small>+{minutes[index] ?? (index + 1) * 5} min</small>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatDate(value) {
  if (!value) return "Date unavailable";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function GlucoseMonitoring() {
  const [sample, setSample] = useState(null);
  const [sampleIndex, setSampleIndex] = useState(0);
  const [acknowledged, setAcknowledged] = useState(false);

  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState([]);

  const [loadingSample, setLoadingSample] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function loadSample(index = sampleIndex) {
    try {
      setLoadingSample(true);
      setError("");
      setSuccess("");
      setPrediction(null);
      setAcknowledged(false);

      const response = await api.get(
        "/api/glucose/dataset/sample",
        {
          params: {
            split: "test",
            index,
          },
        }
      );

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
        "Unable to load the research dataset."
      );
    } finally {
      setLoadingSample(false);
    }
  }

  async function loadHistory() {
    try {
      setLoadingHistory(true);

      const response = await api.get("/api/glucose/history");

      setHistory(response.data.history ?? []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load prediction history."
      );
    } finally {
      setLoadingHistory(false);
    }
  }

  async function generatePrediction() {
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
        throw new Error("The prediction response has an invalid format.");
      }

      setPrediction(result);
      setSuccess("Research forecast generated and saved successfully.");

      await loadHistory();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.message ||
        "Unable to generate glucose forecast."
      );
    } finally {
      setPredicting(false);
    }
  }

  useEffect(() => {
    loadSample(0);
    loadHistory();
  }, []);

  return (
    <div className="gm-page">
      <div className="gm-page-heading">
        <div>
          <div className="gm-eyebrow">
            <span /> MACHINE LEARNING MODULE
          </div>
          <h1>Glucose Monitoring</h1>
          <p>
            Explore one-hour glucose forecasts generated by your LSTM model.
          </p>
        </div>
        <div className="gm-model-status">
          <span />
          LSTM model integration
        </div>
      </div>

      <div className="gm-research-banner">
        <Database size={21} />
        <div>
          <strong>Research dataset mode</strong>
          <p>
            Predictions use HUPA-UCM research participant data.
            They do not represent your personal glucose measurements.
          </p>
        </div>
      </div>

      {error && (
        <div className="gm-alert error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {success && (
        <div className="gm-alert success">
          <CheckCircle2 size={18} />
          {success}
        </div>
      )}

      <section className="gm-panel">
        <div className="gm-section-heading">
          <div>
            <span className="gm-section-label">STEP 01</span>
            <h2>Historical Dataset Selection</h2>
            <p>Choose a historical sample for research prediction.</p>
          </div>
          <Database size={22} />
        </div>

        <div className="gm-sample-controls">
          <div>
            <label htmlFor="sampleIndex">Test dataset sample index</label>
            <input
              id="sampleIndex"
              type="number"
              min="0"
              max="6997"
              value={sampleIndex}
              onChange={(event) => {
                const value = event.target.value;
                setSampleIndex(value === "" ? "" : Number(value));
              }}
            />
          </div>

          <button
            className="gm-secondary-button"
            disabled={
              loadingSample ||
              sampleIndex === "" ||
              !Number.isInteger(sampleIndex) ||
              sampleIndex < 0 ||
              sampleIndex > 6997
            }
            onClick={() => loadSample(sampleIndex)}
          >
            <RefreshCw size={16} />
            {loadingSample ? "Loading..." : "Load sample"}
          </button>
        </div>

        {sample && (
          <>
            <div className="gm-sample-information">
              <div>
                <small>DATA SOURCE</small>
                <strong>{sample.source}</strong>
              </div>
              <div>
                <small>DATA SPLIT</small>
                <strong>{sample.split.toUpperCase()}</strong>
              </div>
              <div>
                <small>SAMPLE INDEX</small>
                <strong>{sample.sample_index}</strong>
              </div>
              <div>
                <small>HISTORICAL RECORDS</small>
                <strong>{sample.lookback_steps} records</strong>
              </div>
            </div>

            <div className="gm-feature-list">
              {sample.feature_columns.map((feature) => (
                <span key={feature}>{feature.replaceAll("_", " ")}</span>
              ))}
            </div>

            <div className="gm-data-acknowledgement">
              <label>
                <input
                  type="checkbox"
                  checked={acknowledged}
                  onChange={(event) =>
                    setAcknowledged(event.target.checked)
                  }
                />
                <span>
                  I understand that this is a research-dataset sample,
                  not my personal glucose history or a live measurement.
                </span>
              </label>
            </div>

            <button
              className="gm-primary-button"
              onClick={generatePrediction}
              disabled={!acknowledged || predicting}
            >
              <Sparkles size={17} />
              {predicting
                ? "Generating forecast..."
                : "Generate 1-hour research forecast"}
            </button>
          </>
        )}
      </section>

      <section className="gm-panel">
        <div className="gm-section-heading">
          <div>
            <span className="gm-section-label">STEP 02</span>
            <h2>Glucose Forecast Results</h2>
            <p>Twelve predicted values at five-minute intervals.</p>
          </div>
          <Activity size={22} />
        </div>

        {prediction ? (
          <>
            <div className="gm-result-meta">
              <div>
                <span>Prediction ID</span>
                <strong>{prediction.prediction_id ?? "Generated"}</strong>
              </div>
              <div>
                <span>Forecast duration</span>
                <strong>60 minutes</strong>
              </div>
              <div>
                <span>Model status</span>
                <strong>Research prototype</strong>
              </div>
            </div>

            <ForecastChart
              values={prediction.predicted_glucose}
              minutes={prediction.forecast_minutes}
            />

            <p className="gm-disclaimer">
              Model outputs are experimental research predictions.
              They are not clinically validated and must not be used
              for insulin dosing or treatment decisions.
            </p>
          </>
        ) : (
          <div className="gm-empty">
            <Activity size={30} />
            <h3>No forecast generated</h3>
            <p>
              Load a dataset sample, acknowledge its research status,
              and generate a forecast to view results here.
            </p>
          </div>
        )}
      </section>

      <section className="gm-panel">
        <div className="gm-section-heading">
          <div>
            <span className="gm-section-label">STEP 03</span>
            <h2>Prediction History</h2>
            <p>Previously generated forecasts saved to your account.</p>
          </div>
          <History size={22} />
        </div>

        {loadingHistory ? (
          <div className="gm-empty">Loading prediction history...</div>
        ) : history.length === 0 ? (
          <div className="gm-empty">
            <Clock3 size={28} />
            <h3>No saved predictions</h3>
            <p>Your generated forecasts will appear here.</p>
          </div>
        ) : (
          <div className="gm-history-list">
            {history.map((item) => (
              <div className="gm-history-item" key={item.prediction_id}>
                <div className="gm-history-icon">
                  <Activity size={19} />
                </div>
                <div className="gm-history-details">
                  <strong>Research forecast</strong>
                  <small>{formatDate(item.created_at)}</small>
                </div>
                <div className="gm-history-values">
                  <strong>
                    {item.predicted_glucose?.length ?? 0} points
                  </strong>
                  <small>{item.model_status || "Model status unavailable"}</small>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="gm-footer-note">
        <ShieldCheck size={17} />
        This application is a research prototype and is not intended
        for clinical decision-making.
      </div>
    </div>
  );
}
