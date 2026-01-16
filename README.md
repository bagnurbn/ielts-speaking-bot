# IELTS Speaking Telegram Bot

A Telegram bot for IELTS Speaking practice that provides automated feedback on spoken answers.

The bot asks an IELTS-style question based on ready set of questions (telegram/data/questions.json), accepts a voice message or audio file, transcribes speech using ASR, extracts fluency-related features, and generates structured feedback with the help of a large language model.

---

## Features

- Accepts Telegram voice messages and audio files (mp3, wav, ogg, etc.)
- Automatic speech transcription (Whisper via faster-whisper)
- Fluency, pronunciation/clarity, grammar, and vocabulary feedback
- Informal IELTS band score range estimation
- Practice drills tailored to detected weaknesses
- Guards against very short or off-topic answers

---

## How It Works

1. User starts the bot and receives a speaking question  
2. User replies with a spoken answer  
3. Bot:
   - converts audio to WAV (16kHz, mono)
   - transcribes speech
   - extracts speech-level features (WPM, pauses, confidence)
   - generates structured feedback using an LLM  
4. User receives feedback directly in Telegram

---

## Tech Stack

- Python
- python-telegram-bot
- faster-whisper (ASR)
- OpenAI API (LLM)
- ffmpeg (audio preprocessing)

> Note: ffmpeg must be installed and available in PATH.

---

> ⚠️ This is an unofficial practice tool and not an IELTS scoring system. Only for practice/preparation purposes.
