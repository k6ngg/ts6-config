import base64
import hashlib
import hmac
import json
import os
import time
import boto3
from botocore.exceptions import ClientError

ec2 = boto3.client("ec2")

INSTANCE_ID = os.environ["INSTANCE_ID"]
WAKE_PIN_HASH = os.environ["WAKE_PIN_HASH"]
DUCKDNS_FQDN = os.environ.get("DUCKDNS_FQDN", "").strip()
PROJECT_NAME = os.environ.get("PROJECT_NAME", "ts6-ondemand")

SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
}


def _verify_pin(pin: str) -> bool:
    if not pin:
        return False
    digest = hashlib.sha256(f"{PROJECT_NAME}:{pin.strip()}".encode("utf-8")).hexdigest()
    return hmac.compare_digest(digest, WAKE_PIN_HASH)


def _json_response(status_code: int, payload: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            **SECURITY_HEADERS,
        },
        "body": json.dumps(payload),
    }


def _html_response(html: str) -> dict:
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "text/html; charset=utf-8",
            **SECURITY_HEADERS,
        },
        "body": html,
    }


def _get_instance_status(include_address: bool) -> dict:
    resp = ec2.describe_instances(InstanceIds=[INSTANCE_ID])
    reservations = resp.get("Reservations", [])
    if not reservations or not reservations[0].get("Instances"):
        return {"state": "unknown", "authorized": include_address}

    inst = reservations[0]["Instances"][0]
    state = inst.get("State", {}).get("Name", "unknown")
    result = {
        "state": state,
        "authorized": include_address,
    }
    if include_address:
        public_ip = inst.get("PublicIpAddress", "") or ""
        result["public_ip"] = public_ip
        result["duckdns"] = DUCKDNS_FQDN
        result["address"] = DUCKDNS_FQDN if DUCKDNS_FQDN else public_ip
        result["instance_type"] = inst.get("InstanceType", "")
    return result


