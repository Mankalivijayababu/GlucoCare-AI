
import { useEffect, useMemo, useState } from "react";
import {
  History as HistoryIcon,
  Activity,
  HeartPulse,
  Utensils,
  RefreshCw,
  Clock,
  AlertCircle,
} from "lucide-react";
import api from "../services/api";

const filters = ["All", "Glucose", "Blood Pressure", "Food"];

function formatDate(value) {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getAverage(values) {
  if (!Array.isArray(values) || values.length === 0) {
    return null;
  }

  const numbers = values.map(Number).filter(Number.isFinite);

  if (numbers.length === 0) {
    return null;
  }

  return numbers.reduce((sum, value) => sum + value, 0) /
    numbers.length;
}

export default function History() {
  const [records, setRecords] = useState([]);
  const [filter, setFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchHistory = async () => {
    setLoading(true);
    setError("");

    try {
      const [glucoseResponse, bpResponse, foodResponse] =
        await Promise.all([
          api.get("/api/glucose/history"),
          api.get("/api/blood-pressure"),
          api.get("/api/food-logs"),
        ]);

      const glucoseRecords =
        glucoseResponse.data?.history || [];

      const bpRecords = Array.isArray(bpResponse.data)
        ? bpResponse.data
        : [];

      const foodRecords = Array.isArray(foodResponse.data)
        ? foodResponse.data
        : [];

      const combined = [
        ...glucoseRecords.map((record) => ({
          type: "Glucose",
          id: record.prediction_id,
          date: record.created_at || record.timestamp,
          data: record,
        })),

        ...bpRecords.map((record) => ({
          type: "Blood Pressure",
          id: record.id,
          date: record.measured_at,
          data: record,
        })),

        ...foodRecords.map((record) => ({
          type: "Food",
          id: record.id,
          date: record.logged_at,
          data: record,
        })),
      ];

      combined.sort((a, b) => {
        const dateA = new Date(a.date || 0).getTime();
        const dateB = new Date(b.date || 0).getTime();

        return dateB - dateA;
      });

      setRecords(combined);
    } catch (err) {
      console.error("History loading error:", err);

      if (err.response?.status === 401) {
        setError(
          "Your session could not be authenticated. Please log out and log in again."
        );
      } else if (err.response?.status === 500) {
        setError(
          "The server encountered an error while loading your records. Please try again."
        );
      } else {
        setError(
          err.response?.data?.detail ||
            "Unable to load your health history. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const filteredRecords = useMemo(() => {
    if (filter === "All") {
      return records;
    }

    return records.filter(
      (record) => record.type === filter
    );
  }, [records, filter]);

  const counts = useMemo(
    () => ({
      all: records.length,
      glucose: records.filter(
        (record) => record.type === "Glucose"
      ).length,
      bp: records.filter(
        (record) => record.type === "Blood Pressure"
      ).length,
      food: records.filter(
        (record) => record.type === "Food"
      ).length,
    }),
    [records]
  );

  const renderRecord = (record) => {
    if (record.type === "Glucose") {
      const prediction = record.data;
      const average = getAverage(
        prediction.predicted_glucose
      );

      return (
        <div className="history-record-content">
          <div className="history-record-title">
            <Activity size={19} />
            <div>
              <h3>Glucose Forecast</h3>
              <p>12-point forecast · 1-hour horizon</p>
            </div>
          </div>

          <div className="history-record-details">
            <div className="history-value">
              <span>Forecast average</span>
              <strong>
                {average !== null
                  ? average.toFixed(1)
                  : "--"}
              </strong>
              <small>Dataset units</small>
            </div>

            <div className="history-value">
              <span>Forecast points</span>
              <strong>
                {prediction.predicted_glucose?.length || 0}
              </strong>
              <small>Predicted values</small>
            </div>
          </div>

          <div className="history-record-footer">
            <span>
              <Clock size={14} />
              {formatDate(record.date)}
            </span>
          </div>

          <p className="history-research-note">
            Research forecast, not clinically validated.
          </p>
        </div>
      );
    }

    if (record.type === "Blood Pressure") {
      const bp = record.data;

      return (
        <div className="history-record-content">
          <div className="history-record-title">
            <HeartPulse size={19} />
            <div>
              <h3>Blood Pressure Reading</h3>
              <p>Manual blood pressure record</p>
            </div>
          </div>

          <div className="history-record-details">
            <div className="history-value">
              <span>Blood pressure</span>
              <strong>
                {bp.systolic}/{bp.diastolic}
              </strong>
              <small>mmHg</small>
            </div>

            <div className="history-value">
              <span>Pulse</span>
              <strong>{bp.pulse ?? "--"}</strong>
              <small>BPM</small>
            </div>
          </div>

          <div className="history-record-footer">
            <span>
              <Clock size={14} />
              {formatDate(record.date)}
            </span>
          </div>
        </div>
      );
    }

    if (record.type === "Food") {
      const food = record.data;

      return (
        <div className="history-record-content">
          <div className="history-record-title">
            <Utensils size={19} />
            <div>
              <h3>{food.food_name}</h3>
              <p>
                {food.serving_size} ·{" "}
                {food.input_method || "manual"}
              </p>
            </div>
          </div>

          <div className="history-record-details history-food-details">
            <div className="history-value">
              <span>Calories</span>
              <strong>{food.calories ?? "--"}</strong>
              <small>kcal</small>
            </div>

            <div className="history-value">
              <span>Carbohydrates</span>
              <strong>
                {food.carbohydrates_g ?? "--"}
              </strong>
              <small>g</small>
            </div>

            <div className="history-value">
              <span>Protein</span>
              <strong>{food.protein_g ?? "--"}</strong>
              <small>g</small>
            </div>

            <div className="history-value">
              <span>Fat</span>
              <strong>{food.fat_g ?? "--"}</strong>
              <small>g</small>
            </div>
          </div>

          <div className="history-record-footer">
            <span>
              <Clock size={14} />
              {formatDate(record.date)}
            </span>
          </div>
        </div>
      );
    }

    return null;
  };

  return (
    <div className="history-page">
      <div className="history-heading">
        <span className="history-eyebrow">
          <HistoryIcon size={16} />
          HEALTH RECORDS
        </span>

        <div className="history-heading-row">
          <div>
            <h1>Health History</h1>
            <p>
              Review your saved glucose forecasts, blood pressure
              readings and food records.
            </p>
          </div>

          <button
            className="history-refresh-button"
            onClick={fetchHistory}
            disabled={loading}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>
      </div>

      <div className="history-stat-grid">
        <div className="history-stat-card">
          <span>Total records</span>
          <strong>{counts.all}</strong>
          <small>Across all categories</small>
        </div>

        <div className="history-stat-card">
          <span>Glucose</span>
          <strong>{counts.glucose}</strong>
          <small>Forecast records</small>
        </div>

        <div className="history-stat-card">
          <span>Blood pressure</span>
          <strong>{counts.bp}</strong>
          <small>BP measurements</small>
        </div>

        <div className="history-stat-card">
          <span>Food</span>
          <strong>{counts.food}</strong>
          <small>Food log records</small>
        </div>
      </div>

      <section className="history-main-card">
        <div className="history-toolbar">
          <div>
            <h2>Records timeline</h2>
            <p>Latest records appear first.</p>
          </div>

          <div className="history-filters">
            {filters.map((item) => (
              <button
                key={item}
                className={`history-filter ${
                  filter === item ? "active" : ""
                }`}
                onClick={() => setFilter(item)}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="history-state">
            <RefreshCw
              size={24}
              className="history-loading-icon"
            />
            <p>Loading your health records...</p>
          </div>
        ) : error ? (
          <div className="history-state history-error">
            <AlertCircle size={24} />
            <p>{error}</p>
            <button onClick={fetchHistory}>Retry</button>
          </div>
        ) : filteredRecords.length === 0 ? (
          <div className="history-state">
            <HistoryIcon size={32} />
            <h3>No records found</h3>
            <p>
              There are no records in this category yet.
            </p>
          </div>
        ) : (
          <div className="history-timeline">
            {filteredRecords.map((record, index) => (
              <div
                className="history-timeline-item"
                key={`${record.type}-${record.id || index}`}
              >
                <div
                  className={`history-timeline-marker ${
                    record.type === "Glucose"
                      ? "glucose-marker"
                      : record.type === "Blood Pressure"
                      ? "bp-marker"
                      : "food-marker"
                  }`}
                >
                  {record.type === "Glucose" ? (
                    <Activity size={18} />
                  ) : record.type === "Blood Pressure" ? (
                    <HeartPulse size={18} />
                  ) : (
                    <Utensils size={18} />
                  )}
                </div>

                <div className="history-timeline-card">
                  {renderRecord(record)}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="history-disclaimer">
        GlucoCare AI is a research prototype. Glucose forecasts
        are not clinically validated and must not be used for
        treatment decisions.
      </div>
    </div>
  );
}
