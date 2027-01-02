"""Motor de reativação Central Park (Hub7WA).

Uso:
  python3 motor.py preparar --perfil INVESTIR --limite 30   # escolhe os leads e cria o estado
  python3 motor.py rodar [--simular]                          # laço de envio
  python3 motor.py responder <telefone> "texto" [--status X]  # resposta manual escrita lendo a conversa
  python3 motor.py resumo

Saídas do laço: 0 = nada mais a fazer hoje; 2 = sessão caiu; 3 = há lead para revisar (resposta que precisa ser lida).
"""
import fcntl, json, os, random, re, sys, time, unicodedata, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG_PATH = sys.argv[sys.argv.index("--config") + 1] if "--config" in sys.argv else os.path.join(RAIZ, "config.json")
CFG = json.load(open(CFG_PATH))
if os.path.exists(os.path.join(RAIZ, "config.local.json")):
    for _k, _v in json.load(open(os.path.join(RAIZ, "config.local.json"))).items(): CFG.setdefault(_k, _v)
ESTADO = os.path.join(RAIZ, CFG.get("estado", "estado.json"))
BASE_LEADS = os.path.join(RAIZ, "dados", "base_limpa.json")
LOG = os.path.join(RAIZ, "logs", CFG.get("log", "motor.log"))
API = "https://openwa.reino.cloud/api/sessions/" + CFG["sessao_id"]
BRT = timezone(timedelta(hours=-3))
SIMULAR = "--simular" in sys.argv

# ---------------------------------------------------------------- textos
ABERTURA = ["Oi, tudo bom? Falo com {nome}?", "Olá, tudo bem? Falo com {nome}?", "Oi! Tudo bem? Falo com {nome}?"]
ABERTURA_SEM_NOME = ["Oi, tudo bom?", "Olá, tudo bem?"]
SEGUNDA_TENTATIVA = ["{nome}, conseguiu ver minha mensagem?", "{nome}, conseguiu ver minha mensagem de outro dia?"]
APRESENTACAO = {
    "INVESTIR": "Aqui é a {corretor}, da equipe do Central Park Itajaí. Você demonstrou interesse em investir em lote há um tempo. Ainda faz sentido para você?",
    "MORAR": "Aqui é a {corretor}, da equipe do Central Park Itajaí. Você se cadastrou há um tempo procurando um lote para construir sua casa. Ainda está nesse plano?",
    "AMBOS": "Aqui é a {corretor}, da equipe do Central Park Itajaí. Você se cadastrou há um tempo procurando lote, para morar ou investir. Ainda faz sentido para você?",
    "SEM PERFIL": "Aqui é a {corretor}, da equipe do Central Park Itajaí. Você se cadastrou há um tempo procurando lote. Ainda está buscando? Seria para morar ou para investir?",
}
FOLLOW = {  # sem resposta depois da apresentação: dia 3, dia 7, dia 12
    "INVESTIR": [
        "{nome}, passando só uma vez mais. Quem investe em lote costuma olhar localização primeiro: o Central Park fica em Espinheiros, Itajaí, às margens da Rod. Jorge Lacerda, com fácil acesso à BR 101, e tem entrega prevista até maio/2027 com infraestrutura completa. Posso te mandar os valores?",
        "{nome}, posso te explicar as condições em uma ligação de 5 minutos? {opcao_1} ou {opcao_2}?",
    ],
    "MORAR": [
        "{nome}, só mais um toque. Para morar, o que costuma pesar é a facilidade de construir e a vizinhança. Prefere uma ligação rápida ou conhecer o loteamento pessoalmente?",
        "{nome}, o melhor jeito de sentir o terreno é visitando. O plantão fica na Rod. Jorge Lacerda, 1964, em Espinheiros, e atende {horario_plantao}. Consigo te receber {opcao_1} ou {opcao_2}?",
    ],
}
FOLLOW["AMBOS"] = FOLLOW["SEM PERFIL"] = [
    "{nome}, só mais um toque. O Central Park fica em Espinheiros, Itajaí, perto da BR 101, com documentação 100% regularizada e entrega prevista até maio/2027. Posso te mandar os valores?",
    FOLLOW["INVESTIR"][1],
]
REATIVACAO = ("{nome}! Só para te lembrar sobre qual é o Loteamento! 😀\n\n"
              "Os terrenos ficam em Espinheiros, Itajaí, perto da BR 101, temos unidades de R$ 399 mil a R$ 529 mil, "
              "com entrada em até 10x sem juros e parcelas a partir de R$ 3.699.\n\n"
              "Você tem interesse em visitar o nosso plantão essa semana?\n\n"
              "Era o que você estava procurando ou desistiu de comprar no momento o seu terreno em Itajaí?")  # texto do Luciano, 30/12
REATIVACAO_SEM_NOME = REATIVACAO.replace("{nome}! Só", "Oi! Só", 1)
ENCERRAMENTO = "{nome}, vou pausar meus contatos para não incomodar. Se voltar a fazer sentido, é só me chamar por aqui."
PARAR = "Sem problema, {nome}. Obrigada pelo retorno e boa semana."

