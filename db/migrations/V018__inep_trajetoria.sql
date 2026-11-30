-- V018: Indicadores de Trajetória da Educação Superior (Inep), para comparar a UnB com
-- outras instituições (ADR-0008, Decisão 4). Dado agregado por curso, sem dado pessoal.
--
-- inep.curso_coorte  uma linha por curso e coorte de ingresso, com as taxas no ano máximo
--                    de acompanhamento. INSERT-ONLY por (lote, ano_ingresso, co_ies, co_curso):
--                    uma nova edição do Inep entra como um lote novo.

CREATE SCHEMA IF NOT EXISTS inep;
REVOKE ALL ON SCHEMA inep FROM PUBLIC;

CREATE TABLE IF NOT EXISTS inep.curso_coorte (
    lote                         TEXT NOT NULL,
    ano_ingresso                 SMALLINT NOT NULL CHECK (ano_ingresso BETWEEN 2000 AND 2100),
    ano_referencia               SMALLINT NOT NULL CHECK (ano_referencia >= ano_ingresso),
    co_ies                       INTEGER NOT NULL,
    no_ies                       TEXT NOT NULL,
    tp_categoria_administrativa  SMALLINT NOT NULL,   -- 1 federal, 2 estadual, 3 municipal, 4-5 privada, 7 especial
    tp_organizacao_academica     SMALLINT NOT NULL,   -- 1 universidade, 2 centro universitário, 3 faculdade, 4 IF, 5 Cefet
    co_curso                     INTEGER NOT NULL,    -- código e-MEC
    no_curso                     TEXT NOT NULL,
    co_regiao                    SMALLINT,
    co_uf                        SMALLINT,
    co_municipio                 INTEGER,
    tp_grau_academico            SMALLINT,            -- 1 bacharelado, 2 licenciatura, 3 tecnológico
    tp_modalidade_ensino         SMALLINT,            -- 1 presencial, 2 a distância
    co_cine_rotulo               TEXT,
    no_cine_rotulo               TEXT,
    co_cine_area_geral           TEXT,
    no_cine_area_geral           TEXT,
    prazo_integralizacao         SMALLINT,
    ano_integralizacao           SMALLINT,
    prazo_acompanhamento         SMALLINT,
    qt_ingressante               INTEGER NOT NULL CHECK (qt_ingressante >= 0),
    qt_concluinte_acum           INTEGER NOT NULL CHECK (qt_concluinte_acum >= 0),
    qt_desistencia_acum          INTEGER NOT NULL CHECK (qt_desistencia_acum >= 0),
    qt_falecido_acum             INTEGER NOT NULL CHECK (qt_falecido_acum >= 0),
    qt_permanencia               INTEGER CHECK (qt_permanencia >= 0),
    tap                          NUMERIC(7,4) CHECK (tap BETWEEN 0 AND 100),
    tca                          NUMERIC(7,4) CHECK (tca BETWEEN 0 AND 100),
    tda                          NUMERIC(7,4) CHECK (tda BETWEEN 0 AND 100),
    tca_no_prazo                 NUMERIC(7,4) CHECK (tca_no_prazo BETWEEN 0 AND 100),
    ingerido_em                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (lote, ano_ingresso, co_ies, co_curso)
);
COMMENT ON TABLE inep.curso_coorte IS 'Indicadores de Trajetória do Inep: um curso por coorte, taxas finais (insert-only por lote)';

DROP TRIGGER IF EXISTS curso_coorte_insert_only ON inep.curso_coorte;
CREATE TRIGGER curso_coorte_insert_only BEFORE UPDATE OR DELETE ON inep.curso_coorte
    FOR EACH ROW EXECUTE FUNCTION public.bloqueia_alteracao();

CREATE TABLE IF NOT EXISTS inep.lote (
    lote          TEXT PRIMARY KEY,
    sha256_dados  CHAR(64) NOT NULL,
    linhas        INTEGER NOT NULL,
    coletado_em   TIMESTAMPTZ NOT NULL,
    carregado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);
