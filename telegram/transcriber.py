from faster_whisper import WhisperModel

_MODEL = None

def get_model(model_size: str = "small", device: str = "cpu", compute_type: str = "int8"):
    """Load and cache the Whisper model once per process."""
    global _MODEL
    if _MODEL is None:
        _MODEL = WhisperModel(model_size, device=device, compute_type=compute_type)
    return _MODEL

def transcribe_audio(audio_path: str, model_size: str = "small", language: str = "en"):
    """Transcribe an audio file and return transcript + segments."""
    model = get_model(model_size=model_size, device="cpu", compute_type="int8")

    segments, info = model.transcribe(
        audio_path,
        language=language,
        beam_size=5,
        vad_filter=True,
    )

    full_text = []
    segments_output = []

    for seg in segments:
        text = (seg.text or "").strip()
        if not text:
            continue

        full_text.append(text)
        segments_output.append({
            "start": float(seg.start),
            "end": float(seg.end),
            "text": text,
            "avg_logprob": float(seg.avg_logprob),
            "no_speech_prob": float(seg.no_speech_prob),
        })

    transcript = " ".join(full_text)

    return {
        "language": info.language,
        "transcript": transcript,
        "segments": segments_output,
    }