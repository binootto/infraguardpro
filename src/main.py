"""
Orquestrador principal do InfraGuard Pro.
Executa varreduras paralelas com ThreadPoolExecutor, aplica anti-spam via state.json,
exibe tabela colorida com 'rich', atualiza STATUS.html e dispara alertas configurados.
"""

from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from src.html_dashboard import gerar_dashboard_html
from src.network_check import verificar_porta_tcp
from src.notifier import disparar_notificacoes
from src.state_manager import StateManager
from src.system_check import verificar_hardware
from src.web_ssl_check import verificar_site_ssl


def carregar_configuracao(console: Console) -> Dict[str, Any]:
    caminho_cfg = RAIZ_PROJETO / "config.json"
    caminho_exemplo = RAIZ_PROJETO / "config.example.json"

    if caminho_cfg.exists():
        alvo = caminho_cfg
    elif caminho_exemplo.exists():
        console.print(
            "[yellow]Aviso:[/yellow] config.json não encontrado. "
            "Usando [bold]config.example.json[/bold] para esta execução."
        )
        alvo = caminho_exemplo
    else:
        raise FileNotFoundError("Nem config.json nem config.example.json foram encontrados na raiz.")

    with open(alvo, "r", encoding="utf-8") as arq:
        return json.load(arq)


def _formatar_status_rich(status: str) -> str:
    if status == "OK":
        return "[bold green]OK[/bold green]"
    if status == "ALERTA":
        return "[bold yellow]ALERTA[/bold yellow]"
    return "[bold red]CRÍTICO[/bold red]"


def exibir_tabela_terminal(
    console: Console,
    resultados: List[Dict[str, Any]],
    duracao: float,
    alertas: List[Dict[str, Any]],
    recuperados: List[Dict[str, Any]],
    logs_notif: List[str],
) -> None:
    tabela = Table(
        title=f"InfraGuard Pro — Varredura Concluída em {duracao:.2f}s",
        box=box.ROUNDED,
        header_style="bold cyan",
        expand=True,
    )
    tabela.add_column("Tipo", style="dim", width=10)
    tabela.add_column("Alvo", style="bold", min_width=20)
    tabela.add_column("Status", justify="center", width=10)
    tabela.add_column("Valor", width=12)
    tabela.add_column("Latência", justify="right", width=10)
    tabela.add_column("SSL", justify="right", width=8)
    tabela.add_column("Detalhes", overflow="fold")

    for r in resultados:
        lat = f"{r['latencia_ms']:.1f} ms" if r.get("latencia_ms") is not None else "—"
        ssl_txt = f"{r['ssl_dias']}d" if r.get("ssl_dias") is not None else "—"
        tabela.add_row(
            r["tipo"],
            r["nome"],
            _formatar_status_rich(r["status"]),
            str(r["valor"]),
            lat,
            ssl_txt,
            r["detalhe"],
        )

    console.print(tabela)

    resumo_notif = (
        f"[bold]Alertas enviados:[/bold] {len(alertas)}  |  "
        f"[bold]Recuperados [RESOLVIDO]:[/bold] {len(recuperados)}\n"
        + "\n".join(f"• {l}" for l in logs_notif)
    )
    console.print(Panel(resumo_notif, title="Notificações & Anti-Spam", border_style="blue"))


def executar() -> int:
    if os.name == "nt":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    load_dotenv(RAIZ_PROJETO / ".env")
    console = Console()
    cfg = carregar_configuracao(console)

    geral = cfg.get("geral", {})
    max_workers = int(geral.get("max_workers", 12))
    timeout_padrao = float(geral.get("timeout_padrao_segundos", 6))
    ignorar_autoassinado = bool(geral.get("ignorar_erros_ssl_autoassinado", False))
    cooldown_horas = float(geral.get("cooldown_horas", 12))
    caminho_estado = str(RAIZ_PROJETO / geral.get("arquivo_estado", "state.json"))
    caminho_dashboard = str(RAIZ_PROJETO / geral.get("arquivo_dashboard", "STATUS.html"))
    auto_refresh = int(geral.get("auto_refresh_dashboard_segundos", 60))

    inicio = time.perf_counter()
    resultados: List[Dict[str, Any]] = []

    resultados.extend(verificar_hardware(cfg.get("hardware", {})))

    sites = cfg.get("sites_ssl", [])
    portas = cfg.get("portas_tcp", [])

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futuros = []
        for site in sites:
            futuros.append(
                executor.submit(verificar_site_ssl, site, timeout_padrao, ignorar_autoassinado)
            )
        for porta in portas:
            futuros.append(executor.submit(verificar_porta_tcp, porta, timeout_padrao))

        for futuro in as_completed(futuros):
            try:
                resultados.append(futuro.result())
            except Exception as exc:
                resultados.append({
                    "id": f"err:{time.time()}",
                    "tipo": "INTERNO",
                    "nome": "Exceção de Worker",
                    "alvo": "ThreadPoolExecutor",
                    "status": "CRITICO",
                    "valor": "ERRO",
                    "latencia_ms": None,
                    "ssl_dias": None,
                    "dns_ip": None,
                    "detalhe": str(exc),
                })

    duracao = time.perf_counter() - inicio

    state_mgr = StateManager(caminho_arquivo=caminho_estado, cooldown_horas=cooldown_horas)
    alertas, recuperados = state_mgr.avaliar_eventos(resultados)
    logs_notif = disparar_notificacoes(alertas, recuperados)

    gerar_dashboard_html(
        resultados=resultados,
        caminho_saida=caminho_dashboard,
        auto_refresh_seg=auto_refresh,
        duracao_varredura_s=duracao,
    )

    exibir_tabela_terminal(console, resultados, duracao, alertas, recuperados, logs_notif)
    console.print(f"[dim]Dashboard atualizado em: {caminho_dashboard}[/dim]")

    return 1 if any(r["status"] == "CRITICO" for r in resultados) else 0


if __name__ == "__main__":
    raise SystemExit(executar())
