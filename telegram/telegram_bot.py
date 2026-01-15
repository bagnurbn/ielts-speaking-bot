import os
import tempfile
import traceback

from telegram import Update, BotCommand
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from audio_utils import convert_to_wav, require_ffmpeg
from config import (
    ASR_LANGUAGE,
    ASR_MODEL_SIZE,
    LLM_MODEL,
    LLM_MAX_OUTPUT_TOKENS,
    MAX_AUDIO_DURATION_SEC,
    MIN_DURATION_FOR_FULL_EVAL_SEC,
    MIN_WORDS_FOR_FULL_EVAL,
)
from features import extract_features
from gpt_feedback import generate_gpt_feedback
from questions import get_random_question
from transcriber import transcribe_audio

# Blobal variable to store user's current question
USER_QUESTION = {}


async def post_init(application: Application) -> None: #???
    """Set command list shown in Telegram UI."""
    commands = [
        BotCommand("start", "Start speaking practice"),
        BotCommand("new", "Get a new speaking question"),
        BotCommand("help", "How this bot works"),
    ]
    await application.bot.set_my_commands(commands)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = get_random_question()
    USER_QUESTION[update.effective_user.id] = q
    await update.message.reply_text(
        "IELTS Speaking practice.\n\n"
        f"Question:\n{q}\n\n"
        f"Send a voice message (preferred) or an audio file up to {MAX_AUDIO_DURATION_SEC} seconds."
    )


async def new_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = get_random_question()
    USER_QUESTION[update.effective_user.id] = q
    await update.message.reply_text(f"New question:\n{q}\n\n")


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Commands:\n"
        "/start - get a question\n"
        "/new - new question\n\n"
        "Then send a voice message or an audio file (<= 120s).\n"
        "The bot will transcribe and return IELTS-style feedback."
    )


def _get_question_for_user(user_id: int) -> str:
    q = USER_QUESTION.get(user_id)
    if not q:
        q = get_random_question()
        USER_QUESTION[user_id] = q
    return q


async def _process_wav_and_reply(update: Update, wav_path: str, question: str):
    await update.message.chat.send_action(ChatAction.TYPING)

    # ASR
    result = transcribe_audio(wav_path, model_size=ASR_MODEL_SIZE, language=ASR_LANGUAGE)
    feats = extract_features(result)

    # Short / not-enough-speech gate (cheap, deterministic)
    if feats["duration_sec"] < MIN_DURATION_FOR_FULL_EVAL_SEC or feats["word_count"] < MIN_WORDS_FOR_FULL_EVAL:
        await update.message.reply_text(
            f"Your answer is too short for a full IELTS-style evaluation "
            f"({feats['duration_sec']}s, {feats['word_count']} words).\n\n"
            "Try speaking for 60–120 seconds and address the question points.\n\n"
            f"Question:\n{question}"
        )
        return

    # GPT feedback
    feedback = generate_gpt_feedback(
        question=question,
        features=feats,
        model=LLM_MODEL,
        max_output_tokens=LLM_MAX_OUTPUT_TOKENS,
    )

    await update.message.reply_text(f"Question:\n{question}\n\nFeedback:\n{feedback}")


# async def handle_voice_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     q = _get_question_for_user(update.effective_user.id)

#     voice = update.message.voice
#     if voice.duration and voice.duration > MAX_AUDIO_DURATION_SEC:
#         await update.message.reply_text(
#             f"Your voice message is too long ({voice.duration}s). "
#             f"Please keep it under {MAX_AUDIO_DURATION_SEC}s."
#         )
#         return

#     await update.message.reply_text("Thanks! Processing your voice message...")

#     with tempfile.TemporaryDirectory() as td:
#         ogg_path = os.path.join(td, "voice.ogg")
#         wav_path = os.path.join(td, "voice.wav")

#         tg_file = await context.bot.get_file(voice.file_id)
#         await tg_file.download_to_drive(custom_path=ogg_path)

#         convert_to_wav(ogg_path, wav_path)
#         await _process_wav_and_reply(update, wav_path, q)


async def process_telegram_audio(update: Update, context: ContextTypes.DEFAULT_TYPE, file_id: str):
    q = _get_question_for_user(update.effective_user.id)

    # audio = update.message.audio
    await update.message.reply_text("Thanks! Processing your audio file...")

    with tempfile.TemporaryDirectory() as td:
        # Avoid using user-provided filenames (can contain odd characters)
        src_path = os.path.join(td, "audio_input")
        wav_path = os.path.join(td, "audio.wav")

        tg_file = await context.bot.get_file(file_id)
        await tg_file.download_to_drive(custom_path=src_path)

        # Try converting to WAV to validate
        try:
            convert_to_wav(src_path, wav_path)
        except Exception as e:
            await update.message.reply_text(f"Audio conversion failed. Details: {e}")
            return

        # ASR
        try:
            result = transcribe_audio(wav_path, model_size=ASR_MODEL_SIZE, language=ASR_LANGUAGE)
        except Exception as e:
            await update.message.reply_text(f"Transcription failed. Details: {e}")
            return
        
        feats = extract_features(result)

        # Feedback
        try:
            feedback = generate_gpt_feedback(
                question=q,
                features=feats,
                model=LLM_MODEL,
                max_output_tokens=LLM_MAX_OUTPUT_TOKENS
            )
        except Exception as e:
            await update.message.reply_text(f"Feedback generation failed. Details: {e}")
            return

        await update.message.reply_text(f"Question:\n{q}\n\nFeedback:\n{feedback}")

async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    voice = update.message.voice
    await process_telegram_audio(update, context, file_id=voice.file_id)

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    audio = update.message.audio
    await process_telegram_audio(update, context, file_id=audio.file_id)

async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    doc = update.message.document
    name = (doc.file_name or "").lower()
    mime = (doc.mime_type or "").lower()
    
    if not (mime.startswith("audio/") or name.endswith((".wav", ".mp3", ".m4a", ".ogg", ".flac"))):
        return

    await process_telegram_audio(update, context, file_id=doc.file_id)


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    print("ERROR:", context.error)
    traceback.print_exc()
    if isinstance(update, Update) and update.message:
        await update.message.reply_text("Internal error while processing your audio. Please try again.")

def main():
    # Ensure ffmpeg is available early
    require_ffmpeg()

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        raise ValueError("Please set TELEGRAM_BOT_TOKEN environment variable.")

    app = (
        ApplicationBuilder()
        .token(bot_token)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("new", new_question))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.VOICE, handle_voice))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio))
    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))

    
    app.add_error_handler(on_error)

    print("Bot started. Listening for messages...")
    app.run_polling()


if __name__ == "__main__":
    main()
