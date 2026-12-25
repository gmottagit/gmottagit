import datetime
import json
import math
import os
import random
import sys
import urllib.request

NIVEIS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
          "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
RAIO = {1: 3.6, 2: 4.6, 3: 5.6, 4: 6.8}
COR = {1: "#7aa2f7", 2: "#a78bfa", 3: "#e6edf3", 4: "#ffd166"}
PASSO, MARGEM, DURACAO = 16, 32, 30

CONSULTA = """
query($usuario: String!) {
  user(login: $usuario) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { weekday contributionLevel } }
      }
    }
  }
}
"""


def buscar(usuario, token):
    corpo = json.dumps({"query": CONSULTA, "variables": {"usuario": usuario}})
    pedido = urllib.request.Request(
        "https://api.github.com/graphql", data=corpo.encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "estrelas"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        dados = json.load(resposta)
    if "errors" in dados:
        raise SystemExit(f"Erro da API do GitHub: {dados['errors']}")
    return dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def exemplo():
    """Dados inventados, só para visualizar o desenho."""
    sorteio = random.Random(7)
    nomes = list(NIVEIS)
    semanas = [{"contributionDays": [
        {"weekday": d, "contributionLevel": sorteio.choices(nomes, [70, 12, 9, 6, 3])[0]}
        for d in range(7)]} for _ in range(53)]
    return {"totalContributions": None, "weeks": semanas}


def estrela(x, y, r):
    c = r * 0.22
    return (f"M{x},{y - r:.1f}Q{x + c:.1f},{y - c:.1f} {x + r:.1f},{y}"
            f"Q{x + c:.1f},{y + c:.1f} {x},{y + r:.1f}"
            f"Q{x - c:.1f},{y + c:.1f} {x - r:.1f},{y}"
            f"Q{x - c:.1f},{y - c:.1f} {x},{y - r:.1f}Z")


def desenhar(calendario):
    semanas = calendario["weeks"]
    largura = MARGEM * 2 + PASSO * (len(semanas) - 1)
    altura = MARGEM * 2 + PASSO * 6 + 16
    sorteio = random.Random(42)

    vazios, alvos = [], []
    for s, semana in enumerate(semanas):
        coluna = []
        for dia in semana["contributionDays"]:
            x, y = MARGEM + s * PASSO, MARGEM + dia["weekday"] * PASSO
            nivel = NIVEIS[dia["contributionLevel"]]
            if nivel:
                coluna.append((x, y, nivel))
            else:
                vazios.append((x, y))
        # zigue-zague: desce numa semana, sobe na seguinte
        alvos += coluna if s % 2 == 0 else coluna[::-1]

    meio = MARGEM + PASSO * 3
    rota = [(-20, meio)] + [(x, y) for x, y, _ in alvos] + [(largura + 20, meio)]
    distancias = [0.0]
    for a, b in zip(rota, rota[1:]):
        distancias.append(distancias[-1] + math.dist(a, b))
    total = distancias[-1]

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura} {altura}" '
           f'width="{largura}" height="{altura}" role="img" '
           f'aria-label="Nave coletando as estrelas das minhas contribuições no GitHub">',
           f'<rect width="{largura}" height="{altura}" rx="12" fill="#0d1117"/>']

    for _ in range(90):
        svg.append(f'<circle cx="{sorteio.uniform(6, largura - 6):.1f}" '
                   f'cy="{sorteio.uniform(6, altura - 6):.1f}" r="0.6" fill="#8b949e" opacity="0.35"/>')
    for x, y in vazios + [(x, y) for x, y, _ in alvos]:
        svg.append(f'<circle cx="{x}" cy="{y}" r="1.2" fill="#30363d"/>')

    for i, (x, y, nivel) in enumerate(alvos, start=1):
        # "paced" é o padrão do animateMotion: o tempo é proporcional à distância
        t = min(distancias[i] / total, 0.95)
        svg.append(
            f'<path d="{estrela(x, y, RAIO[nivel])}" fill="{COR[nivel]}">'
            f'<animate attributeName="opacity" dur="{DURACAO}s" repeatCount="indefinite" '
            f'values="1;1;0;0;1" keyTimes="0;{t:.4f};{t + 0.008:.4f};0.97;1"/></path>')

    caminho = "M" + "L".join(f"{x},{y}" for x, y in rota)
    svg.append(
        '<g>'
        '<path d="M-7,-3L-18,0L-7,3Z" fill="#ff9e64">'
        '<animate attributeName="opacity" values="1;0.4;1" dur="0.25s" repeatCount="indefinite"/></path>'
        '<path d="M11,0C6,-5 -1,-5 -7,-4L-7,4C-1,5 6,5 11,0Z" fill="#e6edf3"/>'
        '<path d="M-3,-4L-9,-9L-7,-3ZM-3,4L-9,9L-7,3Z" fill="#a78bfa"/>'
        '<circle cx="3" cy="0" r="2" fill="#0d1117"/>'
        f'<animateMotion dur="{DURACAO}s" repeatCount="indefinite" rotate="auto" path="{caminho}"/>'
        '</g>')

    soma = calendario["totalContributions"]
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    legenda = ("prévia com dados de exemplo" if soma is None
               else f"{soma} contribuições no último ano · atualizado em {hoje}")
    svg.append(f'<text x="{largura - 16}" y="{altura - 10}" text-anchor="end" fill="#6e7681" '
               f'font-family="monospace" font-size="11">{legenda}</text></svg>')
    return "\n".join(svg) + "\n"


def main():
    destino = sys.argv[1]
    if "--demo" in sys.argv:
        calendario = exemplo()
    else:
        calendario = buscar(os.environ["USUARIO"], os.environ["GITHUB_TOKEN"])
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    with open(destino, "w", encoding="utf-8") as arquivo:
        arquivo.write(desenhar(calendario))


if __name__ == "__main__":
    main()
