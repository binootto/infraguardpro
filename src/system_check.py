"""
Módulo de monitoramento de hardware local (CPU, RAM, Disco e Uptime) via psutil.
"""

from __future__ import annotations

import os
import platform
import time
from typing import Any, Dict, List

import psutil


def _formatar_uptime(segundos: float) -> str:
    dias = int(segundos // 86400)
    horas = int((segundos % 86400) // 3600)
    minutos = int((segundos % 3600) // 60)
    partes = []
    if dias > 0:
        partes.append(f"{dias}d")
    partes.append(f"{horas}h")
    partes.append(f"{minutos}m")
    return " ".join(partes)


def _resolver_particao(particao_config: str) -> str:
    if os.name == "nt" and particao_config == "/":
        drive = os.environ.get("SystemDrive", "C:")
        return f"{drive}\\"
    return particao_config


def verificar_hardware(cfg_hw: Dict[str, Any]) -> List[Dict[str, Any]]:
    resultados: List[Dict[str, Any]] = []
    particao = _resolver_particao(cfg_hw.get("particao_disco", "/"))

    cpu_pct = psutil.cpu_percent(interval=0.8)
    cpu_alerta = float(cfg_hw.get("cpu_alerta_pct", 80))
    cpu_critico = float(cfg_hw.get("cpu_critico_pct", 95))
    status_cpu = "CRITICO" if cpu_pct >= cpu_critico else ("ALERTA" if cpu_pct >= cpu_alerta else "OK")

    resultados.append({
        "id": "hw:cpu",
        "tipo": "HARDWARE",
        "nome": "Uso de CPU",
        "alvo": f"{platform.node()} ({psutil.cpu_count(logical=True)} cores)",
        "status": status_cpu,
        "valor": f"{cpu_pct:.1f}%",
        "latencia_ms": None,
        "ssl_dias": None,
        "dns_ip": None,
        "detalhe": f"Limites: Alerta {cpu_alerta:.0f}% | Crítico {cpu_critico:.0f}%",
    })

    mem = psutil.virtual_memory()
    ram_pct = mem.percent
    ram_alerta = float(cfg_hw.get("ram_alerta_pct", 85))
    ram_critico = float(cfg_hw.get("ram_critico_pct", 95))
    status_ram = "CRITICO" if ram_pct >= ram_critico else ("ALERTA" if ram_pct >= ram_alerta else "OK")

    usada_gb = mem.used / (1024 ** 3)
    total_gb = mem.total / (1024 ** 3)
    resultados.append({
        "id": "hw:ram",
        "tipo": "HARDWARE",
        "nome": "Uso de Memória RAM",
        "alvo": f"{usada_gb:.1f} GB / {total_gb:.1f} GB",
        "status": status_ram,
        "valor": f"{ram_pct:.1f}%",
        "latencia_ms": None,
        "ssl_dias": None,
        "dns_ip": None,
        "detalhe": f"Limites: Alerta {ram_alerta:.0f}% | Crítico {ram_critico:.0f}%",
    })

    try:
        disco = psutil.disk_usage(particao)
        disco_pct = disco.percent
        disco_alerta = float(cfg_hw.get("disco_alerta_pct", 80))
        disco_critico = float(cfg_hw.get("disco_critico_pct", 92))
        status_disco = "CRITICO" if disco_pct >= disco_critico else ("ALERTA" if disco_pct >= disco_alerta else "OK")

        livre_gb = disco.free / (1024 ** 3)
        total_disco_gb = disco.total / (1024 ** 3)
        resultados.append({
            "id": f"hw:disco:{particao}",
            "tipo": "HARDWARE",
            "nome": f"Disco ({particao})",
            "alvo": f"{livre_gb:.1f} GB livres de {total_disco_gb:.1f} GB",
            "status": status_disco,
            "valor": f"{disco_pct:.1f}%",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": None,
            "detalhe": f"Limites: Alerta {disco_alerta:.0f}% | Crítico {disco_critico:.0f}%",
        })
    except OSError as exc:
        resultados.append({
            "id": f"hw:disco:{particao}",
            "tipo": "HARDWARE",
            "nome": f"Disco ({particao})",
            "alvo": particao,
            "status": "CRITICO",
            "valor": "ERRO",
            "latencia_ms": None,
            "ssl_dias": None,
            "dns_ip": None,
            "detalhe": f"Falha ao ler partição: {exc}",
        })

    boot_ts = psutil.boot_time()
    uptime_seg = max(0.0, time.time() - boot_ts)
    resultados.append({
        "id": "hw:uptime",
        "tipo": "HARDWARE",
        "nome": "Uptime do Sistema",
        "alvo": f"{platform.system()} {platform.release()}",
        "status": "OK",
        "valor": _formatar_uptime(uptime_seg),
        "latencia_ms": None,
        "ssl_dias": None,
        "dns_ip": None,
        "detalhe": "Tempo contínuo desde a última inicialização.",
    })

    return resultados
