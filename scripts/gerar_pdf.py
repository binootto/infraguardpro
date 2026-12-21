"""
Gerador do GUIA_COMPLETO.pdf na raiz do projeto usando fpdf2.
"""

from __future__ import annotations

from pathlib import Path
from fpdf import FPDF

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
SAIDA_PDF = RAIZ_PROJETO / "GUIA_COMPLETO.pdf"


def _limpar(texto: str) -> str:
    substituicoes = {
        "—": "-", "–": "-", "“": '"', "”": '"', "’": "'", "‘": "'", "•": "-", "→": "->",
    }
    for orig, dest in substituicoes.items():
        texto = texto.replace(orig, dest)
    return texto.encode("latin-1", errors="replace").decode("latin-1")


class GuiaPDF(FPDF):
    def header(self) -> None:
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, _limpar("InfraGuard Pro — Guia Técnico Completo"), align="L")
        self.ln(10)

    def footer(self) -> None:
        if self.page_no() == 1:
            return
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 10, _limpar(f"Página {self.page_no()}"), align="C")

    def secao(self, titulo: str, paragrafos: list[str]) -> None:
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(14, 116, 144)
        self.cell(0, 10, _limpar(titulo), ln=True)
        self.set_draw_color(203, 213, 225)
        self.line(self.get_x(), self.get_y(), 195, self.get_y())
        self.ln(3)
        self.set_font("Helvetica", "", 10.5)
        self.set_text_color(30, 41, 59)
        for p in paragrafos:
            self.multi_cell(0, 6, _limpar(p))
            self.ln(2)
        self.ln(3)


def gerar_pdf() -> None:
    pdf = GuiaPDF()
    pdf.set_auto_page_break(auto=True, margin=18)

    pdf.add_page()
    pdf.set_fill_color(11, 15, 23)
    pdf.rect(0, 0, 210, 297, style="F")
    pdf.set_y(90)
    pdf.set_font("Helvetica", "B", 30)
    pdf.set_text_color(56, 189, 248)
    pdf.cell(0, 16, _limpar("InfraGuard Pro"), align="C", ln=True)
    pdf.set_font("Helvetica", "", 14)
    pdf.set_text_color(229, 237, 247)
    pdf.multi_cell(
        0, 9,
        _limpar("Monitor Inteligente de Infraestrutura, Rede, DNS e SSL\nGuia Técnico Completo de Implantação"),
        align="C",
    )
    pdf.ln(25)
    pdf.set_font("Helvetica", "I", 11)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 10, _limpar("Versão 2.0 — Execução Paralela, Anti-Spam e Dashboard HTML"), align="C", ln=True)

    pdf.add_page()
    pdf.secao("1. Arquitetura e Fluxo de Funcionamento", [
        "O InfraGuard Pro executa varreduras simultâneas de hardware local, sites/APIs, certificados SSL/TLS, resolução DNS e portas TCP/IP utilizando concurrent.futures.ThreadPoolExecutor.",
        "Módulos: system_check.py (CPU, RAM, Disco, Uptime), web_ssl_check.py (DNS, HTTP, keyword e SSL), network_check.py (sockets TCP), state_manager.py (anti-spam em state.json), notifier.py (Telegram, Teams e Slack) e html_dashboard.py (STATUS.html)."
    ])
    pdf.secao("2. Pré-requisitos e Preparação do Ambiente", [
        "Requer Python 3.10+ no Windows ou Linux.",
        "Linux: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt",
        "Windows (PowerShell): python -m venv venv; .\venv\Scripts\Activate.ps1; pip install -r requirements.txt"
    ])
    pdf.secao("3. Configuração de Segurança (.env)", [
        "Copie .env.example para .env e preencha apenas os canais desejados: TELEGRAM_TOKEN, TELEGRAM_CHAT_ID, TEAMS_WEBHOOK_URL e SLACK_WEBHOOK_URL.",
        "Nunca insira credenciais no config.json. O arquivo .env está listado no .gitignore."
    ])
    pdf.secao("4. Configurando Sites, Palavras-Chave e SSL", [
        "Copie config.example.json para config.json. Em sites_ssl, defina url, palavra_chave esperada no HTML, dias_alerta_ssl (ex: 30), dias_critico_ssl (ex: 10) e verificar_dns."
    ])
    pdf.secao("5. Configurando Varreduras de Rede e Portas TCP/IP", [
        "Em portas_tcp, mapeie hosts e portas críticas como 22 (SSH), 80/443 (Web), 445 (SMB), 1433 (SQL Server), 3306 (MySQL), 3389 (RDP) e 5432 (PostgreSQL).",
        "Status FECHADA indica porta recusada pelo host; TIMEOUT indica ausência de resposta (comum em bloqueios de firewall)."
    ])
    pdf.secao("6. Executando e Interpretando os Resultados", [
        "Execute: python src/main.py. O terminal exibirá uma tabela colorida via biblioteca rich e o arquivo STATUS.html será atualizado com auto-refresh de 60 segundos.",
        "Estados: OK (Verde), ALERTA (Amarelo), CRÍTICO (Vermelho) e [RESOLVIDO] ao retornar de erro para OK."
    ])
    pdf.secao("7. Automação em Segundo Plano", [
        "Linux (crontab -e): */5 * * * * cd /opt/infraguard-pro && /opt/infraguard-pro/venv/bin/python src/main.py >> logs/infraguard.log 2>&1",
        "Windows: Utilize o Agendador de Tarefas (Task Scheduler) apontando para venv\Scripts\python.exe com argumento src\main.py."
    ])
    pdf.secao("8. Troubleshooting", [
        "Certificados autoassinados internos: defina ignorar_erros_ssl_autoassinado como true no config.json.",
        "Bloqueios de firewall/antivírus: libere tráfego de saída para as portas monitoradas.",
        "Falha no Webhook: valide se o .env está na raiz e sem aspas ou espaços extras."
    ])

    pdf.output(str(SAIDA_PDF))
    print(f"PDF gerado com sucesso em: {SAIDA_PDF}")


if __name__ == "__main__":
    gerar_pdf()
