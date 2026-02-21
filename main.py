from __future__ import annotations

import base64
import os
import sys
from typing import List
from typing_extensions import Literal

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import (
    ChatCompletionContentPartParam,
    ChatCompletionMessageParam,
)

load_dotenv()

WHISPER_EXTS: frozenset[str] = frozenset({"mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm"})
STREAMABLE_EXTS: frozenset[str] = frozenset({"wav", "mp3"})


def find_audio_files(directory: str = ".") -> list[str]:
    """Devuelve los archivos de audio compatibles ordenados alfabéticamente."""
    return sorted(
        entry
        for entry in os.listdir(directory)
        if os.path.isfile(entry)
        and os.path.splitext(entry)[1].lower().lstrip(".") in WHISPER_EXTS
    )


def stream_transcribe(client: OpenAI, audio_path: str, ext: str) -> list[str]:
    """
    Transcribe vía streaming (gpt-4o-audio-preview).
    Solo aplica para formatos streamables (wav, mp3).
    Devuelve lista de chunks; vacía si falla o el formato no aplica.
    """
    if ext not in STREAMABLE_EXTS:
        return []

    try:
        with open(audio_path, "rb") as f:
            audio_b64 = base64.b64encode(f.read()).decode("utf-8")

        audio_format: Literal["wav", "mp3"] = "mp3" if ext == "mp3" else "wav"
        content: List[ChatCompletionContentPartParam] = [
            {"type": "text", "text": "Transcribe en español:"},
            {"type": "input_audio", "input_audio": {"data": audio_b64, "format": audio_format}},
        ]
        messages: List[ChatCompletionMessageParam] = [{"role": "user", "content": content}]

        chunks: list[str] = []
        with client.chat.completions.stream(
            model="gpt-4o-audio-preview",
            messages=messages,
            modalities=["text"],
        ) as stream:
            for event in stream:
                if event.type == "content.delta":
                    print(event.delta, end="", flush=True)
                    chunks.append(event.delta)

        return chunks

    except Exception as exc:
        print(f"\nFallo en streaming para {audio_path}: {exc}", file=sys.stderr)
        return []


def fallback_transcribe(client: OpenAI, audio_path: str) -> list[str]:
    """
    Transcribe vía API clásica (gpt-4o-transcribe).
    Fallback para formatos no streamables o cuando el streaming falla.
    """
    try:
        with open(audio_path, "rb") as audio_file:
            result = client.audio.transcriptions.create(
                model="gpt-4o-transcribe",
                file=audio_file,
                language="es",
            )
        print(result.text)
        return [result.text]

    except Exception as exc:
        print(f"Fallo transcribiendo {audio_path}: {exc}", file=sys.stderr)
        return []


def save_text(text: str, out_path: str) -> None:
    """Persiste el texto transcripto en disco."""
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\nGuardado: {out_path}\n")
    except Exception as exc:
        print(f"No se pudo escribir {out_path}: {exc}", file=sys.stderr)


def transcribe_file(client: OpenAI, audio_path: str) -> None:
    """Orquesta la transcripción de un único archivo."""
    if os.path.getsize(audio_path) == 0:
        print(f"Omitido por estar vacío: {audio_path}", file=sys.stderr)
        return

    name, raw_ext = os.path.splitext(audio_path)
    ext = raw_ext.lower().lstrip(".")
    out_path = f"{name}_transcribe.txt"

    print(f"Transcribiendo: {audio_path} -> {out_path}")

    chunks = stream_transcribe(client, audio_path, ext) or fallback_transcribe(client, audio_path)

    if chunks:
        save_text("".join(chunks).strip(), out_path)


def main() -> None:
    audio_files = find_audio_files()

    if not audio_files:
        print("No se encontraron archivos de audio compatibles en el directorio actual.")
        sys.exit(0)

    client = OpenAI()
    for audio_path in audio_files:
        transcribe_file(client, audio_path)


if __name__ == "__main__":
    main()