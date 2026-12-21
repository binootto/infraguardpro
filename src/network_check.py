"""
Módulo de varredura de portas TCP/IP via socket com medição precisa de latência.
"""

from __future__ import annotations

import socket
import time
from typing import Any, Dict


def verificar_porta_tcp(alvo: Dict[str, Any], timeout_padrao: float = 4.0) -> Dict[str, Any]:
    nome = alvo.get("nome", f"{alvo.get('host')}:{alvo.get('porta')}")
    host = str(alvo.get("host", "")).strip()
    porta = int(alvo.get("porta", 0))
    timeout = float(alvo.get("timeout_segundos", timeout_padrao))
    latencia_alerta = float(alvo.get("latencia_alerta_ms", 250))

    if not host or not (1 <= porta <= 65535):
        return {
            "id": f"tcp:{host}:{porta}",
            "tipo": "REDE/TCP",
            "nome": nome,
            "alvo": f"{host}:{porta}",
            "status": "CRITICO",
            "valor": "CONFIG INV.",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": None,
            "detalhe": "Host ou porta inválida no config.json.",
        }

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    inicio = time.perf_counter()

    try:
        resultado_conn = sock.connect_ex((host, porta))
        latencia_ms = round((time.perf_counter() - inicio) * 1000, 1)

        if resultado_conn == 0:
            status = "ALERTA" if latencia_ms > latencia_alerta else "OK"
            detalhe = (
                f"Porta aberta com latência alta ({latencia_ms:.1f} ms > {latencia_alerta:.0f} ms)"
                if status == "ALERTA"
                else f"Handshake TCP concluído em {latencia_ms:.1f} ms"
            )
            return {
                "id": f"tcp:{host}:{porta}",
                "tipo": "REDE/TCP",
                "nome": nome,
                "alvo": f"{host}:{porta}",
                "status": status,
                "valor": "ABERTA",
                "latencia_ms": latencia_ms,
                "ssl_dias": None,
                "dns_ip": host,
                "detalhe": detalhe,
            }
        return {
            "id": f"tcp:{host}:{porta}",
            "tipo": "REDE/TCP",
            "nome": nome,
            "alvo": f"{host}:{porta}",
            "status": "CRITICO",
            "valor": "FECHADA",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": host,
            "detalhe": f"Conexão recusada ou bloqueada (errno={resultado_conn})",
        }
    except socket.timeout:
        return {
            "id": f"tcp:{host}:{porta}",
            "tipo": "REDE/TCP",
            "nome": nome,
            "alvo": f"{host}:{porta}",
            "status": "CRITICO",
            "valor": "TIMEOUT",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": host,
            "detalhe": f"Sem resposta TCP após {timeout:.1f}s (possível firewall dropando pacotes).",
        }
    except socket.gaierror as exc:
        return {
            "id": f"tcp:{host}:{porta}",
            "tipo": "REDE/TCP",
            "nome": nome,
            "alvo": f"{host}:{porta}",
            "status": "CRITICO",
            "valor": "DNS ERRO",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": None,
            "detalhe": f"Não foi possível resolver o host '{host}': {exc}",
        }
    except OSError as exc:
        return {
            "id": f"tcp:{host}:{porta}",
            "tipo": "REDE/TCP",
            "nome": nome,
            "alvo": f"{host}:{porta}",
            "status": "CRITICO",
            "valor": "ERRO",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": host,
            "detalhe": f"Erro de socket: {exc}",
        }
    finally:
        sock.close()