# outro produto no mesmo motor: o config traz "textos" (apresentacao e follow por perfil, encerramento, reativacao) e "base"
PRODUTO = CFG.get("produto", "Central Park")
if CFG.get("textos"):
    _T = CFG["textos"]
    APRESENTACAO = dict(_T["apresentacao"]); FOLLOW = {k: list(v) for k, v in _T["follow"].items()}
    ENCERRAMENTO = _T.get("encerramento", ENCERRAMENTO)
    REATIVACAO = _T.get("reativacao", REATIVACAO); REATIVACAO_SEM_NOME = _T.get("reativacao_sem_nome", REATIVACAO_SEM_NOME)
if CFG.get("base"): BASE_LEADS = os.path.join(RAIZ, "dados", CFG["base"])

RE_PARAR = re.compile(r"\b(sair|parar|pare|remov\w*|descadastr\w*|nao quero|nao tenho interesse|nao me (mande|chame|envie)|bloque\w*|denunci\w*)\b")
OK_ABERTURA = set("sim sin simm sou eu e ele ela isso pode falar fala oi oie ola opa senhora senhor bom dia boa tarde noite tudo bem bom e voce vc tu "
                  "quem fala quem e pois diga ok certo ai sou mesmo eh to aqui prazer obrigado obrigada otimo tranquilo com voce".split())

