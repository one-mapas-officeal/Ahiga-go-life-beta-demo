import os
os.environ.update(SUPABASE_URL="http://x", SUPABASE_SERVICE_KEY="k", IA_TOKEN="t")
from gateway import app
c = app.test_client()
assert c.post("/executar", json={}).status_code == 401
h = {"X-Token": "t"}
assert c.post("/executar", headers=h, json={"op": "listar", "tabela": "outra"}).status_code == 400
assert c.post("/executar", headers=h, json={"op": "apagar", "tabela": "ia_status"}).status_code == 400
assert c.post("/executar", headers=h, json={"op": "atualizar", "tabela": "ia_status", "dados": {}}).status_code == 400
print("ok")
