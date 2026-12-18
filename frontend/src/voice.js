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
