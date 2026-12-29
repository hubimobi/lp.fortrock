"""Transcrição de áudio dos leads.

Na VPS: usa o speaches (STT_URL, STT_API_KEY no ambiente do container).
Na sessão: usa o Whisper small local (modelo fora do repositório, em STT_MODELO).
Se nada estiver disponível, devolve None e o lead vai para revisão como antes.
"""
import json, os, subprocess, urllib.request, uuid
MODELO = os.environ.get("STT_MODELO", "/home/user/modelos/whisper-small")
_m = None

def _speaches(dados):
    url = os.environ.get("STT_URL", "").rstrip("/")
    if not url: return None
    limite = "----" + uuid.uuid4().hex
    partes = []
    for nome, valor in (("model", os.environ.get("STT_MODEL", "Systran/faster-whisper-small")), ("language", "pt")):
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{nome}"\r\n\r\n{valor}\r\n'.encode())
    partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="audio.ogg"\r\nContent-Type: audio/ogg\r\n\r\n'.encode() + dados + b"\r\n")
    corpo = b"".join(partes) + f"--{limite}--\r\n".encode()
    h = {"Content-Type": f"multipart/form-data; boundary={limite}"}
    if os.environ.get("STT_API_KEY"): h["Authorization"] = "Bearer " + os.environ["STT_API_KEY"]
    req = urllib.request.Request(url + "/v1/audio/transcriptions", data=corpo, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r:
        return (json.loads(r.read().decode()).get("text") or "").strip() or None

def _local(dados):
    global _m
    if not os.path.isdir(MODELO): return None
    import numpy as np
    if _m is None:
        from faster_whisper import WhisperModel
        _m = WhisperModel(MODELO, device="cpu", compute_type="int8")
    raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         input=dados, capture_output=True, timeout=120).stdout
    if not raw: return None
    segs, _ = _m.transcribe(np.frombuffer(raw, np.int16).astype(np.float32) / 32768, language="pt", beam_size=1)
    return " ".join(s.text.strip() for s in segs).strip() or None

def transcrever_bytes(dados):
    """Recebe os bytes do áudio (ogg/opus do WhatsApp) e devolve o texto, ou None."""
    for f in (_speaches, _local):
        try:
            t = f(dados)
            if t: return t
        except Exception:
            continue
    return None
