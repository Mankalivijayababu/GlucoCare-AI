
import { useEffect, useRef, useState } from "react";
import {
  Camera,
  ImagePlus,
  Mic,
  MicOff,
  Search,
  Calculator,
  CheckCircle2,
  Trash2,
  Utensils,
  AlertCircle,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import api from "../services/api";

function NutritionCards({ nutrition }) {
  if (!nutrition) return null;

  const values = nutrition.nutrition_for_serving ?? {};

  return (
    <div className="fn-nutrition-grid">
      <div>
        <small>Calories</small>
        <strong>{Number(values.calories ?? 0).toFixed(1)} kcal</strong>
      </div>
      <div>
        <small>Carbohydrates</small>
        <strong>{Number(values.carbohydrates_g ?? 0).toFixed(1)} g</strong>
      </div>
      <div>
        <small>Protein</small>
        <strong>{Number(values.protein_g ?? 0).toFixed(1)} g</strong>
      </div>
      <div>
        <small>Fat</small>
        <strong>{Number(values.fat_g ?? 0).toFixed(1)} g</strong>
      </div>
    </div>
  );
}

export default function FoodNutrition() {
  const [mode, setMode] = useState("image");

  // Preserve the original input method throughout the workflow.
  const [inputMethod, setInputMethod] = useState("image");

  const [description, setDescription] = useState("");
  const [image, setImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [recognition, setRecognition] = useState(null);
  const [items, setItems] = useState([]);
  const [selectedFood, setSelectedFood] = useState(null);
  const [servingGrams, setServingGrams] = useState("100");
  const [nutrition, setNutrition] = useState(null);
  const [history, setHistory] = useState([]);

  const [loading, setLoading] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const recognitionRef = useRef(null);
  const previewRef = useRef("");

  useEffect(() => {
    loadHistory();

    return () => {
      recognitionRef.current?.abort?.();

      if (previewRef.current) {
        URL.revokeObjectURL(previewRef.current);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function loadHistory() {
    try {
      const response = await api.get("/api/food-logs");

      const records = Array.isArray(response.data)
        ? response.data
        : response.data?.food_logs ??
          response.data?.logs ??
          response.data?.history ??
          [];

      setHistory(records);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to load food history."
      );
    }
  }

  function resetResults() {
    setRecognition(null);
    setItems([]);
    setSelectedFood(null);
    setNutrition(null);
    setError("");
    setMessage("");
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    setInputMethod(nextMode === "image" ? "image" : nextMode);
    resetResults();
  }

  function chooseImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("Choose a JPG, PNG or WEBP image.");
      event.target.value = "";
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setError("Image must be smaller than 10 MB.");
      event.target.value = "";
      return;
    }

    if (previewRef.current) {
      URL.revokeObjectURL(previewRef.current);
    }

    const objectUrl = URL.createObjectURL(file);
    previewRef.current = objectUrl;

    setImage(file);
    setPreview(objectUrl);
    setInputMethod("image");
    resetResults();
  }

  async function recognizeImage() {
    if (!image) {
      setError("Please upload a food image first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setItems([]);
      setSelectedFood(null);
      setNutrition(null);
      setInputMethod("image");

      const formData = new FormData();
      formData.append("file", image);

      const response = await api.post(
        "/api/food-logs/recognize-image",
        formData
      );

      setRecognition(response.data);

      const predicted = response.data?.prediction?.predicted_food;

      if (predicted) {
        setDescription(`1 serving ${predicted.replaceAll("_", " ")}`);
        setMessage(
          "Food predicted. Review the suggestions and select the correct food."
        );
      }
    } catch (err) {
      setError(
        err.response?.data?.detail || "Image recognition failed."
      );
    } finally {
      setLoading(false);
    }
  }

  async function estimateText(event) {
    event?.preventDefault();

    const textToEstimate = description.trim();

    if (!textToEstimate) {
      setError("Enter a food description first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setItems([]);
      setSelectedFood(null);
      setNutrition(null);
      console.log("Sending food description to backend:", description);
      const response = await api.post(
        "/api/food-logs/estimate-text",
        {
          description: textToEstimate,
        }
      );

      const parsedItems = response.data?.items ?? [];
      setItems(parsedItems);

      if (!parsedItems.length) {
        setError(
          "No food items identified. Try a clearer description, such as 100 g dosa."
        );
      } else {
        setMessage(
          "Food description processed. Review the serving and food matches."
        );
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to process food description."
      );
    } finally {
      setLoading(false);
    }
  }

  function startVoiceInput() {
    const SpeechRecognition =
      window.SpeechRecognition ||
      window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setError(
        "Voice input is not supported. Please try Google Chrome."
      );
      return;
    }

    recognitionRef.current?.abort?.();

    const speech = new SpeechRecognition();

    speech.lang = "en-IN";
    speech.interimResults = true;
    speech.continuous = false;
    speech.maxAlternatives = 1;

    const startingText = description.trim();

    speech.onstart = () => {
      setListening(true);
      setError("");
      setMessage("Listening... Speak your food and quantity.");
    };

    speech.onresult = (event) => {
      let transcript = "";

      for (let i = 0; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript + " ";
      }

      const combinedText = [
        startingText,
        transcript.trim(),
      ].filter(Boolean).join(" ");

      setDescription(combinedText);
    };

    speech.onerror = (event) => {
      if (event.error !== "aborted") {
        setError(
          `Voice recognition error: ${event.error}`
        );
      }
      setListening(false);
    };

    speech.onend = () => {
      setListening(false);
      setMessage(
        "Voice input completed. Review the text before submitting."
      );
    };

    recognitionRef.current = speech;

    try {
      speech.start();
    } catch {
      setListening(false);
      setError("Could not start voice input. Try again.");
    }
  }

  function stopVoiceInput() {
    recognitionRef.current?.stop?.();
    setListening(false);
  }

  function chooseFood(item, option) {
    if (!item || !option) return;

    setSelectedFood(option);
    setNutrition(null);
    setError("");

    setServingGrams(
  item.quantity_in_grams != null
    ? String(item.quantity_in_grams)
    : ""
);
  }

  async function calculateNutrition() {
    if (!selectedFood) {
      setError("Select a food match first.");
      return;
    }

    const grams = Number(servingGrams);

    if (!Number.isFinite(grams) || grams <= 0 || grams > 5000) {
      setError("Enter a serving weight between 1 and 5000 grams.");
      return;
    }

    try {
      setCalculating(true);
      setError("");
      setNutrition(null);

      const response = await api.post(
        "/api/food-logs/calculate-selection",
        {
          fdc_id: Number(selectedFood.fdc_id),
          serving_grams: grams,
        }
      );

      setNutrition(response.data);
      setMessage("Nutrition calculated. Review it before saving.");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Nutrition calculation failed."
      );
    } finally {
      setCalculating(false);
    }
  }

  async function confirmFood() {
    if (!nutrition || !selectedFood) {
      setError("Calculate and review nutrition before saving.");
      return;
    }

    const grams = Number(servingGrams);

    if (!Number.isFinite(grams) || grams <= 0 || grams > 5000) {
      setError("Enter a valid serving weight.");
      return;
    }

    try {
      setSaving(true);
      setError("");

      const response = await api.post(
        "/api/food-logs/confirm",
        {
          fdc_id: Number(selectedFood.fdc_id),
          serving_grams: grams,
          input_method: inputMethod,
        }
      );

      setMessage(
        response.data?.message ||
          "Food entry saved successfully."
      );

      setNutrition(null);
      setSelectedFood(null);
      setItems([]);
      setRecognition(null);
      setDescription("");
      setImage(null);

      if (previewRef.current) {
        URL.revokeObjectURL(previewRef.current);
        previewRef.current = "";
      }

      setPreview("");
      await loadHistory();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to save food entry."
      );
    } finally {
      setSaving(false);
    }
  }

  async function deleteFood(id) {
    if (!window.confirm("Delete this food record?")) return;

    try {
      await api.delete(`/api/food-logs/${id}`);
      setMessage("Food record deleted.");
      await loadHistory();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Unable to delete food record."
      );
    }
  }

  function selectImagePrediction(prediction) {
    const foodName = prediction.food_name.replaceAll("_", " ");

    setDescription(`1 serving ${predicted.replaceAll("_", " ")}`);
    setInputMethod("image");
    setSelectedFood(null);
    setNutrition(null);
    setError("");

    setMessage(
      `Selected ${foodName}. Find its nutrition match next.`
    );

    // Keep recognition visible until the user searches for nutrition.
  }

  async function findImageNutritionMatch() {
  console.log("FIND NUTRITION BUTTON CLICKED");
  console.log("Current food description:", description);

  setInputMethod("image");
  setMode("manual");

  if (!description.trim()) {
    console.error("Food description is empty");
    setError("Please select a food first.");
    return;
  }

  console.log("Calling estimateText API...");
  await estimateText();
}

  const imagePredictions =
    recognition?.prediction?.top_predictions ?? [];

  return (
    <main className="fn-page">
      <header className="fn-heading">
        <div>
          <span className="fn-eyebrow">
            <Utensils size={15} /> NUTRITION MANAGEMENT
          </span>
          <h1>Food & Nutrition</h1>
          <p>
            Recognize meals and review estimated nutrition before logging.
          </p>
        </div>

        <div className="fn-status">
          <span /> USDA nutrition integration
        </div>
      </header>

      <div className="fn-disclaimer">
        Nutrition values are estimates from food database records.
        Image recognition may be incorrect. Always review the food and
        serving size before saving. These estimates are not personalized
        medical or insulin-dosing advice.
      </div>

      {error && (
        <div className="fn-alert error">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {message && (
        <div className="fn-alert success">
          <CheckCircle2 size={18} />
          {message}
        </div>
      )}

      <section className="fn-panel">
        <div className="fn-panel-title">
          <div>
            <span>STEP 01</span>
            <h2>Add your food</h2>
          </div>
          <Utensils size={23} />
        </div>

        <div className="fn-tabs">
          <button
            type="button"
            className={mode === "image" ? "active" : ""}
            onClick={() => changeMode("image")}
          >
            <Camera size={16} /> Image
          </button>

          <button
            type="button"
            className={mode === "manual" ? "active" : ""}
            onClick={() => changeMode("manual")}
          >
            <Search size={16} /> Text
          </button>

          <button
            type="button"
            className={mode === "voice" ? "active" : ""}
            onClick={() => changeMode("voice")}
          >
            <Mic size={16} /> Voice
          </button>
        </div>

        {mode === "image" && (
          <div className="fn-input-area">
            <label className="fn-upload">
              <ImagePlus size={27} />
              <strong>Choose a food image</strong>
              <span>JPG, PNG or WEBP · Maximum 10 MB</span>

              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={chooseImage}
              />
            </label>

            {preview && (
              <div className="fn-image-preview">
                <img src={preview} alt="Selected food" />

                <button
                  type="button"
                  className="fn-primary"
                  onClick={recognizeImage}
                  disabled={loading}
                >
                  <Sparkles size={16} />
                  {loading ? "Recognizing..." : "Recognize food"}
                </button>
              </div>
            )}
          </div>
        )}

        {(mode === "manual" || mode === "voice") && (
          <form className="fn-input-area" onSubmit={estimateText}>
            <label htmlFor="foodDescription">
              Describe your food and quantity
            </label>

            <textarea
              id="foodDescription"
              rows="3"
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Example: 100 g dosa or I ate 2 idlis"
            />

            {mode === "voice" && (
              <>
                <button
                  type="button"
                  className="fn-secondary"
                  onClick={
                    listening ? stopVoiceInput : startVoiceInput
                  }
                >
                  {listening ? (
                    <MicOff size={17} />
                  ) : (
                    <Mic size={17} />
                  )}

                  {listening ? "Stop listening" : "Start voice input"}
                </button>

                <small className="fn-muted">
                  Voice transcription uses your browser's speech
                  recognition. Review the transcribed text before
                  submitting. Recognition speed depends on your browser
                  and speech service.
                </small>
              </>
            )}

            <button
              className="fn-primary"
              type="submit"
              disabled={loading || listening}
            >
              <Search size={16} />
              {loading ? "Processing..." : "Find food matches"}
            </button>
          </form>
        )}
      </section>

      {imagePredictions.length > 0 && (
        <section className="fn-panel">
          <div className="fn-panel-title">
            <div>
              <span>STEP 02</span>
              <h2>Image recognition results</h2>
            </div>
            <Camera size={22} />
          </div>

          <p className="fn-muted">
            Choose the correct CNN suggestion. Confidence is a model
            score, not a guarantee.
          </p>

          <div className="fn-predictions">
            {imagePredictions.map((prediction, index) => (
              <button
                type="button"
                key={prediction.food_name}
                className="fn-prediction"
                onClick={() => selectImagePrediction(prediction)}
              >
                <strong>
                  {prediction.food_name.replaceAll("_", " ")}
                </strong>
                <span>{prediction.confidence}% confidence</span>
                {index === 0 && <small>Top prediction</small>}
              </button>
            ))}
          </div>

          {description && inputMethod === "image" && (
            <div className="fn-followup">
              <p>
                Selected food: <strong>{description}</strong>
              </p>

              <button
                type="button"
                className="fn-secondary"
                onClick={findImageNutritionMatch}
                disabled={loading}
              >
                {loading ? "Searching..." : "Find nutrition match"}
              </button>
            </div>
          )}
        </section>
      )}

      {items.length > 0 && (
        <section className="fn-panel">
          <div className="fn-panel-title">
            <div>
              <span>STEP 02</span>
              <h2>Food matches</h2>
            </div>
            <Search size={22} />
          </div>

          {items.map((item, index) => (
            <div
              className="fn-item-block"
              key={`${item.food_name}-${index}`}
            >
              <h3>{item.food_name}</h3>

              <p className="fn-muted">
                Parsed quantity: {item.quantity} {item.unit}
                {item.quantity_in_grams
                  ? ` · Estimated ${item.quantity_in_grams} g`
                  : ""}
              </p>

              {item.requires_weight_confirmation && (
                <p className="fn-warning">
                  Please confirm the serving weight in grams before
                  calculating nutrition.
                </p>
              )}

              {item.nutrition_options?.length > 0 ? (
                <div className="fn-options">
                  {item.nutrition_options.map((option) => (
                    <button
                      type="button"
                      key={option.fdc_id}
                      className={`fn-option ${
                        selectedFood?.fdc_id === option.fdc_id
                          ? "selected"
                          : ""
                      }`}
                      onClick={() => chooseFood(item, option)}
                    >
                      <strong>{option.description}</strong>
                      <small>Food ID: {option.fdc_id}</small>
                    </button>
                  ))}
                </div>
              ) : (
                <p className="fn-warning">
                  No nutrition match available. Try another food
                  description or check the backend nutrition search.
                </p>
              )}
            </div>
          ))}
        </section>
      )}

      {selectedFood && (
        <section className="fn-panel">
          <div className="fn-panel-title">
            <div>
              <span>STEP 03</span>
              <h2>Calculate nutrition</h2>
            </div>
            <Calculator size={22} />
          </div>

          <p className="fn-selected-food">
            Selected: <strong>{selectedFood.description}</strong>
          </p>

          <label className="fn-weight-label" htmlFor="servingGrams">
            Serving weight (grams)
          </label>

          <input
            id="servingGrams"
            className="fn-weight-input"
            type="number"
            min="1"
            max="5000"
            value={servingGrams}
            onChange={(event) => {
              setServingGrams(event.target.value);
              setNutrition(null);
            }}
          />

          <button
            type="button"
            className="fn-primary"
            onClick={calculateNutrition}
            disabled={calculating}
          >
            <Calculator size={16} />
            {calculating ? "Calculating..." : "Calculate nutrition"}
          </button>

          {nutrition && (
            <div className="fn-review">
              <h3>Review nutrition estimate</h3>

              <NutritionCards nutrition={nutrition} />

              <p className="fn-muted">
                Food: {nutrition.food_name} · Serving: {servingGrams} g
              </p>

              <p className="fn-warning">
                Check the food match and serving weight. Confirming will
                save this entry to your account.
              </p>

              <button
                type="button"
                className="fn-primary"
                onClick={confirmFood}
                disabled={saving}
              >
                <CheckCircle2 size={17} />
                {saving ? "Saving..." : "Confirm and save food"}
              </button>
            </div>
          )}
        </section>
      )}

      <section className="fn-panel">
        <div className="fn-panel-title">
          <div>
            <span>STEP 04</span>
            <h2>Food history</h2>
            <p>Your saved food entries.</p>
          </div>

          <button
            type="button"
            className="fn-icon-button"
            title="Refresh food history"
            onClick={loadHistory}
          >
            <RefreshCw size={22} />
          </button>
        </div>

        {history.length === 0 ? (
          <div className="fn-empty">
            No food entries saved yet.
          </div>
        ) : (
          <div className="fn-history">
            {history.map((record) => (
              <div className="fn-history-row" key={record.id}>
                <div className="fn-history-icon">
                  <Utensils size={19} />
                </div>

                <div className="fn-history-info">
                  <strong>{record.food_name}</strong>
                  <small>
                    {record.serving_size} · {record.input_method}
                  </small>
                  <small>
                    {record.logged_at
                      ? new Date(record.logged_at).toLocaleString("en-IN")
                      : ""}
                  </small>
                </div>

                <div className="fn-history-calories">
                  <strong>
                    {Number(record.calories ?? 0).toFixed(1)}
                  </strong>
                  <small>kcal</small>
                </div>

                <button
                  type="button"
                  className="fn-delete"
                  title="Delete food record"
                  onClick={() => deleteFood(record.id)}
                >
                  <Trash2 size={17} />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
