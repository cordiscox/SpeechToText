# SpeechToText

Transcribe lotes de audios (WhatsApp u otros) a texto usando la API de OpenAI. El script procesa todos los archivos de audio compatibles en la carpeta actual, hace streaming del texto (si el formato lo permite) y guarda un archivo `*_transcribe.txt` por cada audio.

## Características

- Detección automática de archivos de audio compatibles con Whisper: `mp3, mp4, mpeg, mpga, m4a, wav, webm`.
- Streaming de la transcripción para `wav/mp3` usando Chat Completions (modelo `gpt-4o-audio-preview`) con salida incremental en consola.
- Fallback automático al endpoint de transcripciones (`audio.transcriptions.create`) con el modelo `gpt-4o-transcribe` cuando no se puede hacer streaming o si falla.
- Genera un archivo por resultado: `NombreDelAudio_transcribe.txt`.

## Requisitos

- Python 3.10+ (recomendado 3.11/3.12)
- Paquetes Python: ver `requirements.txt`
- Una API key válida de OpenAI (`OPENAI_API_KEY`)
- (Opcional pero recomendado) FFmpeg para recodificar audios problemáticos

## Instalación rápida

1) Crear y activar entorno virtual

```
python -m venv venv
./venv/Scripts/activate  # Windows PowerShell
```

2) Instalar dependencias

```
pip install -r requirements.txt
```

3) Configurar variables de entorno

- Copia `.env_example` a `.env` y coloca tu API key:

```
OPENAI_API_KEY = sk-...tu-clave...
```

## Uso

Coloca los audios en la carpeta del proyecto y ejecuta:

```
python main.py
```

El script:
- Recorre todos los archivos con extensiones compatibles.
- Para `wav/mp3`, intenta streaming y muestra texto incremental en consola.
- Si no es `wav/mp3` o si falla el streaming, usa el endpoint de transcripción estándar.
- Crea un archivo `*_transcribe.txt` con el resultado. Ejemplos:
  - `WhatsApp1_16k.wav` → `WhatsApp1_16k_transcribe.txt`
  - `WhatsApp2_16k.wav` → `WhatsApp2_16k_transcribe.txt`

## Modelos

- Streaming: `gpt-4o-audio-preview` con `modalities=["text"]`.
  - Si tu cuenta no tiene acceso a este preview, cambia en `main.py` a un modelo disponible (por ejemplo `gpt-4o`) o usa solo el fallback de transcripciones.
- Fallback transcripciones: `gpt-4o-transcribe`.

## Recomendación de formato (FFmpeg)

Para minimizar errores de contenedor/códec, recodifica a WAV 16 kHz mono:

```
ffmpeg -y -i input.mp3 -ar 16000 -ac 1 -c:a pcm_s16le output_16k.wav
```

Instalación rápida de FFmpeg en Windows:
- Winget: `winget install --id FFmpeg.FFmpeg -e` (o `Gyan.FFmpeg`)
- Scoop: `scoop install ffmpeg`
- Chocolatey: `choco install ffmpeg -y`

## Solución de problemas

- Error 400 “Audio file might be corrupted or unsupported”:
  - Verifica que el archivo se reproduzca localmente y no esté vacío.
  - Reconvierte a `WAV 16k mono` con FFmpeg (ver comandos arriba).
  - Si es `mp3/ogg` de WhatsApp, puede venir con códecs no estándar; la recodificación lo corrige.
  - Si el streaming falla por modelo no disponible, usa solo el modo transcripciones.

## Estructura del proyecto

- `main.py`: script principal. Recorre archivos, hace streaming cuando es posible y escribe `*_transcribe.txt`.
- `requirements.txt`: dependencias del proyecto.
- `.env`: tu API key (`OPENAI_API_KEY`).
- `.env_example`: plantilla de ejemplo para `.env`.

## Notas

- Este repositorio imprime por consola la salida incremental durante el streaming; el archivo final siempre se guarda completo.
- Para mejorar la calidad de resultados, audios con ruido o volumen bajo se benefician de una normalización previa y conversión a 16 kHz mono.

