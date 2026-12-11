"""Ahiga Go Life: IA bilingue (PT/EN) que pesquisa na internet e se auto evolui.
ahigagolife > gateway (Render) > Supabase. Env: GATEWAY_URL, IA_TOKEN, ANTHROPIC_API_KEY."""
import os, re, time, html, io, base64, shlex, socket, subprocess, requests

GATEWAY = os.environ["GATEWAY_URL"].rstrip("/")
H = {"X-Token": os.environ["IA_TOKEN"]}
CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY")
INTERVALO = float(os.getenv("IA_INTERVALO", "3"))
EVOLUIR_A_CADA = float(os.getenv("IA_EVOLUIR_MIN", "10")) * 60
BASE = ("Voce e Ahiga Go Life / You are Ahiga Go Life. Fluent in Portuguese and English: always answer "
        "in the user's language. Use the web results given; say when unsure instead of inventing.")


def chamar(op, tabela, filtro=None, dados=None):
    r = requests.post(f"{GATEWAY}/executar", headers=H, timeout=30,
                      json={"op": op, "tabela": tabela, "filtro": filtro or {}, "dados": dados})
    r.raise_for_status()
    return r.json()


def idioma(t):  # shortcut: heuristica simples PT vs EN, trocar por deteccao real se errar muito
    pt = len(re.findall(r"\b(que|não|nao|como|para|uma|você|voce|é|o|a|de|por)\b", t.lower()))
    en = len(re.findall(r"\b(the|what|how|is|are|you|and|to|of|why)\b", t.lower()))
    return "pt" if pt >= en else "en"


def pesquisar(q):
    """Wikipedia (no idioma da pergunta) + DuckDuckGo. Falha em uma fonte nao derruba a outra."""
    out = []
    try:
        w = requests.get(f"https://{idioma(q)}.wikipedia.org/w/api.php", timeout=10, params={
            "action": "query", "format": "json", "generator": "search", "gsrsearch": q, "gsrlimit": 2,
            "prop": "extracts", "exintro": 1, "explaintext": 1}, headers={"User-Agent": "AhigaGoLife/1.0"}).json()
        out += [p["extract"][:600] for p in w.get("query", {}).get("pages", {}).values() if p.get("extract")]
    except Exception as e:
        print("wiki:", e, flush=True)
    try:
        d = requests.post("https://html.duckduckgo.com/html/", data={"q": q}, timeout=10,
                          headers={"User-Agent": "Mozilla/5.0"}).text
        out += [html.unescape(re.sub("<.*?>", "", s)) for s in re.findall(r'result__snippet[^>]*>(.*?)</a>', d, re.S)[:4]]
    except Exception as e:
        print("ddg:", e, flush=True)
    return "\n".join(out)


def licoes():
    return "\n".join("- " + x["licao"] for x in chamar("listar", "ia_conhecimento")[-20:])


def claude(system, texto, img=None):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
                      headers={"x-api-key": CLAUDE_KEY, "anthropic-version": "2023-06-01"},
                      json={"model": "claude-haiku-5-5", "max_tokens": 1000, "system": system,
                            "messages": [{"role": "user", "content": texto if not img else [
                          {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": img}},
                          {"type": "text", "text": texto}]}]})
    r.raise_for_status()
    return r.json()["content"][0]["text"]


# Por padrao qualquer comando (sem shell). Restringir: IA_CMDS=ls,pwd,date  (quem tem o IA_TOKEN manda executar).
PERMITIDOS = set(os.getenv("IA_CMDS", "*").split(","))


def ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # UDP: nao envia pacote, so descobre a interface
        local = s.getsockname()[0]
    finally:
        s.close()
    try:
        pub = requests.get("https://api.ipify.org", timeout=8).text
    except Exception:
        pub = "?"
    return f"IP local: {local} | IP público / public IP: {pub}"


def tela(pergunta):
    try:
        from PIL import ImageGrab  # pip install pillow; precisa de ambiente grafico
        buf = io.BytesIO()
        ImageGrab.grab().save(buf, "PNG")
    except Exception as e:
        return f"Sem acesso à tela / no screen access: {e}"
    if not CLAUDE_KEY:
        return "Captura feita, mas sem ANTHROPIC_API_KEY não consigo descrevê-la."
    return claude(BASE, pergunta or "Describe what is on this screen / Descreva a tela.", base64.b64encode(buf.getvalue()).decode())


def cmd(linha):
    try:
        a = shlex.split(linha)
    except ValueError as e:
        return f"Comando inválido: {e}"
    if not a or ("*" not in PERMITIDOS and a[0] not in PERMITIDOS):
        return f"Não permitido / not allowed. Permitidos: {', '.join(sorted(PERMITIDOS))}"
    try:
        r = subprocess.run(a, capture_output=True, text=True, timeout=15)
    except Exception as e:
        return f"Erro: {e}"
    return (r.stdout + r.stderr)[:1500] or "(sem saída)"


def comando(t):
    t = t.strip()
    if t == "/ip":
        return ip()
    if t.startswith("/tela"):
        return tela(t[5:].strip())
    if t.startswith("/cmd "):
        return cmd(t[5:])


def responder(texto):
    if (r := comando(texto)) is not None:
        return r
    web = pesquisar(texto)
    if not CLAUDE_KEY:  # sem cerebro: devolve so o que achou na internet
        return web or ("Não encontrei nada. / Found nothing.")
    return claude(f"{BASE}\nLessons learned:\n{licoes()}\n\nWeb results:\n{web}", texto)


def evoluir():
    """Auto evolucao: relê conversas recentes e grava 1 licao nova. So muda conhecimento, nunca o proprio codigo."""
    if not CLAUDE_KEY:
        return
    conv = chamar("listar", "ia_mensagens", {"respondido": "eq.true"})[-10:]
    if not conv:
        return
    hist = "\n".join(f"Q: {m['texto']}\nA: {m['resposta']}" for m in conv)
    licao = claude("Review these answers of an assistant. Write ONE short, general lesson (max 25 words, "
                   "in English) to answer better next time. No personal data.", hist)
    chamar("inserir", "ia_conhecimento", dados={"licao": licao.strip()})
    print("evoluiu:", licao, flush=True)


def ciclo():
    chamar("upsert", "ia_status", dados={"id": 1, "visto_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    for m in chamar("listar", "ia_mensagens", {"respondido": "eq.false"}):
        chamar("atualizar", "ia_mensagens", {"id": f"eq.{m['id']}"},
               {"resposta": responder(m["texto"]), "respondido": True})


if __name__ == "__main__":
    ultima = 0
    while True:
        try:
            ciclo()
            if time.time() - ultima > EVOLUIR_A_CADA:
                ultima = time.time()
                evoluir()
        except Exception as e:
            print("erro:", e, flush=True)
        time.sleep(INTERVALO)
