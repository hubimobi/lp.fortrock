"""Atalhos para os motores na VPS (ponte /ponte-cp). O token fica fora do repositório.

  python3 vps.py saude                 # supervisor e motores
  python3 vps.py revisar               # leads em REVISAR
  python3 vps.py log motor-dom-kathia02.log [linhas]
  python3 vps.py puxar                 # baixa estados e configs da VPS para a pasta local (para relatório e leitura)
  python3 vps.py cmd responder <tel> "texto" --config dados/config-dom-kathia02.json
  python3 vps.py motores parar|ligar|reiniciar
  python3 vps.py codigo [ref]          # instala o motor.py do GitHub na VPS
"""
import json, os, sys, urllib.request, urllib.parse

B = "https://openwa.reino.cloud/ponte-cp"
T = open("/home/user/.segredos/ponte_token").read().strip()
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTADOS = ["estado.json", "estado-dom-camilia01.json", "estado-dom-kathia01sim.json", "estado-dom-kathia02.json", "estado-chirlei03.json"]

def pedir(caminho, corpo=None, metodo=None):
    dados = None if corpo is None else (corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode())
    req = urllib.request.Request(B + caminho, data=dados, method=metodo or ("POST" if dados else "GET"),
                                 headers={"X-Ponte-Token": T, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=320) as r: return json.loads(r.read().decode())

def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return
    if a[0] == "saude": print(json.dumps(pedir("/saude"), ensure_ascii=False, indent=1))
    elif a[0] == "revisar": print(json.dumps(pedir("/revisar"), ensure_ascii=False, indent=1))
    elif a[0] == "log":
        n = a[2] if len(a) > 2 else "40"
        try:
            for l in pedir(f"/arquivo?nome=logs/{urllib.parse.quote(a[1])}&linhas={n}").get("linhas", []): print(l)
        except urllib.error.HTTPError as e: print(f"(sem log {a[1]}: {e.code})")
    elif a[0] == "puxar":
        for e in ESTADOS:
            d = pedir("/arquivo?nome=" + e); tmp = os.path.join(RAIZ, e + ".tmp")
            json.dump(d, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, os.path.join(RAIZ, e)); print("puxado", e)
        for lg in ["motor.log", "motor-dom-camilia01.log", "motor-dom-kathia01sim.log", "motor-dom-kathia02.log", "motor-chirlei03.log"]:
            try: linhas = pedir(f"/arquivo?nome=logs/{lg}&linhas=20000").get("linhas", [])
            except urllib.error.HTTPError: continue
            local = os.path.join(RAIZ, "logs", lg)
            ja = set(open(local, encoding="utf-8", errors="replace").read().splitlines()) if os.path.exists(local) else set()
            novas = [l for l in linhas if l not in ja]
            if novas:
                with open(local, "a", encoding="utf-8") as f: f.write("\n".join(novas) + "\n")
            print("log", lg, "+", len(novas))
    elif a[0] == "cmd":
        r = pedir("/cmd", {"args": a[1:]}); print(r.get("saida", "")[-4000:]); print(r.get("erro", "")[-2000:], file=sys.stderr)
        sys.exit(r.get("rc", 1))
    elif a[0] == "motores": print(pedir("/motores", {"acao": a[1]}))
    elif a[0] == "codigo": print(pedir("/atualizar-codigo", {"ref": a[1] if len(a) > 1 else "claude/great-einstein-bcwko8"}))
    else: print(__doc__)

if __name__ == "__main__": main()
