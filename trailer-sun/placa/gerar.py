"""Gera a placa A4 (paisagem) de vende-se. Uso: python3 gerar.py (requer segno) e depois imprima placa.html em PDF."""
import segno, pathlib
d = pathlib.Path(__file__).parent
qr = segno.make('https://wa.me/5547984826726?text=Oi%20Luciano%2C%20vi%20a%20placa%20no%20mini%20trailer.', error='m').svg_inline(border=0, dark='#111')
qr = qr.replace('<svg ', '<svg style="width:100%;height:auto;display:block" ', 1)
import re
w, h = re.search(r'width="(\d+)" height="(\d+)"', qr).groups()
if 'viewBox' not in qr: qr = qr.replace(f'width="{w}" height="{h}"', f'viewBox="0 0 {w} {h}"')
(d / 'placa.html').write_text(f'''<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>Placa de vende-se</title><style>
@font-face{{font-family:Lexend;font-weight:600;src:url(lexend-600.ttf)}}@font-face{{font-family:Lexend;font-weight:800;src:url(lexend-800.ttf)}}
@page{{size:297mm 210mm;margin:0}}*{{box-sizing:border-box;margin:0}}
body{{width:297mm;height:210mm;padding:8mm;font-family:Lexend,"Arial Black",Arial,sans-serif;color:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.p{{height:194mm;border:2.5mm solid #111;border-radius:5mm;overflow:hidden;display:flex;flex-direction:column}}
.t{{background:#ffc53d;height:66mm;display:grid;place-items:center;font-size:51mm;font-weight:800;line-height:1;letter-spacing:-.02em;border-bottom:2.5mm solid #111;white-space:nowrap}}
.m{{flex:1;display:grid;grid-template-columns:1fr 54mm;gap:8mm;align-items:center;padding:0 9mm}}
.m p{{font-size:9mm;font-weight:600;line-height:1.2}}.m b{{display:block;font-size:29mm;font-weight:800;line-height:1.1;letter-spacing:-.03em;white-space:nowrap}}
.q{{text-align:center;font-size:4.6mm;font-weight:600;line-height:1.25}}.q div{{width:44mm;margin:0 auto 2mm}}
.f{{background:#111;color:#fff;height:58mm;display:grid;place-content:center;text-align:center}}
.f span{{font-size:8.5mm;font-weight:600;line-height:1.15}}.f b{{font-size:31.5mm;font-weight:800;line-height:1;letter-spacing:-.03em;white-space:nowrap}}
</style><div class="p"><div class="t">VENDE-SE</div><div class="m"><div><p>Mini trailer Sun 2022</p><b>R$ 65.000</b></div><div class="q"><div>{qr}</div>Aponte a câmera e chame no WhatsApp</div></div><div class="f"><span>Falar com Luciano</span><b>47 98482-6726</b></div></div></html>''')
