# Source modules (planned)

- `ml/`: sequence preparation, persistence baseline, LSTM training, evaluation, risk-flag evaluation.
- `api/`: FastAPI prediction and logging endpoints.
- `services/food/`: image recognition and meal-estimate confirmation.
- `services/speech/`: speech-to-text and structured extraction.
- `services/bp/`: manual BP entry, OCR-assisted report parsing, validation and history.
- `web/`: React client (may be maintained as a separate frontend project).

Keep BP readings separate from glucose model features unless a later dataset and validation study explicitly supports a combined model.
