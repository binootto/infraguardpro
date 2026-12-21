"""
Módulo de envio de notificações para Telegram, Microsoft Teams e Slack.
Todas as credenciais são lidas estritamente das variáveis de ambiente (.env).
"""

from __future__ import annotations

import datetime
import os
from typing import Any, Dict, List, Tuple

import requests


def _montar_resumo_texto(
    alertas: List[Dict[str, Any]],
    recuperados: List[Dict[str, Any]],
    node_name: str,
) -> str:
    agora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    linhas = [f"InfraGuard Pro | Nó: {node_name} | {agora}"]

    if alertas:
        linhas.append("\n[ALERTAS ATIVOS]")
        for a in alertas:
            tag = "CRÍTICO" if a["status"] == "CRITICO" else "ALERTA"
            linhas.append(
                f"- [{tag}] {a['nome']} ({a['alvo']}) -> {a['valor']} | "
                f"{a.get('motivo_alerta', '')} | {a['detalhe']}"
            )

    if recuperados:
        linhas.append("\n[RESOLVIDO]")
        for r in recuperados:
            linhas.append(
                f"- [OK] {r['nome']} ({r['alvo']}) normalizado -> {r['valor']} | {r['detalhe']}"
            )

    return "\n".join(linhas)


def _enviar_telegram(mensagem: str) -> Tuple[bool, str]:
    token = os.getenv("TELEGRAM_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False, "Telegram não configurado (.env)"

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": mensagem,
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Telegram enviado"
        return False, f"Telegram HTTP {resp.status_code}: {resp.text[:120]}"
    except requests.RequestException as exc:
        return False, f"Erro Telegram: {exc}"


def _enviar_teams(mensagem: str) -> Tuple[bool, str]:
    webhook = os.getenv("TEAMS_WEBHOOK_URL", "").strip()
    if not webhook:
        return False, "Teams não configurado (.env)"

    payload = {
        "title": "InfraGuard Pro — Notificação de Infraestrutura",
        "text": mensagem.replace("\n", "\n\n"),
    }
    try:
        resp = requests.post(webhook, json=payload, timeout=10)
        if resp.status_code in (200, 202):
            return True, "Teams enviado"
        return False, f"Teams HTTP {resp.status_code}"
    except requests.RequestException as exc:
        return False, f"Erro Teams: {exc}"


def _enviar_slack(mensagem: str) -> Tuple[bool, str]:
    webhook = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    if not webhook:
        return False, "Slack não configurado (.env)"

    payload = {"text": f"```{mensagem}```"}
    try:
        resp = requests.post(webhook, json=payload, timeout=10)
        if resp.status_code == 200:
            return True, "Slack enviado"
        return False, f"Slack HTTP {resp.status_code}"
    except requests.RequestException as exc:
        return False, f"Erro Slack: {exc}"


def disparar_notificacoes(
    alertas: List[Dict[str, Any]],
    recuperados: List[Dict[str, Any]],
) -> List[str]:
    if not alertas and not recuperados:
        return ["Nenhum evento novo para notificar (anti-spam ativo)."]

    node_name = os.getenv("INFRAGUARD_NODE_NAME", "ESTACAO-INFRA")
    mensagem = _montar_resumo_texto(alertas, recuperados, node_name)

    logs: List[str] = []
    for envio_fn in (_enviar_telegram, _enviar_teams, _enviar_slack):
        ok, status = envio_fn(mensagem)
        if ok or "não configurado" not in status:
            logs.append(status)

    if not logs:
        logs.append("Nenhum canal de alerta configurado no .env (eventos exibidos apenas no terminal/dashboard).")

    return logs
