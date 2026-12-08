---
name: audio-transcription
description: Use when transcribing a local audio file on Sean's Mac (voice messages, .caf/.m4a/.mp3/.wav, any language). Runs Whisper locally via MLX.
---

Transcribe a local audio file, offline.

```sh
~/.claude/skills/audio-transcription/transcribe FILE [LANG]
```

- Pass the ISO code (`fr`, `es`) for non-English. Omit only for English.
- Never use Parakeet for non-English. No language flag. It drifts into English.
- No system ffmpeg. Do not brew it.
- Early stop: a short greeting can end the output. Compare the text with the duration the script prints. If short, cut the first 2s and rerun. Prepend the greeting by hand.
- Whisper invents a repeated phrase after the real end. Drop it.
- Flag names and companies as uncertain.
- Translation: transcript first. Show both, keep the flags.
- First run downloads ~1.5GB of weights.

Done when the transcript spans the full duration and uncertain names are flagged.
