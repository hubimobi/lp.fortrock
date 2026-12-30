#!/usr/bin/env python3
"""Relatório diário dos disparos Central Park, só com números (sem nome ou telefone de lead).

Uso: relatorio.py [AAAA-MM-DD] [--enviar] [--tetos]
  --enviar  manda pelo kathia02 para o aviso_chat e para os chats em relatorio_chats (config.local.json);
            só uma vez por dia (marca em logs/relatorio-enviado.txt).
  --tetos   mostra o teto de aberturas por número para hoje e os próximos dias.
"""
import json, os, re, sys, urllib.request
from datetime import date, datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUMEROS = [("kathia02", ["config.json", "dados/config-dom-kathia02.json"]),
           ("camilia01", ["dados/config-dom-camilia01.json"]),
           ("kathia01sim", ["dados/config-dom-kathia01sim.json"]),
           ("chirlei03", ["dados/config-chirlei03.json"])]
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
LEMBRETE = {"[abertura]", "[apresentacao]", "[follow1]", "[follow2]", "[reativar]"}  # etapa antes do envio agendado
AUTO = re.compile(r"mensagem autom|boas vindas|agradecemos|não estamos dispon|resposta autom", re.I)

def cfg(p):
    c = json.load(open(os.path.join(RAIZ, p)))
    loc = os.path.join(RAIZ, "config.local.json")
    if os.path.exists(loc):
        for k, v in json.load(open(loc)).items(): c.setdefault(k, v)
    return c

def contar(dia):
    pref = dia.strftime("%d/%m ")
    tot = {"aberturas": 0, "lembretes": 0, "respostas": 0, "agendamentos": 0}
    por = {}
    for nome, cfgs in NUMEROS:
        n = {"aberturas": 0, "lembretes": 0, "respostas": set(), "agendamentos": 0}
        for p in cfgs:
            log = os.path.join(RAIZ, "logs", cfg(p).get("log", "motor.log"))
            if not os.path.exists(log): continue
            for linha in open(log, encoding="utf-8", errors="replace"):
                if not linha.startswith(pref): continue
                m = re.match(r"\S+ \S+ ENVIADO (.+?) (\[\w+\]) ", linha)
                if m:
                    if m.group(2) == "[pendente]": n["aberturas"] += 1
                    elif m.group(2) in LEMBRETE: n["lembretes"] += 1
                    continue
                m = re.match(r"\S+ \S+ RESPOSTA (.+?) \[\w+\]: (.*)", linha)
                if m and not AUTO.search(m.group(2)): n["respostas"].add(p + m.group(1))
            est = os.path.join(RAIZ, cfg(p).get("estado", "estado.json"))
            if os.path.exists(est):
                for l in json.load(open(est))["leads"].values():
                    if (l.get("escalado_em") or "").startswith(dia.isoformat()) and re.search(r"LIGAÇÃO|VISITA", l.get("status", ""), re.I):
                        n["agendamentos"] += 1
        n["respostas"] = len(n["respostas"])
        por[nome] = n
        for k in tot: tot[k] += n[k]
    return tot, por

def texto(dia):
    tot, por = contar(dia)
    disp = tot["aberturas"] + tot["lembretes"]
    linhas = [f"Disparos Central Park – {DIAS[dia.weekday()]}, {dia.strftime('%d/%m')}",
              f"Disparos: {disp} ({tot['aberturas']} aberturas e {tot['lembretes']} lembretes)",
              f"Respostas: {tot['respostas']}",
              f"Agendamentos: {tot['agendamentos']} (ligação ou visita marcada)",
              "Por número: " + " · ".join(f"{k} {v['aberturas'] + v['lembretes']}" for k, v in por.items())]
    return "\n".join(linhas), por

def teto(c, d):
    ds = d.strftime("%Y-%m-%d")
    if c.get("aberturas_desligadas") or ds in c.get("sem_aberturas_em", []): return (0, 0)
    if ds in c.get("feriados", ["2026-12-25", "2027-01-01"]): return (0, 0)
    if c.get("aberturas_so_em") and ds not in c["aberturas_so_em"]: return (0, 0)
    if d.weekday() == 6 and ds not in c.get("domingos_liberados", []): return (0, 0)
    l = c.get("limites_por_dia", {}).get(ds, {})
    return (l.get("manha", c["limite_manha"]), l.get("tarde", c["limite_tarde"]))

def enviar(msg):
    c = cfg("config.json")
    marca = os.path.join(RAIZ, "logs", "relatorio-enviado.txt")
    hoje = date.today().isoformat()
    if os.path.exists(marca) and open(marca).read().strip() == hoje: sys.exit("relatório de hoje já enviado")
    api = "https://openwa.reino.cloud/api/sessions/" + c["sessao_id"]
    for chat in [c["aviso_chat"]] + c.get("relatorio_chats", []):
        r = urllib.request.Request(api + "/messages/send-text", data=json.dumps({"chatId": chat, "text": msg}).encode(),
                                   method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=60) as x: print("enviado", x.status)
    open(marca, "w").write(hoje)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dia = date.fromisoformat(args[0]) if args else date.today()
    msg, por = texto(dia)
    print(msg)
    if "--tetos" in sys.argv:
        print("\nDetalhe e tetos de abertura (manhã/tarde):")
        for nome, cfgs in NUMEROS:
            v = por[nome]
            tetos = []
            for i in range(4):
                d = dia + timedelta(days=i)
                m = sum(teto(cfg(p), d)[0] for p in cfgs); t = sum(teto(cfg(p), d)[1] for p in cfgs)
                tetos.append(f"{d.strftime('%d/%m')} {m}/{t}")
            print(f"{nome}: {v['aberturas']} aberturas, {v['lembretes']} lembretes | teto " + ", ".join(tetos))
    if "--enviar" in sys.argv: enviar(msg)
