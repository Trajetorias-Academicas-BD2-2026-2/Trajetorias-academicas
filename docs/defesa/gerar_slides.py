#!/usr/bin/env python3
"""Gera docs/defesa/slides-defesa.pdf (16:9) com os números da API do portal.

Os slides leem os mesmos JSON que o portal (trajetorias e observatorio), então não
podem discordar dele. Com o sistema no ar (docker compose up):

  pip install reportlab==4.2.5
  python docs/defesa/gerar_slides.py                      # lê http://localhost:8080/api/...
  python docs/defesa/gerar_slides.py --trajetorias t.json --observatorio o.json
"""

from __future__ import annotations

import argparse
import json
import math
import urllib.request
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

W, H = 960, 540
COR = {k: HexColor(v) for k, v in {
    "noite": "#14213D", "noite2": "#1C2C50", "noite3": "#26385F", "giz": "#F4F6FB", "giz3": "#D5DBE8",
    "claro": "#F4F6FB", "claro2": "#B9C3D9", "escuro": "#14213D", "escuro2": "#4E5B78", "energ": "#FFC145",
    "formado": "#1BA58D", "matric": "#BF8E22", "troca": "#8B74F0", "evasao": "#E8603C", "calouro": "#8C9AB8",
    "vazio": "#33466F", "soft": "#4C8DFF"}.items()}
FONTES = {"normal": "Helvetica", "forte": "Helvetica-Bold", "titulo": "Helvetica-Bold"}


def registrar_fontes() -> None:
    base = Path("/usr/share/fonts/truetype/lato")
    pares = {"normal": "Lato-Regular.ttf", "forte": "Lato-Bold.ttf", "titulo": "Lato-Black.ttf"}
    if all((base / f).exists() for f in pares.values()):
        for nome, arq in pares.items():
            pdfmetrics.registerFont(TTFont(f"Lato-{nome}", str(base / arq)))
            FONTES[nome] = f"Lato-{nome}"


def ler(fonte: str) -> dict:
    if fonte.startswith("http"):
        with urllib.request.urlopen(fonte, timeout=30) as r:
            return json.load(r)
    return json.loads(Path(fonte).read_text(encoding="utf-8"))


def pct(x: float | None, casas: int = 0) -> str:
    """Percentual com arredondamento meio-para-cima, como o round() do PostgreSQL."""
    if x is None:
        return "–"
    from decimal import ROUND_HALF_UP, Decimal
    v = (Decimal(str(x)) * 100).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    return f"{v}%".replace(".", ",")


def fmt(n: float | None) -> str:
    return "–" if n is None else f"{round(n):,}".replace(",", ".")


