# InsureAI Architecture

## Request flow

```text
React
  -> JWT-authenticated FastAPI
  -> prompt/content safety
  -> selected/detected language
  -> deterministic intent detection
  -> fixed query handler with customer.id from JWT
  -> SQLAlchemy / SQLite
  -> approved internal data
  -> response presentation layer
       -> safe structured UI metadata
       -> grounded NVIDIA answer OR deterministic fallback
  -> optional Sarvam TTS
```

## Voice flow

```text
Microphone
  -> WebM/Opus
  -> POST /api/voice/transcribe
  -> Sarvam Saaras v4, mode=transcribe
  -> transcript + detected BCP-47 language
  -> same language /api/query
  -> answer in same language
  -> POST /api/voice/synthesize
  -> Sarvam Bulbul v4 Flash
  -> browser audio
```

French text remains supported. Because Bulbul v4 Flash's documented language list does not include French, the frontend uses native browser French speech synthesis when the backend indicates that fallback is required.

## Grounding boundary

The database/query layer owns facts. The response layer owns presentation. The LLM only receives the approved presentation data for the authenticated customer's selected intent. It never receives database access and never generates SQL.
