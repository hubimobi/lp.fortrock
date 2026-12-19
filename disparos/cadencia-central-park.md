# Reativação Central Park Itajaí — leads de mar–nov/2025

Textos e regras em vigor estão em `scripts/motor.py` (fonte única). Resumo:

- Remetente: chirlei03 ("Lot. Central Park Itajaí"), corretora Chirlei.
- Abertura: "Oi, tudo bom? Falo com {nome}?" (3 variações). Nada mais até o lead responder.
- Resposta curta de confirmação/cumprimento ("sim", "sou eu", "quem é?", "bom dia"): apresentação do perfil 5, 10 ou 15 min depois (alternando).
- Qualquer outra resposta: REVISAR, lida e respondida à mão com base na conversa. Pedido de parar: uma frase e NÃO CONTATAR.
- Sem resposta à abertura: uma 2ª tentativa no dia 3 ("{nome}, conseguiu ver minha mensagem?"); sem resposta até o dia 6: SEM RETORNO.
- Respondeu a abertura e não respondeu a apresentação: lembrete no dia 3, convite para ligação/visita no dia 7, encerramento no dia 12.
- Ordem: INVESTIR, depois MORAR, AMBOS e SEM PERFIL.
- Envio só seg–sáb, 9h–20h, no horário preferido do lead (manhã 9–12, tarde 13–18, noite 18–20). Novas aberturas só sem ninguém aguardando resposta.
- Limite de aberturas por dia em `config.json` (primeira semana: 12 manhã + 8 tarde).
- Já comprou: pergunta se foi no Central Park ou em outro; "cliente Central Park" ou "comprou outro".

Ajustes feitos no prompt original:
- "condomínio" virou "loteamento" (os dados falam em loteamento).
- MORAR dia 3 não oferece vídeo (não há vídeo aprovado); oferece ligação ou visita.
- AMBOS e SEM PERFIL usam lembrete neutro no dia 3.
- Modelos da Meta e janela de 24h não se aplicam: o Hub7WA não usa a API oficial.
