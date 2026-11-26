"""Skyline Vice City a partir das contribuições do último ano.

Cada semana vira um prédio. Semana com commit = prédio aceso em neon,
mais alto quanto mais contribuições. Semana sem commit = prédio apagado ao fundo.
Roda no GitHub Actions (variável GITHUB_TOKEN) ou local com --json.

Uso:  python scripts/skyline.py --usuario joaolucasluz --saida dist/skyline-vice.svg
      python scripts/skyline.py --json contrib.json --saida previa.svg
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import urllib.request
from pathlib import Path

W, H = 900, 280
CHAO = 214          # linha d'água
FUNDO, ROXO, ROSA, LARANJA, CIANO = "#0D0A1F", "#7B2FF7", "#FF2E88", "#FF8A3D", "#22D3C5"

CONSULTA = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{contributionCount}}}}}}"""


def buscar(usuario: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": CONSULTA, "variables": {"u": usuario}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def semanas(dados: dict) -> tuple[int, list[int]]:
    cal = dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]


def desenhar(total: int, por_semana: list[int]) -> str:
    rnd = random.Random(404)  # mesma silhueta todo dia; só a luz muda com os commits
    n = len(por_semana)
    larg = W / n
    maximo = max(por_semana) or 1
    o: list[str] = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
      f'aria-label="Skyline neon: cada prédio é uma semana; {total} contribuições no último ano">')
    a(f'''<defs>
  <linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{FUNDO}"/><stop offset=".7" stop-color="#2A0F45"/><stop offset="1" stop-color="#6A1B5C"/>
  </linearGradient>
  <linearGradient id="aceso" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="{ROSA}"/><stop offset="1" stop-color="{ROXO}"/>
  </linearGradient>
  <linearGradient id="agua" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#2A0F45"/><stop offset="1" stop-color="{FUNDO}"/>
  </linearGradient>
  <linearGradient id="reflexo" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".45"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <mask id="some"><rect x="0" y="{CHAO}" width="{W}" height="{H - CHAO}" fill="url(#reflexo)"/></mask>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
  <style>
    .j {{ animation: pisca 4s steps(1) infinite }}
    @keyframes pisca {{ 0%,100% {{ opacity:1 }} 50% {{ opacity:.15 }} }}
    .onda {{ animation: onda 6s ease-in-out infinite }}
    @keyframes onda {{ 50% {{ transform: translateX(6px) }} }}
    .txt {{ font: 600 13px ui-monospace, "JetBrains Mono", Consolas, monospace; letter-spacing:.5px }}
    @media (prefers-reduced-motion: reduce) {{ .j, .onda {{ animation: none }} }}
  </style>
</defs>''')
    a(f'<rect width="{W}" height="{CHAO}" fill="url(#ceu)"/>')
    for _ in range(30):
        a(f'<circle cx="{rnd.uniform(0, W):.0f}" cy="{rnd.uniform(6, 90):.0f}" r="{rnd.choice([.7, 1, 1.3])}" fill="#fff" opacity="{rnd.uniform(.3, .9):.2f}"/>')

    # camada de trás: silhueta fixa, dá profundidade mesmo em ano com poucos commits
    a('<g fill="#1A1033">')
    x = 0.0
    while x < W:
        w = rnd.uniform(18, 46)
        h = rnd.uniform(30, 95)
        a(f'<rect x="{x:.1f}" y="{CHAO - h:.1f}" width="{w:.1f}" height="{h:.1f}"/>')
        x += w + rnd.uniform(-4, 2)
    a('</g>')

    predios = []
    janelas = []
    for i, c in enumerate(por_semana):
        x = i * larg + 1
        w = larg - 2
        if c:
            h = 40 + 130 * math.sqrt(c / maximo)
            predios.append(f'<rect x="{x:.1f}" y="{CHAO - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="url(#aceso)"/>'
                           f'<rect x="{x:.1f}" y="{CHAO - h:.1f}" width="{w:.1f}" height="2" fill="{CIANO}"/>')
            # janelas: 2 colunas, uma a cada 9px de altura
            for yy in range(int(CHAO - h + 8), CHAO - 8, 9):
                for xx in (x + 3, x + w - 6):
                    if rnd.random() < .7:
                        cor = rnd.choice([LARANJA, "#FFD27A", CIANO])
                        cls = ' class="j"' if rnd.random() < .25 else ""
                        atraso = f' style="animation-delay:{rnd.uniform(0, 4):.1f}s"' if cls else ""
                        janelas.append(f'<rect{cls}{atraso} x="{xx:.1f}" y="{yy}" width="3" height="4" fill="{cor}"/>')
        else:
            h = rnd.uniform(14, 34)
            predios.append(f'<rect x="{x:.1f}" y="{CHAO - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#24143F"/>')
    cidade = "".join(predios) + "".join(janelas)
    a(f'<g>{cidade}</g>')

    # água com reflexo espelhado
    a(f'<rect x="0" y="{CHAO}" width="{W}" height="{H - CHAO}" fill="url(#agua)"/>')
    a(f'<g mask="url(#some)"><g class="onda" transform="translate(0 {2 * CHAO}) scale(1 -1)" opacity=".55">{cidade}</g></g>')
    a(f'<line x1="0" x2="{W}" y1="{CHAO}" y2="{CHAO}" stroke="{ROSA}" stroke-width="1.5" filter="url(#glow)"/>')
    a(f'<line x1="0" x2="{W}" y1="{CHAO}" y2="{CHAO}" stroke="{ROSA}" stroke-width=".8"/>')

    a(f'<text class="txt" x="14" y="{H - 14}" fill="{CIANO}">{total} contribuições no último ano</text>')
    a(f'<text class="txt" x="{W - 14}" y="{H - 14}" fill="#B9A6D9" text-anchor="end" opacity=".8">cada prédio = uma semana</text>')
    a('</svg>')
    return "\n".join(o)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--usuario")
    ap.add_argument("--json", help="resposta da API salva em arquivo (para testar local)")
    ap.add_argument("--saida", default="dist/skyline-vice.svg")
    args = ap.parse_args()
    dados = json.loads(Path(args.json).read_text(encoding="utf-8")) if args.json else buscar(args.usuario)
    total, por_semana = semanas(dados)
    saida = Path(args.saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(desenhar(total, por_semana), encoding="utf-8")
    print(f"{saida}: {total} contribuições, {sum(1 for s in por_semana if s)} semanas acesas de {len(por_semana)}")


if __name__ == "__main__":
    main()