def _parse_body(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8", errors="replace")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {}


HTML_PAGE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TeamSpeak 6 — Painel Sob Demanda</title>
  <style>
    :root {
      --bg: #0f172a; --card: #1e293b; --border: #334155;
      --text: #f8fafc; --muted: #94a3b8; --accent: #3b82f6;
      --accent-hover: #2563eb; --ok: #22c55e; --warn: #f59e0b; --off: #ef4444;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0; min-height: 100vh; display: grid; place-items: center;
      background: radial-gradient(circle at top, #1e293b, var(--bg));
      color: var(--text); padding: 16px;
    }
    .card {
      width: 100%; max-width: 440px; background: var(--card);
      border: 1px solid var(--border); border-radius: 16px;
      padding: 28px; box-shadow: 0 20px 50px rgba(0,0,0,0.4);
    }
    h1 { margin: 0 0 6px; font-size: 1.35rem; }
    .sub { margin: 0 0 22px; color: var(--muted); font-size: 0.9rem; }
    .status-box {
      display: flex; align-items: center; justify-content: space-between;
      background: #0f172a; border: 1px solid var(--border);
      border-radius: 12px; padding: 14px 16px; margin-bottom: 16px;
    }
    .badge { display: inline-flex; align-items: center; gap: 8px; font-weight: 600; font-size: 0.95rem; }
    .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--muted); }
    .dot.running { background: var(--ok); box-shadow: 0 0 10px var(--ok); }
    .dot.pending, .dot.stopping { background: var(--warn); box-shadow: 0 0 10px var(--warn); }
    .dot.stopped { background: var(--off); }
    .addr-box {
      background: #0f172a; border: 1px solid var(--border);
      border-radius: 12px; padding: 12px 16px; margin-bottom: 18px;
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
    }
    .addr-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
    .addr-val { font-family: ui-monospace, monospace; font-size: 0.95rem; word-break: break-all; margin-top: 2px; }
    .copy-btn {
      background: #334155; color: var(--text); border: none; border-radius: 8px;
      padding: 8px 12px; cursor: pointer; font-size: 0.8rem; font-weight: 600; flex-shrink: 0;
    }
    .copy-btn:hover { background: #475569; }
    input {
      width: 100%; padding: 12px 14px; border-radius: 10px;
      border: 1px solid var(--border); background: #0f172a; color: var(--text);
      font-size: 1rem; margin-bottom: 12px;
    }
    button.primary {
      width: 100%; padding: 13px; border-radius: 10px; border: none;
      background: var(--accent); color: white; font-size: 1rem; font-weight: 600;
      cursor: pointer; transition: background .15s;
    }
    button.primary:hover:not(:disabled) { background: var(--accent-hover); }
    button.primary:disabled { opacity: 0.55; cursor: not-allowed; }
    a.connect-now {
      display: none; width: 100%; padding: 13px; border-radius: 10px;
      background: #16a34a; color: white; font-size: 1rem; font-weight: 600;
      text-align: center; text-decoration: none; margin-bottom: 12px;
      transition: background .15s;
    }
    a.connect-now:hover { background: #15803d; }
    .msg { margin-top: 14px; font-size: 0.88rem; min-height: 20px; color: var(--muted); text-align: center; }
    .msg.err { color: #fca5a5; }
    .msg.ok { color: #86efac; }
    .footer { margin-top: 18px; font-size: 0.78rem; color: var(--muted); text-align: center; }
  </style>
</head>
<body>
  <div class="card">
    <h1>TeamSpeak 6 — AWS São Paulo</h1>
    <p class="sub">Servidor sob demanda com desligamento automático quando vazio.</p>

    <div class="status-box">
      <div class="badge">
        <span id="dot" class="dot"></span>
        <span id="stateText">Consultando status...</span>
      </div>
      <span id="itype" style="font-size:0.8rem;color:var(--muted);"></span>
    </div>

    <div class="addr-box">
      <div>
        <div class="addr-label">Endereço TeamSpeak 6</div>
        <div id="addrVal" class="addr-val">Digite o PIN para revelar</div>
      </div>
      <button id="copyBtn" class="copy-btn" onclick="copyAddr()" disabled>Copiar</button>
    </div>

    <a id="connectNowBtn" class="connect-now" href="#">Entrar Agora no TeamSpeak (IP Direto)</a>

    <form id="wakeForm" onsubmit="wakeServer(event)">
      <input id="pin" type="password" placeholder="Digite o PIN de acesso" autocomplete="current-password" required />
      <button id="wakeBtn" class="primary" type="submit">Ligar / Destravar Painel</button>
    </form>

    <div id="msg" class="msg"></div>
    <div class="footer">O servidor desliga sozinho após 30 min vazio para economizar créditos AWS.</div>
  </div>

  <script>
    const stateLabels = {
      running: "Online — Pronto para conectar",
      pending: "Iniciando servidor (~30s)...",
      stopping: "Desligando servidor...",
      stopped: "Offline (Economizando créditos)",
      unknown: "Status indisponível"
    };

    let currentAddr = "";

    async function refreshStatus() {
      try {
        const savedPin = sessionStorage.getItem("ts6_pin") || "";
        const headers = savedPin ? { "X-Wake-Pin": savedPin } : {};
        const res = await fetch("?action=status", { cache: "no-store", headers });
        const data = await res.json();
        const st = data.state || "unknown";
        document.getElementById("dot").className = "dot " + st;
        document.getElementById("stateText").textContent = stateLabels[st] || st;
        document.getElementById("itype").textContent = data.instance_type || "";

        const copyBtn = document.getElementById("copyBtn");
        const connectNowBtn = document.getElementById("connectNowBtn");
        if (data.authorized) {
          const baseAddr = data.address || data.public_ip || "";
          currentAddr = baseAddr ? (baseAddr + ":9987") : "";
          const ipHint = (data.duckdns && data.public_ip) ? ` (${data.public_ip})` : "";
          document.getElementById("addrVal").textContent = currentAddr ? (currentAddr + ipHint) : "Aguardando ligar...";
          copyBtn.disabled = !currentAddr;
          if (st === "running" && data.public_ip) {
            connectNowBtn.href = `ts3server://${data.public_ip}?port=9987`;
            connectNowBtn.style.display = "block";
          } else {
            connectNowBtn.style.display = "none";
          }
        } else {
          currentAddr = "";
          document.getElementById("addrVal").textContent = "Digite o PIN para revelar";
          copyBtn.disabled = true;
          connectNowBtn.style.display = "none";
        }

        const btn = document.getElementById("wakeBtn");
        if (st === "running" && data.authorized) {
          btn.disabled = true;
          btn.textContent = "Servidor já está Online";
        } else if (st === "pending") {
          btn.disabled = true;
          btn.textContent = "Iniciando...";
        } else {
          btn.disabled = false;
          btn.textContent = st === "running" ? "Destravar Endereço" : "Ligar Servidor TS6";
        }
      } catch (e) {
        document.getElementById("stateText").textContent = "Erro ao consultar status";
      }
    }

    async function wakeServer(ev) {
      ev.preventDefault();
      const pin = document.getElementById("pin").value;
      const msg = document.getElementById("msg");
      const btn = document.getElementById("wakeBtn");
      btn.disabled = true;
      msg.className = "msg";
      msg.textContent = "Validando PIN...";

      try {
        const res = await fetch("/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pin })
        });
        const data = await res.json();
        if (res.ok) {
          sessionStorage.setItem("ts6_pin", pin);
          msg.className = "msg ok";
          msg.textContent = data.message || "Pronto!";
          refreshStatus();
        } else {
          sessionStorage.removeItem("ts6_pin");
          msg.className = "msg err";
          msg.textContent = data.error || "PIN incorreto.";
          btn.disabled = false;
        }
      } catch (e) {
        msg.className = "msg err";
        msg.textContent = "Erro de rede ao contactar a Lambda.";
        btn.disabled = false;
      }
    }

    function copyAddr() {
      if (!currentAddr) return;
      navigator.clipboard.writeText(currentAddr);
      const msg = document.getElementById("msg");
      msg.className = "msg ok";
      msg.textContent = "Endereço copiado: " + currentAddr;
    }

    refreshStatus();
    setInterval(refreshStatus, 4000);
  </script>
</body>
</html>
"""


def handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method = http.get("method", "GET").upper()
    query = event.get("queryStringParameters") or {}
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}

    if method == "GET":
        if query.get("action") == "status":
            is_auth = _verify_pin(headers.get("x-wake-pin", ""))
            try:
                return _json_response(200, _get_instance_status(include_address=is_auth))
            except ClientError as exc:
                return _json_response(500, {"error": str(exc)})
        return _html_response(HTML_PAGE)

    if method == "POST":
        body = _parse_body(event)
        provided_pin = str(body.get("pin", "")).strip()
        if not _verify_pin(provided_pin):
            time.sleep(1.2)
            return _json_response(403, {"error": "PIN incorreto."})

        try:
            status = _get_instance_status(include_address=True)
            if status["state"] in ("running", "pending"):
                return _json_response(
                    200,
                    {
                        "message": "Painel destravado! O servidor já está ligado.",
                        **status,
                    },
                )
            if status["state"] == "stopping":
                return _json_response(
                    409,
                    {"error": "O servidor está finalizando o desligamento. Tente novamente em 15 segundos."},
                )

            ec2.start_instances(InstanceIds=[INSTANCE_ID])
            return _json_response(
                200,
                {
                    "message": f"Servidor {PROJECT_NAME} iniciando! Aguarde ~30 segundos para conectar.",
                    "state": "pending",
                    "authorized": True,
                },
            )
        except ClientError as exc:
            return _json_response(500, {"error": f"Erro AWS: {exc.response['Error']['Message']}"})

    return _json_response(405, {"error": "Método não permitido."})
