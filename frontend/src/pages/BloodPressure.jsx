
import { useEffect, useState } from "react";
import {
  HeartPulse,
  Plus,
  Trash2,
  RefreshCw,
  Clock3,
  Activity,
  AlertCircle,
  CheckCircle2,
  CalendarDays,
} from "lucide-react";
import api from "../services/api";

function formatDate(value) {
  if (!value) return "Date unavailable";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function ReadingCard({ title, value, unit }) {
  return (
    <div className="bp-metric">
      <span>{title}</span>
      <strong>{value ?? "—"}</strong>
      <small>{unit}</small>
    </div>
  );
}

export default function BloodPressure() {
  const [readings, setReadings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [form, setForm] = useState({
    systolic: "",
    diastolic: "",
    pulse: "",
    measured_at: new Date().toISOString().slice(0, 16),
  });

  async function loadReadings() {
    try {
      setLoading(true);
      setError("");

      const response = await api.get("/api/blood-pressure");
      setReadings(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to retrieve blood pressure readings."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReadings();
  }, []);

  function updateField(event) {
    setForm((previous) => ({
      ...previous,
      [event.target.name]: event.target.value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setSuccess("");

    const systolic = Number(form.systolic);
    const diastolic = Number(form.diastolic);
    const pulse = form.pulse === "" ? null : Number(form.pulse);

    if (
      !Number.isInteger(systolic) ||
      !Number.isInteger(diastolic) ||
      systolic < 50 ||
      systolic > 300 ||
      diastolic < 30 ||
      diastolic > 200
    ) {
      setError("Enter valid systolic and diastolic values.");
      return;
    }

    if (systolic <= diastolic) {
      setError("Systolic pressure must be greater than diastolic pressure.");
      return;
    }

    if (
      pulse !== null &&
      (!Number.isInteger(pulse) || pulse < 20 || pulse > 250)
    ) {
      setError("Pulse must be between 20 and 250 beats per minute.");
      return;
    }

    try {
      setSaving(true);

      await api.post("/api/blood-pressure", {
        systolic,
        diastolic,
        pulse,
        measured_at: form.measured_at
          ? new Date(form.measured_at).toISOString()
          : null,
      });

      setSuccess("Blood pressure reading saved successfully.");

      setForm({
        systolic: "",
        diastolic: "",
        pulse: "",
        measured_at: new Date().toISOString().slice(0, 16),
      });

      await loadReadings();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to save the blood pressure reading."
      );
    } finally {
      setSaving(false);
    }
  }

  async function deleteReading(id) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this reading?"
    );

    if (!confirmed) return;

    try {
      setDeleting(id);
      setError("");
      setSuccess("");

      await api.delete(`/api/blood-pressure/${id}`);

      setReadings((previous) =>
        previous.filter((reading) => reading.id !== id)
      );

      setSuccess("Reading deleted successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to delete this reading."
      );
    } finally {
      setDeleting("");
    }
  }

  const latest = readings[0];

  const average = readings.length
    ? {
        systolic: Math.round(
          readings.reduce((sum, item) => sum + item.systolic, 0) /
          readings.length
        ),
        diastolic: Math.round(
          readings.reduce((sum, item) => sum + item.diastolic, 0) /
          readings.length
        ),
      }
    : null;

  return (
    <div className="bp-page">
      <section className="bp-heading">
        <div>
          <div className="bp-eyebrow">
            <span /> CARDIOVASCULAR HEALTH RECORDS
          </div>
          <h1>Blood Pressure Monitoring</h1>
          <p>
            Record and review your manually entered blood pressure readings.
          </p>
        </div>

        <button
          className="bp-refresh"
          onClick={loadReadings}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </section>

      {error && (
        <div className="bp-alert error">
          <AlertCircle size={17} />
          {error}
        </div>
      )}

      {success && (
        <div className="bp-alert success">
          <CheckCircle2 size={17} />
          {success}
        </div>
      )}

      <section className="bp-summary-grid">
        <ReadingCard
          title="Latest systolic"
          value={latest?.systolic}
          unit="mmHg"
        />
        <ReadingCard
          title="Latest diastolic"
          value={latest?.diastolic}
          unit="mmHg"
        />
        <ReadingCard
          title="Latest pulse"
          value={latest?.pulse}
          unit="bpm"
        />
        <ReadingCard
          title="Total recorded readings"
          value={readings.length}
          unit="records"
        />
      </section>

      <section className="bp-content-grid">
        <div className="bp-panel bp-form-panel">
          <div className="bp-panel-heading">
            <div>
              <span className="bp-section-label">NEW RECORD</span>
              <h2>Add blood pressure reading</h2>
              <p>Enter values from your BP measuring device.</p>
            </div>
            <div className="bp-icon">
              <Plus size={20} />
            </div>
          </div>

          <form onSubmit={handleSubmit} className="bp-form">
            <div className="bp-field">
              <label htmlFor="systolic">Systolic pressure (mmHg)</label>
              <input
                id="systolic"
                name="systolic"
                type="number"
                min="50"
                max="300"
                required
                value={form.systolic}
                onChange={updateField}
                placeholder="e.g. 120"
              />
            </div>

            <div className="bp-field">
              <label htmlFor="diastolic">Diastolic pressure (mmHg)</label>
              <input
                id="diastolic"
                name="diastolic"
                type="number"
                min="30"
                max="200"
                required
                value={form.diastolic}
                onChange={updateField}
                placeholder="e.g. 80"
              />
            </div>

            <div className="bp-field">
              <label htmlFor="pulse">Pulse rate (optional, bpm)</label>
              <input
                id="pulse"
                name="pulse"
                type="number"
                min="20"
                max="250"
                value={form.pulse}
                onChange={updateField}
                placeholder="e.g. 72"
              />
            </div>

            <div className="bp-field">
              <label htmlFor="measured_at">Measurement date and time</label>
              <input
                id="measured_at"
                name="measured_at"
                type="datetime-local"
                value={form.measured_at}
                onChange={updateField}
              />
            </div>

            <button
              type="submit"
              className="bp-submit"
              disabled={saving}
            >
              <Plus size={17} />
              {saving ? "Saving reading..." : "Save reading"}
            </button>
          </form>
        </div>

        <div className="bp-panel bp-overview-panel">
          <div className="bp-panel-heading">
            <div>
              <span className="bp-section-label">RECORD OVERVIEW</span>
              <h2>Reading summary</h2>
              <p>Calculated from your saved records.</p>
            </div>
            <Activity size={22} />
          </div>

          {average ? (
            <>
              <div className="bp-average">
                <span>Average of available readings</span>
                <strong>
                  {average.systolic}/{average.diastolic}
                  <small> mmHg</small>
                </strong>
              </div>

              <div className="bp-overview-detail">
                <span>Records available</span>
                <strong>{readings.length}</strong>
              </div>

              <div className="bp-overview-detail">
                <span>Most recent measurement</span>
                <strong>{formatDate(latest?.measured_at)}</strong>
              </div>
            </>
          ) : (
            <div className="bp-empty">
              <HeartPulse size={30} />
              <h3>No readings available</h3>
              <p>Save your first reading to see your summary.</p>
            </div>
          )}
        </div>
      </section>

      <section className="bp-panel bp-history-panel">
        <div className="bp-panel-heading">
          <div>
            <span className="bp-section-label">MEASUREMENT RECORDS</span>
            <h2>Blood pressure history</h2>
            <p>Your latest manually entered readings.</p>
          </div>
          <Clock3 size={21} />
        </div>

        {loading ? (
          <div className="bp-empty">Loading readings...</div>
        ) : readings.length === 0 ? (
          <div className="bp-empty">
            <HeartPulse size={30} />
            <h3>No blood pressure history</h3>
            <p>Your saved readings will appear here.</p>
          </div>
        ) : (
          <div className="bp-table-wrapper">
            <table className="bp-table">
              <thead>
                <tr>
                  <th>Measurement date</th>
                  <th>Systolic</th>
                  <th>Diastolic</th>
                  <th>Pulse</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {readings.map((reading) => (
                  <tr key={reading.id}>
                    <td>
                      <div className="bp-date-cell">
                        <CalendarDays size={15} />
                        {formatDate(reading.measured_at)}
                      </div>
                    </td>
                    <td>{reading.systolic} mmHg</td>
                    <td>{reading.diastolic} mmHg</td>
                    <td>{reading.pulse ?? "—"}</td>
                    <td>
                      <button
                        className="bp-delete"
                        onClick={() => deleteReading(reading.id)}
                        disabled={deleting === reading.id}
                        aria-label="Delete reading"
                      >
                        <Trash2 size={16} />
                        {deleting === reading.id ? "Deleting" : "Delete"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="bp-note">
        <HeartPulse size={17} />
        <p>
          These are manually entered records, not automatic device readings.
          This screen provides record keeping, not a medical diagnosis.
          Consult a qualified healthcare professional about your readings.
        </p>
      </div>
    </div>
  );
}
