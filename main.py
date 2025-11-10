from openai import OpenAI
from openai.types.chat import (
    ChatCompletionContentPartParam,
    ChatCompletionMessageParam,
)
from dotenv import load_dotenv
import os
import sys
import base64
from typing import List
from typing_extensions import Literal

load_dotenv()

client = OpenAI()

WHISPER_EXTS = {"mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm"}
STREAMABLE_EXTS = {"wav", "mp3"}

all_files = sorted(
    f for f in os.listdir(".")
    if os.path.isfile(f) and os.path.splitext(f)[1].lower().lstrip(".") in WHISPER_EXTS
)

if not all_files:
    print("No se encontraron archivos de audio compatibles en el directorio actual.")
    sys.exit(0)

idx = 0
while idx < len(all_files):
    audio_path = all_files[idx]
    idx += 1

    if os.path.getsize(audio_path) == 0:
        print(f"Omitido por estar vacío: {audio_path}", file=sys.stderr)
        continue

    name, ext = os.path.splitext(audio_path)
    ext = ext.lower().lstrip(".")
    out_path = f"{name}_transcribe.txt"

    print(f"Transcribiendo: {audio_path} -> {out_path}")

    chunks: list[str] = []

    # Intentar streaming, si no, usar transcriptions
    if ext in STREAMABLE_EXTS:
        try:
            with open(audio_path, "rb") as f:
                audio_b64 = base64.b64encode(f.read()).decode("utf-8")

            # Pylance-friendly typing for message structure
            audio_format: Literal["wav", "mp3"] = ("mp3" if ext == "mp3" else "wav")
            content: List[ChatCompletionContentPartParam] = [
                {"type": "text", "text": "Transcribe en español:"},
                {"type": "input_audio", "input_audio": {"data": audio_b64, "format": audio_format}},
            ]
            messages: List[ChatCompletionMessageParam] = [
                {"role": "user", "content": content},
            ]

            with client.chat.completions.stream(
                model="gpt-4o-audio-preview",
                messages=messages,
                modalities=["text"],
            ) as stream:
                for event in stream:
                    if event.type == "content.delta":
                        print(event.delta, end="", flush=True)
                        chunks.append(event.delta)

                _final = stream.get_final_completion()
        except Exception as e:
            print(f"\nFallo en streaming para {audio_path}: {e}", file=sys.stderr)
            chunks = []

    # Fallback o ruta directa para formatos no streamables
    if not chunks:
        try:
            with open(audio_path, "rb") as audio_file:
                result = client.audio.transcriptions.create(
                    model="gpt-4o-transcribe",
                    file=audio_file,
                    language="es",
                )
            chunks = [result.text]
            print(result.text)
        except Exception as e2:
            print(f"Fallo transcribiendo {audio_path}: {e2}", file=sys.stderr)
            continue

    full_text = "".join(chunks).strip()

    try:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(full_text)
        print(f"\nGuardado: {out_path}\n")
    except Exception as e3:
        print(f"No se pudo escribir {out_path}: {e3}", file=sys.stderr)
