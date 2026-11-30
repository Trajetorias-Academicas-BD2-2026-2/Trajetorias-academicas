"""Trajetórias Acadêmicas UnB: o portal de toda a UnB e a história das reservas da FCTE.

GET /                  início: trajetórias de todos os cursos (static/index.html)
GET /fcte.html         a história das reservas da FCTE (static/fcte.html)
GET /api/trajetorias   JSON das trajetórias (marts agregados, com supressão)
GET /api/observatorio  JSON das reservas da FCTE

Lê só a camada de consumo, com o usuário `painel` (sem acesso ao OLTP):
  - os NÚMEROS vêm de analytics.metricas_oficiais, gerada pela camada semântica
    (analytics/models/semantic/semantica.yml): o painel não recalcula métrica;
  - o detalhe visual (matriz, listas) vem dos marts;
  - "vale conferir" lista as matérias com 50 lugares ou mais no último semestre,
    lidas das mesmas métricas oficiais.
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg.rows import dict_row

ESTATICO = Path(__file__).parent / "static"
PAGINAS = {"/": "index.html", "/index.html": "index.html", "/fcte": "fcte.html", "/fcte.html": "fcte.html"}

# Trajetórias de toda a UnB (ADR-0008): só marts agregados e a dimensão de curso.
# O microdado (fct_vinculos) não é legível pelo papel painel (V016).
TRAJETORIAS = {
    "meta": "select * from analytics.meta_trajetorias",
    "cursos": """
        select curso_sk as sk, curso_slug as slug, curso_nome as nome, campus, unidade, area_conhecimento as area,
               grau_academico as grau, turnos, modalidade, codigos_inep, em_cadastro, ativo,
               vinculos, primeiro_ingresso, ultimo_ingresso
        from analytics.dim_curso_unb order by curso_nome, campus""",
    "recorte": """
        select escopo, escopo_id, dimensao, categoria, suprimido, ingressantes, base, formados, evadidos,
               trocas_de_curso, ativos + trancados as matriculados, taxa_conclusao, taxa_evasao,
               taxa_troca_de_curso, taxa_ainda_matriculados, taxa_conclusao_ate_6_anos,
               mediana_semestres_ate_formar
        from analytics.mart_trajetoria_recorte
        where dimensao <> 'cota'  -- o painel mostra os grupos de cota; o detalhe fica no mart
        order by escopo, escopo_id, dimensao, categoria""",
    "coortes": """
        select escopo, escopo_id, ano_ingresso, coorte_madura, suprimido, ingressantes, taxa_conclusao,
               taxa_evasao, taxa_troca_de_curso, taxa_ainda_matriculados, taxa_conclusao_ate_6_anos
        from analytics.mart_trajetoria_coorte order by escopo, escopo_id, ano_ingresso""",
    "tempo": """
        select escopo, escopo_id, semestres, formados_com_tempo, parcela_no_semestre, parcela_ate
        from analytics.mart_trajetoria_tempo order by escopo, escopo_id, semestres""",
}
# Comparação com outras instituições (Inep). Opcional: o portal funciona sem ela se o lote não existir.
TRAJETORIAS_OPCIONAIS = {
    "inep": """
        select curso_sk, ano_ingresso, grupo, ordem, curso_cine, cursos, instituicoes, ingressantes,
               taxa_conclusao, taxa_desistencia, taxa_permanencia, taxa_conclusao_no_prazo, prazo_medio_anos
        from analytics.mart_comparacao_inep where comparavel order by curso_sk, ano_ingresso, ordem""",
    "inep_panorama": """
        select ano_ingresso, area, grupo, ordem, cursos, instituicoes, ingressantes,
               taxa_conclusao, taxa_desistencia, taxa_permanencia, taxa_conclusao_no_prazo
        from analytics.mart_inep_panorama order by ano_ingresso, area, ordem""",
}

CONSULTAS = {
    "cursos": "select curso_codigo as codigo, curso_nome as nome from analytics.dim_curso order by curso_codigo",
    # série curso × semestre, inteira a partir das métricas oficiais
    "serie": """
        select m.curso_codigo, s.semestre_key, m.semestre,
               max(m.valor) filter (where m.metrica = 'lugares_guardados')                 as vagas_reservadas,
               max(m.valor) filter (where m.metrica = 'materias_com_reserva')              as obrigatorias_com_reserva,
               max(m.valor) filter (where m.metrica = 'turmas_que_guardaram')              as turmas_com_reserva,
               max(m.valor) filter (where m.metrica = 'participacao_outros_departamentos') as participacao_outros
        from analytics.metricas_oficiais m
        join analytics.dim_semestre s on s.semestre = m.semestre
        where m.recorte = 'total'
        group by m.curso_codigo, s.semestre_key, m.semestre
        order by m.curso_codigo, s.semestre_key""",
    # valores do período inteiro, por curso
    "totais": """
        select curso_codigo, metrica, valor
        from analytics.metricas_oficiais
        where semestre = 'todos' and recorte = 'total'
        order by curso_codigo, metrica""",
    # lugares por departamento de origem, período inteiro
    "origem": """
        select curso_codigo, substr(recorte, 9) as unidade, valor
        from analytics.metricas_oficiais
        where metrica = 'lugares_guardados' and recorte like 'unidade:%%'
        order by curso_codigo, unidade""",
    "definicoes": "select metrica, rotulo, descricao, tipo, versao from analytics.metricas_definicoes order by metrica",
    "disciplinas": """
        select curso_codigo, disciplina_codigo, disciplina_nome, unidade_origem, obrigatoria,
               semestre_key, vagas_reservadas, turmas
        from analytics.mart_disciplina_semestre order by curso_codigo, disciplina_codigo, semestre_key""",
    "cobertura": """
        select curso_codigo, curriculo_codigo, disciplina_codigo, disciplina_nome, unidade_origem,
               grupo, semestres_com_reserva, vagas_no_recorte, primeiro_semestre, ultimo_semestre
        from analytics.mart_cobertura_curriculo order by curso_codigo, vagas_no_recorte desc""",
    # matérias com 50 lugares ou mais no último semestre de cada curso (métricas oficiais)
    "alertas": """
        with disc as (
            select curso_codigo, semestre, substr(recorte, 12) as disciplina_codigo, valor
            from analytics.metricas_oficiais
            where metrica = 'lugares_guardados' and recorte like 'disciplina:%%' and semestre ~ '^[0-9]{4}[.][12]$'
        ), ultimo as (
            select curso_codigo, max(semestre) as semestre from disc group by curso_codigo
        )
        select d.curso_codigo, d.semestre, d.disciplina_codigo, d.valor::int as vagas_reservadas
        from disc d join ultimo u using (curso_codigo, semestre)
        where d.valor >= 50
        order by d.curso_codigo, vagas_reservadas desc""",
    "semestres": "select semestre_key, semestre from analytics.dim_semestre order by semestre_key",
}


def conectar() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("PGHOST", "db"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "ofertas_unb"),
        user=os.getenv("PGUSER", "g2"),
        password=os.getenv("PGPASSWORD", "g2_dev_only"),
        row_factory=dict_row,
    )


def serializar(valor: object) -> object:
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    if isinstance(valor, Decimal):
        return float(valor)
    raise TypeError(type(valor))


def observatorio() -> dict[str, object]:
    with conectar() as conn, conn.cursor() as cur:
        dados: dict[str, object] = {}
        for chave, sql in CONSULTAS.items():
            cur.execute(sql)
            dados[chave] = cur.fetchall()
        cur.execute("select * from analytics.metricas_freshness")
        dados["freshness"] = cur.fetchone()
    # Só semestres que têm reserva no recorte (o calendário tem um a mais).
    com_dado = {linha["semestre_key"] for linha in dados["serie"]}
    dados["semestres"] = [s for s in dados["semestres"] if s["semestre_key"] in com_dado]
    return dados


def trajetorias() -> dict[str, object]:
    with conectar() as conn, conn.cursor() as cur:
        dados: dict[str, object] = {}
        for chave, sql in TRAJETORIAS.items():
            cur.execute(sql)
            dados[chave] = cur.fetchall()
        dados["meta"] = dados["meta"][0] if dados["meta"] else None
        for chave, sql in TRAJETORIAS_OPCIONAIS.items():
            try:
                with conn.transaction():
                    cur.execute(sql)
                    dados[chave] = cur.fetchall()
            except psycopg.errors.UndefinedTable:
                dados[chave] = []
    return dados


def json_ou_503(gerar) -> tuple[int, bytes]:
    try:
        return 200, json.dumps(gerar(), default=serializar, ensure_ascii=False).encode()
    except psycopg.Error as erro:
        mensagem = {"erro": "Banco indisponível ou camada analítica não gerada. Rode docker compose up.",
                    "detalhe": str(erro).strip()}
        return 503, json.dumps(mensagem, ensure_ascii=False).encode()


class Handler(BaseHTTPRequestHandler):
    def responder(self, status: int, tipo: str, corpo: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self) -> None:
        caminho = urlsplit(self.path).path
        if caminho in ("/api/observatorio", "/api/trajetorias"):
            status, corpo = json_ou_503(observatorio if caminho == "/api/observatorio" else trajetorias)
            self.responder(status, "application/json; charset=utf-8", corpo)
        elif caminho in PAGINAS:
            self.responder(200, "text/html; charset=utf-8", (ESTATICO / PAGINAS[caminho]).read_bytes())
        else:
            self.responder(404, "text/plain; charset=utf-8", b"nao encontrado")

    def log_message(self, formato: str, *args: object) -> None:
        pass


ThreadingHTTPServer(("0.0.0.0", int(os.getenv("PORT", "8080"))), Handler).serve_forever()
