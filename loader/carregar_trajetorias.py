#!/usr/bin/env python3
"""Carrega o lote minimizado de trajetórias (data/trajetorias_unb_*) no schema trajetoria.

Mesmas garantias da carga das reservas (ADR-0004):
  - confere cada arquivo com SHA256SUMS.txt antes de tocar no banco;
  - uma transação: ou o lote inteiro entra, ou nada entra;
  - vinculo é insert-only por (lote, id_vinculo): reprocessar o mesmo lote não
    insere nada; um lote com o mesmo nome e outro conteúdo é recusado;
  - curso recebe upsert (o cadastro é corrigido no portal).

  TRAJ_DIR=data/trajetorias_unb_2025-06-17 python carregar_trajetorias.py
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

import psycopg

import config

TRAJ_DIR = Path(os.getenv("TRAJ_DIR", "../data/trajetorias_unb_2025-06-17"))
ARQUIVOS = ("cursos.csv", "vinculos.csv.gz", "MANIFESTO.json")
COLUNAS = ["id_vinculo", "fonte", "curso_nome", "curso_chave", "campus", "unidade_origem", "ano_ingresso",
           "forma_ingresso", "forma_ingresso_original", "cota", "grupo_cota", "sexo", "raca_cor", "faixa_etaria",
           "assistencia_estudantil", "desfecho", "motivo_saida", "ano_saida", "periodo_saida", "saida_aproximada",
           "semestres_cursados"]


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def verificar() -> dict[str, str]:
    somas = {}
    for linha in (TRAJ_DIR / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if linha.strip():
            soma, nome = linha.split(maxsplit=1)
            somas[nome.strip()] = soma
    for nome in ARQUIVOS:
        if somas.get(nome) != sha256(TRAJ_DIR / nome):
            raise SystemExit(f"{TRAJ_DIR / nome}: checksum não confere com SHA256SUMS.txt; lote recusado")
    return somas


def main() -> int:
    if not TRAJ_DIR.exists():
        print(f"Trajetórias: lote {TRAJ_DIR} ausente, nada a carregar.")
        return 0
    somas = verificar()
    manifesto = json.loads((TRAJ_DIR / "MANIFESTO.json").read_text(encoding="utf-8"))
    lote, coletado_em = manifesto["lote"], manifesto["coletado_em"]
    with (TRAJ_DIR / "cursos.csv").open(encoding="utf-8", newline="") as f:
        cursos = list(csv.DictReader(f))
    with gzip.open(TRAJ_DIR / "vinculos.csv.gz", "rt", encoding="utf-8", newline="") as f:
        vinculos = list(csv.DictReader(f))
    if len(vinculos) != manifesto["linhas"]["vinculos"]:
        raise SystemExit("número de vínculos difere do MANIFESTO.json; lote recusado")

    with psycopg.connect(host=config.DB_HOST, port=config.DB_PORT, dbname=config.DB_NAME,
                         user=config.DB_USER, password=config.DB_PASSWORD) as conn, conn.cursor() as cur:
        cur.execute("SELECT sha256_vinculos, linhas FROM trajetoria.lote WHERE lote = %s", (lote,))
        ja = cur.fetchone()
        if ja and ja[0] != somas["vinculos.csv.gz"]:
            raise SystemExit(f"o lote {lote} já foi carregado com OUTRO conteúdo; um lote novo precisa de um "
                             "nome novo (insert-only, ver docs/historico.md)")
        for c in cursos:
            cur.execute("""
                INSERT INTO trajetoria.curso (id_curso, nome, nome_chave, campus, unidade_responsavel,
                    area_conhecimento, grau_academico, modalidade, turno, codigo_inep, situacao, lote)
                VALUES (%(id_curso)s, %(nome)s, %(nome_chave)s, %(campus)s, %(unidade_responsavel)s,
                    %(area_conhecimento)s, %(grau_academico)s, %(modalidade)s, %(turno)s,
                    NULLIF(%(codigo_inep)s, ''), %(situacao)s, %(lote)s)
                ON CONFLICT (id_curso) DO UPDATE SET nome = EXCLUDED.nome, nome_chave = EXCLUDED.nome_chave,
                    campus = EXCLUDED.campus, unidade_responsavel = EXCLUDED.unidade_responsavel,
                    area_conhecimento = EXCLUDED.area_conhecimento, grau_academico = EXCLUDED.grau_academico,
                    modalidade = EXCLUDED.modalidade, turno = EXCLUDED.turno, codigo_inep = EXCLUDED.codigo_inep,
                    situacao = EXCLUDED.situacao, lote = EXCLUDED.lote
                WHERE (trajetoria.curso.*) IS DISTINCT FROM (EXCLUDED.*)""", c | {"lote": lote})
        cur.execute("CREATE TEMP TABLE carga (LIKE trajetoria.vinculo INCLUDING DEFAULTS) ON COMMIT DROP")
        with cur.copy(f"COPY carga ({', '.join(COLUNAS)}, lote, coletado_em) FROM STDIN") as copia:
            for v in vinculos:
                copia.write_row([v[c] or None for c in COLUNAS] + [lote, coletado_em])
        cur.execute("""INSERT INTO trajetoria.vinculo SELECT * FROM carga
                       ON CONFLICT (lote, id_vinculo) DO NOTHING""")
        inseridos = cur.rowcount
        cur.execute("""INSERT INTO trajetoria.lote (lote, sha256_vinculos, linhas, coletado_em)
                       VALUES (%s, %s, %s, %s) ON CONFLICT (lote) DO NOTHING""",
                    (lote, somas["vinculos.csv.gz"], len(vinculos), coletado_em))
        cur.execute("SELECT count(*) FROM trajetoria.vinculo WHERE lote = %s", (lote,))
        no_banco = cur.fetchone()[0]
        if no_banco != len(vinculos):
            raise SystemExit(f"esperava {len(vinculos)} vínculos do lote {lote} no banco, há {no_banco}")
        cur.execute("ANALYZE trajetoria.vinculo")
    estado = "idêntico (reprocessamento)" if inseridos == 0 else f"{inseridos} inseridos"
    print(f"Trajetórias: lote {lote}, {len(cursos)} cursos, {len(vinculos)} vínculos: {estado}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
