# XLU/SPY React Quant Dashboard

This is the React rebuild of the Streamlit MVP. The Streamlit app remains in `../xlu_spy_dashboard` as a backup.

## Install

```bash
cd react_dashboard
npm install
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
```

## Run

### Docker

Build and run everything in one container:

```bash
docker build -t xlu-spy-react-dashboard .
docker run --rm -p 8080:8080 xlu-spy-react-dashboard
```

Or with Compose:

```bash
docker compose up --build
```

Open:

```text
http://localhost:8080
```

The container builds the React frontend, serves it from FastAPI, and exposes the API under `/api`.

### Local Development

Start the data API:

```bash
.venv/bin/uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Start the React app:

```bash
npm run dev
```

Open the Vite URL, usually `http://localhost:5173`. Vite proxies `/api` to the local FastAPI server on port `8000`.

## Notes

- Market data refreshes every 15 minutes.
- The comparison ETF is configurable, with presets such as XLU, XLP, XLV, XLE, XLF, XLI, XLK, and more.
- The cards and control drawer are hidden by default.
- Range/zoom changes on any chart synchronize the timeline across all three charts.
