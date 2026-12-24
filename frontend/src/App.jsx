import { useEffect, useRef, useState } from "react";
import { createFrenchSpeechRecognition, playStreamedAudio } from "./voice.js";

const LANGUAGES = [
  { code: "en", name: "English", speech: "en-IN" },
  { code: "hi", name: "हिन्दी", speech: "hi-IN" },
  { code: "te", name: "తెలుగు", speech: "te-IN" },
  { code: "ta", name: "தமிழ்", speech: "ta-IN" },
  { code: "fr", name: "Français", speech: "fr-FR" },
];

const QUICK_ACTIONS = [
  ["My policies", "What policies do I have?"],
  ["Latest claim", "What is the status of my latest claim?"],
  ["Premium due", "When is my next premium due?"],
  ["Coverage", "What does my insurance cover?"],
  ["Beneficiaries", "Who are my beneficiaries?"],
  ["Policy activity", "Show my recent policy activity."],
];

const money = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", {
    maximumFractionDigits: 0,
  })}`;


function speakBrowser(text, lang) {
  if (!("speechSynthesis" in window)) return;

  window.speechSynthesis.cancel();

  const locale =
    LANGUAGES.find((item) => item.code === lang)?.speech ||
    "en-IN";

  const utterance =
    new SpeechSynthesisUtterance(text);

  utterance.lang = locale;
  utterance.rate = 0.95;

  const voices =
    window.speechSynthesis.getVoices();

  const voice =
    voices.find(
      (item) =>
        item.lang?.toLowerCase() ===
        locale.toLowerCase()
    ) ||
    voices.find(
      (item) =>
        item.lang
          ?.toLowerCase()
          .startsWith(lang)
    );

  if (voice) {
    utterance.voice = voice;
  }

  window.speechSynthesis.speak(utterance);
}


function StructuredCard({ structured }) {
  if (!structured) return null;

  const items = structured.items || [];

  const labels = {
    en: {
      sum: "Sum insured",
      premium: "Premium",
      frequency: "Frequency",
      start: "Start",
      end: "End",
      filed: "Filed",
      claimed: "Claimed",
      approved: "Approved",
      due: "Due",
      paid: "Paid",
      deductible: "Deductible",
      total: "Total paid",
    },

    hi: {
      sum: "बीमा राशि",
      premium: "प्रीमियम",
      frequency: "आवृत्ति",
      start: "आरंभ",
      end: "समाप्ति",
      filed: "दायर",
      claimed: "क्लेम राशि",
      approved: "स्वीकृत",
      due: "देय",
      paid: "भुगतान",
      deductible: "कटौती",
      total: "कुल भुगतान",
    },

    te: {
      sum: "బీమా మొత్తం",
      premium: "ప్రీమియం",
      frequency: "పౌనఃపున్యం",
      start: "ప్రారంభం",
      end: "ముగింపు",
      filed: "దాఖలు",
      claimed: "క్లెయిమ్ మొత్తం",
      approved: "ఆమోదం",
      due: "గడువు",
      paid: "చెల్లింపు",
      deductible: "డిడక్టిబుల్",
      total: "మొత్తం చెల్లింపు",
    },

    ta: {
      sum: "காப்பீட்டு தொகை",
      premium: "பிரீமியம்",
      frequency: "அடிக்கடி",
      start: "தொடக்கம்",
      end: "முடிவு",
      filed: "தாக்கல்",
      claimed: "கோரிக்கை தொகை",
      approved: "அங்கீகரிப்பு",
      due: "காலக்கெடு",
      paid: "செலுத்தியது",
      deductible: "கழிவு",
      total: "மொத்த கட்டணம்",
    },

    fr: {
      sum: "Capital assuré",
      premium: "Prime",
      frequency: "Fréquence",
      start: "Début",
      end: "Fin",
      filed: "Déposée",
      claimed: "Montant réclamé",
      approved: "Approuvé",
      due: "Échéance",
      paid: "Payé",
      deductible: "Franchise",
      total: "Total payé",
    },
  }[structured.language] || {};

  if (structured.kind === "empty") {
    return (
      <div className="structured-empty">
        {structured.message}
      </div>
    );
  }

  if (structured.kind === "metric") {
    return (
      <div className="metric-card">
        <span>{structured.label}</span>
        <strong>{structured.metric}</strong>
      </div>
    );
  }

  if (structured.kind === "policy_list") {
    return (
      <div className="structured-grid">
        {items.map((p) => (
          <article
            className="mini-card"
            key={p.policy_number}
          >
            <div className="mini-card-top">
              <span className="mini-icon">
                P
              </span>

              <span
                className={`status-pill ${
                  p.status
                    ?.toLowerCase()
                    .includes("active")
                    ? "good"
                    : ""
                }`}
              >
                {p.status}
              </span>
            </div>

            <strong>{p.policy_type}</strong>

            <small>
              {p.policy_number} · {p.plan_name}
            </small>

            <div className="mini-fields">
              <span>
                {labels.sum}
                <b>{p.sum_insured}</b>
              </span>

              <span>
                {labels.premium}
                <b>{p.premium}</b>
              </span>

              <span>
                {labels.start}
                <b>{p.start_date}</b>
              </span>

              <span>
                {labels.end}
                <b>{p.end_date}</b>
              </span>
            </div>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "claim_list") {
    return (
      <div className="structured-list">
        {items.map((c) => (
          <article
            className="claim-card"
            key={c.claim_number}
          >
            <div>
              <strong>{c.claim_number}</strong>
              <span>
                {c.claim_type} · {c.policy_number}
              </span>
            </div>

            <span className="status-pill">
              {c.status}
            </span>

            <div className="mini-fields">
              <span>
                {labels.filed}
                <b>{c.filed_date}</b>
              </span>

              <span>
                {labels.claimed}
                <b>{c.amount_claimed}</b>
              </span>

              <span>
                {labels.approved}
                <b>{c.amount_approved}</b>
              </span>
            </div>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "payment_list") {
    return (
      <div className="structured-list">
        {items.slice(0, 8).map((p) => (
          <article
            className="list-row"
            key={p.reference}
          >
            <div>
              <strong>{p.reference}</strong>

              <span>
                {p.policy_number} · {labels.due}{" "}
                {p.due_date}
              </span>
            </div>

            <div className="row-right">
              <b>{p.amount}</b>

              <span className="status-pill">
                {p.status}
              </span>
            </div>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "coverage_list") {
    return (
      <div className="structured-list">
        {items.map((c, i) => (
          <article
            className="list-row"
            key={`${c.policy_number}-${c.name}-${i}`}
          >
            <div>
              <strong>{c.name}</strong>

              <span>
                {c.policy_number} ·{" "}
                {labels.deductible} {c.deductible}
              </span>
            </div>

            <div className="row-right">
              <b>{c.limit}</b>
              <span>{c.status}</span>
            </div>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "beneficiary_list") {
    return (
      <div className="structured-list">
        {items.map((b, i) => (
          <article
            className="list-row"
            key={`${b.name}-${i}`}
          >
            <div>
              <strong>{b.name}</strong>

              <span>
                {b.relationship} · {b.policy_number}
              </span>
            </div>

            <b>{b.allocation}</b>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "transaction_list") {
    return (
      <div className="structured-list">
        {items.map((t) => (
          <article
            className="list-row"
            key={t.reference}
          >
            <div>
              <strong>{t.type}</strong>

              <span>
                {t.date} · {t.policy_number}
              </span>

              <small>{t.description}</small>
            </div>

            <div className="row-right">
              <b>{t.amount}</b>
            </div>
          </article>
        ))}
      </div>
    );
  }

  if (structured.kind === "profile") {
    return (
      <div className="profile-grid">
        {items.map((item) => (
          <div key={item.label}>
            <span>{item.label}</span>
            <strong>{item.value}</strong>
          </div>
        ))}
      </div>
    );
  }

  return null;
}


function App() {
  const [token, setToken] = useState(
    localStorage.getItem("insureai_token")
  );

  const [customer, setCustomer] =
    useState(null);

  const [dashboard, setDashboard] =
    useState(null);

  const [question, setQuestion] =
    useState("");

  const [messages, setMessages] =
    useState([]);

  const [language, setLanguage] =
    useState("en");

  const [responseMode, setResponseMode] =
    useState("text");

  const [loading, setLoading] =
    useState(false);

  const [recording, setRecording] =
    useState(false);

  const [recordingSeconds, setRecordingSeconds] =
    useState(0);

  const [systemStatus, setSystemStatus] =
    useState(null);

  const [loginNumber, setLoginNumber] =
    useState("CUST1001");

  const [loginPassword, setLoginPassword] =
    useState("Demo@123");

  const [loginError, setLoginError] =
    useState("");

  const [voiceTranscript, setVoiceTranscript] =
    useState("");

  const [activeNav, setActiveNav] =
    useState("dashboard");

  const mediaRecorder =
    useRef(null);

  const browserRecognition = useRef(null);
  const turnInFlight = useRef(false);
  const microphoneStarting = useRef(false);

  const audioChunks =
    useRef([]);

  const recordingTimer =
    useRef(null);

  const chatEnd =
    useRef(null);


  useEffect(() => {
    if (token) {
      loadDashboard();
      loadSystemStatus();
    }
  }, [token]);


  useEffect(() => {
    chatEnd.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);


  useEffect(() => {
    return () => {
      clearInterval(recordingTimer.current);
      const recognition = browserRecognition.current;
      browserRecognition.current = null;
      recognition?.abort();
    };
  }, []);


  async function loadDashboard() {
    try {
      const response = await fetch(
        "/api/customer/dashboard",
        {
          headers: {
            Authorization:
              `Bearer ${token}`,
          },
        }
      );

      if (!response.ok) {
        logout();
        return;
      }

      const data =
        await response.json();

      setDashboard(data);
      setCustomer(data.customer);

    } catch (error) {
      console.error(error);
    }
  }


  async function loadSystemStatus() {
    try {
      const response = await fetch(
        "/api/system/status"
      );

      if (response.ok) {
        setSystemStatus(
          await response.json()
        );
      }

    } catch (error) {
      console.error(error);
    }
  }


  async function login(event) {
    event.preventDefault();

    setLoginError("");

    try {
      const response = await fetch(
        "/api/auth/login",
        {
          method: "POST",

          headers: {
            "Content-Type":
              "application/json",
          },

          body: JSON.stringify({
            customer_number:
              loginNumber.trim(),

            password:
              loginPassword,
          }),
        }
      );

      const data =
        await response.json();

      if (!response.ok) {
        setLoginError(
          data.detail ||
          "Login failed"
        );

        return;
      }

      localStorage.setItem(
        "insureai_token",
        data.access_token
      );

      setToken(
        data.access_token
      );

      setCustomer(
        data.customer
      );

    } catch {
      setLoginError(
        "Unable to connect to the backend."
      );
    }
  }


  function logout() {
    const recognition = browserRecognition.current;
    if (recognition) {
      browserRecognition.current = null;
      recognition.abort();
      clearInterval(recordingTimer.current);
      setRecording(false);
      setRecordingSeconds(0);
    }

    localStorage.removeItem(
      "insureai_token"
    );

    setToken(null);
    setCustomer(null);
    setDashboard(null);
    setMessages([]);
  }


  async function playSarvamAudio(
    answer,
    lang
  ) {
    if (lang === "fr") {
      speakBrowser(answer, lang);
      return;
    }

    try {
      const response = await fetch(
        "/api/voice/synthesize/stream",
        {
          method: "POST",

          headers: {
            "Content-Type":
              "application/json",

            Authorization:
              `Bearer ${token}`,
          },

          body: JSON.stringify({
            text: answer,
            language: lang,
            audio_format: "mp3",
          }),
        }
      );

      if (response.ok && response.headers.get("content-type")?.startsWith("audio/mpeg")) {
        await playStreamedAudio(response);
        return;
      }

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
          "Voice generation failed"
        );
      }

      if (data.fallback_required) {
        speakBrowser(answer, lang);
        return;
      }

      const audio = new Audio(
        `data:${data.mime_type || "audio/wav"};base64,${data.audio_base64}`
      );

      await audio.play();

    } catch (error) {
      console.warn(
        "Sarvam TTS fallback:",
        error
      );

      speakBrowser(
        answer,
        lang
      );
    }
  }


  async function askQuestion(
    questionText = question,
    forcedLanguage = null,
    fromVoice = false
  ) {
    const cleaned =
      questionText.trim();

    if (!cleaned || turnInFlight.current || (!fromVoice && (recording || microphoneStarting.current || mediaRecorder.current || browserRecognition.current))) {
      return;
    }

    const requestLanguage =
      forcedLanguage || language;

    turnInFlight.current = true;
    setLoading(true);
    setQuestion("");

    setMessages(
      (previous) => [
        ...previous,
        {
          role: "user",
          text: cleaned,
          language:
            requestLanguage,
          voice: fromVoice,
        },
      ]
    );

    try {
      const response = await fetch(
        "/api/query",
        {
          method: "POST",

          headers: {
            "Content-Type":
              "application/json",

            Authorization:
              `Bearer ${token}`,
          },

          body: JSON.stringify({
            question: cleaned,
            language:
              requestLanguage,
            response_mode:
              responseMode,
          }),
        }
      );

      const data =
        await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
          "Request failed"
        );
      }

      setMessages(
        (previous) => [
          ...previous,
          {
            role: "assistant",
            text: data.answer,
            structured:
              data.structured,
            intent:
              data.intent,
            requestId:
              data.request_id,
            latency:
              data.latency_ms,
            language:
              data.language,
          },
        ]
      );

      if (
        responseMode ===
        "audio"
      ) {
        await playSarvamAudio(
          data.answer,
          data.language ||
            requestLanguage
        );
      }

    } catch (error) {
      setMessages(
        (previous) => [
          ...previous,
          {
            role: "assistant",
            text:
              error.message ||
              "Something went wrong.",
            error: true,
          },
        ]
      );

    } finally {
      turnInFlight.current = false;
      setLoading(false);
    }
  }


  async function startRecording() {
    if (recording || browserRecognition.current || mediaRecorder.current || microphoneStarting.current || turnInFlight.current) {
      return;
    }

    if (language === "fr") {
      try {
        const recognition = createFrenchSpeechRecognition((transcript, error) => {
          if (browserRecognition.current !== recognition) return;

          browserRecognition.current = null;
          clearInterval(recordingTimer.current);
          setRecording(false);
          setRecordingSeconds(0);

          if (error || !transcript) {
            alert(error || "No speech was detected. Please speak clearly and try again.");
            return;
          }
          submitVoiceTranscript(transcript, language);
        });
        browserRecognition.current = recognition;
        recognition.start();
        startRecordingTimer();
      } catch (error) {
        browserRecognition.current = null;
        alert(error.message || "French dictation could not be started.");
      }
      return;
    }

    if (
      !navigator.mediaDevices
        ?.getUserMedia
    ) {
      alert(
        "Your browser does not support microphone recording."
      );

      return;
    }

    microphoneStarting.current = true;
    try {
      const stream =
        await navigator.mediaDevices.getUserMedia(
          {
            audio: true,
          }
        );

      audioChunks.current = [];

      const mimeType =
        MediaRecorder.isTypeSupported(
          "audio/webm;codecs=opus"
        )
          ? "audio/webm;codecs=opus"
          : "audio/webm";

      const recorder =
        new MediaRecorder(
          stream,
          {
            mimeType,
          }
        );

      mediaRecorder.current =
        recorder;

      recorder.ondataavailable =
        (event) => {
          if (
            event.data.size > 0
          ) {
            audioChunks.current.push(
              event.data
            );
          }
        };

      recorder.onstop =
        async () => {
          mediaRecorder.current = null;
          stream
            .getTracks()
            .forEach(
              (track) =>
                track.stop()
            );

          clearInterval(
            recordingTimer.current
          );

          setRecordingSeconds(0);

          const blob =
            new Blob(
              audioChunks.current,
              {
                type: mimeType,
              }
            );

          await transcribe(
            blob
          );
        };

      recorder.start();

      startRecordingTimer();

    } catch (error) {
      console.error(error);

      alert(
        "Microphone permission was denied or unavailable."
      );
    } finally {
      microphoneStarting.current = false;
    }
  }


  function startRecordingTimer() {
    setRecording(true);
    setRecordingSeconds(0);
    let seconds = 0;
    recordingTimer.current = setInterval(() => {
      seconds += 1;
      setRecordingSeconds(seconds);
      if (seconds >= 30) stopRecording();
    }, 1000);
  }

  function stopRecording() {
    clearInterval(recordingTimer.current);
    if (browserRecognition.current) browserRecognition.current.stop();
    if (mediaRecorder.current?.state === "recording") mediaRecorder.current.stop();
    setRecording(false);
  }


  // -------------------------------------------------------------------------
  // VOICE TRANSCRIPTION
  // -------------------------------------------------------------------------
  //
  // IMPORTANT:
  //
  // Do NOT call:
  //
  // http://127.0.0.1:8000/api/voice/transcribe
  //
  // directly from the browser.
  //
  // That creates a browser CORS preflight.
  //
  // Instead:
  //
  // Browser :5174
  //      |
  //      | POST /api/voice/transcribe
  //      v
  // Vite proxy
  //      |
  //      | http://127.0.0.1:8000
  //      v
  // FastAPI
  //
  // -------------------------------------------------------------------------

  async function transcribe(
    audioBlob
  ) {
    if (turnInFlight.current) return;
    turnInFlight.current = true;
    setLoading(true);

    try {
      const formData =
        new FormData();

      formData.append(
        "file",
        audioBlob,
        "recording.webm"
      );

      /*
       * IMPORTANT:
       *
       * Keep this URL relative.
       *
       * Vite will proxy /api to FastAPI.
       */
      const response =
        await fetch(
          "/api/voice/transcribe",
          {
            method: "POST",

            headers: {
              Authorization:
                `Bearer ${token}`,

              "X-Language":
                language,
            },

            body: formData,
          }
        ).catch(() => {
          throw new Error("The insurance assistant backend is unavailable. Please try again.");
        });

      let data = {};

      try {
        data =
          await response.json();
      } catch {
        data = {};
      }

      if (!response.ok) {
        if (typeof data?.detail === "string") {
          throw new Error(data.detail);
        }

        throw new Error(
          response.status >= 500 && !response.headers.has("X-Request-ID")
            ? "The insurance assistant backend is unavailable. Please try again."
            : `Speech recognition failed (${response.status}). Please try again.`
        );
      }

      if (
        !data.text ||
        !data.text.trim()
      ) {
        throw new Error(
          "No speech was detected. Please speak clearly and try again."
        );
      }

      /*
       * Continue through the normal AI query pipeline.
       *
       * Speech
       *   ↓
       * Sarvam STT
       *   ↓
       * Transcript
       *   ↓
       * AI Query
       *   ↓
       * Grounded Answer
       *   ↓
       * Optional TTS
       */
      turnInFlight.current = false;
      await submitVoiceTranscript(data.text, data.language || language);

    } catch (error) {
      console.error(
        "Speech-to-text error:",
        error
      );

      alert(
        error.message ||
        "Speech-to-text failed."
      );

    } finally {
      turnInFlight.current = false;
      setLoading(false);
    }
  }


  function submitVoiceTranscript(transcript, requestLanguage) {
    setVoiceTranscript(transcript);
    setQuestion(transcript);
    return askQuestion(transcript, requestLanguage, true);
  }

  function scrollTo(id) {
    setActiveNav(id);

    document
      .getElementById(id)
      ?.scrollIntoView({
        behavior: "smooth",
        block: "start",
      });
  }


  if (!token) {
    return (
      <div className="login-page">

        <div className="login-visual">
          <div className="hero-orb" />

          <span className="eyebrow">
            SECURE INSURANCE INTELLIGENCE
          </span>

          <h1>
            Your insurance,{" "}
            <em>
              simplified by AI.
            </em>
          </h1>

          <p>
            One secure place to
            understand policies,
            claims, premiums and
            coverage through
            natural language and
            multilingual voice.
          </p>

          <div className="login-benefits">
            <span>
              ✓ Customer-scoped data
            </span>

            <span>
              ✓ Grounded AI answers
            </span>

            <span>
              ✓ Multilingual voice
            </span>
          </div>
        </div>

        <div className="login-card">

          <div className="brand">
            <div className="brand-mark">
              IA
            </div>

            <div>
              <strong>
                InsureAI
              </strong>

              <span>
                Insurance Intelligence
              </span>
            </div>
          </div>

          <h2>
            Welcome back
          </h2>

          <p>
            Sign in to access your
            personalized insurance
            workspace.
          </p>

          <form onSubmit={login}>

            <label>
              Customer number
            </label>

            <input
              value={loginNumber}
              onChange={(e) =>
                setLoginNumber(
                  e.target.value
                )
              }
              placeholder="CUST1001"
            />

            <label>
              Password
            </label>

            <input
              type="password"
              value={loginPassword}
              onChange={(e) =>
                setLoginPassword(
                  e.target.value
                )
              }
              placeholder="Demo@123"
            />

            {loginError && (
              <div className="error-box">
                {loginError}
              </div>
            )}

            <button
              className="primary-button"
              type="submit"
            >
              Secure sign in{" "}
              <span>→</span>
            </button>

          </form>

          <div className="demo-info">
            <strong>
              Demo access
            </strong>

            <span>
              CUST1001 · Demo@123
            </span>
          </div>

        </div>
      </div>
    );
  }


  const kpis =
    dashboard?.kpis || {};


  return (
    <div className="app-shell">

      <header className="site-header">

        <div className="brand">
          <div className="brand-mark small">
            IA
          </div>

          <div>
            <strong>
              InsureAI
            </strong>

            <span>
              Insurance Intelligence
            </span>
          </div>
        </div>

        <nav>
          {[
            ["dashboard", "Dashboard"],
            ["policies", "My Policies"],
            ["claims", "Claims"],
            ["payments", "Payments"],
            ["coverage", "Coverage"],
            [
              "beneficiaries",
              "Beneficiaries",
            ],
            [
              "transactions",
              "Activity",
            ],
            [
              "assistant",
              "AI Assistant",
            ],
          ].map(
            ([id, label]) => (
              <button
                className={
                  activeNav === id
                    ? "active"
                    : ""
                }
                key={id}
                onClick={() =>
                  scrollTo(id)
                }
              >
                {label}
              </button>
            )
          )}
        </nav>

        <div className="header-actions">

          <span className="customer-chip">
            {customer?.customer_number}
          </span>

          <button
            className="logout-button"
            onClick={logout}
          >
            Logout
          </button>

        </div>
      </header>


      <main>

        <section
          id="dashboard"
          className="hero-section"
        >

          <div className="hero-copy">

            <span className="eyebrow">
              PERSONALIZED INSURANCE WORKSPACE
            </span>

            <h1>
              Your insurance.
              <br />
              <em>
                Simplified by AI.
              </em>
            </h1>

            <p>
              Ask questions in plain
              language, understand
              your coverage, track
              claims and manage
              premium activity — all
              from one secure customer
              experience.
            </p>

            <div className="hero-actions">

              <button
                onClick={() =>
                  scrollTo("assistant")
                }
                className="hero-button"
              >
                Ask InsureAI{" "}
                <span>→</span>
              </button>

              <button
                onClick={() =>
                  scrollTo("policies")
                }
                className="secondary-button"
              >
                View my policies
              </button>

            </div>

            <div className="trust-row">
              <span>
                ✓ Secure customer session
              </span>

              <span>
                ✓ Grounded insurance data
              </span>

              <span>
                ✓ Voice-ready
              </span>
            </div>

          </div>


          <div className="hero-panel">

            <div className="hero-panel-glow" />

            <span className="panel-kicker">
              INSUREAI ASSURANCE
            </span>

            <h3>
              Everything important,
              <br />
              one conversation away.
            </h3>

            <div className="hero-mini-grid">

              <div>
                <b>
                  {kpis.active_policies ||
                    0}
                </b>

                <span>
                  Active policies
                </span>
              </div>

              <div>
                <b>
                  {money(
                    kpis.total_sum_insured
                  )}
                </b>

                <span>
                  Total coverage
                </span>
              </div>

              <div>
                <b>
                  {kpis.total_claims ||
                    0}
                </b>

                <span>
                  Claims
                </span>
              </div>

              <div>
                <b>
                  {money(
                    kpis.total_premium_paid
                  )}
                </b>

                <span>
                  Premium paid
                </span>
              </div>

            </div>

            <div className="voice-banner">
              ◉ Multilingual voice{" "}
              <span>
                English · हिन्दी · తెలుగు · தமிழ் · Français
              </span>
            </div>

          </div>

        </section>


        <section className="benefits-strip">

          <div>
            <span>01</span>
            <strong>
              Personalized
            </strong>
            <p>
              Your authenticated
              policy portfolio in one
              view.
            </p>
          </div>

          <div>
            <span>02</span>
            <strong>
              Conversational
            </strong>
            <p>
              Ask natural questions
              instead of navigating
              complex records.
            </p>
          </div>

          <div>
            <span>03</span>
            <strong>
              Grounded
            </strong>
            <p>
              Insurance facts come
              from your authorized
              records.
            </p>
          </div>

          <div>
            <span>04</span>
            <strong>
              Multilingual
            </strong>
            <p>
              Speak and receive
              answers in your selected
              language.
            </p>
          </div>

        </section>


        <section
          id="policies"
          className="content-section"
        >

          <div className="section-heading">

            <div>
              <span className="eyebrow">
                YOUR PORTFOLIO
              </span>

              <h2>
                Insurance policies
              </h2>

              <p>
                Clear, customer-friendly
                view of your active
                protection.
              </p>
            </div>

            <span className="section-count">
              {dashboard?.policies?.length ||
                0}{" "}
              policies
            </span>

          </div>


          <div className="policy-grid">

            {(dashboard?.policies || [])
              .map((policy) => (
                <article
                  className="policy-card"
                  key={
                    policy.policy_number
                  }
                >

                  <div className="policy-top">

                    <span className="policy-type">
                      {policy.policy_type}
                    </span>

                    <span className="status-pill good">
                      {policy.status}
                    </span>

                  </div>

                  <h3>
                    {policy.plan_name}
                  </h3>

                  <p className="policy-number">
                    {policy.policy_number}
                  </p>

                  <div className="policy-highlight">
                    <span>
                      Sum insured
                    </span>

                    <strong>
                      {money(
                        policy.sum_insured
                      )}
                    </strong>
                  </div>

                  <div className="policy-details">

                    <div>
                      <span>
                        Premium
                      </span>

                      <b>
                        {money(
                          policy.premium_amount
                        )}
                      </b>
                    </div>

                    <div>
                      <span>
                        Frequency
                      </span>

                      <b>
                        {
                          policy.premium_frequency
                        }
                      </b>
                    </div>

                    <div>
                      <span>
                        Start date
                      </span>

                      <b>
                        {policy.start_date}
                      </b>
                    </div>

                    <div>
                      <span>
                        End date
                      </span>

                      <b>
                        {policy.end_date}
                      </b>
                    </div>

                  </div>

                </article>
              ))}

          </div>

        </section>


        <section className="metrics-grid">

          <div className="metric-panel">
            <span>
              Active policies
            </span>

            <strong>
              {kpis.active_policies ||
                0}
            </strong>

            <small>
              of{" "}
              {kpis.total_policies ||
                0}{" "}
              total policies
            </small>
          </div>

          <div className="metric-panel">
            <span>
              Total coverage
            </span>

            <strong>
              {money(
                kpis.total_sum_insured
              )}
            </strong>

            <small>
              sum assured across
              policies
            </small>
          </div>

          <div className="metric-panel">
            <span>
              Premium paid
            </span>

            <strong>
              {money(
                kpis.total_premium_paid
              )}
            </strong>

            <small>
              {kpis.pending_payments ||
                0}{" "}
              payment(s) pending
            </small>
          </div>

          <div className="metric-panel">
            <span>
              Latest claims
            </span>

            <strong>
              {kpis.total_claims ||
                0}
            </strong>

            <small>
              {kpis.pending_claims ||
                0}{" "}
              under review
            </small>
          </div>

        </section>


        <section
          id="claims"
          className="split-section"
        >

          <div className="content-card">

            <div className="section-heading compact">

              <div>
                <span className="eyebrow">
                  CLAIMS
                </span>

                <h2>
                  Claims timeline
                </h2>
              </div>

            </div>


            <div className="timeline">

              {(dashboard?.claims || [])
                .map((claim) => (
                  <div
                    className="timeline-item"
                    key={
                      claim.claim_number
                    }
                  >

                    <span className="timeline-dot" />

                    <div>

                      <div className="timeline-head">

                        <strong>
                          {claim.claim_number}
                        </strong>

                        <span className="status-pill">
                          {claim.status}
                        </span>

                      </div>

                      <span>
                        {claim.claim_type} ·{" "}
                        {claim.filed_date} ·{" "}
                        {claim.policy_number}
                      </span>

                      <p>
                        Claimed{" "}
                        {money(
                          claim.amount_claimed
                        )}{" "}
                        {claim.amount_approved !=
                        null
                          ? `· Approved ${money(
                              claim.amount_approved
                            )}`
                          : "· Approval pending"}
                      </p>

                    </div>

                  </div>
                ))}

            </div>

          </div>


          <div
            id="payments"
            className="content-card"
          >

            <div className="section-heading compact">

              <div>
                <span className="eyebrow">
                  PREMIUMS
                </span>

                <h2>
                  Payment activity
                </h2>
              </div>

            </div>


            <div className="timeline">

              {(dashboard?.payments || [])
                .slice(0, 8)
                .map((payment) => (
                  <div
                    className="timeline-item"
                    key={
                      payment.payment_reference
                    }
                  >

                    <span className="timeline-dot" />

                    <div>

                      <div className="timeline-head">

                        <strong>
                          {
                            payment.payment_reference
                          }
                        </strong>

                        <span className="status-pill">
                          {payment.status}
                        </span>

                      </div>

                      <span>
                        {payment.policy_number} ·
                        Due{" "}
                        {payment.due_date}
                      </span>

                      <p>
                        {money(
                          payment.amount
                        )}{" "}
                        ·{" "}
                        {payment.method ||
                          "Payment pending"}
                      </p>

                    </div>

                  </div>
                ))}

            </div>

          </div>

        </section>


        <section
          id="coverage"
          className="split-section"
        >

          <div className="content-card">

            <div className="section-heading compact">

              <div>
                <span className="eyebrow">
                  PROTECTION
                </span>

                <h2>
                  Coverage overview
                </h2>
              </div>

            </div>


            <div className="coverage-bars">

              {(dashboard?.coverage || [])
                .map((item, i) => (
                  <div
                    className="coverage-bar"
                    key={`${item.coverage_name}-${i}`}
                  >

                    <div>
                      <strong>
                        {item.coverage_name}
                      </strong>

                      <span>
                        {item.policy_number} ·{" "}
                        {item.status}
                      </span>
                    </div>

                    <b>
                      {money(
                        item.coverage_limit
                      )}
                    </b>

                    <div className="bar-track">

                      <span
                        style={{
                          width: `${
                            Math.min(
                              100,
                              Math.max(
                                8,
                                Number(
                                  item.coverage_limit
                                ) /
                                  Math.max(
                                    1,
                                    Number(
                                      kpis.total_sum_insured ||
                                        item.coverage_limit
                                    )
                                  ) *
                                  100
                              )
                            )
                          }%`,
                        }}
                      />

                    </div>

                  </div>
                ))}

            </div>

          </div>


          <div
            id="beneficiaries"
            className="content-card"
          >

            <div className="section-heading compact">

              <div>
                <span className="eyebrow">
                  PEOPLE
                </span>

                <h2>
                  Beneficiaries
                </h2>
              </div>

            </div>


            <div className="beneficiary-list">

              {(dashboard?.beneficiaries || [])
                .map((item, i) => (
                  <div
                    className="beneficiary-row"
                    key={`${item.policy_number}-${i}`}
                  >

                    <div className="avatar">
                      {item.name.charAt(0)}
                    </div>

                    <div>
                      <strong>
                        {item.name}
                      </strong>

                      <span>
                        {item.relationship} ·{" "}
                        {item.policy_number}
                      </span>
                    </div>

                    <b>
                      {item.allocation_percentage}%
                    </b>

                  </div>
                ))}

            </div>

          </div>

        </section>


        <section
          id="transactions"
          className="content-card wide-card"
        >

          <div className="section-heading compact">

            <div>
              <span className="eyebrow">
                AUDITABLE ACTIVITY
              </span>

              <h2>
                Recent policy activity
              </h2>

              <p>
                Transparent history of
                important policy events.
              </p>
            </div>

          </div>


          <div className="transaction-table">

            <div className="transaction-row header">
              <span>Date</span>
              <span>Activity</span>
              <span>Reference</span>
              <span>Amount</span>
            </div>

            {(dashboard?.transactions || [])
              .slice(0, 12)
              .map((tx) => (
                <div
                  className="transaction-row"
                  key={
                    tx.transaction_reference
                  }
                >

                  <span>
                    {tx.transaction_date}
                  </span>

                  <strong>
                    {tx.transaction_type}
                  </strong>

                  <span>
                    {tx.transaction_reference}
                  </span>

                  <b>
                    {money(tx.amount)}
                  </b>

                </div>
              ))}

          </div>

        </section>


        <section
          id="assistant"
          className="assistant-section"
        >

          <div className="assistant-intro">

            <span className="eyebrow">
              AI CUSTOMER SUPPORT
            </span>

            <h2>
              Ask InsureAI anything
              about your insurance.
            </h2>

            <p>
              Ask in plain language.
              The assistant securely
              retrieves only your
              authorized insurance
              records and turns them
              into a clear answer.
            </p>

            <div className="assistant-points">

              <span>
                ✓ No SQL or manual joins
              </span>

              <span>
                ✓ Customer-scoped answers
              </span>

              <span>
                ✓ Structured policy,
                claim and payment views
              </span>

              <span>
                ✓ Multilingual voice
              </span>

            </div>

          </div>


          <div className="assistant-panel">

            <div className="assistant-header">

              <div>
                <span className="eyebrow">
                  INSUREAI ASSISTANT
                </span>

                <h3>
                  How can I help today?
                </h3>
              </div>

              <div className="ai-status">
                <span className="status-dot" />
                Secure
              </div>

            </div>


            <div className="chat-area">

              {messages.length === 0 && (
                <div className="empty-chat">

                  <div className="assistant-avatar">
                    IA
                  </div>

                  <h3>
                    One question is all
                    it takes.
                  </h3>

                  <p>
                    Try asking about
                    your latest claim,
                    premium due,
                    coverage or
                    beneficiaries.
                  </p>

                </div>
              )}


              {messages.map(
                (message, index) => (
                  <div
                    className={
                      message.role ===
                      "user"
                        ? "message user-message"
                        : "message assistant-message"
                    }
                    key={index}
                  >

                    <div className="message-label">
                      {message.role ===
                      "user"
                        ? message.voice
                          ? "You · Voice"
                          : "You"
                        : "InsureAI"}
                    </div>

                    <div
                      className={`message-bubble ${
                        message.error
                          ? "error-message"
                          : ""
                      }`}
                    >
                      {message.text}
                    </div>

                    {message.structured && (
                      <StructuredCard
                        structured={
                          message.structured
                        }
                      />
                    )}

                    {message.intent && (
                      <small className="message-meta">
                        {message.intent} ·{" "}
                        {message.requestId} ·{" "}
                        {message.latency} ms
                      </small>
                    )}

                  </div>
                )
              )}


              <div ref={chatEnd} />

              {loading && (
                <div className="typing">
                  InsureAI is securely
                  retrieving your
                  records…
                </div>
              )}

            </div>


            {voiceTranscript && (
              <div className="transcript-strip">
                <span>
                  Latest voice transcript
                </span>

                <strong>
                  {voiceTranscript}
                </strong>
              </div>
            )}


            <div className="quick-actions">

              {QUICK_ACTIONS.map(
                ([label, text]) => (
                  <button
                    key={label}
                    onClick={() =>
                      askQuestion(text)
                    }
                  >
                    {label}
                  </button>
                )
              )}

            </div>


            <div className="controls-row">

              <label>
                Language

                <select
                  value={language}
                  onChange={(e) =>
                    setLanguage(
                      e.target.value
                    )
                  }
                >

                  {LANGUAGES.map(
                    (item) => (
                      <option
                        key={item.code}
                        value={item.code}
                      >
                        {item.name}
                      </option>
                    )
                  )}

                </select>
              </label>


              <label>
                Response

                <select
                  value={responseMode}
                  onChange={(e) =>
                    setResponseMode(
                      e.target.value
                    )
                  }
                >
                  <option value="text">
                    Text
                  </option>

                  <option value="audio">
                    Text + voice
                  </option>
                </select>
              </label>

            </div>


            <div className="composer">

              <textarea
                value={question}
                onChange={(e) =>
                  setQuestion(
                    e.target.value
                  )
                }
                onKeyDown={(e) => {
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey
                  ) {
                    e.preventDefault();
                    askQuestion();
                  }
                }}
                placeholder="Ask about your policy, claim, premium or coverage…"
              />


              <div className="composer-footer">

                <div className="voice-control">

                  <button
                    className={
                      recording
                        ? "mic-button recording"
                        : "mic-button"
                    }
                    disabled={loading && !recording}
                    onClick={
                      recording
                        ? stopRecording
                        : startRecording
                    }
                  >
                    {recording
                      ? "■"
                      : "🎙"}
                  </button>

                  {recording && (
                    <span>
                      Recording{" "}
                      {recordingSeconds}s /
                      30s
                    </span>
                  )}

                </div>


                <button
                  className="send-button"
                  onClick={() =>
                    askQuestion()
                  }
                  disabled={
                    loading ||
                    !question.trim()
                  }
                >
                  Send <span>→</span>
                </button>

              </div>

            </div>


            <div className="assistant-foot">

              <span>
                Request IDs are shown
                for support and
                troubleshooting.
              </span>

              <span>
                Voice:{" "}
                {
                  systemStatus
                    ?.speech_to_text
                    ?.status ||
                  "checking"
                }
              </span>

            </div>

          </div>

        </section>

      </main>


      <footer>

        <div>
          <strong>
            InsureAI
          </strong>

          <span>
            Secure conversational
            access to your insurance
            records.
          </span>
        </div>

        <span>
          Local enterprise demo ·
          Customer-scoped · Grounded AI
        </span>

      </footer>

    </div>
  );
}


export default App;
