# Voice AI Agent — Appointment Reminder System

An outbound calling agent that reminds patients about upcoming appointments using **LiveKit Agents** framework with **OpenAI Realtime API** (speech-to-speech) for natural voice conversation. Built with **FastAPI**.

## Architecture

```
┌──────────────┐         ┌──────────────────┐         ┌──────────────────┐
│  Browser UI  │◄─WebRTC─►│  LiveKit Server  │◄─WebRTC─►│  Agent Worker   │
│  (mic/spkr)  │         │  (local --dev)   │         │  (Python)        │
└──────────────┘         └──────────────────┘         └────────┬─────────┘
       │                          ▲                             │
       │ POST /api/start-call     │                             │
       ▼                          │                             ▼
┌──────────────┐                  │                    ┌──────────────────┐
│   FastAPI    │──────────────────┘                    │  OpenAI Realtime │
│  (tokens +   │  Creates room + dispatches agent      │  (STT+LLM+TTS)  │
│   serves UI) │                                       └──────────────────┘
└──────────────┘
```

### Flow

1. User fills in appointment details in the web UI and clicks **"Start Call"**
2. FastAPI creates a LiveKit room, generates an access token with agent dispatch
3. Browser connects to the LiveKit room via WebRTC (publishes microphone)
4. LiveKit automatically dispatches the agent worker to the same room
5. Agent connects to OpenAI Realtime API (speech-to-speech model)
6. Bidirectional audio flows: Browser ↔ LiveKit ↔ Agent ↔ OpenAI Realtime
7. Agent converses naturally, then executes function tools (confirm/reschedule/cancel)
8. Call ends gracefully

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI (Python 3.11+) |
| Voice AI | OpenAI Realtime API via LiveKit Agents |
| Real-time Transport | LiveKit (WebRTC) |
| Agent Framework | LiveKit Agents SDK |
| Frontend | Vanilla HTML + Tailwind CSS + livekit-client JS SDK |

## Quick Start

### Prerequisites

- Python 3.11+
- Docker (for LiveKit server) OR [livekit-server binary](https://github.com/livekit/livekit/releases)
- OpenAI API key with Realtime API access

### 1. Clone & Install

```bash
git clone <repo-url>
cd voice-ai-agent

python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` — set your OpenAI key (LiveKit dev defaults are pre-filled):

```env
LIVEKIT_URL=ws://localhost:7880
LIVEKIT_API_KEY=your-api-key
LIVEKIT_API_SECRET=your-api-secret
OPENAI_API_KEY=sk-your-openai-key-here
```

### 3. Start LiveKit Server (Terminal 1)

```bash
docker run --rm -p 7880:7880 -p 7881:7881 -p 7882:7882/udp livekit/livekit-server --dev --bind 0.0.0.0 --node-ip 127.0.0.1
```

Or if you have the binary (no Docker needed):
```bash
livekit-server --dev
```

### 4. Start the Agent Worker (Terminal 2)

```bash
python agent.py dev
```

### 5. Start FastAPI (Terminal 3)

```bash
uvicorn backend.main:app --reload --port 8000
```

### 6. Make a Call

1. Open `http://localhost:8000`
2. Fill in appointment details (pre-filled with defaults)
3. Click **"Start Call"**
4. Allow microphone access
5. Have a voice conversation with Sarah (the AI agent)

## Project Structure

```
├── agent.py                  # LiveKit Agent worker (voice AI logic + function tools)
├── backend/
│   ├── main.py               # FastAPI app: serves UI, creates rooms & tokens
│   ├── prompts.py            # Agent persona & dynamic system instructions
│   ├── schemas.py            # Pydantic request/response models
│   └── config.py             # Settings (pydantic-settings)
├── frontend/
│   └── index.html            # Single-page UI with livekit-client SDK
├── requirements.txt
├── .env.example
└── README.md
```

## Design Decisions

### Why LiveKit Agents?

- **Production-grade WebRTC** — handles echo cancellation, jitter buffers, codec negotiation automatically
- **Agent framework** — clean abstractions for voice AI (Agent, AgentSession, function tools)
- **OpenAI Realtime integration** — `RealtimeModel` plugin provides speech-to-speech with zero glue code
- **Scalable** — same code works locally (`--dev`) and in production (LiveKit Cloud)
- **Open source** — no vendor lock-in, self-hostable

### Why OpenAI Realtime (speech-to-speech)?

- **Single model** handles STT + LLM + TTS in one round-trip — lowest possible latency
- **Native function calling** — agent can execute tools mid-conversation
- **Server-side VAD** — clean turn detection without client-side processing
- **Natural conversation** — handles interruptions, backchanneling, pauses

### Why Local LiveKit Server?

- **Zero cost** — `livekit-server --dev` is free and open source
- **No account needed** — auto-generates API keys in dev mode
- **Same architecture as production** — swap to LiveKit Cloud by changing env vars
- **Telephony-ready** — add SIP trunk for real phone calls without code changes

### Conversation Design

The agent ("Sarah") uses **function tools** to make decisions explicit and actionable:
- `confirm_appointment()` — patient confirms attendance
- `reschedule_appointment(date, time)` — captures new preference
- `cancel_appointment(reason)` — records cancellation
- `end_call()` — terminates gracefully

The system prompt is dynamically generated with appointment context (patient name, date, time, doctor), enabling the agent to reference specific details naturally.

## Agent Scenario: Appointment Reminder

**Persona:** Sarah — friendly, professional assistant at HealthFirst Clinic

**Flow:**
1. Greeting → verify identity
2. Reminder → ask confirm/reschedule/cancel
3. Handle response → execute appropriate tool
4. Goodbye → end call

**Context-aware:** Agent receives full appointment details and references them naturally throughout the conversation.

## Extending

- **PSTN calls:** Add a SIP trunk to LiveKit for real outbound phone calls (no code changes needed — LiveKit handles SIP natively)
- **New scenarios:** Modify `prompts.py` and the `@function_tool` methods in `agent.py`
- **Persistence:** Log tool call results to a database
- **Multiple voices:** Change `voice` parameter in `RealtimeModel` (`alloy`, `echo`, `shimmer`, `coral`, etc.)
- **Analytics:** LiveKit provides room/participant metrics out of the box

## Outbound Phone Calls (SIP/PSTN)

To enable real outbound phone calls via a SIP trunk (e.g., Twilio), use the LiveKit CLI (`lk`):

### 1. Create a SIP Dispatch Rule

```bash
lk sip dispatch create \
  --url wss://your-livekit-server.example.com \
  --api-key YOUR_API_KEY \
  --api-secret YOUR_API_SECRET \
  dispatch-rule.json
```

### 2. List Active Dispatch Rules

```bash
lk sip dispatch list \
  --url wss://your-livekit-server.example.com \
  --api-key YOUR_API_KEY \
  --api-secret YOUR_API_SECRET
```

### 3. Delete a Dispatch Rule

```bash
lk sip dispatch delete SDR_XXXXXXXXXXXXXX \
  --url wss://your-livekit-server.example.com \
  --api-key YOUR_API_KEY \
  --api-secret YOUR_API_SECRET
```

> **Note:** Twilio account registration was unavailable during development, so the demo uses browser-based WebRTC. The architecture is fully telephony-ready — adding PSTN requires only a SIP trunk configuration, zero code changes.

## Console Mode (Alternative)

For quick testing without a web UI:

```bash
python agent.py console
```

This connects your terminal microphone/speaker directly to the agent — no LiveKit server or browser needed.
