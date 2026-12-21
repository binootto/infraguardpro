"""
Módulo de verificação profunda: Resolução DNS, HTTP Status, Latência,
Presença de Palavra-Chave no HTML e Expiração de Certificado SSL/TLS.
"""

from __future__ import annotations

import datetime
import socket
import ssl
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

import dns.resolver
import requests


def _resolver_dns(hostname: str, timeout: float) -> Tuple[Optional[str], Optional[str]]:
    try:
        resolver = dns.resolver.Resolver()
        resolver.lifetime = timeout
        respostas = resolver.resolve(hostname, "A")
        ips = [r.to_text() for r in respostas]
        return (", ".join(ips[:2]), None)
    except Exception as dns_exc:
        try:
            ip_fallback = socket.gethostbyname(hostname)
            return (ip_fallback, None)
        except OSError:
            return (None, f"Falha DNS: {dns_exc}")


def _checar_ssl_dias(
    hostname: str,
    porta: int,
    timeout: float,
    ignorar_autoassinado: bool = False,
) -> Tuple[Optional[int], Optional[str]]:
    try:
        contexto = ssl.create_default_context()
        if ignorar_autoassinado:
            contexto.check_hostname = False
            contexto.verify_mode = ssl.CERT_NONE

        with socket.create_connection((hostname, porta), timeout=timeout) as sock:
            with contexto.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if not cert or "notAfter" not in cert:
                    return (None, "Certificado não retornou data de expiração.")
                exp_str = cert["notAfter"]
                exp_dt = datetime.datetime.strptime(exp_str, "%b %d %H:%M:%S %Y %Z").replace(
                    tzinfo=datetime.timezone.utc
                )
                agora = datetime.datetime.now(datetime.timezone.utc)
                return ((exp_dt - agora).days, None)
    except ssl.SSLError as exc:
        return (None, f"Erro SSL/TLS: {exc}")
    except OSError as exc:
        return (None, f"Falha ao conectar para ler SSL: {exc}")


def _pior_status(atual: str, novo: str) -> str:
    peso = {"OK": 0, "ALERTA": 1, "CRITICO": 2}
    return novo if peso.get(novo, 0) > peso.get(atual, 0) else atual


def verificar_site_ssl(
    alvo: Dict[str, Any],
    timeout_padrao: float = 6.0,
    ignorar_autoassinado: bool = False,
) -> Dict[str, Any]:
    nome = alvo.get("nome", alvo.get("url", "Site sem nome"))
    url = alvo.get("url", "").strip()
    palavra_chave = alvo.get("palavra_chave", "")
    dias_alerta = int(alvo.get("dias_alerta_ssl", 30))
    dias_critico = int(alvo.get("dias_critico_ssl", 10))
    timeout = float(alvo.get("timeout_segundos", timeout_padrao))
    checar_dns = bool(alvo.get("verificar_dns", True))

    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    esquema = (parsed.scheme or "https").lower()
    porta_ssl = parsed.port or (443 if esquema == "https" else 80)

    status = "OK"
    detalhes = []
    dns_ip: Optional[str] = None
    ssl_dias: Optional[int] = None
    latencia_ms: Optional[float] = None
    valor_exibicao = "HTTP --"

    if not hostname:
        return {
            "id": f"web:{url or nome}",
            "tipo": "WEB/SSL",
            "nome": nome,
            "alvo": url,
            "status": "CRITICO",
            "valor": "URL INVÁLIDA",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": None,
            "detalhe": "URL ausente ou malformada no config.json.",
        }

    if checar_dns:
        dns_ip, erro_dns = _resolver_dns(hostname, timeout)
        if erro_dns:
            status = _pior_status(status, "CRITICO")
            detalhes.append(erro_dns)
        else:
            detalhes.append(f"DNS OK ({dns_ip})")

    try:
        inicio = time.perf_counter()
        headers = {"User-Agent": "InfraGuardPro/2.0 (+Monitor)"}
        resp = requests.get(
            url,
            timeout=timeout,
            headers=headers,
            verify=not ignorar_autoassinado,
            allow_redirects=True,
        )
        latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)
        valor_exibicao = f"HTTP {resp.status_code}"

        if resp.status_code >= 400:
            status = _pior_status(status, "CRITICO")
            detalhes.append(f"Status HTTP {resp.status_code}")
        elif resp.status_code != 200:
            status = _pior_status(status, "ALERTA")
            detalhes.append(f"Status inesperado ({resp.status_code})")
        else:
            detalhes.append(f"HTTP 200 ({latencia_ms:.0f} ms)")

        if palavra_chave:
            if palavra_chave.lower() not in resp.text.lower():
                status = _pior_status(status, "CRITICO")
                detalhes.append(f"Palavra-chave ausente: '{palavra_chave}'")
            else:
                detalhes.append(f"Keyword OK: '{palavra_chave}'")

    except requests.exceptions.SSLError as exc:
        status = _pior_status(status, "CRITICO")
        valor_exibicao = "ERRO SSL"
        detalhes.append(f"Falha TLS/SSL na requisição: {exc}")
    except requests.exceptions.Timeout:
        status = _pior_status(status, "CRITICO")
        valor_exibicao = "TIMEOUT"
        detalhes.append(f"Timeout HTTP após {timeout:.1f}s")
    except requests.exceptions.RequestException as exc:
        status = _pior_status(status, "CRITICO")
        valor_exibicao = "OFFLINE"
        detalhes.append(f"Erro de conexão HTTP: {exc}")

    if esquema == "https":
        ssl_dias, erro_ssl = _checar_ssl_dias(hostname, porta_ssl, timeout, ignorar_autoassinado)
        if erro_ssl:
            if not ignorar_autoassinado:
                status = _pior_status(status, "ALERTA")
            detalhes.append(erro_ssl)
        elif ssl_dias is not None:
            if ssl_dias <= dias_critico:
                status = _pior_status(status, "CRITICO")
                detalhes.append(f"SSL vence em {ssl_dias}d (CRÍTICO <= {dias_critico}d)")
            elif ssl_dias <= dias_alerta:
                status = _pior_status(status, "ALERTA")
                detalhes.append(f"SSL vence em {ssl_dias}d (ALERTA <= {dias_alerta}d)")
            else:
                detalhes.append(f"SSL válido ({ssl_dias}d)")

    return {
        "id": f"web:{url}",
        "tipo": "WEB/SSL",
        "nome": nome,
        "alvo": url,
        "status": status,
        "valor": valor_exibicao,
        "latencia_ms": latencia_ms,
        "ssl_dias": ssl_dias,
        "dns_ip": dns_ip,
        "detalhe": " | ".join(detalhes),
    }
