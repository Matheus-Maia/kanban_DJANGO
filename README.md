## Kanban Prototype Backend

Este repositório contém um esqueleto backend Django para um protótipo Kanban com suporte a WebSocket via Django Channels.

Passos rápidos para rodar em desenvolvimento (Windows PowerShell):

## Rodar em desenvolvimento e permitir acesso na rede local

Instruções mínimas para desenvolvimento (Windows PowerShell).

1) Preparar e migrar:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
```

2) Ajustes para acessar pela rede local (apenas para testes):

- Em `core/settings.py` defina `ALLOWED_HOSTS = ['*']` ou liste o IP da máquina.
- Descubra seu IP local (PowerShell):

```powershell
ipconfig
# copie o IPv4 da interface (ex.: 192.168.15.27)
```

- Rode o servidor escutando todas as interfaces:

```powershell
python manage.py runserver 0.0.0.0:8000
```

- Se preferir um servidor ASGI dedicado (opcional):

```powershell
pip install daphne
daphne -b 0.0.0.0 -p 8000 core.asgi:application
```

- Abra a porta 8000 no firewall (PowerShell como Administrador):

```powershell
New-NetFirewallRule -DisplayName "Django Dev 8000" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

3) Testes e WebSocket

- Acesse o dashboard de outra máquina: `http://<SEU_IP>:8000/dashboard/` (ex.: `http://192.168.15.27:8000/dashboard/`).
- O WebSocket do projeto fica em `ws://<SEU_IP>:8000/ws/tasks/`.
- Para depurar handshake em outra máquina, teste no console do navegador:

```js
new WebSocket('ws://localhost:8000/ws/tasks/');
// ou
new WebSocket('ws://192.168.15.27:8000/ws/tasks/');
```

4) Alternativa sem abrir portas: `ngrok`

```powershell
ngrok http 8000
```

Observações rápidas:
- `ALLOWED_HOSTS = ['*']` é inseguro fora de testes.
- Em desenvolvimento o `InMemoryChannelLayer` é suficiente; para staging/produção use Redis.

Se quiser, eu insiro comandos de teste automatizados ou um bloco com exemplos `curl`/JS para as rotas de API e WebSocket.