# ---------------------------------------------------------------- desenho
class Deck:
    def __init__(self, caminho: Path):
        self.c = canvas.Canvas(str(caminho), pagesize=(W, H))
        self.c.setTitle("Trajetórias Acadêmicas UnB · Defesa final · Squad G2")
        self.c.setAuthor("Squad G2 · Sistemas de Banco de Dados 2 · FCTE/UnB")
        self.n = 0

    def slide(self, fundo: str = "noite", marca: str | None = None):
        if self.n:
            self.c.showPage()
        self.n += 1
        self.escuro = fundo != "giz"
        self.c.setFillColor(COR[fundo])
        self.c.rect(0, 0, W, H, stroke=0, fill=1)
        tinta = COR["claro2"] if self.escuro else COR["escuro2"]
        self.c.setFillColor(tinta)
        self.c.setFont(FONTES["normal"], 10)
        self.c.drawRightString(W - 36, 20, f"Trajetórias Acadêmicas UnB · Squad G2 · {self.n}")
        if marca:
            self.c.setFillColor(COR["energ"])
            self.c.circle(50, H - 48, 13, stroke=0, fill=1)
            self.c.setFillColor(COR["noite"])
            self.c.setFont(FONTES["titulo"], 12)
            num, _, rot = marca.partition(" ")
            self.c.drawCentredString(50, H - 52, num)
            self.c.setFillColor(tinta)
            self.c.setFont(FONTES["forte"], 13)
            self.c.drawString(72, H - 52, rot)

    def texto(self, x, y, w, html, tam=16, fonte="normal", cor=None, entrelinha=None, alinhar=0):
        cor = cor or (COR["claro"] if self.escuro else COR["escuro"])
        estilo = ParagraphStyle("p", fontName=FONTES[fonte], fontSize=tam, leading=entrelinha or tam * 1.22,
                                textColor=cor, alignment=alinhar)
        p = Paragraph(html, estilo)
        _, h = p.wrap(w, H)
        p.drawOn(self.c, x, y - h)
        return y - h

    def titulo(self, html, y=H - 80, w=820, tam=36):
        return self.texto(50, y, w, html, tam=tam, fonte="titulo", entrelinha=tam * 1.08)

    # ícones (equivalentes aos símbolos do portal)
    def aluno(self, x, y, s, cor):
        c = self.c
        c.setFillColor(cor)
        c.circle(x + s * .5, y + s * .73, s * .18, stroke=0, fill=1)
        p = c.beginPath()
        p.moveTo(x + s * .14, y)
        p.curveTo(x + s * .14, y + s * .36, x + s * .86, y + s * .36, x + s * .86, y)
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    def capelo(self, x, y, s, cor):
        c = self.c
        c.setFillColor(cor)
        p = c.beginPath()
        p.moveTo(x + s * .5, y + s * .9)
        p.lineTo(x + s * .02, y + s * .66)
        p.lineTo(x + s * .5, y + s * .43)
        p.lineTo(x + s * .98, y + s * .66)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        p = c.beginPath()
        p.moveTo(x + s * .2, y + s * .53)
        p.lineTo(x + s * .2, y + s * .3)
        p.curveTo(x + s * .2, y + s * .12, x + s * .8, y + s * .12, x + s * .8, y + s * .3)
        p.lineTo(x + s * .8, y + s * .53)
        p.lineTo(x + s * .5, y + s * .39)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        c.rect(x + s * .88, y + s * .3, s * .05, s * .36, stroke=0, fill=1)
        c.circle(x + s * .905, y + s * .28, s * .06, stroke=0, fill=1)

    def livro(self, x, y, s, cor):
        c = self.c
        c.setFillColor(cor)
        c.roundRect(x + s * .08, y + s * .15, s * .4, s * .66, s * .06, stroke=0, fill=1)
        c.roundRect(x + s * .52, y + s * .15, s * .4, s * .66, s * .06, stroke=0, fill=1)

    def troca(self, x, y, s, cor):
        c = self.c
        c.setFillColor(cor)
        for yy, dirx in ((.66, 1), (.32, -1)):
            p = c.beginPath()
            x0, x1 = (x + s * .12, x + s * .72) if dirx > 0 else (x + s * .88, x + s * .28)
            p.moveTo(x0, y + s * (yy + .06)); p.lineTo(x1, y + s * (yy + .06)); p.lineTo(x1, y + s * (yy + .16))
            p.lineTo(x + s * (.92 if dirx > 0 else .08), y + s * yy); p.lineTo(x1, y + s * (yy - .16))
            p.lineTo(x1, y + s * (yy - .06)); p.lineTo(x0, y + s * (yy - .06)); p.close()
            c.drawPath(p, stroke=0, fill=1)

    def porta(self, x, y, s, cor):
        c = self.c
        c.setFillColor(cor)
        c.setFillAlpha(.55)
        c.rect(x + s * .1, y + s * .08, s * .44, s * .84, stroke=0, fill=1)
        c.setFillAlpha(1)
        p = c.beginPath()
        p.moveTo(x + s * .54, y + s * .44); p.lineTo(x + s * .75, y + s * .44); p.lineTo(x + s * .75, y + s * .3)
        p.lineTo(x + s * .97, y + s * .5); p.lineTo(x + s * .75, y + s * .7); p.lineTo(x + s * .75, y + s * .56)
        p.lineTo(x + s * .54, y + s * .56); p.close()
        c.drawPath(p, stroke=0, fill=1)

    def icone(self, nome, x, y, s, cor):
        getattr(self, nome)(x, y, s, cor)

    def fileira(self, x, y, s, valor, icone="capelo", cor="formado"):
        """10 ícones; a parte colorida é o valor (0..1), como no portal."""
        c = self.c
        for i in range(10):
            self.icone(icone, x + i * s * 1.12, y, s, COR["vazio"] if self.escuro else COR["giz3"])
        c.saveState()
        p = c.beginPath()
        p.rect(x, y - 2, valor * 10 * s * 1.12, s + 4)
        c.clipPath(p, stroke=0, fill=0)
        for i in range(10):
            self.icone(icone, x + i * s * 1.12, y, s, COR[cor])
        c.restoreState()

    def barra(self, x, y, w, h, partes):
        """Barra empilhada com 2 pt de vão entre os segmentos."""
        cx = x
        for v, cor in partes:
            if v <= 0:
                continue
            seg = max(w * v - 2, 1)
            self.c.setFillColor(COR[cor])
            self.c.roundRect(cx, y, seg, h, 3, stroke=0, fill=1)
            if v >= .09:
                self.c.setFillColor(COR["claro"])
                self.c.setFont(FONTES["forte"], 10)
                self.c.drawCentredString(cx + seg / 2, y + h / 2 - 3.5, pct(v))
            cx += w * v

    def caixa(self, x, y, w, h, titulo, corpo, cor="noite2"):
        self.c.setFillColor(COR[cor])
        self.c.roundRect(x, y, w, h, 12, stroke=0, fill=1)
        self.texto(x + 14, y + h - 12, w - 28, f"<b>{titulo}</b>", tam=13, fonte="forte", cor=COR["claro"])
        self.texto(x + 14, y + h - 34, w - 28, corpo, tam=10.5, cor=COR["claro2"], entrelinha=13.5)

    def numero(self, x, y, valor, rotulo, cor="claro", tam=44, w=200):
        self.c.setFillColor(COR[cor])
        self.c.setFont(FONTES["titulo"], tam)
        self.c.drawString(x, y, valor)
        self.texto(x, y - 10, w, rotulo, tam=12, cor=COR["claro2"] if self.escuro else COR["escuro2"])

    def salvar(self):
        self.c.save()


