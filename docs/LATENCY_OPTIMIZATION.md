# InsureAI Latency Optimization

## 1. Problem

The existing local insurance assistant already used deterministic multilingual intent matching, intent-specific SQLAlchemy handlers, and a single Nemotron generation request for supported questions. Its principal avoidable costs were repeated HTTP client construction, lazy loading of policy records after joined queries, verbose prompt metadata, and a generation call for unsupported questions.

The configured Nemotron 3.5 Lightning model also enables reasoning by default. The original live request used a 700-token completion limit. Reasoning can exhaust the completion budget before final text is produced, causing the application to use its multilingual fallback. The new flow explicitly requests direct answers from the configured model. [NVIDIA NIM guidance](https://build.nvidia.com/playbooks/nim-llm/instructions)

## 2. Previous Flow

```text
User
  -> STT if microphone input is used
  -> JWT authentication
  -> input validation, prompt shield, customer scope, content safety
  -> language detection and deterministic intent matching
  -> intent-specific SQLite query + lazy policy lookups
  -> one Nemotron generation call (reasoning enabled by provider default)
  -> multilingual response and output validation
  -> optional TTS endpoint
  -> User
```

The original implementation did not call the LLM to classify intent, and the query endpoint did not fetch the dashboard. Sarvam STT and TTS were already separate, requested operations.

## 3. Optimized Flow

```text
User
  -> STT (voice input only)
  -> JWT authentication and existing input/security checks
  -> fast deterministic multilingual intent
  -> targeted, customer-scoped SQLite query
  -> one direct-answer Nemotron call
  -> short grounded response and output validation
  -> TTS (voice output selected only)
  -> User
```

Unknown intent returns localized help locally, without a database handler or a model request. If the model is unavailable or does not produce a usable answer, the existing localized fallback provides the response.

## 4. Key Optimizations

- **Intent** — reuse Unicode normalization, case folding, phrase scoring and multilingual premium/due cues. Added Telugu policy wording and French and English variants. Canonical API intent names are preserved: policy lists use `policy_summary`, claim status uses `latest_claim`, and premium payment queries use `premium_paid` or `payment_history` according to the question.
- **Database** — use the existing customer-filtered joins to load the policy number in the same SQL statement. This avoids a follow-up lazy query on claim, premium, coverage, beneficiary and transaction paths.
- **LLM** — use one generation request with a shorter instruction and compact JSON presentation data. UI title, kind, language and intent metadata are omitted from the data payload; factual records remain available. The model receives the original normalized question and approved intent, with the response language in its instruction.
- **Generation** — request 1–3 sentences with a 384-token ceiling. For Nemotron 3.5 Lightning, set `chat_template_kwargs.enable_thinking=false` using the OpenAI-compatible extra body. A completion truncated by the token ceiling uses the existing localized fallback.
- **HTTP connections** — reuse thread-safe HTTPX clients keyed by timeout and TLS verification mode, and close them at process exit. Both NVIDIA and Sarvam can reuse established HTTPS connections.
- **Voice** — existing microphone and output-mode gates retained. French output uses the existing browser speech fallback directly, skipping an unnecessary API round trip. Sarvam receives only the final answer when synthesis is requested.
- **Concurrency and monitoring** — FastAPI runs the synchronous query handler in a worker thread, and the blocking TTS call is offloaded like STT. SQLite operations within a request remain sequential. Langfuse keeps its existing failure-tolerant spans and shutdown behavior, without a request-time flush. Numeric timing metadata is added to classification, retrieval, generation, composition and voice spans.

## 5. Before vs After

| Area | Before | After |
|---|---|---|
| Intent | Local multilingual phrases | Same deterministic approach, expanded aliases |
| Database | Targeted query, with lazy policy load | Targeted joined query, policy number loaded immediately |
| LLM calls | One for supported and unknown questions | One for supported questions, zero for unknown |
| LLM context | Verbose prompt and full presentation dictionary | Short instruction and compact factual presentation JSON |
| Response length | Concise request, 700-token maximum | 1–3 sentence instruction, 384-token maximum |
| Model reasoning | Provider default | Direct-answer mode for configured Nemotron 3.5 Lightning |
| STT | Mic input only, fresh HTTP connection | Mic input only, pooled HTTP client |
| TTS | Audio mode only, French endpoint fallback | Audio mode only, pooled client; French browser fallback directly |
| Observability | Failure-tolerant trace and total latency | Existing tracing plus stage timing and pseudonymous query logs |
| Request execution | Synchronous work on async query/TTS routes | Worker-thread query and TTS |

The demo database contains six customers. Primary keys, customer number, policy number and claim number already have indexes. For this small dataset, the priority is eliminating extra SQL statements. No schema migration or speculative indexes were added.

## 6. Latency Measurements

### Local controlled benchmark

Twenty measured requests per scenario after one warm-up, using the existing demo SQLite database and the authenticated FastAPI TestClient. Langfuse export is disabled for the benchmark. The LLM completion response is stubbed, while real application code including HTTP-client setup executes. Values are medians in milliseconds. SQL counts include authentication. STT and TTS are inapplicable to these three text scenarios.

| Scenario | Intent before / after | DB before / after | LLM wrapper before / after | Total before / after | SQL before / after |
|---|---:|---:|---:|---:|---:|
| English premium due | 0.123 / 0.092 | 1.016 / 0.805 | 1.952 / 0.028 | 10.239 / 7.871 | 3 / 2 |
| English latest claim | 0.112 / 0.090 | 1.136 / 0.720 | 1.537 / 0.026 | 9.392 / 7.238 | 3 / 2 |
| Telugu premium due | 0.168 / 0.111 | 1.026 / 0.768 | 1.798 / 0.027 | 9.879 / 8.172 | 3 / 2 |

The controlled benchmark demonstrates local overhead. The LLM wrapper measurements exclude external inference and should not be used as Nemotron service latency.

### Live provider benchmark

One measured live request per scenario per version, executed sequentially against configured NVIDIA and Sarvam APIs. The same seeded demo account and synthetic Telugu WAV (created once with Sarvam before the timed requests) were used. Login and fixture generation are excluded. Values are actual elapsed milliseconds, not an average or a latency guarantee. Total is the TestClient request elapsed time, including authentication and response handling. For voice, total includes STT, query, and TTS endpoint calls, excluding recording and playback.

| Scenario | Intent B / A | DB B / A | Nemotron B / A | STT B / A | TTS B / A | Total B / A |
|---|---:|---:|---:|---:|---:|---:|
| English premium due | 0.080 / 0.089 | 4.283 / 2.818 | 8064.171 / 1285.143 | N/A | N/A | 8082.386 / 1299.016 |
| English latest claim | 0.111 / 0.093 | 7.434 / 4.292 | 6294.343 / 1601.361 | N/A | N/A | 6311.484 / 1615.730 |
| Telugu premium due | 0.189 / 0.096 | 1.166 / 0.826 | 8013.313 / 1825.310 | N/A | N/A | 8023.113 / 1835.188 |
| Telugu voice premium due | 0.270 / 0.177 | 1.041 / 1.414 | 8264.174 / 1123.744 | 812.898 / 2444.360 | 2932.495 / 1735.898 | 12185.959 / 5339.757 |

B = original commit, A = optimized working tree. The original model reached the completion limit (finish reason length) on all four requests. Three text requests used local fallback; the voice request returned the truncated model content. All four optimized requests finished normally (finish reason stop), and the generated answer was accepted by the application's language and output checks. The measured total reductions are 83.9%, 74.4%, 77.1% and 56.2% respectively.

The earlier live smoke test observed 8278.24 ms for a synthetic premium prompt. A restricted-network attempt failed at 8996.70 ms and was excluded from the comparison. The final live comparison used network access with working credentials.

### Remaining bottleneck

Nemotron accounts for most of the optimized text request time (approximately 1.3-1.8 seconds in the measured scenarios). For the optimized voice request, Sarvam STT (2.44 seconds) and TTS (1.74 seconds) together account for most of the 5.34-second total. Service and network conditions vary, and the single live sample per scenario is illustrative. The STT stage was slower in this run despite client pooling; no STT improvement is claimed.

## 7. Architecture

The frontend keeps its existing text and voice controls. The backend uses authenticated customer identity to dispatch the recognized canonical intent to a predefined SQLAlchemy handler. Only that handler supplies structured insurance data. Nemotron formats the retrieved facts in the selected language. Existing validation protects the generated answer. Sarvam is called separately when microphone input or audio output requires it. Langfuse records privacy-conscious stage metadata, and its generation span records model token usage when available.

The timing logs include `language_ms`, `intent_ms`, `database_ms`, `compose_ms`, `llm_ms`, `stt_ms`, `tts_ms` and `total_ms`. Query total covers backend processing of the text query. The separate voice endpoint spans cover their own stage, and the benchmark measures the total elapsed time across all three endpoints.

## 8. Security Preservation

JWT authentication, customer filtering, explicit customer-scope validation, prompt shield, content safety, output validation, and security event logging remain in the normal request path. SQLAlchemy binds the authenticated customer ID as a parameter. The LLM has no database tool or SQL-generation responsibility. Langfuse exports lengths, model usage, timings and a pseudonymous user ID. Routine performance logs use a keyed customer hash, and the security audit events retain their existing customer identifiers.

## 9. Testing

- Before changes: **199 passed, 1 skipped**.
- After changes: **209 passed, 1 skipped**.
- New multilingual examples cover English, Hindi, Telugu (policy and premium), Tamil and French.
- New API tests verify exactly one completion, direct-answer configuration, targeted query count, no automatic STT/TTS, explicit synthesis, and zero completion calls for unknown intent.
- Existing authentication, customer isolation, security, multilingual, dashboard, voice, and Langfuse tests all remain in the suite.
- The skipped test is the external Sarvam test when its key is disabled by the test fixture.
- Frontend Vite build succeeded.

Run from the repository root in PowerShell:

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests -q -o addopts='' -p no:cacheprovider
backend\.venv\Scripts\python.exe backend/latency_benchmark.py --baseline
backend\.venv\Scripts\python.exe backend/latency_benchmark.py
```

For an optional live benchmark using configured providers and the supplied WAV file, use `--live --voice-file <path-to-telugu-wav>`. The script can generate a synthetic test WAV with `--live --make-voice-file <path>` in a separate preparation step. This requires working provider credentials and network connectivity. The baseline flag loads source from commit `d1a427335172c34a776c8e2d662bb2f90019aa38` without changing the working tree. Run the baseline and current script sequentially under equivalent conditions.

## 10. Reviewer Explanation

InsureAI already had deterministic multilingual intent detection and customer-scoped SQLite retrieval. I reduced unnecessary policy lookups, reused HTTP connections, shortened the Nemotron prompt, and disabled its default extended reasoning for grounded answers. I also retained voice processing only when requested and added stage timings to Langfuse. In the live demo, English premium due went from 8.08 to 1.30 seconds, and Telugu voice went from 12.19 to 5.34 seconds. All four optimized requests returned complete generated answers. Authentication, customer isolation, prompt shielding and safety checks remain active, and 209 automated tests passed.

## 11. Multilingual Response and Voice Quality Refinement

The first optimization above remains the historical comparison with the original Git revision. A second live benchmark was captured immediately before this refinement, using the already optimized direct-answer design. This provides a separate baseline for evaluating language quality and any additional latency changes.

### Findings in the immediate baseline

- The Telugu policy summary included Arabic text, English terminology and a materially incorrect insured amount.
- Telugu coverage used unnatural wording around the policy identifier and English benefit labels. Telugu claim responses repeated internal field names.
- Tamil policy and coverage responses mixed scripts and English terms. Hindi and French claim responses repeated English status labels.
- A Hindi coverage answer added three individual coverage limits into an unsupported combined limit.
- The previous language check accepted a response containing any one native-script character. The previous text-to-voice handoff also passed the selected language even when STT returned a different detected language.

### Refinement architecture

```text
Input (text or one optional STT call)
  -> JWT, prompt shield, scope and content safety
  -> deterministic language / intent matching
  -> targeted customer-scoped SQLite retrieval
  -> localized reference answer and compact additional facts
  -> one direct-answer Nemotron completion
  -> local language and factual consistency checks
  -> final grounded answer (localized reference on a failed check)
  -> existing output security validation
  -> optional one Sarvam TTS request, or French browser speech
```

The four common intents now construct localized reference wording from the retrieved customer records. The reference gives the model a natural sentence pattern and accurate status, date and amount associations. Fields already covered by the reference are omitted from the additional facts; other potentially relevant details and identifiers remain available. The original structured API records retain their database values. Generic terms receive display translations, official names and identifiers remain exact, and calendar dates are rendered in the requested language. The model is still called once for supported queries, with the same 384-token completion ceiling and direct-answer mode. Automatic LLM transport retries are disabled, with local fallback on failure.

The local response check rejects foreign scripts in prose (except exact approved names and identifiers), stray field names, Markdown lists, more than three sentences, unsupported explicit rupee amounts, incorrect premium amount/date/policy combinations, and claim responses that substitute premium terminology. A known Telugu policy construction using “మీరు … నించి” is also rejected. These targeted checks cover specific language and factual consistency failures. A failed check uses the localized reference without a translation or second model call. Coverage reference wording groups limits by policy and does not add them together.

Example refined Telugu premium answer:

> మీ పాలసీ (HLT-2026-1001)కి తదుపరి ప్రీమియం ₹4,750 2027 జనవరి 5 నాటికి చెల్లించాలి.

### Voice changes

- Selected-language insurance keyterms guide Saaras v4 while keeping its existing native-script transcription mode. Supported detected language is passed to the query and final TTS; if the provider returns an unknown language, the transcript script can supply the fallback.
- A frontend in-flight guard prevents rapid duplicate query submissions, overlapping microphone starts and duplicate STT-to-query handoffs. The microphone control is disabled while a turn is processing. The UI design is unchanged.
- Browser synthesis requests MP3 through the optional `audio_format` field. Existing callers can omit the field to receive WAV as before. The MIME type is returned accurately and the existing player uses it. Sarvam models, speaker configuration and French browser fallback are preserved. Audio compression reduces transfer overhead in principle; the prior run did not record audio byte size, so a measured compression ratio against the old WAV path is unavailable. [Sarvam output formats](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/how-to/set-audio-format-for-output)
- Existing pooled HTTP connections and worker-thread query/voice operations are retained. Langfuse still exports in the background without a per-request flush. The timing spans and sensitive-data protection remain active.
- Sarvam keyterm prompting uses the existing Saaras v4 REST request and does not introduce a translation call. [Sarvam keyterm prompting](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/how-to/keyterms)

### Before vs after refinement

| Area | Immediate before | Refined implementation |
|---|---|---|
| Language | Single native character sufficient | Native-script prose check with approved literal exceptions |
| Multilingual terms | Raw English categorical values | Localized statuses, claim/coverage terms and dates |
| Grounding | Full presentation facts in compact JSON | Localized reference plus only remaining facts |
| Response | Direct model answer, weak language check | One completion with focused consistency checks and local reference fallback |
| Money | Integer-only rendering | Fractional recorded amounts retained; explicit unsupported amounts rejected |
| Voice language | Selected language passed to query | Supported STT-detected language passed through |
| Voice duplication | React loading-state check | Synchronous in-flight guard across recording and query |
| TTS | WAV response | Browser opts into MP3, WAV default retained |
| Security | JWT and existing guardrails | Same checks and customer-scoped data access |
| Monitoring | Failure-tolerant Langfuse stage spans | Preserved; no request-time flush |

### Live measurement and language review

Actual live elapsed times in milliseconds from one authenticated request per scenario in the immediate baseline and final reference-answer run. The Telugu premium text and voice values use the final focused verification after correcting the currency/date boundary. The remaining cases use the complete five-language run. Login, audio recording and playback are excluded. Langfuse export was disabled for these timing runs; existing monitoring is exercised by automated tests.

| Language | Policy before / after | Claim before / after | Premium before / after | Coverage before / after |
|---|---:|---:|---:|---:|
| English | 1430.269 / 2373.755 | 1359.692 / 2103.791 | 4272.374 / 1058.890 | 1816.249 / 2625.148 |
| Hindi | 1783.582 / 1064.439 | 1164.349 / 1357.188 | 967.566 / 1144.672 | 1537.717 / 1997.682 |
| Telugu | 2048.069 / 1191.962 | 2077.413 / 1223.797 | 1313.297 / 2800.338 | 1984.978 / 981.967 |
| Tamil | 2530.892 / 1135.473 | 1780.030 / 1312.925 | 1220.733 / 1231.231 | 2091.715 / 2656.606 |
| French | 2057.384 / 1083.711 | 650.674 / 847.534 | 869.523 / 1039.638 | 2237.593 / 1827.991 |

Median across the 20 different scenarios: **1781.806 ms before, 1227.514 ms after (31.1% lower)**. Nine of the 20 individual samples were faster. These are single samples across different queries, so the median is illustrative and does not establish a production latency distribution. Repeated observations varied considerably. For example, the focused Telugu premium run returned in 1056.048 ms before the final currency-boundary check and 2800.338 ms in the final verification. Tamil premium was also observed at 3684.669 ms in a later repeat. The difference illustrates provider variability, despite identical core logic.

| Telugu voice stage | Immediate before (WAV) | Final after (MP3) |
|---|---:|---:|
| STT | 1142.133 | 1175.635 |
| Intent | 0.125 | 0.186 |
| Database | 1.143 | 1.342 |
| Nemotron | 1115.058 | 1272.138 |
| TTS | 1438.886 | 2304.538 |
| Total | 3725.693 | 4781.500 |

The same 70,604-byte synthetic Telugu recording was used for both tests. The final answer included the exact policy identifier, premium amount and natural-language due date. Its MP3 response contained 212,323 decoded bytes. The prior WAV byte count was not recorded. Another focused MP3 run took 4352.926 ms, with 1827.571 ms of TTS, demonstrating variability. The final measured voice total was **28.3% slower than the immediate baseline**, while remaining below the historical original voice measurement of 12.19 seconds. TTS had the largest measured voice stage, and the more complete spoken answer requires additional synthesis work. No additional STT, TTS or LLM request was introduced in a successful turn.

All 20 text scenarios produced a final answer after one Nemotron completion, with two SQL statements including the authenticated customer lookup. Every completion finished with stop. Eighteen final answers exactly matched the returned model answer and two Telugu scenarios (claim and coverage) delivered the localized reference wording. Equality is a benchmark observation, not a guarantee of the internal acceptance branch when a model copies the reference. The final voice turn also returned the same concise Telugu wording, with one STT, one completion and one TTS. Its four SQL statements include authentication for the three separate endpoints.

The reviewed answers preserved the seeded monetary values in these scenarios and used localized statuses and natural-language dates. The quality checks and reference prevent the specific mixed-script, unsupported amount and claim/premium problems observed earlier. They do not prove grammatical or semantic correctness for every possible answer. A native-speaker evaluation and repeated microphone/playback measurements have not been performed.

**Remaining bottleneck:** external Nemotron inference for text, and Sarvam synthesis plus network/inference time for voice. The local intent and retrieval timings remain in the millisecond range. The voice regression is reported rather than treating codec compression as an observed latency improvement.

### Verification and reproduction

The refinement includes a 20-case API matrix (five languages, four primary intents), checks against mixed-script prose and unsupported monetary values, claim-vs-premium terminology tests, exact-name exceptions, localized date and currency-boundary tests, native STT keyterms and detected-language handling, and optional single-call MP3 synthesis. Existing security, authentication, API isolation, and one-completion assertions remain in the suite.

Previous optimization baseline suite: 209 passed, 1 skipped. Final refinement suite: **243 passed, 1 skipped**. Frontend production build passed.

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests -q -o addopts='' -p no:cacheprovider
backend\.venv\Scripts\python.exe backend/latency_benchmark.py --live --multilingual --voice-file "<path-to-telugu-wav>" --voice-format mp3
```

Use `--show-answers` only to inspect the seeded demo responses. Use `--intent premium_due --language te` for the focused Telugu text and voice scenario. The historical `--baseline` flag continues to load the original Git revision. The separate immediate pre-refinement measurements above were captured from the working tree before the changes.

Follow-up: the intent classifier now recognizes colloquial latest-claim wording, including Telugu “నా లేటెస్ట్ క్లెయిమ్ ఏంటి?”, and equivalent English, Hindi, Tamil and French variants. Mixed-language claim queries are recognized with both a claim term and a recency or status cue. API regressions confirm that the authenticated customer's latest claim is returned. The updated suite passed 263 tests with one skip.

Singular policy questions now also recognize colloquial Hindi “मेरा पॉलिसी क्या है?”, mixed-language variants and equivalent questions in the other four languages. API tests verify that they return the authenticated customer's policies while policy-number, coverage and premium intents retain their existing routing. The updated suite passed 278 tests with one skip.

Further multilingual intent refinement: beneficiary queries recognize colloquial “मेरा बेनिफिशियरीज़ कौन है?” and report registered names, including when multiple policy records exist. The classifier now combines bounded insurance terms, contextual cues, personal references and speech-transcription variants across all five languages. It recognizes “मेरा प्रीमियम लियो क्या है?” as `premium_due` because the ambiguous transcription occurs in premium context, while preserving separate paid-premium, payment-history, claim-history and policy-detail intents. A 60-case matrix covers all 12 supported intent handlers in five languages at both classifier and authenticated API levels. The full suite passed 418 tests with one skip. The exact Hindi premium query was also verified against the running local backend, which returned the recorded due premium of ₹4,750 for policy HLT-2026-1001 and the due date of 5 January 2027. No additional intent-model call or database access path was introduced.

Policy voice follow-up: plural Hindi “पॉलिसीज़” and corresponding variants now resolve to `policy_summary`. Policy activity wording and observed transcription variants such as “पॉलिसी एक्सटेंटिविटी” and “policy extentivity” resolve to `transactions` only when policy context is present. Localized transaction references and response checks reject invented coverage interpretations and require a recorded activity and date. Eleven additional authenticated voice-transcript scenarios verify the requested policy or transaction records in all five languages. The running backend returned four recorded transactions and the latest claim-filing event for the exact Hindi and English activity questions. The full suite passed 445 tests with one skip.

Langfuse follow-up: enabled the existing configured integration and corrected the corporate HTTPS certificate trust failure. Both REST and OTLP export now use trusted system and bundled CA roots with certificate verification enabled. Authenticated remote verification confirmed the running application's premium query trace, including the root request, intent, retrieval, composition and Nemotron generation observations. Export remains batched, without a request-time flush. The full suite passed 447 tests with one skip.

## 12. Streaming Voice Optimization

The previous voice path waited for all Sarvam audio to be synthesized, base64-encoded, returned as JSON and decoded by the frontend before playback could begin. The refined path uses Sarvam's documented streaming endpoint with the same `bulbul:v4-flash` model and speaker, MP3 at 96 kbps and the existing 22,050 Hz sample rate. An authenticated `/api/voice/synthesize/stream` endpoint forwards binary chunks as they arrive. Chromium-compatible browsers append them to a MediaSource buffer and begin playing before synthesis completes. Other browsers consume the same binary response as a Blob. The existing JSON WAV/MP3 endpoint is retained for compatibility, and French continues to use browser speech synthesis directly. Voice-mode Nemotron prompts request a single concise sentence when that fully answers the question.

There is still one STT call, one Nemotron completion and one TTS call for a normal Sarvam voice turn. No audio is synthesized for text-only output. Stream failures use the existing browser fallback and close the upstream response. Langfuse records streaming TTS time to first audio, total synthesis duration and audio-byte count without exporting the text or audio. [Sarvam streaming API](https://docs.sarvam.ai/api-reference/text-to-speech/convert-stream)

### Measured end-to-end voice latency

The previous historical Telugu voice measurement was 4.7815 seconds. A fresh three-run benchmark before the streaming change observed a 3.2921-second complete-turn median. The following paired measurements compare the existing buffered and new streaming endpoints against the same running backend, with Langfuse enabled, using the same 70,604-byte Telugu premium recording. Each mode was run three times in alternating order. Login, recording and playback duration are excluded; times are medians in milliseconds.

| Stage | Buffered MP3 | Streamed MP3 |
|---|---:|---:|
| STT | 464.90 | 424.53 |
| Query (includes Nemotron) | 1069.44 | 970.71 |
| TTS until audio available | 2394.13 | 272.57 |
| TTS complete | 2394.13 | 1511.26 |
| Entire voice turn until first audio | 3809.18 | **1638.87** |
| Entire voice turn until all audio delivered | 3809.18 | **2877.56** |
| Decoded audio bytes | 211069 | 159242 |

The observed paired median improved 57.0% to first audio and 24.5% for complete audio delivery. The new complete-turn median is also below the earlier 3.73-second immediate baseline and 4.78-second refinement observation. Provider timings vary; one buffered run took 11.02 seconds due largely to an unusually slow STT call, which is why the median is reported. Independent stage medians need not add to the total median.

### Browser playback verification across languages

The same short, localized premium statement within each language was sent once to buffered synthesis and once to streaming synthesis from a headless Edge browser connected to the running frontend and backend. MediaSource MP3 support was confirmed. The browser `playing` event was recorded from request initiation; it measures the start of browser playback, without requiring physical speakers or including STT and LLM processing.

| Language | Buffered playback starts | Streamed playback starts | Stream fully received |
|---|---:|---:|---:|
| English | 3963 ms | 341 ms | 846 ms |
| Hindi | 1351 ms | 224 ms | 733 ms |
| Telugu | 1205 ms | 328 ms | 1007 ms |
| Tamil | 1332 ms | 265 ms | 982 ms |

These individual playback samples demonstrate that audio begins before the complete stream arrives in each Sarvam language. French retains the local browser speech path and benefits from shorter voice-mode answers; French acoustic playback latency was not measured. No Sarvam call is needed for French TTS.

Separate direct provider measurements, using the same text for each buffered/streamed pair, observed first MP3 chunks at 209.2 ms (English), 210.8 ms (Hindi), 336.1 ms (Telugu) and 319.6 ms (Tamil), while complete buffered synthesis took approximately 1.83–1.89 seconds. This confirms the streaming transport can reduce both audio readiness and full delivery time, subject to provider variability.

### Verification and reproduction

The final suite passed **455 tests with one skip**, and the frontend Vite build succeeded. New tests cover all four Sarvam language codes, one binary synthesis call, authenticated streaming, upstream resource cleanup, French fallback and the separation of query and TTS requests. The real running browser and server were also exercised as described above. Recent `text-to-speech-stream` observations were confirmed in the Langfuse cloud API with first-audio latency, complete TTS duration and audio-byte metadata.

Run the paired voice benchmark while the backend is running:

```powershell
backend\.venv\Scripts\python.exe backend/voice_latency_benchmark.py --voice-file "$env:TEMP\insureai-telugu-latency.wav" --language te --runs 3
```

Remaining bottleneck: external Nemotron generation, STT network variability, and the remainder of speech synthesis. The streaming path overlaps playback with synthesis and removes the previous wait for a full base64 audio response.
