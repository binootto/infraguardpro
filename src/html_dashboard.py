"""
Gerador do painel visual STATUS.html em Dark Mode com auto-refresh (60s),
cards coloridos (Verde/Amarelo/Vermelho), latência, validade SSL e portas TCP.
"""

from __future__ import annotations

import datetime
import html
import os
from typing import Any, Dict, List


def _classe_status(status: str) -> str:
    if status == "OK":
        return "ok"
    if status == "ALERTA":
        return "warn"
    return "crit"


def _label_status(status: str) -> str:
    if status == "OK":
        return "OK"
    if status == "ALERTA":
        return "ALERTA"
    return "CRÍTICO"


def gerar_dashboard_html(
    resultados: List[Dict[str, Any]],
    caminho_saida: str = "STATUS.html",
    auto_refresh_seg: int = 60,
    duracao_varredura_s: float = 0.0,
) -> str:
    agora_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    total = len(resultados)
    qtd_ok = sum(1 for r in resultados if r["status"] == "OK")
    qtd_alerta = sum(1 for r in resultados if r["status"] == "ALERTA")
    qtd_critico = sum(1 for r in resultados if r["status"] == "CRITICO")

    cards_html = []
    for item in resultados:
        cls = _classe_status(item["status"])
        lbl = _label_status(item["status"])
        nome = html.escape(str(item.get("nome", "")))
        tipo = html.escape(str(item.get("tipo", "")))
        alvo = html.escape(str(item.get("alvo", "")))
        valor = html.escape(str(item.get("valor", "")))
        detalhe = html.escape(str(item.get("detalhe", "")))

        lat = f"{item['latencia_ms']:.1f} ms" if item.get("latencia_ms") is not None else "—"
        ssl_txt = f"{item['ssl_dias']} dias" if item.get("ssl_dias") is not None else "—"
        dns_txt = html.escape(str(item["dns_ip"])) if item.get("dns_ip") else "—"

        cards_html.append(f"""
        <article class="card card-{cls}">
          <div class="card-top">
            <span class="type-tag">{tipo}</span>
            <span class="badge badge-{cls}">{lbl}</span>
          </div>
          <h3>{nome}</h3>
          <p class="target" title="{alvo}">{alvo}</p>
          <div class="metrics">
            <div><span class="m-label">Status</span><span class="m-val">{valor}</span></div>
            <div><span class="m-label">Latência</span><span class="m-val">{lat}</span></div>
            <div><span class="m-label">SSL</span><span class="m-val">{ssl_txt}</span></div>
            <div><span class="m-label">DNS/IP</span><span class="m-val mono">{dns_txt}</span></div>
          </div>
          <p class="detail">{detalhe}</p>
        </article>
        """)

    conteudo = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta http-equiv="refresh" content="{int(auto_refresh_seg)}" />
  <title>InfraGuard Pro — STATUS</title>
  <style>
    :root {{
      --bg: #0b0f17;
      --panel: #131b2b;
      --border: #24324a;
      --text: #e5edf7;
      --muted: #93a4bc;
      --ok: #22c55e;
      --ok-bg: rgba(34, 197, 94, 0.12);
      --warn: #f59e0b;
      --warn-bg: rgba(245, 158, 11, 0.12);
      --crit: #ef4444;
      --crit-bg: rgba(239, 68, 68, 0.14);
      --accent: #38bdf8;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 24px;
      line-height: 1.5;
    }}
    .container {{ max-width: 1320px; margin: 0 auto; }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      padding-bottom: 20px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 24px;
    }}
    header h1 {{ font-size: 1.65rem; letter-spacing: -0.02em; }}
    header h1 span {{ color: var(--accent); }}
    .meta {{ color: var(--muted); font-size: 0.9rem; }}
    .btn-guide {{
      display: inline-block;
      background: var(--panel);
      color: var(--accent);
      border: 1px solid var(--accent);
      padding: 8px 16px;
      border-radius: 8px;
      text-decoration: none;
      font-weight: 600;
      font-size: 0.9rem;
    }}
    .btn-guide:hover {{ background: rgba(56, 189, 248, 0.12); }}
    .summary {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 28px;
    }}
    .stat {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 16px 20px;
    }}
    .stat .label {{ color: var(--muted); font-size: 0.85rem; }}
    .stat .num {{ font-size: 1.9rem; font-weight: 700; margin-top: 4px; }}
    .stat.ok .num {{ color: var(--ok); }}
    .stat.warn .num {{ color: var(--warn); }}
    .stat.crit .num {{ color: var(--crit); }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 16px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-top: 4px solid var(--border);
      border-radius: 12px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .card-ok {{ border-top-color: var(--ok); }}
    .card-warn {{ border-top-color: var(--warn); }}
    .card-crit {{ border-top-color: var(--crit); }}
    .card-top {{ display: flex; justify-content: space-between; align-items: center; }}
    .type-tag {{
      font-size: 0.72rem;
      color: var(--muted);
      letter-spacing: 0.06em;
      font-weight: 600;
    }}
    .badge {{
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.75rem;
      font-weight: 700;
    }}
    .badge-ok {{ background: var(--ok-bg); color: var(--ok); }}
    .badge-warn {{ background: var(--warn-bg); color: var(--warn); }}
    .badge-crit {{ background: var(--crit-bg); color: var(--crit); }}
    .card h3 {{ font-size: 1.05rem; }}
    .target {{
      color: var(--muted);
      font-size: 0.85rem;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      background: rgba(11, 15, 23, 0.55);
      border-radius: 8px;
      padding: 10px;
    }}
    .m-label {{ display: block; font-size: 0.72rem; color: var(--muted); }}
    .m-val {{ font-size: 0.9rem; font-weight: 600; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.82rem; }}
    .detail {{ font-size: 0.82rem; color: var(--muted); }}
    footer {{
      margin-top: 32px;
      text-align: center;
      color: var(--muted);
      font-size: 0.82rem;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>InfraGuard <span>Pro</span> — Painel de Status</h1>
        <p class="meta">Última varredura: <strong>{agora_str}</strong> | Duração: <strong>{duracao_varredura_s:.2f}s</strong> | Auto-refresh: {int(auto_refresh_seg)}s</p>
      </div>
      <a class="btn-guide" href="INDEX.html">Abrir Manual (INDEX.html)</a>
    </header>

    <section class="summary">
      <div class="stat"><div class="label">Total de Alvos</div><div class="num">{total}</div></div>
      <div class="stat ok"><div class="label">Saudáveis (OK)</div><div class="num">{qtd_ok}</div></div>
      <div class="stat warn"><div class="label">Em Alerta</div><div class="num">{qtd_alerta}</div></div>
      <div class="stat crit"><div class="label">Críticos</div><div class="num">{qtd_critico}</div></div>
    </section>

    <main class="grid">
      {"".join(cards_html)}
    </main>

    <footer>
      InfraGuard Pro v2.0 — Gerado automaticamente por <code>src/html_dashboard.py</code>
    </footer>
  </div>
</body>
</html>
"""
    pasta = os.path.dirname(caminho_saida)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    with open(caminho_saida, "w", encoding="utf-8") as arq:
        arq.write(conteudo)
    return caminho_saida
