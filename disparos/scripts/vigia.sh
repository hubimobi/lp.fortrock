#!/bin/bash
# Mantém os motores vivos até HHMM (BRT) ou por no máximo 115 min; religa quem cair.
# Sai antes se houver lead em REVISAR (para a IA responder).
# Uso: vigia.sh 2002 config1.json [config2.json ...]   (sem config = config.json padrão)
ATE=$1; shift
FIM=$(( $(date +%s) + 115*60 ))
M=/home/user/lp.fortrock/disparos/scripts/motor.py
CFGS=("$@"); [ ${#CFGS[@]} -eq 0 ] && CFGS=("")
while [ "$(TZ=America/Sao_Paulo date +%H%M)" -lt "$ATE" ] && [ "$(date +%s)" -lt "$FIM" ]; do
  for c in "${CFGS[@]}"; do
    if [ -z "$c" ]; then pat="motor.py rodar$"; args=(rodar); else pat="motor.py rodar --config $c"; args=(rodar --config "$c"); fi
    if ! pgrep -f "$pat" >/dev/null; then
      echo "$(TZ=America/Sao_Paulo date +%H:%M) religando ${c:-padrao}"
      (cd /tmp && setsid nohup python3 -I "$M" "${args[@]}" >> /home/user/lp.fortrock/disparos/logs/nohup.out 2>&1 < /dev/null &)
    fi
  done
  # lead esperando resposta: sai para acordar a IA, que responde e religa o vigia (os motores seguem rodando)
  if grep -l '"etapa": "revisar"' /home/user/lp.fortrock/disparos/estado*.json >/dev/null 2>&1; then echo "REVISAR pendente"; exit 0; fi
  sleep 120
done
echo fim
