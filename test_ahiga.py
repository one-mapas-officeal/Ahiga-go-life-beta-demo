import os
os.environ.update(GATEWAY_URL="http://x", IA_TOKEN="t")
import ahigagolife as a
assert "*" in a.PERMITIDOS
a.PERMITIDOS = {"ls", "pwd"}
assert a.idioma("o que é uma estrela?") == "pt" and a.idioma("what is the sun?") == "en"
print("ok")
assert "IP local" in a.comando("/ip")
assert "Não permitido" in a.comando("/cmd cat /etc/passwd")
assert "Não permitido" in a.comando("/cmd echo oi")
assert a.comando("/cmd pwd").startswith("/")
assert "Não permitido" in a.comando("/cmd sh -c ls")
assert a.comando("oi") is None
a.PERMITIDOS = {"*"}
assert a.comando("/cmd echo oi").strip() == "oi"
assert "Erro" in a.comando("/cmd naoexiste123")
print(a.comando("/tela")[:60]); print("ok2")
