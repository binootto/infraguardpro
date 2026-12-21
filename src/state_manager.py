"""
Gerenciador de estado persistente (state.json) para controle Anti-Spam,
cooldown configurável e detecção automática de recuperação [RESOLVIDO].
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Tuple


class StateManager:
    def __init__(self, caminho_arquivo: str = "state.json", cooldown_horas: float = 12.0) -> None:
        self.caminho_arquivo = caminho_arquivo
        self.cooldown_segundos = float(cooldown_horas) * 3600.0
        self.estado: Dict[str, Dict[str, Any]] = self._carregar()

    def _carregar(self) -> Dict[str, Dict[str, Any]]:
        if not os.path.exists(self.caminho_arquivo):
            return {}
        try:
            with open(self.caminho_arquivo, "r", encoding="utf-8") as arq:
                dados = json.load(arq)
                return dados if isinstance(dados, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def salvar(self) -> None:
        pasta = os.path.dirname(self.caminho_arquivo)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        with open(self.caminho_arquivo, "w", encoding="utf-8") as arq:
            json.dump(self.estado, arq, indent=2, ensure_ascii=False)

    def avaliar_eventos(
        self, resultados: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        agora = time.time()
        alertas_para_enviar: List[Dict[str, Any]] = []
        recuperados: List[Dict[str, Any]] = []

        for item in resultados:
            chave = item["id"]
            status_atual = item["status"]
            registro_anterior = self.estado.get(chave, {})
            status_anterior = registro_anterior.get("status", "OK")
            ultimo_alerta_ts = float(registro_anterior.get("ultimo_alerta_ts", 0.0))

            if status_atual in ("ALERTA", "CRITICO"):
                mudou_para_erro = status_anterior == "OK"
                escalou = status_anterior == "ALERTA" and status_atual == "CRITICO"
                cooldown_expirou = (agora - ultimo_alerta_ts) >= self.cooldown_segundos

                if mudou_para_erro or escalou or cooldown_expirou:
                    evento = dict(item)
                    if mudou_para_erro:
                        evento["motivo_alerta"] = "NOVO INCIDENTE"
                    elif escalou:
                        evento["motivo_alerta"] = "ESCALONADO PARA CRÍTICO"
                    else:
                        evento["motivo_alerta"] = "LEMBRETE (COOLDOWN EXPIRADO)"
                    alertas_para_enviar.append(evento)
                    ultimo_alerta_ts = agora

            elif status_atual == "OK" and status_anterior in ("ALERTA", "CRITICO"):
                evento = dict(item)
                evento["motivo_alerta"] = "RESOLVIDO"
                recuperados.append(evento)
                ultimo_alerta_ts = 0.0

            self.estado[chave] = {
                "nome": item["nome"],
                "status": status_atual,
                "valor": item["valor"],
                "ultimo_alerta_ts": ultimo_alerta_ts,
                "ultima_checagem_ts": agora,
            }

        self.salvar()
        return alertas_para_enviar, recuperados
