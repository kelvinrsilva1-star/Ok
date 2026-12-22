#!/usr/bin/env python3
# server.py - Render / Python, sem dependencias
# Start Command no Render: python server.py
# Porta: usa a variavel PORT do Render (padrao 8000 local)
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from datetime import datetime

PORT = int(os.environ.get("PORT", 8000))
LOG = "acessos.json"

def carregar():
    if os.path.exists(LOG):
        try:
            with open(LOG, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def salvar(dados):
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>⚠ VOCÊ FOI HACKED ⚠</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{background:#000;color:#0f0;font-family:monospace,Arial,sans-serif;text-align:center;padding:20px;min-height:100vh;display:flex;flex-direction:column;justify-content:center;align-items:center}
h1{font-size:clamp(28px,7vw,44px);letter-spacing:2px;text-shadow:0 0 15px #0f0;animation:blink 1s infinite}
@keyframes blink{50%{opacity:.45}}
.box{border:2px solid #0f0;padding:18px;margin:22px auto;max-width:440px;width:100%;background:#021002;border-radius:12px;text-align:left}
.box p{font-size:15px;margin:12px 0}.big{font-size:18px;font-weight:bold;color:#fff;word-break:break-all}
button{background:#0f0;color:#000;border:0;padding:14px 20px;font-size:17px;font-weight:bold;border-radius:8px;cursor:pointer;width:100%;margin-top:8px}
button.sec{background:#111;color:#0f0;border:1px solid #0f0}
</style></head><body>
<h1>⚠ VOCÊ FOI HACKED ⚠</h1>
<p style="color:#fff;margin-top:10px">SEU IP E SUA LOCALIZAÇÃO FORAM ENVIADOS</p>
<div class="box">
<p>IP:<br><span class="big" id="ip">Carregando...</span></p>
<p>Localização (pela rede):<br><span class="big" id="loc">Carregando...</span></p>
<p>País:<br><span class="big" id="pais">...</span></p>
<p>Provedor:<br><span class="big" id="isp">...</span></p>
<p>GPS exato:<br><span class="big" id="gps">Toque abaixo e permita</span></p>
<button onclick="pedirGPS()">📍 ENVIAR MINHA LOCALIZAÇÃO EXATA</button>
<button class="sec" onclick="location.reload()">↻ ATUALIZAR</button>
</div>
<script>
async function enviar(dados){
  try{ await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(dados)}); }catch(e){}
}
async function carregar(){
  let dados={hora:new Date().toISOString(),userAgent:navigator.userAgent};
  try{ const j=await (await fetch('https://api.ipify.org?format=json')).json(); dados.ip=j.ip; document.getElementById('ip').textContent=j.ip; }catch(e){}
  try{
    const j=await (await fetch('https://ipinfo.io/json')).json();
    dados.ip=dados.ip||j.ip; dados.cidade=j.city; dados.regiao=j.region; dados.pais=j.country; dados.isp=j.org; dados.loc=j.loc;
    if(j.ip) document.getElementById('ip').textContent=j.ip;
    document.getElementById('loc').textContent=[j.city,j.region].filter(Boolean).join(', ')||'Não identificado';
    document.getElementById('pais').textContent=j.country||'Não identificado';
    document.getElementById('isp').textContent=j.org||'Não identificado';
  }catch(e){}
  enviar(dados);
}
function pedirGPS(){
  const el=document.getElementById('gps');
  if(!navigator.geolocation){el.textContent='Sem GPS';return;}
  el.textContent='Buscando...';
  navigator.geolocation.getCurrentPosition(pos=>{
    const lat=pos.coords.latitude, lon=pos.coords.longitude;
    el.innerHTML=lat.toFixed(5)+', '+lon.toFixed(5)+'<br><a style="color:#0ff" href="https://www.google.com/maps?q='+lat+','+lon+'">Ver no Google Maps</a>';
    enviar({hora:new Date().toISOString(),gps_lat:lat,gps_lon:lon});
  },()=>{el.textContent='Permissão negada. O IP e a cidade já foram enviados.';},{enableHighAccuracy:true,timeout:10000});
}
carregar();
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        p = urlparse(self.path).path
        if p in ("/", "/index.html"):
            self._send(200, PAGINA)
        elif p == "/admin":
            dados = carregar()
            linhas = "".join(f"<li><pre>{json.dumps(d, ensure_ascii=False, indent=2)}</pre></li>" for d in reversed(dados)) or "<li>Nenhum acesso ainda.</li>"
            self._send(200, f"<h1>Acessos ({len(dados)})</h1><ul>{linhas}</ul>")
        elif p == "/api":
            self._send(200, json.dumps(carregar(), ensure_ascii=False, indent=2), "application/json")
        elif p in ("/health", "/healthz"):
            self._send(200, "ok", "text/plain")
        else:
            self._send(404, "nao encontrado")

    def do_POST(self):
        if urlparse(self.path).path != "/api":
            self._send(404, "nao encontrado"); return
        n = int(self.headers.get("Content-Length", 0))
        try:
            dados = json.loads(self.rfile.read(n).decode())
        except Exception:
            dados = {}
        dados["ip_servidor"] = self.headers.get("X-Forwarded-For", "").split(",")[0].strip() or self.client_address[0]
        dados["recebido_em"] = datetime.now().isoformat(timespec="seconds")
        lista = carregar(); lista.append(dados); salvar(lista)
        print("NOVO ACESSO:", json.dumps(dados, ensure_ascii=False), flush=True)
        self._send(200, json.dumps({"ok": True, "total": len(lista)}), "application/json")

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    print(f"Rodando em http://0.0.0.0:{PORT}/  -  lista em http://0.0.0.0:{PORT}/admin", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
