#!/usr/bin/env python3
"""Lê os Indicadores de Trajetória da Educação Superior (Inep) e gera um lote versionado.

Fonte: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/indicadores-de-trajetoria-da-educacao-superior
Os ZIPs (≈80 MB cada) são baixados pelo navegador, porque o servidor do Inep é
instável (HTTP 502 em out/2026), e ficam em data/inep_trajetoria/, fora do git.

Cada ZIP traz uma planilha com uma linha por curso de graduação × ano de
referência (do ano de ingresso da coorte até o ano máximo de acompanhamento).
O lote guarda UMA linha por curso e coorte:
  - as taxas no ano máximo de acompanhamento (TCA, TDA, TAP), que são as finais;
  - a taxa de conclusão no ano previsto de integralização (conclusão "no prazo");
  - as contagens acumuladas (concluintes, desistentes, falecidos).

São dados agregados por curso, publicados pelo Inep: não há dado pessoal.

  python loader/coletar_inep.py      (precisa de openpyxl; só para gerar o lote)
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "data" / "inep_trajetoria"
LOTE = RAIZ / "data" / "inep_indicadores_trajetoria"
PAGINA = "https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/indicadores-de-trajetoria-da-educacao-superior"
ARQUIVOS = {
    2015: ("indicadores_trajetoria_es_2015_2024.zip",
           "https://download.inep.gov.br/informacoes_estatisticas/indicadores_educacionais/indicadores_trajetoria_es_2015_2024.zip"),
    2016: ("indicadores_trajetoria_es_2016-2025.zip",
           "https://download.inep.gov.br/informacoes_estatisticas/indicadores_educacionais/indicadores_trajetoria_es_2016-2025.zip"),
}
CAMPOS = ["ano_ingresso", "ano_referencia", "co_ies", "no_ies", "tp_categoria_administrativa", "tp_organizacao_academica",
          "co_curso", "no_curso", "co_regiao", "co_uf", "co_municipio", "tp_grau_academico", "tp_modalidade_ensino",
          "co_cine_rotulo", "no_cine_rotulo", "co_cine_area_geral", "no_cine_area_geral", "prazo_integralizacao",
          "ano_integralizacao", "prazo_acompanhamento", "qt_ingressante", "qt_concluinte_acum", "qt_desistencia_acum",
          "qt_falecido_acum", "qt_permanencia", "tap", "tca", "tda", "tca_no_prazo"]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def planilha(zip_path: Path) -> tuple[str, bytes]:
    """Devolve (nome, bytes) do .xlsx do ZIP, conferido contra o MD5 publicado junto."""
    with zipfile.ZipFile(zip_path) as z:
        nome = next(n for n in z.namelist() if n.endswith(".xlsx"))
        dados = z.read(nome)
        md5_txt = z.read(next(n for n in z.namelist() if n.startswith("md5_"))).decode("latin-1")
    esperado = re.search(r"([0-9a-f]{32})\s+\*?" + re.escape(nome), md5_txt)
    if not esperado or hashlib.md5(dados).hexdigest() != esperado.group(1):
        raise SystemExit(f"{zip_path.name}: MD5 de {nome} não confere com o publicado pelo Inep")
    return nome, dados


def linhas(dados: bytes):
    import openpyxl  # só o coletor precisa; o loader lê o CSV do lote
    ws = openpyxl.load_workbook(io.BytesIO(dados), read_only=True).active
    it = ws.iter_rows(values_only=True)
    for _ in range(8):  # títulos do Inep antes do cabeçalho técnico (CO_IES, NO_IES...)
        next(it)
    cab = [str(c).strip() for c in next(it)]
    for r in it:
        if r[0] is None or not isinstance(r[0], int):
            continue  # rodapé
        yield dict(zip(cab, r))


def consolidar(coorte: int, registros) -> list[dict]:
    por_curso: dict[tuple, list[dict]] = {}
    for l in registros:
        if l["NU_ANO_INGRESSO"] != coorte:
            raise SystemExit(f"linha da coorte {l['NU_ANO_INGRESSO']} no arquivo da coorte {coorte}")
        por_curso.setdefault((l["CO_IES"], l["CO_CURSO"]), []).append(l)
    saida = []
    for (_, _), anos in por_curso.items():
        anos.sort(key=lambda l: l["NU_ANO_REFERENCIA"])
        maximo = anos[0]["NU_ANO_MAXIMO_ACOMPANHAMENTO"]
        ate = [l for l in anos if l["NU_ANO_REFERENCIA"] <= maximo] or anos
        fim = ate[-1]
        no_prazo = next((l for l in anos if l["NU_ANO_REFERENCIA"] == fim["NU_ANO_INTEGRALIZACAO"]), None)
        num = lambda v: None if v is None else round(float(v), 4)
        saida.append({
            "ano_ingresso": coorte, "ano_referencia": fim["NU_ANO_REFERENCIA"],
            "co_ies": fim["CO_IES"], "no_ies": fim["NO_IES"],
            "tp_categoria_administrativa": fim["TP_CATEGORIA_ADMINISTRATIVA"], "tp_organizacao_academica": fim["TP_ORGANIZACAO_ACADEMICA"],
            "co_curso": fim["CO_CURSO"], "no_curso": fim["NO_CURSO"], "co_regiao": fim["CO_REGIAO"], "co_uf": fim["CO_UF"],
            "co_municipio": fim["CO_MUNICIPIO"], "tp_grau_academico": fim["TP_GRAU_ACADEMICO"], "tp_modalidade_ensino": fim["TP_MODALIDADE_ENSINO"],
            "co_cine_rotulo": fim["CO_CINE_ROTULO"], "no_cine_rotulo": fim["NO_CINE_ROTULO"],
            "co_cine_area_geral": fim["CO_CINE_AREA_GERAL"], "no_cine_area_geral": fim["NO_CINE_AREA_GERAL"],
            "prazo_integralizacao": fim["NU_PRAZO_INTEGRALIZACAO"], "ano_integralizacao": fim["NU_ANO_INTEGRALIZACAO"],
            "prazo_acompanhamento": fim["NU_PRAZO_ACOMPANHAMENTO"], "qt_ingressante": fim["QT_INGRESSANTE"],
            "qt_concluinte_acum": sum(l["QT_CONCLUINTE"] or 0 for l in ate),
            "qt_desistencia_acum": sum(l["QT_DESISTENCIA"] or 0 for l in ate),
            "qt_falecido_acum": sum(l["QT_FALECIDO"] or 0 for l in ate),
            "qt_permanencia": fim["QT_PERMANENCIA"],
            "tap": num(fim["TAP"]), "tca": num(fim["TCA"]), "tda": num(fim["TDA"]),
            "tca_no_prazo": num(no_prazo["TCA"]) if no_prazo else None,
        })
    return saida


def main() -> None:
    LOTE.mkdir(parents=True, exist_ok=True)
    todas, fontes = [], []
    for coorte, (arquivo, url) in ARQUIVOS.items():
        zip_path = BRUTOS / arquivo
        if not zip_path.exists():
            raise SystemExit(f"{zip_path} não encontrado: baixe {url} pelo navegador e salve nessa pasta")
        nome, dados = planilha(zip_path)
        registros = consolidar(coorte, linhas(dados))
        todas += registros
        fontes.append({"coorte": coorte, "arquivo": arquivo, "url": url, "pagina": PAGINA,
                       "sha256_zip": sha256(zip_path), "bytes_zip": zip_path.stat().st_size,
                       "planilha": nome, "md5_planilha_conferido": True, "cursos": len(registros)})
        print(f"coorte {coorte}: {len(registros)} cursos", file=sys.stderr)
    todas.sort(key=lambda r: (r["ano_ingresso"], r["co_ies"], r["co_curso"]))
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CAMPOS, lineterminator="\n")
    w.writeheader()
    w.writerows(todas)
    with (LOTE / "curso_coorte.csv.gz").open("wb") as bruto, gzip.GzipFile(filename="", mode="wb", fileobj=bruto, mtime=0) as gz:
        gz.write(buf.getvalue().encode("utf-8"))
    manifesto = {
        "lote": LOTE.name, "coletado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fonte": "Inep, Indicadores de Trajetória da Educação Superior (dados abertos)",
        "fontes": fontes, "linhas": len(todas),
        "regra": "uma linha por curso e coorte: taxas no ano máximo de acompanhamento; tca_no_prazo no ano previsto de integralização",
        "dado_pessoal": False,
    }
    (LOTE / "MANIFESTO.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    somas = [f"{sha256(LOTE / n)}  {n}" for n in ("curso_coorte.csv.gz", "MANIFESTO.json")]
    (LOTE / "SHA256SUMS.txt").write_text("\n".join(somas) + "\n", encoding="utf-8")
    print(json.dumps({"linhas": len(todas), "fontes": [(f["coorte"], f["cursos"]) for f in fontes]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
