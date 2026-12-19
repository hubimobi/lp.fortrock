"""Fase 1: limpa a base do Central Park e gera base_limpa.json (sem enviar nada)."""
import csv, json, re, sys, unicodedata
SRC, OUT = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(SRC, encoding="utf-8-sig"), delimiter=";"))
import os
INTERNOS_EMAIL = ("gruporgubert", "realinvest") + tuple(x.strip() for x in open(os.path.join(os.path.dirname(SRC), "internos.txt")).read().split() if x.strip()) if os.path.exists(os.path.join(os.path.dirname(SRC), "internos.txt")) else ("gruporgubert", "realinvest")
NOMES_RUINS = {"cliente","teste","test","empresa","imobiliaria","imobiliária","corretor","lead","nao","não","sem","x","a","oi","ola","olá"}

def cands(raw):
    d = re.sub(r"\D", "", raw or "")
    if not d: return []
    if not d.startswith("55"):
        if len(d) in (10, 11): d = "55" + d
        else: return []
    if len(d) == 13 and d[4] == "9": return [d[:4] + d[5:], d]   # sem o 9 primeiro
    if len(d) == 12: return [d, d[:4] + "9" + d[4:]]
    return []

def primeiro_nome(n):
    p = (n or "").strip().split()
    if not p: return ""
    f = p[0]
    if not re.fullmatch(r"[A-Za-zÀ-ÿ]{2,}", f) or f.lower() in NOMES_RUINS: return ""
    return f.capitalize()

out, fora, vistos = [], {}, set()
def excluir(motivo, r): fora.setdefault(motivo, []).append(r["Nome"])
for r in rows:
    origem, tags, email = r["Origem"].lower(), r["Etiquetas"].lower(), r["E-mail"].lower()
    if "now residence" in origem: excluir("outro produto (NOW Residence)", r); continue
    if any(x in email for x in INTERNOS_EMAIL): excluir("contato interno", r); continue
    if "corretor" in tags: excluir("corretor de imóveis", r); continue
    if "cobrança" in tags or "cobranca" in tags: excluir("já é cliente (cobrança de parcela)", r); continue
    c = cands(r["Telefone"]) or cands(r["Qual é o seu WhatsApp?"])
    alt = cands(r["Qual é o seu WhatsApp?"]) if cands(r["Telefone"]) else []
    if not c: excluir("sem telefone válido / estrangeiro", r); continue
    chave = c[0]
    if chave in vistos: excluir("duplicado", r); continue
    vistos.add(chave)
    interesse = (r["Você procura um imóvel para morar ou investir?"] or re.sub(r'[\["\]]', "", r["Tipo de imóvel"])).upper()
    out.append({
        "nome": r["Nome"].strip().title(), "primeiro_nome": primeiro_nome(r["Nome"]),
        "candidatos": c, "alternativos": [x for x in alt if x not in c],
        "email": r["E-mail"], "cidade": r["Cidade"], "criado_em": r["Criado em"],
        "interesse": interesse if interesse in ("MORAR", "INVESTIR", "AMBOS") else "",
        "horario": r["Qual o melhor horário para contato"], "origem": r["Origem"], "etiquetas": r["Etiquetas"],
        "revisar": "sobrenome Gubert" if "gubert" in r["Nome"].lower() else "",
    })
out.sort(key=lambda x: x["criado_em"], reverse=True)
json.dump({"leads": out, "fora": fora}, open(OUT, "w"), ensure_ascii=False, indent=1)
print("total", len(rows), "| base limpa", len(out))
for k, v in fora.items(): print(f"  fora - {k}: {len(v)}")
print("sem nome valido:", sum(1 for x in out if not x["primeiro_nome"]))
print("revisar:", [x["nome"] for x in out if x["revisar"]])