def cem(r: dict) -> list[int]:
    chaves = ["taxa_conclusao", "taxa_ainda_matriculados", "taxa_troca_de_curso", "taxa_evasao"]
    brutos = [(r.get(k) or 0) * 100 for k in chaves]
    base = [math.floor(v) for v in brutos]
    falta = 100 - sum(base)
    for _, i in sorted(((v - math.floor(v), i) for i, v in enumerate(brutos)), reverse=True):
        if falta <= 0:
            break
        base[i] += 1
        falta -= 1
    return base


def main() -> None:
    raiz = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--trajetorias", default="http://localhost:8080/api/trajetorias")
    ap.add_argument("--observatorio", default="http://localhost:8080/api/observatorio")
    ap.add_argument("--saida", default=str(raiz / "slides-defesa.pdf"))
    a = ap.parse_args()
    registrar_fontes()
    T, O = ler(a.trajetorias), ler(a.observatorio)
    m = T["meta"]
    rec = {(r["escopo"], r["escopo_id"], r["dimensao"], r["categoria"]): r for r in T["recorte"]}
    unb = rec[("unb", "unb", "total", "Todos")]
    q = cem(unb)
    tempo = [l for l in T["tempo"] if l["escopo"] == "unb"]
    ate10 = next(l for l in tempo if l["semestres"] == 10)["parcela_ate"]
    mediana = next(l for l in tempo if l["parcela_ate"] >= .5)["semestres"]
    grupos = {r["categoria"]: r for (e, i, d, cat), r in rec.items() if e == "unb" and d == "grupo_cota" and not r["suprimido"]}
    cot = [g for k, g in grupos.items() if k not in ("Ampla concorrência", "Não informado")]
    cot_base = sum(g["base"] for g in cot)
    cotistas = sum(g["formados"] for g in cot) / cot_base
    ampla = grupos["Ampla concorrência"]["taxa_conclusao"]
    pan = {(l["ano_ingresso"], l["grupo"]): l for l in T.get("inep_panorama", []) if l["area"] == "Todas as áreas"}
    coorte = max(k[0] for k in pan)
    pu, pf, pb = (pan[(coorte, g)] for g in ("UnB", "Federais (sem a UnB)", "Brasil (sem a UnB)"))
    nossa = next(l for l in T["coortes"] if l["escopo"] == "unb" and l["ano_ingresso"] == coorte)["taxa_conclusao"]
    cursos = {c["sk"]: c for c in T["cursos"]}
    inep_ex = {}
    for l in T.get("inep", []):
        c = cursos.get(l["curso_sk"])
        if c and l["ano_ingresso"] == coorte and c["nome"] in ("ENGENHARIA DE SOFTWARE", "MEDICINA", "DIREITO"):
            inep_ex.setdefault(c["nome"].title().replace(" De ", " de "), {})[l["grupo"]] = l["taxa_conclusao"]
    serie = {(s["curso_codigo"], s["semestre"]): s["vagas_reservadas"] for s in O["serie"]}
    nomes_fcte = {"FGA_SOFT": "Software", "FGA_AERO": "Aeroespacial", "FGA_AUTO": "Automotiva", "FGA_ELET": "Eletrônica", "FGA_ENERG": "Energia"}
    suprimidos = sum(1 for r in T["recorte"] + T["coortes"] if r["suprimido"])

    d = Deck(Path(a.saida))
    # 1 capa
    d.slide("noite")
    for i, (x, y, s, cor) in enumerate([(640, 380, 70, "energ"), (760, 300, 90, "formado"), (600, 210, 56, "troca"), (820, 430, 50, "soft"), (700, 120, 64, "energ")]):
        d.capelo(x, y, s, COR[cor])
    d.texto(50, 470, 520, "Sistemas de Banco de Dados 2 · FCTE/UnB · Defesa final · 02/12/2026", tam=13, cor=COR["claro2"])
    fim = d.texto(50, 440, 560, "Trajetórias Acadêmicas UnB", tam=48, fonte="titulo")
    d.texto(50, fim - 18, 560, f"Cem calouros entram na UnB. <font color='#FFC145'>Quantos saem de canudo na mão?</font>", tam=26, fonte="forte")
    d.texto(50, 200, 560, "Squad G2: Ana Joyce · Gustavo Alves · Gabriel Lima da Silva · Nathan Abreu · Guilherme Evangelista · Angélica Campos · Davi Araújo", tam=13, cor=COR["claro2"])
    d.texto(50, 130, 560, "Portal: trajetorias-academicas-bd2-2026-2.github.io/Trajetorias-academicas", tam=12, cor=COR["energ"])

    # 2 a pergunta
    d.slide("giz", "1 A pergunta")
    d.titulo("Quem entra na UnB, se forma? Em quanto tempo? E nas outras universidades?")
    for i, (t, corpo) in enumerate([
        ("Quem pergunta", "Coordenações de curso, que planejam oferta e acompanham evasão; futuros e atuais estudantes, que querem saber o que esperar."),
        ("Com que dados", f"Dados Abertos da UnB (SIGRA + SIGAA): {fmt(m['vinculos'])} trajetórias reais de quem entrou de {m['primeira_coorte']} a {m['ultima_coorte']}. Inep: Indicadores de Trajetória de todo o país. SIGAA: vagas reservadas nas engenharias da FCTE."),
        ("O que o portal entrega", "Conclusão, evasão, troca de curso e tempo até o diploma por curso, campus e departamento; por cota, ingresso e perfil; comparação com federais e Brasil; a história das reservas da FCTE.")]):
        d.caixa(50 + i * 295, 120, 275, 220, t, corpo)
    d.texto(50, 92, 860, "O projeto nasceu como Trajetórias Acadêmicas, passou pelas reservas da FCTE quando o SIGAA não deu dado de alunos (E1) e voltou ao nome dele quando achamos os Dados Abertos da UnB (ADR-0008).", tam=12, cor=COR["escuro2"])

    # 3 a turma de 100
    d.slide("noite", "2 Oito anos depois")
    d.titulo(f"{q[0]} colaram grau. <font color='#FFC145'>{q[3]} deixaram a UnB.</font>", w=520)
    nomes = [("capelo", "formado", "Colaram grau"), ("livro", "matric", "Ainda estudam"), ("troca", "troca", "Trocaram de curso"), ("porta", "evasao", "Deixaram a UnB")]
    seq = [i for i, n in enumerate(q) for _ in range(n)]
    for k in range(100):
        ic, cor, _ = nomes[seq[k]]
        d.icone(ic, 560 + (k % 10) * 36, 420 - (k // 10) * 36, 30, COR[cor])
    for i, (ic, cor, rot) in enumerate(nomes):
        y = 330 - i * 52
        d.icone(ic, 50, y, 32, COR[cor])
        d.c.setFillColor(COR["claro"]); d.c.setFont(FONTES["titulo"], 30); d.c.drawString(96, y + 4, str(q[i]))
        d.texto(150, y + 28, 300, rot, tam=15, fonte="forte")
    d.texto(50, 110, 460, f"Turmas que entraram de {m['primeira_coorte']} a {m['ultima_coorte_madura']}, com pelo menos oito anos de UnB na data dos dados (15/07/2024). As taxas reais arredondadas para 100 pessoas.", tam=11.5, cor=COR["claro2"])

    # 4 campi
    d.slide("noite2", "2 Quatro campi")
    d.titulo("Uma universidade, quatro histórias")
    linhas = [("UnB", unb)] + [(cp, rec[("campus", cp, "total", "Todos")]) for cp in ("Darcy Ribeiro", "Ceilândia", "Gama", "Planaltina")]
    for i, (nome, r) in enumerate(linhas):
        y = 360 - i * 52
        d.texto(50, y + 26, 160, f"<b>{nome}</b>", tam=15, fonte="forte")
        d.texto(50, y + 6, 160, f"{fmt(r['base'])} calouros · {str(r['mediana_semestres_ate_formar']).replace('.0', '')} sem.", tam=10, cor=COR["claro2"])
        d.barra(220, y, 690, 26, [(r["taxa_conclusao"], "formado"), (r["taxa_ainda_matriculados"], "matric"), (r["taxa_troca_de_curso"], "troca"), (r["taxa_evasao"], "evasao")])
    for i, (ic, cor, rot) in enumerate(nomes):
        d.icone(ic, 220 + i * 170, 70, 18, COR[cor])
        d.texto(244 + i * 170, 86, 140, rot, tam=11, cor=COR["claro2"])

    # 5 tempo e cotas
    d.slide("giz", "3 O tempo e as cotas")
    d.titulo(f"Só {round(ate10 * 100)} de cada 100 formados pegam o diploma em até 10 semestres", w=880, tam=30)
    maxp = max(l["parcela_no_semestre"] for l in tempo)
    for i, l in enumerate(tempo):
        h = l["parcela_no_semestre"] / maxp * 170
        d.c.setFillColor(COR["formado"] if l["semestres"] <= 10 else COR["giz3"])
        d.c.roundRect(50 + i * 28, 150, 22, h, 3, stroke=0, fill=1)
        d.c.setFillColor(COR["escuro2"]); d.c.setFont(FONTES["normal"], 9)
        d.c.drawCentredString(61 + i * 28, 136, "até 6" if l["semestres"] == 6 else ("20+" if l["semestres"] == 20 else str(l["semestres"])))
    d.texto(50, 120, 420, f"Semestres até o diploma. Metade leva {mediana} ou mais. A maioria dos cursos é planejada para 8 a 10.", tam=11.5, cor=COR["escuro2"])
    d.texto(520, 390, 400, "<b>Cotistas e ampla concorrência</b>", tam=16, fonte="forte")
    for i, (rot, v) in enumerate([("Ampla concorrência", ampla), ("Todos os cotistas", cotistas)]):
        y = 320 - i * 70
        d.texto(520, y + 46, 260, rot, tam=12, cor=COR["escuro2"])
        d.fileira(520, y, 28, v)
        d.c.setFillColor(COR["escuro"]); d.c.setFont(FONTES["titulo"], 22); d.c.drawString(850, y + 5, pct(v))
    d.texto(520, 175, 400, f"Entre os cotistas, {round(cotistas * 100)} de cada 100 colaram grau; na ampla concorrência, {round(ampla * 100)}. Comparação descritiva: a Lei de Cotas é de 2013 e seus cotistas estão nas turmas mais novas.", tam=11.5, cor=COR["escuro2"])

    # 6 inep panorama
    d.slide("giz", "4 Fora da UnB")
    d.titulo(f"A UnB forma {round(pu['taxa_conclusao'] * 100)} de cada 100. As federais, {round(pf['taxa_conclusao'] * 100)}. O Brasil, {round(pb['taxa_conclusao'] * 100)}.", w=880, tam=30)
    for i, (rot, l) in enumerate([("UnB", pu), ("Outras federais", pf), ("Brasil, sem a UnB", pb)]):
        y = 330 - i * 70
        d.texto(50, y + 34, 200, f"<b>{rot}</b>", tam=15, fonte="forte")
        d.texto(50, y + 14, 200, f"{fmt(l['cursos'])} cursos · {fmt(l['ingressantes'])} calouros", tam=10, cor=COR["escuro2"])
        d.fileira(260, y, 30, l["taxa_conclusao"])
        d.c.setFillColor(COR["escuro"]); d.c.setFont(FONTES["titulo"], 22); d.c.drawString(610, y + 6, pct(l["taxa_conclusao"], 1))
        d.c.setFont(FONTES["forte"], 13); d.c.setFillColor(COR["matric"]); d.c.drawString(730, y + 14, f"no prazo: {pct(l['taxa_conclusao_no_prazo'], 1)}")
        d.c.setFillColor(COR["evasao"]); d.c.drawString(730, y - 4, f"desistiram: {pct(l['taxa_desistencia'], 1)}")
    d.texto(50, 120, 860, f"Inep, Indicadores de Trajetória, calouros de {coorte} acompanhados até o fim do prazo do curso; presencial, bacharelado e licenciatura; taxas ponderadas. A UnB forma mais e perde menos alunos, <b>mas forma menos no prazo previsto</b>. Para o Inep, desistência inclui trocar de curso.", tam=11.5, cor=COR["escuro2"])

    # 7 inep exemplos e régua
    d.slide("noite", "4 O mesmo curso, em todo o país")
    d.titulo(f"A régua confere: {pct(pu['taxa_conclusao'], 1)} pelo Inep, {pct(nossa, 1)} pelos dados da UnB", w=880, tam=28)
    for i, (curso, g) in enumerate(sorted(inep_ex.items())):
        y = 330 - i * 75
        d.texto(50, y + 30, 230, f"<b>{curso}</b>", tam=15, fonte="forte")
        for j, (grp, cor) in enumerate([("UnB (Inep)", "formado"), ("Federais", "soft"), ("Brasil", "calouro")]):
            v = g.get(grp)
            if v is None:
                continue
            d.c.setFillColor(COR[cor]); d.c.roundRect(290, y + 14 - j * 16, 500 * v, 12, 3, stroke=0, fill=1)
            d.c.setFillColor(COR["claro"]); d.c.setFont(FONTES["normal"], 10); d.c.drawString(296 + 500 * v, y + 15 - j * 16, f"{grp.replace(' (Inep)', '')} {pct(v)}")
    d.texto(50, 120, 860, f"Calouros de {coorte}. \"Mesmo curso\" = mesmo rótulo CINE, grau e modalidade, em grupos com 3 cursos ou mais. 110 cursos da UnB comparados, ligados pelo código e-MEC do cadastro oficial, nunca pelo nome.", tam=11.5, cor=COR["claro2"])

    # 8 reservas fcte
    d.slide("noite2", "5 A história das reservas (FCTE)")
    d.titulo("Quantos lugares a UnB guarda para cada engenharia do Gama?", w=880, tam=30)
    maxv = max(v for v in serie.values())
    for i, (cod, nome) in enumerate(nomes_fcte.items()):
        a0, a1 = serie.get((cod, "2022.1"), 0), serie.get((cod, "2026.1"), 0)
        y = 340 - i * 46
        d.texto(50, y + 22, 150, f"<b>{nome}</b>", tam=14, fonte="forte")
        d.c.setFillColor(COR["calouro"]); d.c.roundRect(200, y + 10, 560 * a0 / maxv + 2, 12, 3, stroke=0, fill=1)
        d.c.setFillColor(COR["energ"]); d.c.roundRect(200, y - 6, 560 * a1 / maxv + 2, 12, 3, stroke=0, fill=1)
        d.c.setFillColor(COR["claro"]); d.c.setFont(FONTES["forte"], 11)
        d.c.drawString(770, y + 2, f"{fmt(a0)} para {fmt(a1)}")
    d.texto(200, 100, 600, "Cinza: 1º semestre de 2022 · Amarelo: 1º semestre de 2026. Vagas reservadas nas obrigatórias do currículo de referência (SIGAA). Lugar guardado não é aluno matriculado.", tam=11.5, cor=COR["claro2"])

    # 9 arquitetura
    d.slide("noite", "6 Como o dado chega")
    d.titulo("Três fontes, um banco, uma camada testada")
    caixas = [("Fontes", "SIGAA (reservas) · Dados Abertos da UnB (trajetórias) · Inep (Indicadores de Trajetória)"),
              ("Lotes versionados", "CSV com SHA-256 no git; coleta minimiza dado pessoal; reprodutível offline (ADR-0004)"),
              ("PostgreSQL", "public · trajetoria · inep; insert-only por lote; 19 migrações"),
              ("dbt", "snapshot SCD 2, estrela, marts com supressão k = 10, camada semântica"),
              ("Consumo", "portal em cenas + história das reservas; JSON no GitHub Pages")]
    for i, (t, corpo) in enumerate(caixas):
        d.caixa(50 + i * 176, 220, 160, 170, t, corpo, cor="noite3" if i % 2 else "noite2")
        if i < 4:
            d.c.setFillColor(COR["energ"]); p = d.c.beginPath(); xx = 50 + i * 176 + 162
            p.moveTo(xx, 312); p.lineTo(xx + 12, 305); p.lineTo(xx, 298); p.close(); d.c.drawPath(p, stroke=0, fill=1)
    d.caixa(226, 90, 336, 100, "E2 · armazenamento aberto", "Parquet zstd particionado + Delta Lake; CDC por outbox transacional com MERGE idempotente (at-least-once, efeito exactly-once).", cor="noite2")
    d.caixa(578, 90, 332, 100, "Orquestração", "Script com retry e cron; GitHub Actions roda todos os testes e só publica se passarem.", cor="noite2")

    # 10 qualidade
    d.slide("giz", "6 Como o número é garantido")
    d.titulo("Testes em cada camada, e o pipeline para quando algo falha")
    for i, (v, r) in enumerate([("72", "testes dbt: esquema, unicidade, relações, volume, supressão, contas"), ("31", "testes de origem: esquema, volume, calendário, trajetórias, Inep"),
                                ("17", "verificações de acesso: RLS por curso, coluna bloqueada, painel sem microdado"), ("558", "comparações de consistência entre MetricFlow, mart e painel")]):
        d.c.setFillColor(COR["formado"]); d.c.setFont(FONTES["titulo"], 46); d.c.drawString(50 + i * 225, 300, v)
        d.texto(50 + i * 225, 290, 200, r, tam=12, cor=COR["escuro2"])
    d.texto(50, 170, 860, "<b>Retry com o banco derrubado</b>: o grafo repete e segue, ou desiste e para. <b>Backfill</b> de um semestre sem tocar os outros. <b>EXPLAIN (ANALYZE, BUFFERS)</b>: a consulta das reservas caiu de 5.721 para 188 buffers. <b>Reprocessar não duplica</b>: lote idêntico não insere nada; lote com o mesmo nome e outro conteúdo é recusado.", tam=13, cor=COR["escuro"])

    # 11 proteção de dados
    d.slide("noite", "7 Proteção de dados")
    d.titulo(f"Nenhum grupo com menos de {m['k_minimo']} alunos aparece")
    for i, (t, corpo) in enumerate([
        ("Na coleta", "Código do aluno vira hash; nascimento vira faixa etária; auxílios viram sim/não; nomes de coordenadores saem; brutos ficam fora do git."),
        ("No banco", "Schema próprio sem acesso do consumo; insert-only; teste falha se surgir coluna de nome, nascimento, CPF ou matrícula."),
        ("Na camada analítica", f"Supressão k = {m['k_minimo']} em toda contagem e taxa: {fmt(suprimidos)} grupos suprimidos só no que o portal publica. Teste dbt e checagem no CI antes de publicar."),
        ("No consumo", "O papel do painel lê só marts agregados; recebe permission denied no fato com o microdado (V016).")]):
        d.caixa(50 + i * 220, 170, 205, 200, t, corpo, cor="noite2" if i % 2 == 0 else "noite3")
    d.texto(50, 135, 860, "Docentes (reservas): nome bloqueado por coluna, descarte por pseudonimização em 30/06/2027, e a recarga do lote continua funcionando depois do descarte. Sal da pseudonimização público: o projeto é aberto e reprodutível.", tam=11.5, cor=COR["claro2"])

    # 12 decisões
    d.slide("giz", "8 As decisões")
    d.titulo("Sete decisões vigentes, todas com gatilho")
    adrs = [("0003", "Reservas por curso insert-only, currículo versionado"), ("0004", "Lote versionado com SHA-256 em vez de raspar a cada carga"),
            ("0005", "Lote idempotente + CDC por outbox; Delta Lake, não Debezium"), ("0006", "Estrela em dbt, fato por turma × curso, script + cron"),
            ("0007", "Camada semântica e cópia publicada no Pages"), ("0008", "Trajetórias de toda a UnB, minimizadas, comparadas ao Inep"),
            ("0009", "Retirar a Pauta: itens sobre semestres encerrados, sem previsto para comparar")]
    for i, (n, t) in enumerate(adrs):
        y = 380 - i * 36
        d.c.setFillColor(COR["energ"]); d.c.roundRect(50, y - 4, 54, 24, 6, stroke=0, fill=1)
        d.c.setFillColor(COR["escuro"]); d.c.setFont(FONTES["titulo"], 12); d.c.drawCentredString(77, y + 3, n)
        d.texto(118, y + 16, 780, t, tam=14, cor=COR["escuro"])
    d.texto(50, 110, 860, "Substituídos: 0001 (lotação, sem dado público) e 0002 (raspar com navegador). A opção nula ganhou com número três vezes: recarga × Kafka, cron × Airflow, arquivo × servidor.", tam=11.5, cor=COR["escuro2"])

    # 13 limites
    d.slide("noite2", "9 Limites")
    d.titulo("O que os números não dizem")
    for i, t in enumerate([
        "A situação dos alunos é a de 15/07/2024: a UnB ainda não publicou um retrato mais novo ligável aos anteriores.",
        "Só o ano de ingresso é publicado: o tempo até o diploma tem erro de até um semestre.",
        "Por que alguém saiu, e para onde foi: a forma de saída diz como o vínculo terminou, não o motivo.",
        "Para o Inep, desistência inclui trocar de curso na mesma instituição; por isso a comparação usa a régua do Inep dos dois lados.",
        "Reservas não são ocupação: a série de vagas ocupadas não é pública (ADR-0003)."]):
        d.c.setFillColor(COR["energ"]); d.c.circle(58, 382 - i * 50, 4, stroke=0, fill=1)
        d.texto(74, 392 - i * 50, 840, t, tam=15)

    # 14 fecho
    d.slide("noite")
    for x, y, s, cor in [(700, 330, 80, "formado"), (800, 250, 60, "energ"), (640, 200, 50, "troca")]:
        d.capelo(x, y, s, COR[cor])
    d.texto(50, 420, 560, "Um futuro calouro vê, num só lugar, quanto tempo leva e quantos chegam ao fim do curso que escolheu.", tam=28, fonte="titulo")
    d.texto(50, 250, 560, "<b>Próximos passos:</b> lote novo quando a UnB atualizar os Dados Abertos; pedido via LAI da oferta prevista e da ocupação de turmas; edições novas do Inep.", tam=14, cor=COR["claro2"])
    d.texto(50, 160, 600, "Portal: trajetorias-academicas-bd2-2026-2.github.io/Trajetorias-academicas<br/>Documentação: trajetorias-academicas-bd2-2026-2.github.io/documentation<br/>Código: github.com/Trajetorias-Academicas-BD2-2026-2", tam=12, cor=COR["energ"], entrelinha=18)
    d.salvar()
    print(f"{d.n} slides em {a.saida}")


if __name__ == "__main__":
    main()
