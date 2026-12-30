#!/bin/bash
# Acorda a IA quando há lead em REVISAR nos motores da VPS (não roda motor nenhum aqui).
# Sai com "REVISAR pendente" ou "fim" (20h02 BRT ou 115 min).
FIM=$(( $(date +%s) + 115*60 ))
cd /home/user/lp.fortrock/disparos/scripts
while [ "$(TZ=America/Sao_Paulo date +%H%M)" -lt 2002 ] && [ "$(date +%s)" -lt "$FIM" ]; do
  n=$(python3 vps.py revisar 2>/dev/null | python3 -c "import json,sys;print(len(json.load(sys.stdin)['revisar']))" 2>/dev/null)
  if [ -n "$n" ] && [ "$n" -gt 0 ]; then echo "REVISAR pendente ($n)"; exit 0; fi
  sleep 120
done
echo fim
