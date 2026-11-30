#!/usr/bin/env python3
"""Coleta as trajetórias discentes da UnB nos Dados Abertos e gera um lote minimizado.

Fonte: https://dados.unb.br (CKAN da UnB), licença CC-BY.
  - SIGRA.csv  graduação no sistema antigo: quem ingressou de 2010 a 2020 e saiu
               antes da migração para o SIGAA, com forma e semestre de saída;
  - SIGAA.csv  graduação no sistema atual: ingressos de 2011 a 2024, com o status
               atual (ativo, concluído, cancelado, trancado) e a data do diploma;
  - curso_graduacao.csv  cadastro de cursos: campus, unidade, área, grau, turno,
               código do curso no Inep.

Proteção de dados (LGPD, ver docs/lgpd.md) — aplicada AQUI, antes de qualquer
coisa ir para o repositório ou para o banco:
  - o código do aluno (pseudônimo publicado pela UnB) vira um hash SHA-256 com
    um sal PÚBLICO e fixo (SAL_PADRAO): qualquer pessoa regenera o mesmo lote.
    O sal não é segredo de propósito (ADR-0008): o arquivo da UnB já é público e
    traz MAIS detalhe que o lote (data de nascimento, auxílios), então ligar o
    lote a ele não revela nada novo. A proteção real é a minimização abaixo e a
    supressão de grupos pequenos na camada analítica;
  - a data de nascimento vira faixa etária no ingresso;
  - os auxílios estudantis (uma linha por auxílio no SIGAA) viram um único
    sim/não "recebeu assistência estudantil";
  - os nomes dos coordenadores do cadastro de cursos não entram;
  - os arquivos brutos ficam em data/brutos/ (fora do git), só para auditoria.

Saída: data/<lote>/ com cursos.csv, vinculos.csv.gz, MANIFESTO.json e
SHA256SUMS.txt. O lote é determinístico para a mesma entrada e o mesmo sal.

  python loader/coletar_trajetorias.py             baixa e gera o lote
  python loader/coletar_trajetorias.py --sem-baixar usa os brutos já baixados
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trajetorias_regras as R  # noqa: E402

BASE = "https://dados.unb.br/dataset"
FONTES = {
    "SIGRA.csv": f"{BASE}/5422b7d5-9bbf-47b8-9e94-5e29e5ab22e9/resource/095bf52c-9e71-4742-bbef-4c76c3c1979f/download/sigra.csv",
    "SIGAA.csv": f"{BASE}/5422b7d5-9bbf-47b8-9e94-5e29e5ab22e9/resource/abad7f5d-0c5b-463f-b604-aaaadf99b6f6/download/sigaa.csv",
    "curso_graduacao.csv": f"{BASE}/cbae3cab-650f-487e-b936-0a5576ff757b/resource/0ba5ceeb-63e0-4c96-8251-cb9751fcd874/download/curso_graduacao.csv",
}
PAGINAS = {
    "SIGRA.csv": "https://dados.unb.br/dataset/dados-referente-aos-alunos-de-graduacao-pos-graduacao-latu-sensu-mestrado-e-doutorado",
    "SIGAA.csv": "https://dados.unb.br/dataset/dados-referente-aos-alunos-de-graduacao-pos-graduacao-latu-sensu-mestrado-e-doutorado",
    "curso_graduacao.csv": "https://dados.unb.br/dataset/cursos-de-graduacao",
}
# O conjunto de discentes foi atualizado no portal em 17/06/2025 (nome do lote), mas
# SIGRA.csv e SIGAA.csv são de 15/07/2024: é a data em que a situação de cada aluno foi
# retratada (por isso 2024 só tem os ingressantes de 2024.1). Os arquivos de 2025
# (ativos 2025.1, concluintes 2024–2025) trazem nome e CPF e não se ligam a estes.
LOTE_PADRAO = "trajetorias_unb_2025-06-17"
# Sal público e versionado: mudar o sal muda todos os id_vinculo, então só muda junto com um lote novo.
SAL_PADRAO = "trajetorias-unb:pseudonimo:v1"
RETRATO_EM = "2024-07-15"

CAMPOS_CURSO = ["id_curso", "nome", "nome_chave", "campus", "unidade_responsavel", "area_conhecimento",
                "grau_academico", "modalidade", "turno", "codigo_inep", "situacao"]
CAMPOS_VINCULO = ["id_vinculo", "fonte", "curso_nome", "curso_chave", "campus", "unidade_origem",
                  "ano_ingresso", "forma_ingresso", "forma_ingresso_original", "cota", "grupo_cota",
                  "sexo", "raca_cor", "faixa_etaria", "assistencia_estudantil", "desfecho",
                  "motivo_saida", "ano_saida", "periodo_saida", "saida_aproximada", "semestres_cursados"]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with caminho.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def baixar(destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, url in FONTES.items():
        print(f"baixando {nome} ...", file=sys.stderr)
        r = requests.get(url, timeout=300)
        r.raise_for_status()
        if r.content[:15].lower().startswith(b"<!doctype html") or len(r.content) < 1000:
            raise SystemExit(f"{nome}: o portal devolveu HTML ou arquivo vazio, não o CSV")
        (destino / nome).write_bytes(r.content)


def ler(caminho: Path, sep: str) -> list[dict]:
    with caminho.open(encoding="utf-8-sig", newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in linha.items() if k} for linha in csv.DictReader(f, delimiter=sep)]


def pseudonimo(sal: str, *partes: str) -> str:
    return hashlib.sha256((sal + "|" + "|".join(partes)).encode()).hexdigest()[:20]


def cursos(brutos: Path) -> list[dict]:
    saida = []
    for c in ler(brutos / "curso_graduacao.csv", ","):
        if c.get("nivel_ensino") not in ("NULL", "", "GRADUAÇÃO", "Graduação"):
            continue
        saida.append({
            "id_curso": c["id_curso"], "nome": c["nome"], "nome_chave": R.chave_curso(c["nome"]),
            "campus": R.campus(c["campus"]) if c["campus"] != "DARCY RIBEIRO" else R.CAMPUS_PADRAO,
            "unidade_responsavel": c["unidade_responsavel"], "area_conhecimento": c["area_conhecimento"],
            "grau_academico": c["grau_academico"], "modalidade": c["modalidade_educacao"], "turno": c["turno"],
            "codigo_inep": "" if c["codigo_inep"] in ("NULL", "null") else c["codigo_inep"],
            "situacao": c["situacao_curso"],
        })
    return sorted(saida, key=lambda c: int(c["id_curso"]))


def vinculo_base(sal: str, fonte: str, l: dict, ano: int, unidade: str) -> dict:
    return {
        "id_vinculo": pseudonimo(sal, fonte, l["aluno"], R.chave_curso(l["curso"]), str(ano)),
        "fonte": fonte, "curso_nome": l["curso"], "curso_chave": R.chave_curso(l["curso"]),
        "campus": R.campus(unidade), "unidade_origem": unidade, "ano_ingresso": ano,
        "forma_ingresso": R.forma_ingresso(l["forma_ingresso"]), "forma_ingresso_original": l["forma_ingresso"],
        "cota": R.cota(l["cota_ingresso"]), "grupo_cota": R.GRUPO_COTA[R.cota(l["cota_ingresso"])],
        "sexo": R.sexo(l["sexo"]), "raca_cor": R.raca_cor(l["raca_cor"]),
        "faixa_etaria": R.faixa_etaria(l["data_nascimento"], ano),
    }


def reclassificar_trocas(vinculos: dict[str, dict], pessoa_de: dict[str, str], stats: Counter, fonte: str) -> None:
    """Evasão seguida de um vínculo em OUTRO curso, no mesmo ano ou depois, é troca de curso:
    a pessoa continua na UnB. A ligação usa o código do aluno antes da pseudonimização,
    dentro do mesmo sistema (os códigos do SIGRA e do SIGAA não se cruzam)."""
    da_pessoa: dict[str, list[dict]] = defaultdict(list)
    for chave, v in vinculos.items():
        da_pessoa[pessoa_de[chave]].append(v)
    for lista in da_pessoa.values():
        for v in lista:
            if v["desfecho"] == R.EVASAO and any(
                    o is not v and o["curso_chave"] != v["curso_chave"] and o["ano_ingresso"] >= v["ano_ingresso"]
                    for o in lista):
                v["desfecho"] = R.TROCA
                stats[f"{fonte}: evasão reclassificada como troca de curso (vínculo posterior em outro curso)"] += 1


def vinculos_sigra(sal: str, linhas: list[dict], stats: Counter) -> list[dict]:
    saida = {}
    pessoa_de: dict[str, str] = {}
    for l in linhas:
        if "GRADUA" not in R.normalizar(l["nivel"]):
            continue
        ano = int(l["ano_ingresso"])
        v = vinculo_base(sal, "SIGRA", l, ano, l["departamento"])
        sem = R.semestre_de_codigo(l["periodo_saida"])
        v.update({
            "assistencia_estudantil": "",  # o SIGRA não publica auxílios
            "desfecho": R.desfecho_sigra(l["forma_saida"]), "motivo_saida": l["forma_saida"],
            "ano_saida": sem[0] if sem else "", "periodo_saida": sem[1] if sem else "",
            "saida_aproximada": "false",
            "semestres_cursados": R.semestres_cursados(ano, sem) or "",
        })
        atual = saida.get(v["id_vinculo"])
        if atual is not None:
            stats["SIGRA: vínculo repetido (mesmo aluno, curso e ano), mantido o desfecho mais final"] += 1
            if R.PRIORIDADE_STATUS[v["desfecho"]] >= R.PRIORIDADE_STATUS[atual["desfecho"]]:
                continue
        saida[v["id_vinculo"]] = v
        pessoa_de[v["id_vinculo"]] = l["aluno"]
    reclassificar_trocas(saida, pessoa_de, stats, "SIGRA")
    return list(saida.values())


def vinculos_sigaa(sal: str, linhas: list[dict], stats: Counter) -> list[dict]:
    por_vinculo: dict[str, dict] = {}
    assistencia: dict[str, bool] = defaultdict(bool)
    pessoa_de: dict[str, str] = {}
    for l in linhas:
        if "GRADUA" not in R.normalizar(l["nivel"]):
            continue
        desf = R.desfecho_sigaa(l["status_aluno"])
        if desf is None:
            stats["SIGAA: matrícula nunca efetivada (não entra na coorte)"] += 1
            continue
        ano = int(l["ano_ingresso"].replace(",", "").replace(".", ""))
        v = vinculo_base(sal, "SIGAA", l, ano, l["unidade"])
        saida = R.semestre_de_data(l["data_registro_diploma"]) if desf == R.FORMADO else None
        v.update({
            "desfecho": desf, "motivo_saida": l["status_aluno"],
            "ano_saida": saida[0] if saida else "", "periodo_saida": saida[1] if saida else "",
            "saida_aproximada": "true" if saida else "false",
            "semestres_cursados": R.semestres_cursados(ano, saida) or "",
        })
        chave = v["id_vinculo"]
        if l.get("bolsa"):
            assistencia[chave] = True
        pessoa_de[chave] = l["aluno"]
        atual = por_vinculo.get(chave)
        if atual is None:
            por_vinculo[chave] = v
        else:
            stats["SIGAA: linha repetida do mesmo vínculo (uma por auxílio), unificada"] += 1
            if R.PRIORIDADE_STATUS[v["desfecho"]] < R.PRIORIDADE_STATUS[atual["desfecho"]]:
                por_vinculo[chave] = v
    reclassificar_trocas(por_vinculo, pessoa_de, stats, "SIGAA")
    for chave, v in por_vinculo.items():
        v["assistencia_estudantil"] = "true" if assistencia[chave] else "false"
    return list(por_vinculo.values())


def gravar_csv(caminho: Path, campos: list[str], linhas: list[dict], comprimir: bool = False) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, lineterminator="\n")
    w.writeheader()
    w.writerows(linhas)
    dados = buf.getvalue().encode("utf-8")
    if comprimir:
        # mtime=0 e sem nome de arquivo: o mesmo conteúdo gera os mesmos bytes (checksum estável)
        with caminho.open("wb") as bruto, gzip.GzipFile(filename="", mode="wb", fileobj=bruto, mtime=0) as gz:
            gz.write(dados)
    else:
        caminho.write_bytes(dados)


def main() -> None:
    raiz = Path(__file__).resolve().parent.parent
    p = argparse.ArgumentParser()
    p.add_argument("--brutos", default=str(raiz / "data" / "brutos" / "trajetorias"))
    p.add_argument("--lote", default=LOTE_PADRAO)
    p.add_argument("--sem-baixar", action="store_true")
    args = p.parse_args()
    sal = os.getenv("TRAJ_SAL", SAL_PADRAO)

    brutos = Path(args.brutos)
    if not args.sem_baixar:
        baixar(brutos)
    stats: Counter = Counter()
    lista_cursos = cursos(brutos)
    vinculos = vinculos_sigra(sal, ler(brutos / "SIGRA.csv", ";"), stats) + \
        vinculos_sigaa(sal, ler(brutos / "SIGAA.csv", ";"), stats)
    vinculos.sort(key=lambda v: (v["fonte"], v["id_vinculo"]))
    if len({v["id_vinculo"] for v in vinculos}) != len(vinculos):
        raise SystemExit("id_vinculo repetido entre SIGRA e SIGAA: revisar a pseudonimização")

    saida = raiz / "data" / args.lote
    saida.mkdir(parents=True, exist_ok=True)
    gravar_csv(saida / "cursos.csv", CAMPOS_CURSO, lista_cursos)
    gravar_csv(saida / "vinculos.csv.gz", CAMPOS_VINCULO, vinculos, comprimir=True)
    por_fonte = Counter(v["fonte"] for v in vinculos)
    manifesto = {
        "lote": args.lote,
        "coletado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "retrato_em": RETRATO_EM,
        "nota_retrato": "SIGRA.csv e SIGAA.csv publicados em 15/07/2024: a situação de cada vínculo é a dessa data",
        "licenca": "CC-BY (Dados Abertos da UnB)",
        "fontes": [{"arquivo": n, "url": FONTES[n], "pagina": PAGINAS[n], "sha256_bruto": sha256(brutos / n),
                    "bytes": (brutos / n).stat().st_size} for n in FONTES],
        "linhas": {"cursos": len(lista_cursos), "vinculos": len(vinculos), **{f"vinculos_{k}": n for k, n in por_fonte.items()}},
        "tratamento": dict(sorted(stats.items())),
        "protecao_de_dados": [
            f"código do aluno substituído por hash SHA-256 com sal público ({SAL_PADRAO}); o lote é reprodutível por qualquer pessoa",
            "data de nascimento substituída por faixa etária no ingresso",
            "auxílios estudantis reduzidos a sim/não",
            "nomes de coordenadores do cadastro de cursos descartados",
            "arquivos brutos mantidos só em data/brutos/ (fora do git)",
        ],
    }
    (saida / "MANIFESTO.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    somas = [f"{sha256(saida / n)}  {n}" for n in ("cursos.csv", "vinculos.csv.gz", "MANIFESTO.json")]
    (saida / "SHA256SUMS.txt").write_text("\n".join(somas) + "\n", encoding="utf-8")
    print(json.dumps(manifesto["linhas"] | {"tratamento": manifesto["tratamento"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
