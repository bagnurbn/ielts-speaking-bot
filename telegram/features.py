from __future__ import annotations

from typing import Any


def _word_count(text: str) -> int:
    return len([w for w in (text or "").split() if w.strip()])


def extract_features(result: dict[str, Any]) -> dict[str, Any]:
    """Extract lightweight ASR-derived features for feedback."""

    segments = result.get("segments", []) or []
    transcript = result.get("transcript", "") or ""

    # Duration (by last segment end)
    duration = float(segments[-1]["end"]) if segments else 0.0

    # Word count / WPM
    words = _word_count(transcript)
    wpm = (words / duration) * 60.0 if duration > 0 else 0.0

    # Pause-before per segment
    pauses = []
    prev_end = None
    for seg in segments:
        if prev_end is None:
            pauses.append(0.0)
        else:
            i = max(0.0, seg["start"] - prev_end)
            pauses.append(i)
        prev_end = seg["end"]

    # Confidence aggregates
    avg_logprobs = [s.get("avg_logprob", 0.0) for s in segments] or [0.0]
    no_speech_probs = [s.get("no_speech_prob", 0.0) for s in segments] or [0.0]

    # Risk score per segment: pause_before + no_speech_prob + low avg_logprob
    scored = []
    for i, seg in enumerate(segments, start=1):
        pause_before = pauses[i - 1] if i - 1 < len(pauses) else 0.0
        seg_avg_logprob = seg.get("avg_logprob", 0.0)
        seg_no_speech_prob = seg.get("no_speech_prob", 0.0)

        score = 0.0
        score += min(pause_before / 1.5, 1.0) * 0.5 # long pauses up to 1.5s <= 0.5 points
        score += min(seg_no_speech_prob / 1.0, 1.0) * 0.3 # high no_speech_prob <= 0.3 points
        score += min(max((-seg_avg_logprob - 0.5) / 2.0, 0.0), 1.0) * 0.2 # low avg_logprob <= 0.2 points

        scored.append({
            "segment_index": i,
            "start": seg["start"],
            "end": seg["end"],
            "recognized_text": seg["text"],
            "avg_logprob": seg_avg_logprob,
            "no_speech_prob": seg_no_speech_prob,
            "pause_before": pause_before,
            "risk_score": score,
        })

    top_segments = sorted(scored, key=lambda s: s["risk_score"], reverse=True)[:5]

    return {
        "language": result.get("language", "en"),
        "duration_sec": round(duration, 2),
        "word_count": words,
        "wpm": round(wpm, 1),
        "pause_max_sec": round(max(pauses) if pauses else 0.0, 2),
        "avg_logprob_mean": round(sum(avg_logprobs) / max(len(avg_logprobs), 1), 3),
        "avg_logprob_min": round(min(avg_logprobs), 3),
        "no_speech_prob_mean": round(sum(no_speech_probs) / max(len(no_speech_probs), 1), 3),
        "no_speech_prob_max": round(max(no_speech_probs), 3),
        "top_segments": top_segments,
        "transcript": transcript[:1200],
    }
