#!/usr/bin/env bash
# Carga do lote versionado. Não acessa o SIGAA: o lote em data/ já contém
# tudo e é conferido por checksum antes de entrar no banco.
set -euo pipefail

echo "[1/4] Testes unitários (parsing, coletor e regras das trajetórias)..."
python -m unittest discover -s tests

echo "[2/4] Carregando o lote ${DATA_DIR:-} no banco..."
python load_to_db.py

echo "[3/4] Carregando as trajetórias da UnB (${TRAJ_DIR:-})..."
python carregar_trajetorias.py

echo "[4/4] Carregando os Indicadores de Trajetória do Inep (${INEP_DIR:-})..."
python carregar_inep.py

echo "Carga completa."
