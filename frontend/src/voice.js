export const TTS_LANGUAGES = {
  en: "en-IN",
  hi: "hi-IN",
  te: "te-IN",
  ta: "ta-IN",
  fr: "fr-FR",
};

export function createFrenchSpeechRecognition(onComplete) {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    throw new Error("French dictation is unavailable in this browser. You can type your question in French.");
  }

  const recognition = new SpeechRecognition();
  recognition.lang = "fr-FR";
  recognition.interimResults = false;
  let transcript = "";
  let error = "";

  recognition.onresult = (event) => {
    transcript = Array.from(event.results, (result) => result[0].transcript)
      .join(" ")
      .trim();
  };
  recognition.onerror = (event) => {
    if (event.error === "no-speech") return;
    error = ["not-allowed", "service-not-allowed"].includes(event.error)
      ? "Microphone permission or browser dictation access was denied."
      : "French dictation is unavailable. Please try again or type your question in French.";
  };
  recognition.onend = () => onComplete(error ? "" : transcript, error);
  return recognition;
}

function waitForMediaEvent(target, event, failure = "error") {
  return new Promise((resolve, reject) => {
    const cleanup = () => {
      target.removeEventListener(event, onSuccess);
      target.removeEventListener(failure, onFailure);
    };
    const onSuccess = () => { cleanup(); resolve(); };
    const onFailure = () => { cleanup(); reject(new Error("Audio playback failed.")); };
    target.addEventListener(event, onSuccess, { once: true });
    target.addEventListener(failure, onFailure, { once: true });
  });
}

export async function playStreamedAudio(response) {
  const mime = "audio/mpeg";
  if (!response.body || !window.MediaSource?.isTypeSupported(mime)) {
    // Browsers without MediaSource still consume the same single binary request.
    const url = URL.createObjectURL(await response.blob());
    const audio = new Audio(url);
    audio.addEventListener("ended", () => URL.revokeObjectURL(url), { once: true });
    audio.addEventListener("error", () => URL.revokeObjectURL(url), { once: true });
    try {
      await audio.play();
    } catch (error) {
      URL.revokeObjectURL(url);
      throw error;
    }
    return;
  }

  const reader = response.body.getReader();
  const media = new MediaSource();
  const url = URL.createObjectURL(media);
  const audio = new Audio();
  let playbackError;
  const release = () => URL.revokeObjectURL(url);
  audio.addEventListener("ended", release, { once: true });
  audio.addEventListener("error", () => {
    playbackError = new Error("Streamed audio playback failed.");
    reader.cancel().catch(() => {});
    release();
  }, { once: true });

  try {
    const opened = waitForMediaEvent(media, "sourceopen", "sourceclose");
    audio.src = url;
    await opened;
    const buffer = media.addSourceBuffer(mime);
    // Playback starts once enough frames arrive; downloading continues in parallel.
    const playback = audio.play().catch((error) => {
      playbackError = error;
      reader.cancel().catch(() => {});
    });
    while (!playbackError) {
      const { done, value } = await reader.read();
      if (done) break;
      if (!value.length) continue;
      const appended = waitForMediaEvent(buffer, "updateend");
      buffer.appendBuffer(value);
      await appended;
    }
    if (playbackError) throw playbackError;
    if (media.readyState === "open") media.endOfStream();
    await playback;
    if (playbackError) throw playbackError;
  } catch (error) {
    audio.pause();
    audio.removeAttribute("src");
    release();
    await reader.cancel().catch(() => {});
    throw error;
  } finally {
    reader.releaseLock();
  }
}

export function speakText(text, language = "en") {
  if (!("speechSynthesis" in window)) {
    alert("Text-to-speech is not supported in this browser.");
    return;
  }

  window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);

  const locale =
    TTS_LANGUAGES[language] || TTS_LANGUAGES.en;

  utterance.lang = locale;

  utterance.rate = 0.92;
  utterance.pitch = 1.0;
  utterance.volume = 1.0;

  const voices =
    window.speechSynthesis.getVoices();

  const exactVoice = voices.find(
    (voice) =>
      voice.lang.toLowerCase() ===
      locale.toLowerCase()
  );

  const languageVoice = voices.find(
    (voice) =>
      voice.lang
        .toLowerCase()
        .startsWith(language)
  );

  if (exactVoice) {
    utterance.voice = exactVoice;
  } else if (languageVoice) {
    utterance.voice = languageVoice;
  }

  window.speechSynthesis.speak(
    utterance
  );
}
