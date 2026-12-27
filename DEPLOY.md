# Deploying Twiggy

Three free services: **Neon** (database), **Render** (API + MCP server), **Vercel** (web app).
Do them in this order, because each one needs a value from the one before.

## 1. Neon: the database

1. Sign up at neon.tech and create a project (any name, region closest to Render's).
2. Click **Connect**. Turn **Connection pooling off** (use the direct connection) and copy the connection string.
3. Change its start from `postgresql://` to `postgresql+psycopg://`. This is your `DATABASE_URL`.
   If the app later says it can't connect, remove `&channel_binding=require` from the end.

Tables and the menu (120 restaurants, 3,000 dishes) are created automatically the first time the API starts.

## 2. Render: the API and the MCP server

1. Push the repo to GitHub. Make sure `backend/.env` is **not** in it.
2. render.com: **New +** then **Web Service**, connect the repo.
3. Settings: **Language** Docker, **Dockerfile Path** `./backend/Dockerfile`, **Docker Build Context Directory** `.` (a dot),
   **Instance type** Free, **Health Check Path** `/health`.
   (Or use **New +** then **Blueprint**, which reads `render.yaml`.)
4. Environment variables:

   | Key | Value |
   |---|---|
   | `DATABASE_URL` | the Neon string from step 1 |
   | `JWT_SECRET` | any long random text (32+ characters) |
   | `CORS_ORIGINS` | `http://localhost:5173` for now; add the Vercel URL in step 4 |
   | `LLM_API_KEY` | your Gemini key (optional, see below) |

5. **Create Web Service**. The first build takes a few minutes. When it is live open
   `https://YOUR-SERVICE.onrender.com/health`: it should show `"restaurants":120,"dishes":3000`.

Your MCP endpoint is `https://YOUR-SERVICE.onrender.com/mcp`.

**Free plan caveat:** Render puts a free service to sleep after 15 minutes without traffic and needs about a minute to wake up.
For a demo or for automated tests, ping `/health` every 5 minutes with a free monitor (for example UptimeRobot), or use a paid instance.
Do not use Render's free Postgres: it expires after 30 days. That is why the database is on Neon.

## 3. Gemini key (makes Genie an LLM agent)

1. Open aistudio.google.com, sign in with a Google account, click **Get API key**, then **Create API key**.
2. Put it in Render as `LLM_API_KEY` and save (Render redeploys).
3. Check: `GET /api/genie/agent/status` (with a bearer token) returns `"enabled": true`.

The free tier has low rate limits, fine for one person testing, slow for many users at once.
If Google renames the model, set `LLM_MODEL` in Render to a current Flash model from the Gemini docs.
Any OpenAI-compatible provider also works (Groq, OpenRouter): set `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`.

## 4. Vercel: the web app

1. vercel.com: **Add New** then **Project**, import the repo.
2. **Root Directory**: `twiggy`. Framework: Vite (detected automatically).
3. Environment variable: `VITE_API_URL` = `https://YOUR-SERVICE.onrender.com` (no trailing slash).
4. Deploy. Copy the Vercel URL, go back to Render and set
   `CORS_ORIGINS` = `http://localhost:5173,https://YOUR-PROJECT.vercel.app`, then save.

## 5. Check everything

```bash
API=https://YOUR-SERVICE.onrender.com
curl $API/health
TOKEN=$(curl -s -X POST $API/api/eval/token -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Delhi","budget":500}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
npx @modelcontextprotocol/inspector   # Transport: Streamable HTTP, URL: $API/mcp, header Authorization: Bearer $TOKEN
```

Redeploys happen automatically on every `git push`.
