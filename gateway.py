"""Render: unico que fala com o Supabase. A IA so chama aqui (ia > render > supabase)."""
import os, hmac, requests
from flask import Flask, request, jsonify

app = Flask(__name__)
URL = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/"
KEY = os.environ["SUPABASE_SERVICE_KEY"]
TOKEN = os.environ["IA_TOKEN"]
TABELAS = {"ia_mensagens", "ia_status", "ia_conhecimento"}  # lista branca
H = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}


@app.before_request
def auth():
    if request.path != "/" and not hmac.compare_digest(request.headers.get("X-Token", ""), TOKEN):
        return jsonify(erro="token invalido"), 401


@app.get("/")
def vivo():
    return "ok"


@app.post("/executar")
def executar():
    b = request.get_json(force=True)
    op, tab = b.get("op"), b.get("tabela")
    if tab not in TABELAS:
        return jsonify(erro="tabela nao permitida"), 400
    f = b.get("filtro", {})  # ex: {"respondido": "eq.false"}
    if op == "listar":
        r = requests.get(URL + tab, headers=H, params={**f, "order": "id.asc", "limit": 20}, timeout=15)
    elif op == "inserir":
        r = requests.post(URL + tab, headers={**H, "Prefer": "return=representation"}, json=b["dados"], timeout=15)
    elif op == "atualizar":  # sem filtro nao atualiza (evita mexer em tudo)
        if not f:
            return jsonify(erro="filtro obrigatorio"), 400
        r = requests.patch(URL + tab, headers=H, params=f, json=b["dados"], timeout=15)
    elif op == "upsert":
        r = requests.post(URL + tab, headers={**H, "Prefer": "resolution=merge-duplicates"}, json=b["dados"], timeout=15)
    else:  # nao existe delete de proposito
        return jsonify(erro="operacao invalida"), 400
    return (r.text or "[]"), r.status_code, {"Content-Type": "application/json"}
