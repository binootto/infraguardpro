# InfraGuard Pro — Guia Técnico Completo

Monitor Inteligente de Infraestrutura, Rede, DNS e SSL em Python com execução paralela, filtro anti-spam (`state.json`), isolamento de segredos (`.env`) e painel visual em tempo real (`STATUS.html`).

## Sumário
1. [Arquitetura e Fluxo de Funcionamento](#1-arquitetura-e-fluxo-de-funcionamento)
2. [Pré-requisitos e Preparação do Ambiente (Do Zero)](#2-pré-requisitos-e-preparação-do-ambiente-do-zero)
3. [Configuração de Segurança (.env)](#3-configuração-de-segurança-env)
4. [Configurando Varreduras de Sites, Palavras-Chave e Certificados SSL](#4-configurando-varreduras-de-sites-palavras-chave-e-certificados-ssl)
5. [Configurando Varreduras de Rede e Portas TCP/IP](#5-configurando-varreduras-de-rede-e-portas-tcpip)
6. [Executando e Interpretando os Resultados](#6-executando-e-interpretando-os-resultados)
7. [Automação em Segundo Plano (Agendamento)](#7-automação-em-segundo-plano-agendamento)
8. [Troubleshooting (Resolução de Problemas Comuns)](#8-troubleshooting-resolução-de-problemas-comuns)

---

## 1. Arquitetura e Fluxo de Funcionamento
O **InfraGuard Pro** foi projetado para rodar em estações de trabalho de Analistas de Infraestrutura (Windows/Linux) ou servidores dedicados de monitoramento.

* **`src/main.py`**: Orquestrador central. Carrega `.env` e `config.json`, dispara todas as checagens em paralelo via `concurrent.futures.ThreadPoolExecutor`.
* **`src/system_check.py`**: Mede CPU, Memória RAM, uso de Disco e Uptime via `psutil`.
* **`src/web_ssl_check.py`**: Executa resolução DNS (`dnspython`), requisição HTTP com latência (`requests`), validação de palavra-chave no corpo HTML e validade SSL/TLS.
* **`src/network_check.py`**: Executa handshake TCP via `socket` com medição de latência em milissegundos.
* **`src/state_manager.py`**: Mantém o `state.json` com controle anti-spam, `cooldown_horas` e detecção de `[RESOLVIDO]`.
* **`src/notifier.py`**: Envia notificações para Telegram, Microsoft Teams e Slack lendo tokens do `.env`.
* **`src/html_dashboard.py`**: Gera o painel `STATUS.html` em Dark Mode com `meta refresh` de 60 segundos.

## 2. Pré-requisitos e Preparação do Ambiente (Do Zero)
* **Python 3.10+** instalado no Windows ou Linux.

### Linux (Ubuntu/Debian)
```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Windows (PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Configuração de Segurança (.env)
```bash
cp .env.example .env
```
* **Telegram**: Obtenha `TELEGRAM_TOKEN` com `@BotFather` e `TELEGRAM_CHAT_ID` com `@userinfobot`.
* **Microsoft Teams**: Crie um *Incoming Webhook* ou fluxo do Power Automate e cole em `TEAMS_WEBHOOK_URL`.
* **Slack**: Crie um *Incoming Webhook* em `api.slack.com/apps` e preencha `SLACK_WEBHOOK_URL`.

## 4. Configurando Varreduras de Sites, Palavras-Chave e Certificados SSL
Copie `config.example.json` para `config.json`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `geral.max_workers` | `int` | Threads simultâneas (ex: `12`). |
| `geral.cooldown_horas` | `float` | Intervalo mínimo para reenviar o mesmo alerta persistente (ex: `12`). |
| `sites_ssl[].url` | `string` | URL completa (`https://...`). |
| `sites_ssl[].palavra_chave` | `string` | Texto obrigatório no HTML para evitar falsos positivos. |
| `sites_ssl[].dias_alerta_ssl` | `int` | Dispara `ALERTA` se o SSL vencer em até N dias. |
| `sites_ssl[].dias_critico_ssl` | `int` | Dispara `CRITICO` se o SSL vencer em até N dias. |

## 5. Configurando Varreduras de Rede e Portas TCP/IP
Mapeie portas críticas no bloco `portas_tcp`: `22` (SSH), `80/443` (Web), `445` (SMB), `1433` (SQL Server), `3306` (MySQL), `3389` (RDP) e `5432` (PostgreSQL).
* **FECHADA**: Host respondeu com recusa (serviço parado).
* **TIMEOUT**: Sem resposta dentro do limite (possível firewall dropando pacotes).

## 6. Executando e Interpretando os Resultados
```bash
python src/main.py
```
* **`[OK]` (Verde)**, **`[ALERTA]` (Amarelo)**, **`[CRÍTICO]` (Vermelho)** e **`[RESOLVIDO]`**.

## 7. Automação em Segundo Plano (Agendamento)
### Linux (`crontab -e`)
```cron
*/5 * * * * cd /opt/infraguard-pro && /opt/infraguard-pro/venv/bin/python src/main.py >> logs/infraguard.log 2>&1
```
### Windows (PowerShell)
```powershell
$Acao = New-ScheduledTaskAction -Execute "C:\infraguard-pro\venv\Scripts\python.exe" -Argument "src\main.py" -WorkingDirectory "C:\infraguard-pro"
$Gatilho = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "InfraGuardPro" -Action $Acao -Trigger $Gatilho
```

## 8. Troubleshooting (Resolução de Problemas Comuns)
* **Certificado autoassinado interno**: Defina `"ignorar_erros_ssl_autoassinado": true`.
* **Bloqueio de firewall/antivírus**: Libere saída TCP para as portas monitoradas.
* **Codificação no Windows**: Utilize `set PYTHONUTF8=1`.
* **Falha de Webhook**: Confirme o preenchimento correto do `.env`.
