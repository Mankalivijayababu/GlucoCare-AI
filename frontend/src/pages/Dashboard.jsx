import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  Apple,
  CalendarDays,
  ChartLine,
  Clock3,
  Droplets,
  Utensils,
  ShieldCheck,
} from "lucide-react";

import { NavLink } from "react-router-dom";
import api from "../services/api";

function formatTime(value) {
  if (!value) return "Time unavailable";

  return new Date(value).toLocaleTimeString("en-IN", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatDate(value) {
  if (!value) return "Today";

  return new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

function ForecastChart({ prediction }) {
  const values = prediction?.predicted_glucose ?? [];
  const minutes = prediction?.forecast_minutes ?? [];

  const points = useMemo(() => {
    if (!values.length) return [];

    const numericValues = values.map(Number);
    const min = Math.min(...numericValues);
    const max = Math.max(...numericValues);
    const range = max - min || 1;

    return numericValues.map((value, index) => ({
      x: 35 + (index / Math.max(values.length - 1, 1)) * 530,
      y: 155 - ((value - min) / range) * 115,
      value,
    }));
  }, [values]);

  if (!values.length) {
    return (
      <div className="dashboard-empty">
        <ChartLine size={30} />
        <h3>No glucose forecasts yet</h3>
        <p>
          Your forecast will appear here after your first
          successful prediction.
        </p>
      </div>
    );
  }

  const polyline = points.map((p) => `${p.x},${p.y}`).join(" ");

  return (
    <div className="forecast-chart">
      <div className="forecast-chart-legend">
        <span>
          <i /> Predicted glucose
        </span>
        <small>{values.length} forecast points</small>
      </div>

      <svg
        viewBox="0 0 600 195"
        className="forecast-svg"
        role="img"
        aria-label="Predicted glucose forecast chart"
      >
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
          points={polyline}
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
            fill="#ffffff"
            stroke="#159b93"
            strokeWidth="2.5"
          >
            <title>{point.value.toFixed(2)}</title>
          </circle>
        ))}
      </svg>

      <div className="forecast-chart-labels">
        <span>Now</span>
        <span>Forecast horizon: 1 hour</span>
      </div>

      <div className="forecast-values">
        {points.slice(0, 4).map((point, index) => (
          <div key={index}>
            <strong>{point.value.toFixed(1)}</strong>
            <small>
              {minutes[index] !== undefined
                ? `+${minutes[index]} min`
                : `Point ${index + 1}`}
            </small>
          </div>
        ))}
      </div>

      <p className="dashboard-chart-note">
        Values are model predictions, not live glucose measurements.
        Units: {prediction?.units ?? "Not specified by the model"}.
      </p>
    </div>
  );
}

function MetricCard({ icon: Icon, title, value, unit, description }) {
  return (
    <div className="dashboard-metric-card">
      <div className="metric-icon">
        <Icon size={20} />
      </div>

      <p>{title}</p>

      <div className="metric-value">
        {value} <small>{unit}</small>
      </div>

      <span>{description}</span>
    </div>
  );
}

