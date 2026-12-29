"""Transcrição local de áudio (Whisper small, CPU). Modelo fica fora do repositório."""
import os, subprocess, numpy as np
MODELO = os.environ.get("STT_MODELO", "/home/user/modelos/whisper-small")
_m = None

def transcrever_bytes(dados):
    """Recebe os bytes do áudio (ogg/opus do WhatsApp) e devolve o texto, ou None se não der."""
    global _m
    if not os.path.isdir(MODELO): return None
    try:
        if _m is None:
            from faster_whisper import WhisperModel
            _m = WhisperModel(MODELO, device="cpu", compute_type="int8")
        raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                             input=dados, capture_output=True, timeout=120).stdout
        if not raw: return None
        segs, _ = _m.transcribe(np.frombuffer(raw, np.int16).astype(np.float32) / 32768, language="pt", beam_size=1)
        txt = " ".join(s.text.strip() for s in segs).strip()
        return txt or None
    except Exception:
        return None
