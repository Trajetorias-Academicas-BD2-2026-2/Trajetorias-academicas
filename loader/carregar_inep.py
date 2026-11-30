#!/usr/bin/env python3
"""Carrega o lote dos Indicadores de Trajetória do Inep (data/inep_indicadores_trajetoria) no schema inep.

Mesmas garantias dos outros lotes: checksum conferido, uma transação, insert-only por
lote (reprocessar não insere nada; mesmo nome com outro conteúdo é recusado).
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

INEP_DIR = Path(os.getenv("INEP_DIR", "../data/inep_indicadores_trajetoria"))
DADOS = "curso_coorte.csv.gz"


def sha256(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def main() -> int:
    if not INEP_DIR.exists():
        print(f"Inep: lote {INEP_DIR} ausente, nada a carregar.")
        return 0
    somas = dict(reversed(l.split(maxsplit=1)) for l in (INEP_DIR / "SHA256SUMS.txt").read_text().splitlines() if l.strip())
    somas = {k.strip(): v for k, v in somas.items()}
    for nome in (DADOS, "MANIFESTO.json"):
        if somas.get(nome) != sha256(INEP_DIR / nome):
            raise SystemExit(f"{INEP_DIR / nome}: checksum não confere; lote recusado")
    manifesto = json.loads((INEP_DIR / "MANIFESTO.json").read_text(encoding="utf-8"))
    lote = manifesto["lote"]
    with gzip.open(INEP_DIR / DADOS, "rt", encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f)
        colunas = leitor.fieldnames
        linhas = list(leitor)
    if len(linhas) != manifesto["linhas"]:
        raise SystemExit("número de linhas difere do MANIFESTO.json; lote recusado")
    with psycopg.connect(host=config.DB_HOST, port=config.DB_PORT, dbname=config.DB_NAME,
                         user=config.DB_USER, password=config.DB_PASSWORD) as conn, conn.cursor() as cur:
        cur.execute("SELECT sha256_dados FROM inep.lote WHERE lote = %s", (lote,))
        ja = cur.fetchone()
        if ja and ja[0] != somas[DADOS]:
            raise SystemExit(f"o lote {lote} já foi carregado com OUTRO conteúdo; uma edição nova precisa de um lote novo")
        cur.execute("CREATE TEMP TABLE carga (LIKE inep.curso_coorte INCLUDING DEFAULTS) ON COMMIT DROP")
        with cur.copy(f"COPY carga ({', '.join(colunas)}, lote) FROM STDIN") as copia:
            for l in linhas:
                copia.write_row([l[c] if l[c] != "" else None for c in colunas] + [lote])
        cur.execute("INSERT INTO inep.curso_coorte SELECT * FROM carga ON CONFLICT DO NOTHING")
        inseridos = cur.rowcount
        cur.execute("INSERT INTO inep.lote (lote, sha256_dados, linhas, coletado_em) VALUES (%s, %s, %s, %s) ON CONFLICT DO NOTHING",
                    (lote, somas[DADOS], len(linhas), manifesto["coletado_em"]))
        cur.execute("SELECT count(*) FROM inep.curso_coorte WHERE lote = %s", (lote,))
        if cur.fetchone()[0] != len(linhas):
            raise SystemExit("contagem no banco difere do lote")
        cur.execute("ANALYZE inep.curso_coorte")
    print(f"Inep: lote {lote}, {len(linhas)} cursos×coorte: {'idêntico (reprocessamento)' if inseridos == 0 else f'{inseridos} inseridos'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
