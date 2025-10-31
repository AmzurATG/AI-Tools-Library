# Examples

This directory contains example HTML files demonstrating how to use @devai/logger in different scenarios.

## Available Examples

### 1. Basic Example (`basic.html`)
A simple example showing:
- Logger initialization
- Console logging (info, warn, error)
- Error throwing and catching
- Network request logging

**To run:**
```bash
# Open in browser
open basic.html
# or
python -m http.server 8080
# Then navigate to http://localhost:8080/basic.html
```

### 2. Advanced Example (`advanced.html`)
A comprehensive demo featuring:
- Dynamic logger configuration
- Stacked function error traces
- Async error handling
- Promise rejection handling
- Network request testing (fetch, XHR)
- Custom metadata and context
- Real-time log display

**To run:**
```bash
# Open in browser
open advanced.html
# or
python -m http.server 8080
# Then navigate to http://localhost:8080/advanced.html
```

## Backend Setup

Both examples require a backend endpoint to receive logs. You can use the companion Python package `amzurlog`:

```python
# Python backend example
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/logs/browser")
async def receive_logs(request: Request):
    data = await request.json()
    logs = data.get("logs", [])
    for log in logs:
        print(f"[{log['level']}] {log['message']}")
    return {"status": "ok"}

# Run with: uvicorn main:app --reload --port 8000
```

Or use Node.js/Express:

```javascript
const express = require('express');
const cors = require('cors');
const app = express();

app.use(cors());
app.use(express.json());

app.post('/api/logs/browser', (req, res) => {
  const { logs } = req.body;
  logs.forEach(log => {
    console.log(`[${log.level}] ${log.message}`);
  });
  res.json({ status: 'ok' });
});

app.listen(8000, () => console.log('Backend running on port 8000'));
```

## Tips

- Open the browser's DevTools Console to see logs in real-time
- Check the Network tab to see log transmission to the backend
- Modify the examples to test your own logging scenarios
- Use different log levels to filter logs based on severity