def norm(t):
    t = unicodedata.normalize("NFKD", (t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"([aeiou])\1+", r"\1", t); t = re.sub(r"([a-z])\1{2,}", r"\1", t)  # oii -> oi, simmm -> sim
    return re.sub(r"[^a-z ]", " ", t).split()

# ---------------------------------------------------------------- util
def agora(): return datetime.now(BRT)
def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    linha = agora().strftime("%d/%m %H:%M:%S ") + msg
    print(linha, flush=True)
    open(LOG, "a").write(linha + "\n")

def api(caminho, corpo=None):
    if SIMULAR and corpo is not None and "send-text" in caminho: return 201, {}
    req = urllib.request.Request(API + caminho, data=json.dumps(corpo).encode() if corpo is not None else None,
                                 method="POST" if corpo is not None else "GET", headers={"Content-Type": "application/json"})
    err = "sem resposta"
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read().decode()
                return r.status, (json.loads(b) if b.strip().startswith(("{", "[")) else b)
        except urllib.error.HTTPError as e:
            if e.code == 429: err = "HTTP 429 (limite da API)"; time.sleep(30 * (tentativa + 1)); continue
            return e.code, e.read().decode()[:300]
        except Exception as e:
            time.sleep(10); err = str(e)
    return 0, err

class Estado:
    """Leitura/gravação com trava e gravação atômica (outro processo pode estar escrevendo)."""
    def __enter__(self):
        self.f = open(ESTADO + ".lock", "w"); fcntl.flock(self.f, fcntl.LOCK_EX)
        self.d = json.load(open(ESTADO)) if os.path.exists(ESTADO) else {"leads": {}, "contagem": {}, "giro": 0}
        return self.d
    def __exit__(self, *a):
        tmp = ESTADO + ".tmp"; json.dump(self.d, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, ESTADO)
        fcntl.flock(self.f, fcntl.LOCK_UN); self.f.close()

def opcoes_visita():
    """Próximo dia útil (seg-sex) de manhã ou à tarde, dentro do plantão das 9h às 17h."""
    hoje = agora().date(); d = hoje + timedelta(days=1)
    while d.weekday() >= 5: d += timedelta(days=1)
    dia = "amanhã" if d == hoje + timedelta(days=1) else ["segunda", "terça", "quarta", "quinta", "sexta"][d.weekday()]
    return f"{dia} de manhã", "à tarde"

def preencher(txt, l):
    o1, o2 = (CFG["opcao_1"], CFG["opcao_2"]) if CFG.get("opcao_1") and CFG.get("opcao_2") else opcoes_visita()
    v = {"nome": l["primeiro_nome"], "corretor": CFG["corretor"], "horario_plantao": CFG.get("horario_plantao") or "[horário do plantão]",
         "opcao_1": o1, "opcao_2": o2}
    t = txt.format(**v)
    if not l["primeiro_nome"]: t = re.sub(r"^\s*,\s*", "", t).replace(", .", ".").replace(", !", "!").replace(" , ", " ")
    return t[0].upper() + t[1:]

def faltam_variaveis(txt):
    return "{horario_plantao}" in txt and not CFG.get("horario_plantao")

def na_janela(l, t):
    dia = t.strftime("%Y-%m-%d")
    if t.weekday() == 6 and dia not in CFG.get("domingos_liberados", []): return False  # domingo
    if dia in CFG.get("feriados", ["2026-12-25", "2027-01-01"]): return False  # feriado: nada sai
    if dia in CFG.get("ignorar_faixa_em", []): return 9 <= t.hour < 20
    h = t.hour + t.minute / 60
    faixa = {"MANHÃ": (9, 12), "TARDE": (13, 18), "NOITE": (18, 20)}.get(l.get("horario"), (9, 20))
    return faixa[0] <= h < faixa[1] and 9 <= h < 20

def sessao_pronta():
    c, b = api("")
    return c == 200 and isinstance(b, dict) and b.get("status") == "ready", (b.get("status") if isinstance(b, dict) else c)

def historico(l):
    c, b = api(f"/messages/{l['chat']}/history?limit=20&deep=true")
    if c == 200 and isinstance(b, list): return b
    if c in (404, 500) and l.get("etapa") == "pendente": return []  # número nunca conversou: o OpenWA não acha a conversa
    return None

def _txt(t): return " ".join((t or "").split())

def msgs_equipe(l, h):
    """Mensagens nossas (fromMe) que não saíram do motor nem da IA: foram digitadas por alguém da equipe."""
    nossas = {_txt(x["texto"]) for x in l.get("enviadas", [])}
    inicio = min([datetime.fromisoformat(x["em"]).timestamp() for x in l.get("enviadas", [])] or [0]) - 60
    return [m for m in h if m.get("fromMe") and m.get("timestamp", 0) > max(l.get("equipe_ts", 0), inicio)
            and m.get("type") not in ("unknown", "e2e_notification", "notification_template", "protocol")  # aviso do sistema, não é a equipe
            and _txt(m.get("body")) not in nossas]

def pausar_equipe(l, ms):
    ts = max(m["timestamp"] for m in ms)
    if l["etapa"] != "pausa_equipe": l["etapa_antes"] = l["etapa"]
    l.update(etapa="pausa_equipe", equipe_ts=ts, pausa_ate=ts + 30 * 60, status="PAUSADO: equipe falou com o lead")
    log(f"EQUIPE falou com {l['primeiro_nome'] or l['nome']}: motor pausado 30 min ({_txt(ms[-1].get('body'))[:60] or ms[-1].get('type')})")

def blocos(texto):
    """Quebra a mensagem em balões: cada parágrafo vira um balão, e parágrafo longo vira balões de até 4 linhas."""
    out = []
    for par in [x.strip("\n") for x in re.split(r"\n\s*\n", (texto or "").strip()) if x.strip()]:
        ls = par.split("\n")
        out += ["\n".join(ls[i:i + 4]) for i in range(0, len(ls), 4)]
    return out or [texto]

def _mandar_partes(l, texto, pausa_inicial):
    """Manda os balões em sequência, com digitando e alguns segundos entre eles.
    Antes de cada balão depois do primeiro, relê a conversa: se o lead escreveu, para e não manda o resto."""
    partes = blocos(texto); feitas = 0; c, b = None, None
    api("/chats/read", {"chatId": l["chat"]}); time.sleep(pausa_inicial)
    for i, parte in enumerate(partes):
        if i > 0:
            time.sleep(random.uniform(2, 5))
            h = historico(l) or []
            if any(not m.get("fromMe") and m.get("timestamp", 0) > l.get("visto_ts", 0) for m in h):
                log(f"  {l['primeiro_nome'] or l['nome']} escreveu no meio: {len(partes) - i} balão(ões) não enviado(s)"); break
        api("/chats/typing", {"chatId": l["chat"], "state": "typing"}); time.sleep(min(25, len(parte) / 4))
        c, b = api("/messages/send-text", {"chatId": l["chat"], "text": parte})
        api("/chats/typing", {"chatId": l["chat"], "state": "paused"})
        if c not in (200, 201): break
        l.setdefault("enviadas", []).append({"em": agora().isoformat(timespec="seconds"), "texto": parte})
        l["ultimo_envio"] = agora().isoformat(timespec="seconds"); feitas += 1
    return c, b, feitas, len(partes)

def enviar(l, texto):
    """Envia como pessoa. Antes relê o histórico: se o lead escreveu algo não lido por nós, não envia."""
    h = historico(l)
    if h is None: return "erro_historico"
    eq = msgs_equipe(l, h)
    if eq: pausar_equipe(l, eq); return "equipe"
    novas = [m for m in h if not m.get("fromMe") and m.get("timestamp", 0) > l.get("visto_ts", 0)]
    if novas and l["etapa"] != "apresentacao_agendada": return "lead_escreveu"
    if not novas: l["visto_ts"] = max([l.get("visto_ts", 0)] + [m.get("timestamp", 0) for m in h if not m.get("fromMe")])
    c, b, feitas, total = _mandar_partes(l, texto, random.uniform(2, 6))
    if feitas:
        log(f"ENVIADO {l['primeiro_nome'] or l['nome']} [{l['etapa']}] {texto[:60]}" + (f" ({feitas}/{total} balões)" if total > 1 else ""))
        return "ok"
    log(f"FALHA {c} {l['nome']}: {str(b)[:120]}")
    return "sessao" if c == 409 else "falha"

def _stt_speaches(dados):
    import uuid
    url = os.environ.get("STT_URL", "").rstrip("/"); lim = "----" + uuid.uuid4().hex
    partes = [f'--{lim}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
              for n, v in (("model", os.environ.get("STT_MODEL", "Systran/faster-whisper-small")), ("language", "pt"))]
    partes.append(f'--{lim}\r\nContent-Disposition: form-data; name="file"; filename="audio.ogg"\r\nContent-Type: audio/ogg\r\n\r\n'.encode() + dados + b"\r\n")
    h = {"Content-Type": f"multipart/form-data; boundary={lim}"}
    if os.environ.get("STT_API_KEY"): h["Authorization"] = "Bearer " + os.environ["STT_API_KEY"]
    req = urllib.request.Request(url + "/v1/audio/transcriptions", data=b"".join(partes) + f"--{lim}--\r\n".encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=180) as r: return (json.loads(r.read().decode()).get("text") or "").strip() or None

def transcrever_audio(l, m):
    try:
        try: import stt  # na sessão: scripts/stt.py (speaches ou Whisper local)
        except ImportError: stt = None
        if stt is None and os.environ.get("STT_URL"):  # na VPS o stt.py não é instalado: usa o speaches direto
            import types; stt = types.SimpleNamespace(transcrever_bytes=_stt_speaches)
        mid = m.get("id") if isinstance(m.get("id"), str) else (m.get("id") or {}).get("_serialized")
        import urllib.parse
        req = urllib.request.Request(f"{API}/messages/{l['chat']}/{urllib.parse.quote(str(mid), safe='')}/media",
                                     headers={k: v for k, v in globals().get("HDR", {}).items() if k != "Content-Type"})
        with urllib.request.urlopen(req, timeout=60) as r: dados = r.read()
        t = stt.transcrever_bytes(dados) if stt else None
        if t: log(f"  áudio transcrito: {t[:100]}")
        return t
    except Exception as e:
        log(f"  áudio não transcrito: {str(e)[:80]}"); return None

def validar_numero(l):
    for n in l["candidatos"] + l.get("alternativos", []):
        c, b = api(f"/contacts/{n}/lid")
        if c == 409: return "sessao"
        if c == 200 and isinstance(b, dict) and b.get("lid"): l["chat"] = n + "@c.us"; return "ok"
        time.sleep(random.uniform(1, 3))
    return "sem_whatsapp"

def dias_desde(iso): return (agora().date() - datetime.fromisoformat(iso).astimezone(BRT).date()).days

# ---------------------------------------------------------------- comandos
def preparar(perfil, limite):
    base = json.load(open(BASE_LEADS))["leads"]
    escolhidos = [l for l in base if not l["revisar"] and (l["interesse"] or "SEM PERFIL") == perfil
                  and CFG.get("periodo", ["2025-03", "2025-11"])[0] <= l["criado_em"][:7] <= CFG.get("periodo", ["2025-03", "2025-11"])[1]]
    import glob
    usados = set()
    for f in glob.glob(os.path.join(RAIZ, "estado*.json")):
        if os.path.abspath(f) != os.path.abspath(ESTADO): usados |= set(json.load(open(f))["leads"])
    with Estado() as e:
        novos = [l for l in escolhidos if l["candidatos"][0] not in e["leads"] and l["candidatos"][0] not in usados][:limite]
        for l in novos:
            e["leads"][l["candidatos"][0]] = {**l, "perfil": perfil, "etapa": "pendente", "status": "na fila"}
    print(f"{len(novos)} leads {perfil} na fila")

def novidades():
    """Uma chamada só: últimas mensagens da sessão (entrada e saída) -> {chat ou lid: timestamp mais novo}.
    Evita ler o histórico de cada lead a cada volta (o OpenWA limita 1000 chamadas/hora por IP)."""
    c, b = api("/messages?limit=200&inlineMedia=false")
    if c != 200: return None
    ms = b.get("messages", []) if isinstance(b, dict) else (b if isinstance(b, list) else [])
    d = {}
    for m in ms:
        for k in (m.get("chatId"), m.get("from"), m.get("to")):
            if k: d[k] = max(d.get(k, 0), int(m.get("timestamp") or 0))
    return d

def checar_respostas(e):
    """Lê o que cada lead em conversa escreveu e decide. Devolve quantos foram para revisar."""
    novos_revisar = 0
    nov = novidades()
    lids = 0; extras = 0  # por volta: no máximo 2 lids e 2 conversas "de segurança" (o OpenWA limita 100 chamadas/min por IP)
    for l in e["leads"].values():
        if l["etapa"] not in ("abertura", "segunda_tentativa", "apresentacao", "follow1", "follow2", "aguardando", "apresentacao_agendada", "pausa_equipe", "reativar") or "chat" not in l: continue
        if "lid" not in l and lids < 2:  # o OpenWA identifica as conversas pelo lid: descobre uma vez e guarda
            lids += 1; c, b = api(f"/contacts/{l['chat'].split('@')[0]}/lid")
            l["lid"] = (b.get("lid") if c == 200 and isinstance(b, dict) else None) or ""
        if nov is not None and l["etapa"] != "pausa_equipe":
            ts = max(nov.get(l["chat"], 0), nov.get(l.get("lid") or "-", 0))
            novo = ts > l.get("nov_ts", 0) or l.get("lid") == ""
            seguranca = not novo and extras < 2 and time.time() - l.get("checado_em", 0) > 30 * 60  # revisão lenta de todos
            if not novo and not seguranca: continue  # nada novo nesta conversa
            if seguranca: extras += 1
            l["nov_ts"] = max(ts, l.get("nov_ts", 0))
        l["checado_em"] = time.time()
        h = historico(l)
        if h is None: continue
        eq = msgs_equipe(l, h)
        if eq: pausar_equipe(l, eq); continue
        if l["etapa"] == "pausa_equipe":  # 30 min depois da última mensagem da equipe: a IA confere a conversa inteira
            if time.time() >= l["pausa_ate"]:
                l.update(etapa="revisar", status="REVISAR: equipe atendeu, conferir se finalizou"); novos_revisar += 1
                log(f"REVISAR {l['primeiro_nome'] or l['nome']}: 30 min após a equipe, conferir conversa")
            continue
        if l["etapa"] == "apresentacao_agendada": continue
        novas = [m for m in h if not m.get("fromMe") and m.get("timestamp", 0) > l.get("visto_ts", 0)]
        if not novas: continue
        if l["etapa"] not in ("abertura",) and l.get("ultimo_envio"):  # resposta escrita antes da nossa última mensagem não responde a ela
            corte = datetime.fromisoformat(l["ultimo_envio"]).timestamp()
            antigas = [m for m in novas if m["timestamp"] < corte]
            if antigas: l["visto_ts"] = max(l.get("visto_ts", 0), max(m["timestamp"] for m in antigas))
            novas = [m for m in novas if m["timestamp"] >= corte]
            if not novas: continue
        for m in novas:  # áudio: baixa e transcreve localmente; se não der, continua "(voice)" e vai para revisão
            if m.get("type") in ("voice", "ptt", "audio") and not m.get("body"):
                t = transcrever_audio(l, m)
                if t: m["body"] = f"(áudio) {t}"; m["type"] = "chat"
        texto = " / ".join(m.get("body") or f"({m.get('type')})" for m in novas)
        l["ultima_resposta"] = texto; l["visto_ts"] = max(m["timestamp"] for m in novas)
        midia = any(m.get("type") not in ("chat", "text") for m in novas)
        palavras = norm(texto)
        log(f"RESPOSTA {l['primeiro_nome'] or l['nome']} [{l['etapa']}]: {texto[:100]}")
        if (re.search(r"mensagem automatica|resposta automatica", " ".join(palavras)) or not l.get("ultimo_envio") or min(m["timestamp"] for m in novas) - datetime.fromisoformat(l["ultimo_envio"]).timestamp() < 30) and re.search(r"mensagem automatica|resposta automatica|ausente no momento|estou de ferias|nao estamos disponiveis|agradecemos sua mensagem|agradecemos seu contato|agradece seu contato|boas vindas|bem vindo|seja bem", " ".join(palavras)):  # automática chega em segundos; "estou de férias" escrito depois é gente
            log("  resposta automática: continua aguardando"); continue
        if RE_PARAR.search(" ".join(palavras)):
            enviar_direto(l, preencher(PARAR, l)); l.update(etapa="fim", status="NÃO CONTATAR"); continue
        if l["etapa"] in ("abertura", "segunda_tentativa") and not midia and palavras and len(palavras) <= 8 and all(p in OK_ABERTURA for p in palavras) and ("nao" not in palavras):
            e["giro"] = e.get("giro", 0) + 1
            espera = [5, 10, 15][e["giro"] % 3]
            l.update(etapa="apresentacao_agendada", status="respondeu a abertura",
                     apresentar_em=(agora() + timedelta(minutes=espera)).isoformat(timespec="seconds"))
            log(f"  apresentação agendada em {espera} min")
            continue
        l.update(etapa="revisar", status="REVISAR: ler e responder"); novos_revisar += 1
    return novos_revisar

def enviar_direto(l, texto):
    h = historico(l) or []
    l["visto_ts"] = max([l.get("visto_ts", 0)] + [m.get("timestamp", 0) for m in h if not m.get("fromMe")])
    c, _, feitas, total = _mandar_partes(l, texto, random.uniform(3, 8))
    log(f"ENVIADO {l['primeiro_nome'] or l['nome']} {texto[:60]} ({c})" + (f" ({feitas}/{total} balões)" if total > 1 else ""))
    return 201 if feitas else c

CONDICAO_BASE = """Hoje temos dois terrenos disponíveis, vou te passar a condição base deles:

*Lote 287,53 m²*  Medidas: 10 x 28,75

Valor á vista: R$ 399 mil
* Entrada mínima de 7%: em 1 + 9 parcelas de R$ 2.791
* Saldo:  em 180x de R$ 4.096 ou 240x de R$ 3.699

Ou o maior de *425,98 m²* 

Valor á vista: R$ 529 mil
* Entrada mínima de 7%: 1 + 9 parcelas de R$ 3.705
* Saldo:  em 180x de R$ 5.436 ou 240x de R$ 4.909

Qual deles se encaixaria no que você procura hoje?"""  # confirmado pelo Luciano em 24/12 (1 + 9)

def precisa_condicao_base(l, t):
    """Perguntamos a parcela confortável, o lead não respondeu em 30 min e ainda não recebeu valores completos."""
    env = l.get("enviadas", [])
    if l["etapa"] != "aguardando" or not env or "3, 4 ou 5 mil" not in env[-1]["texto"]: return False
    if any(("R$ 2.791" in x["texto"] or "R$ 3.699" in x["texto"] or "R$ 4.909" in x["texto"]) for x in env): return False
    return (t - datetime.fromisoformat(env[-1]["em"])).total_seconds() >= 30 * 60

def proximo_passo(l, t):
    """Mensagem agendada que vence agora para este lead (ou None)."""
    et = l["etapa"]
    if et == "apresentacao_agendada" and t.strftime("%Y-%m-%d") not in CFG.get("feriados", ["2026-12-25", "2027-01-01"]) and t >= datetime.fromisoformat(l["apresentar_em"]) and 9 <= t.hour < 20 and (t.weekday() != 6 or t.strftime("%Y-%m-%d") in CFG.get("domingos_liberados", [])):
        return "apresentacao", APRESENTACAO[l["perfil"]]
    if not na_janela(l, t): return None
    if et == "reativar": return "reativacao", (REATIVACAO if l.get("primeiro_nome") else REATIVACAO_SEM_NOME)
    if CFG.get("condicao_base_ativa") and precisa_condicao_base(l, t): return "aguardando", CONDICAO_BASE
    d = dias_desde(l["ultimo_envio"]) if l.get("ultimo_envio") else 0
    if et == "abertura" and d >= 3: return "segunda_tentativa", random.choice(SEGUNDA_TENTATIVA)
    if et == "apresentacao" and d >= 3: return "follow1", FOLLOW[l["perfil"]][0]
    if et == "follow1" and d >= 4: return "follow2", FOLLOW[l["perfil"]][1]
    if et == "follow2" and d >= 5: return "encerramento", ENCERRAMENTO
    return None

def avisar(texto):
    """Aviso para o WhatsApp do Luciano: pela sessão de envio; se ela estiver fora, pela sessão reserva."""
    if SIMULAR: log("AVISO (simulado): " + texto); return
    for sid in (CFG["sessao_id"], CFG["aviso_sessao_reserva"]):
        try:
            req = urllib.request.Request(f"https://openwa.reino.cloud/api/sessions/{sid}/messages/send-text",
                data=json.dumps({"chatId": CFG["aviso_chat"], "text": texto}).encode(), method="POST", headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                if r.status in (200, 201): log("AVISO enviado: " + texto[:80]); return
        except Exception as e: log(f"aviso falhou por {sid[:8]}: {e}")

def relatorio(e, titulo):
    from collections import Counter
    L = list(e["leads"].values())
    c = Counter(l["status"] for l in L)
    linhas = [titulo, f"Leads no teste: {len(L)} ({CFG['sessao_nome']})"]
    linhas += [f"- {k}: {v}" for k, v in c.most_common()]
    resp = [l for l in L if l.get("ultima_resposta")]
    if resp:
        linhas.append("Respostas:")
        linhas += [f"- {l['primeiro_nome'] or l['nome']}: {l['ultima_resposta'][:80]}" for l in resp]
    return "\n".join(linhas)

def rodar():
    try: _rodar()
    except SystemExit: raise
    except Exception as ex:
        log(f"ERRO {ex!r}"); avisar(f"ALERTA disparos {PRODUTO}: o motor travou ({type(ex).__name__}). Envios parados até eu reiniciar."); sys.exit(1)

def esperar_sessao(st):
    log(f"SESSÃO {CFG['sessao_nome']} fora ({st}). Envios parados.")
    avisar(f"ALERTA: o número {CFG['sessao_nome']} ({CFG['sessao_fone']}) caiu (status: {st}). Envios parados. Escaneie o QR no painel do Hub7WA; retomo sozinho quando voltar.")
    while True:
        time.sleep(120)
        ok, st2 = sessao_pronta()
        if ok:
            avisar(f"{CFG['sessao_nome']} voltou. Envios retomados."); log("sessão voltou"); return

def _rodar():
    ok, st = sessao_pronta()
    if not ok: esperar_sessao(st)
    with Estado() as e:
        if not e.get("aviso_inicio"):
            n = sum(1 for l in e["leads"].values() if l["etapa"] == "pendente")
            avisar(f"Teste iniciado: {CFG['sessao_nome']} vai mandar a abertura para {n} leads de {PRODUTO} ({CFG.get('sessao_fone','')}), "
                   f"até {CFG['limite_manha'] + CFG['limite_tarde']} por dia, seg a sáb, das 9h às 20h. Aviso aqui se algo travar ou cair.")
            e["aviso_inicio"] = agora().isoformat(timespec="seconds")
    proxima_abertura = time.time()
    proxima_msg = time.time()  # espaço entre mensagens agendadas (lembretes), para não sair em rajada
    while True:
        ok, st = sessao_pronta()
        if not ok: esperar_sessao(st); continue
        t = agora()
        with Estado() as e:
            aplicar_pedidos(e)
            r = checar_respostas(e)
            for l in e["leads"].values():
                if l["etapa"] == "revisar" and not l.get("avisado"):
                    log(f"REVISAR {l['primeiro_nome'] or l['nome']}: a IA responde no check-in; Luciano só é avisado se escalar")
                    l["avisado"] = True
            pend_revisar = [l for l in e["leads"].values() if l["etapa"] == "revisar"]
            for l in e["leads"].values():
                if l["etapa"] == "segunda_tentativa" and dias_desde(l["ultimo_envio"]) >= 3: l.update(etapa="fim", status="SEM RETORNO")
                if l["etapa"] == "encerramento": l.update(etapa="fim", status="encerrado sem resposta")
            for l in sorted(e["leads"].values(), key=lambda x: x["etapa"] != "apresentacao_agendada"):  # quem respondeu passa na frente dos lembretes
                if time.time() < proxima_msg: break
                p = proximo_passo(l, t)
                if not p: continue
                etapa, modelo = p
                if faltam_variaveis(modelo): l["status"] = "aguardando horário do plantão"; continue
                res = enviar(l, preencher(modelo, l))
                if res == "sessao": break
                if res == "ok": proxima_msg = time.time() + random.uniform(120, 300)
                if res == "ok": l["etapa"] = etapa; l["status"] = {"apresentacao": "apresentação enviada", "segunda_tentativa": "2ª tentativa enviada",
                                                                   "follow1": "lembrete dia 3", "follow2": "convite ligação/visita", "encerramento": "encerrado", "aguardando": "condição base enviada", "reativacao": "reativação enviada (30/12)"}[etapa]
                if res == "ok" and etapa == "reativacao": l["etapa"] = "follow2"  # segue a cadência normal (encerramento depois)
                elif res == "lead_escreveu": l.update(etapa="revisar", status="REVISAR: ler e responder")
                elif res in ("erro_historico", "falha") and not l.get("erro_avisado"): l["erro_avisado"] = True; log(f"NÃO ENVIADO {l['primeiro_nome'] or l['nome']} [{etapa}]: {res}")
            dia = t.strftime("%Y-%m-%d"); turno = "manha" if t.hour < 13 else "tarde"
            cont = e["contagem"].setdefault(dia, {"manha": 0, "tarde": 0})
            lim_dia = CFG.get("limites_por_dia", {}).get(dia, {})
            limite = lim_dia.get(turno, CFG["limite_manha"] if turno == "manha" else CFG["limite_tarde"])
            fila = [l for l in e["leads"].values() if l["etapa"] == "pendente" and na_janela(l, t) and time.time() >= l.get("tentar_depois", 0)]
            if CFG.get("aberturas_so_em") and dia not in CFG["aberturas_so_em"]: fila = []
            if dia in CFG.get("sem_aberturas_em", []): fila = []
            if CFG.get("aberturas_desligadas"): fila = []  # número em aquecimento: só conversa, sem abertura nova  # dia em que este motor só responde/segue
            if not pend_revisar and fila and cont[turno] < limite and time.time() >= proxima_abertura:
                l = fila[0]
                v = validar_numero(l)
                if v == "sem_whatsapp": l.update(etapa="fim", status="sem WhatsApp"); log(f"SEM WHATSAPP {l['nome']}")
                elif v == "ok":
                    h = historico(l)
                    if h:  # já existe conversa neste número: não manda automático
                        l.update(etapa="revisar", status="REVISAR: já havia conversa no número", ultima_resposta="(conversa anterior)")
                    else:
                        res = enviar(l, preencher(random.choice(ABERTURA if l["primeiro_nome"] else ABERTURA_SEM_NOME), l))
                        if res == "ok": l.update(etapa="abertura", status="abertura enviada"); cont[turno] += 1
                        elif res != "sessao":  # não trava a fila num lead com problema: tenta de novo daqui a 30 min
                            l["tentar_depois"] = time.time() + 1800; log(f"ABERTURA ADIADA {l['primeiro_nome'] or l['nome']}: {res}")
                    espera = random.uniform(90, 360) if (random.random() > 0.15 or t.strftime("%Y-%m-%d") in CFG.get("sem_pausa_longa_em", [])) else random.uniform(600, 900)
                    proxima_abertura = time.time() + espera
            if not e.get("relatorio_aberturas") and not any(l["etapa"] == "pendente" for l in e["leads"].values()):
                avisar(relatorio(e, "Relatório: abertura enviada para todos os leads do teste."))
                e["relatorio_aberturas"] = agora().isoformat(timespec="seconds")
            ativos = [l for l in e["leads"].values() if l["etapa"] != "fim"]
        if not ativos:
            with Estado() as e: avisar(relatorio(e, "Relatório final: todos os leads do teste foram encerrados."))
            sys.exit(0)
        time.sleep(90)  # OpenWA na VPS: 1000 chamadas/hora por IP para os 5 motores juntos

# ---------------------------------------------------------------- comandos da IA/equipe
# Se o motor estiver rodando (segura a trava do estado), o comando entra numa fila (PEDIDOS) e o próprio motor
# aplica na volta seguinte; assim a IA nunca espera o motor nem trava a ponte da VPS.
PEDIDOS = ESTADO + ".pedidos.jsonl"

def _responder(e, tel, texto, status=None):
    l = e["leads"][tel]
    primeiro = blocos(texto)[0]; limite = agora() - timedelta(minutes=30)
    if any(m.get("texto") == primeiro and datetime.fromisoformat(m["em"]) > limite for m in l.get("enviadas", [])):
        log(f"DUPLICADO ignorado: resposta manual igual já enviada a {l['primeiro_nome'] or l['nome']} há menos de 30 min"); return False
    c = enviar_direto(l, texto)
    if c not in (200, 201): log(f"FALHA resposta manual {l['primeiro_nome'] or l['nome']}: {c}"); return False
    if status: l["etapa"] = "fim"
    elif l["etapa"] == "humano": pass  # escalado continua com a equipe
    elif "R$" in texto: l["etapa"] = "aguardando"  # em negociação: sem lembrete genérico depois
    else: l["etapa"] = "apresentacao"
    if status or l["etapa"] != "humano": l["status"] = status or "em conversa (resposta manual)"
    return True

def _escalar(e, tel, motivo):
    """Lead que a IA não deve resolver: avisa o Luciano e tira o lead da fila de revisão."""
    l = e["leads"][tel]
    avisar(f"Precisa de você: {l['primeiro_nome'] or l['nome']} ({l['chat'].split('@')[0]}) pelo {CFG['sessao_nome']} escreveu: \"{(l.get('ultima_resposta') or '')[:200]}\". Motivo: {motivo}")
    l.update(etapa="humano", status=f"COM LUCIANO: {motivo}", escalado_em=agora().isoformat(timespec="seconds"))
    log(f"ESCALADO {l['primeiro_nome'] or l['nome']}: {motivo}")

def _retomar(e, tel, apresentar=None):
    """Depois da pausa da equipe, sem nada fechado e sem resposta do lead: volta ao fluxo normal.
    Com apresentar=min: lead só confirmou a identidade ou perguntou quem é; agenda a apresentação."""
    l = e["leads"][tel]
    if apresentar is not None:
        l.update(etapa="apresentacao_agendada", status="respondeu a abertura",
                 apresentar_em=(agora() + timedelta(minutes=apresentar)).isoformat(timespec="seconds"))
        log(f"APRESENTAÇÃO AGENDADA {l['primeiro_nome'] or l['nome']} em {apresentar} min"); return
    h = historico(l) or []
    l["visto_ts"] = max([l.get("visto_ts", 0)] + [m.get("timestamp", 0) for m in h if not m.get("fromMe")])
    l["etapa"] = l.get("etapa_antes") or "apresentacao"; l["status"] = "retomado após a equipe"
    if l["etapa"] == "reativar": l["etapa"] = "follow2"  # a equipe já mandou a reativação à mão: não repetir
    log(f"RETOMADO {l['primeiro_nome'] or l['nome']} na etapa {l['etapa']}")

def _encerrar(e, tel, status):
    """Atendimento finalizado (pela equipe ou pelo lead): o motor nunca mais manda para este lead."""
    l = e["leads"][tel]; l.update(etapa="fim", status=status)
    log(f"ENCERRADO {l['primeiro_nome'] or l['nome']}: {status}")

def _reativar_lote(e, *_):
    """Quem recebeu a mensagem do "faz sentido" e não respondeu depois dela (nem recebeu valores) entra na reativação."""
    n = 0
    for l in e["leads"].values():
        if l["etapa"] not in ("apresentacao", "follow1", "follow2"): continue
        env = l.get("enviadas", []); ap = [x for x in env if "faz sentido" in x["texto"].lower()]
        if not ap or any("R$" in x["texto"] for x in env): continue
        if l.get("visto_ts", 0) > datetime.fromisoformat(ap[0]["em"]).timestamp(): continue
        l["etapa_antes"] = l["etapa"]; l.update(etapa="reativar", status="reativação agendada (30/12)"); n += 1
    log(f"REATIVAÇÃO: {n} leads na fila")

ACOES = {"reativar_lote": _reativar_lote, "responder": _responder, "escalar": _escalar, "retomar": _retomar, "encerrar": _encerrar}

def comando(nome, *args):
    """Aplica já se o motor não estiver segurando o estado; senão deixa na fila para o motor aplicar."""
    f = open(ESTADO + ".lock", "w")
    try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.close()
        with open(PEDIDOS + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            open(PEDIDOS, "a").write(json.dumps({"cmd": nome, "args": list(args), "em": agora().isoformat(timespec="seconds")}, ensure_ascii=False) + "\n")
        print(f"na fila: o motor aplica {nome} em até 1 minuto"); return
    fcntl.flock(f, fcntl.LOCK_UN); f.close()
    if nome == "responder":
        ok, st = sessao_pronta()
        if not ok: sys.exit(f"sessão não pronta: {st}")
    with Estado() as e:
        r = ACOES[nome](e, *args)
    if r is False: sys.exit("falha no envio")

def aplicar_pedidos(e):
    """Dentro da trava do motor: aplica os comandos que a IA deixou na fila."""
    if not os.path.exists(PEDIDOS): return
    with open(PEDIDOS + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        linhas = open(PEDIDOS).read().splitlines(); os.remove(PEDIDOS)
    for ln in linhas:
        try:
            p = json.loads(ln); log(f"PEDIDO {p['cmd']} {(p['args'] or [''])[0]}"); ACOES[p["cmd"]](e, *p["args"])
        except Exception as ex: log(f"PEDIDO com erro {ln[:80]}: {ex!r}")

def responder(tel, texto, status=None): comando("responder", tel, texto, status)
def escalar(tel, motivo): comando("escalar", tel, motivo)
def retomar(tel, apresentar=None): comando("retomar", tel, apresentar)
def encerrar(tel, status): comando("encerrar", tel, status)

def resumo():
    with Estado() as e:
        from collections import Counter
        print(Counter(l["status"] for l in e["leads"].values()))
        for l in e["leads"].values():
            if l["etapa"] == "revisar": print("REVISAR", l["candidatos"][0], l["primeiro_nome"], "|", l.get("ultima_resposta"))

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "preparar": preparar(sys.argv[sys.argv.index("--perfil") + 1], int(sys.argv[sys.argv.index("--limite") + 1]))
    elif cmd == "rodar": rodar()
    elif cmd == "responder":
        st = sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else None
        responder(sys.argv[2], sys.argv[3], st)
    elif cmd == "resumo": resumo()
    elif cmd == "escalar": escalar(sys.argv[2], sys.argv[3])
    elif cmd == "retomar" and "--reativar-lote" in sys.argv: comando("reativar_lote")
    elif cmd == "retomar":
        ap = None
        if "--apresentar" in sys.argv:
            i = sys.argv.index("--apresentar"); ap = int(sys.argv[i + 1]) if len(sys.argv) > i + 1 and sys.argv[i + 1].isdigit() else 1
        retomar(sys.argv[2], ap)
    elif cmd == "encerrar": encerrar(sys.argv[2], sys.argv[3])
