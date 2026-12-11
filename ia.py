"""IA em contato constante com o Supabase (via gateway no Render)."""
import os, time, requests

GATEWAY = os.environ["GATEWAY_URL"].rstrip("/")
H = {"X-Token": os.environ["IA_TOKEN"]}
INTERVALO = float(os.getenv("IA_INTERVALO", "3"))
CLAUDE_KEY = os.getenv("ANTHROPIC_API_KEY")  # opcional


def chamar(op, tabela, filtro=None, dados=None):
    r = requests.post(f"{GATEWAY}/executar", headers=H, timeout=30,
                      json={"op": op, "tabela": tabela, "filtro": filtro or {}, "dados": dados})
    r.raise_for_status()
    return r.json()


def pensar(texto):
    """Cerebro da IA. Sem chave, so repete; com ANTHROPIC_API_KEY usa o Claude."""
    if not CLAUDE_KEY:
        return f"Recebi: {texto}"
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
                      headers={"x-api-key": CLAUDE_KEY, "anthropic-version": "2023-06-01"},
                      json={"model": "claude-haiku-5-5", "max_tokens": 1000,
                            "messages": [{"role": "user", "content": texto}]})
    r.raise_for_status()
    return r.json()["content"][0]["text"]


def ciclo():
    chamar("upsert", "ia_status", dados={"id": 1, "visto_em": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    for m in chamar("listar", "ia_mensagens", {"respondido": "eq.false"}):
        chamar("atualizar", "ia_mensagens", {"id": f"eq.{m['id']}"},
               {"resposta": pensar(m["texto"]), "respondido": True})


if __name__ == "__main__":
    while True:
        try:
            ciclo()
        except Exception as e:  # nunca morre; tenta de novo
            print("erro:", e, flush=True)
        time.sleep(INTERVALO)