export default function Dashboard() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDashboard() {
      try {
        setLoading(true);
        setError("");

        const response = await api.get("/api/dashboard");

        if (active) {
          setDashboard(response.data);
        }
      } catch (err) {
        if (active) {
          setError(
            err.response?.data?.detail ||
              "Unable to load dashboard data. Please try again."
          );
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      active = false;
    };
  }, []);

  const nutrition = dashboard?.nutrition;
  const latestPrediction = dashboard?.glucose?.latest_prediction;
  const foodLogs = nutrition?.recent_food_logs ?? [];

  return (
    <div className="dashboard-content">
      <section className="dashboard-welcome">
        <div>
          <div className="dashboard-eyebrow">
            <span className="status-dot" />
            PERSONAL HEALTH WORKSPACE
          </div>

          <h1>Welcome to GlucoCare AI</h1>

          <p>
            Review your glucose forecasts and daily nutrition activity.
          </p>
        </div>

        <div className="dashboard-date">
          <CalendarDays size={17} />
          {formatDate(dashboard?.date)}
        </div>
      </section>

      {error && (
        <div className="dashboard-error">
          <div>
            <strong>Dashboard data unavailable</strong>
            <p>{error}</p>
          </div>

          <button onClick={() => window.location.reload()}>
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="dashboard-loading">
          <div className="loading-spinner" />
          <p>Loading your health dashboard...</p>
        </div>
      ) : (
        <>
          <section className="dashboard-metrics">
            <MetricCard
              icon={Apple}
              title="Food entries today"
              value={nutrition?.food_logs_today ?? 0}
              unit="entries"
              description="Recorded food logs"
            />

            <MetricCard
              icon={Utensils}
              title="Calories consumed"
              value={nutrition?.total_calories?.toFixed(1) ?? "0.0"}
              unit="kcal"
              description="From today's food logs"
            />

            <MetricCard
              icon={Droplets}
              title="Carbohydrates"
              value={
                nutrition?.total_carbohydrates_g?.toFixed(1) ?? "0.0"
              }
              unit="g"
              description="Estimated daily intake"
            />

            <MetricCard
              icon={Activity}
              title="Glucose forecasts"
              value={
                dashboard?.glucose?.total_predictions_available ?? 0
              }
              unit="saved"
              description="Available prediction records"
            />
          </section>

          <section className="dashboard-primary-grid">
            <div className="dashboard-panel forecast-panel">
              <div className="panel-heading">
                <div>
                  <span className="panel-eyebrow">
                    MACHINE LEARNING
                  </span>
                  <h2>Glucose Forecast</h2>
                  <p>Your latest available LSTM prediction</p>
                </div>

                <div className="panel-icon teal">
                  <ChartLine size={20} />
                </div>
              </div>

              <ForecastChart prediction={latestPrediction} />

              {latestPrediction && (
                <div className="forecast-timestamp">
                  <Clock3 size={14} />
                  Last generated:{" "}
                  {formatTime(latestPrediction.created_at)}
                </div>
              )}
            </div>

            <div className="dashboard-panel nutrition-panel">
              <div className="panel-heading">
                <div>
                  <span className="panel-eyebrow">
                    DAILY NUTRITION
                  </span>
                  <h2>Nutrition Summary</h2>
                  <p>Based on your confirmed food logs</p>
                </div>

                <div className="panel-icon green">
                  <Apple size={20} />
                </div>
              </div>

              <div className="nutrition-total">
                <strong>
                  {nutrition?.total_calories?.toFixed(1) ?? "0.0"}
                </strong>
                <span>kcal recorded today</span>
              </div>

              <div className="nutrition-breakdown">
                <div>
                  <span>Carbohydrates</span>
                  <strong>
                    {nutrition?.total_carbohydrates_g?.toFixed(1) ??
                      "0.0"}{" "}
                    g
                  </strong>
                </div>

                <div>
                  <span>Protein</span>
                  <strong>
                    {nutrition?.total_protein_g?.toFixed(1) ?? "0.0"} g
                  </strong>
                </div>

                <div>
                  <span>Fat</span>
                  <strong>
                    {nutrition?.total_fat_g?.toFixed(1) ?? "0.0"} g
                  </strong>
                </div>
              </div>

              <p className="nutrition-disclaimer">
                Nutrition values are estimates from recorded food entries.
              </p>
            </div>
          </section>

          <section className="dashboard-panel recent-food-panel">
            <div className="panel-heading recent-heading">
              <div>
                <span className="panel-eyebrow">
                  TODAY'S ACTIVITY
                </span>
                <h2>Recent Food Entries</h2>
                <p>Your latest recorded meals and food items</p>
              </div>

              <NavLink to="/food" className="panel-action">
                Food & Nutrition
              </NavLink>
            </div>

            {foodLogs.length === 0 ? (
              <div className="dashboard-empty food-empty">
                <Utensils size={27} />
                <h3>No food entries today</h3>
                <p>Your confirmed food logs will appear here.</p>
              </div>
            ) : (
              <div className="food-table-wrapper">
                <table className="food-table">
                  <thead>
                    <tr>
                      <th>Food item</th>
                      <th>Serving</th>
                      <th>Calories</th>
                      <th>Carbohydrates</th>
                      <th>Logged at</th>
                    </tr>
                  </thead>

                  <tbody>
                    {foodLogs.map((food) => (
                      <tr key={food.id}>
                        <td>
                          <div className="food-name-cell">
                            <div className="food-row-icon">
                              <Apple size={16} />
                            </div>

                            <strong>
                              {food.food_name || "Food item"}
                            </strong>
                          </div>
                        </td>

                        <td>{food.serving_size || "—"}</td>

                        <td>
                          {Number(food.calories || 0).toFixed(1)} kcal
                        </td>

                        <td>
                          {Number(
                            food.carbohydrates_g || 0
                          ).toFixed(1)}{" "}
                          g
                        </td>

                        <td>{formatTime(food.logged_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <div className="dashboard-disclaimer">
            <ShieldCheck size={17} />

            <p>
              <strong>Research prototype:</strong>{" "}
              {dashboard?.disclaimer ||
                "Glucose forecasts are not clinically validated. Do not use predictions for insulin dosing or treatment decisions."}
            </p>
          </div>
        </>
      )}

      <footer className="dashboard-footer">
        <span>
          GlucoCare AI · Personal health monitoring research prototype
        </span>

        <span>
          All times displayed in Indian Standard Time where applicable
        </span>
      </footer>
    </div>
  );
}