-- V015: trajetórias discentes de TODA a UnB (Dados Abertos da UnB: SIGRA + SIGAA).
--
-- Schema próprio (trajetoria), separado das reservas da FCTE (public): são
-- dois domínios com fontes, granularidades e ritmos de atualização diferentes.
--
-- curso    cadastro oficial de cursos de graduação (upsert: o cadastro é corrigido no portal)
-- vinculo  um vínculo aluno–curso, num lote. INSERT-ONLY e chave (lote, id_vinculo):
--          o status muda entre coletas (ativo → formado), então cada lote é um
--          retrato novo e o anterior fica preservado.
--
-- Proteção de dados: o lote já chega minimizado (loader/coletar_trajetorias.py).
-- Não há nome, data de nascimento nem código de aluno da UnB: id_vinculo é um
-- hash com sal público (lote reprodutível), e a idade é uma faixa. Ninguém além do dono lê este schema.

CREATE SCHEMA IF NOT EXISTS trajetoria;
REVOKE ALL ON SCHEMA trajetoria FROM PUBLIC;

CREATE TABLE IF NOT EXISTS trajetoria.curso (
    id_curso             INTEGER PRIMARY KEY,
    nome                 TEXT NOT NULL,
    nome_chave           TEXT NOT NULL,
    campus               TEXT NOT NULL CHECK (campus IN ('Darcy Ribeiro', 'Ceilândia', 'Gama', 'Planaltina')),
    unidade_responsavel  TEXT,
    area_conhecimento    TEXT,
    grau_academico       TEXT,
    modalidade           TEXT,
    turno                TEXT,
    codigo_inep          TEXT,
    situacao             TEXT,
    lote                 TEXT NOT NULL,
    ingerido_em          TIMESTAMPTZ NOT NULL DEFAULT now()
);
COMMENT ON TABLE trajetoria.curso IS 'Cadastro de cursos de graduação da UnB (dados.unb.br), sem nomes de coordenadores';

CREATE TABLE IF NOT EXISTS trajetoria.vinculo (
    lote                     TEXT NOT NULL,
    id_vinculo               CHAR(20) NOT NULL,
    fonte                    TEXT NOT NULL CHECK (fonte IN ('SIGRA', 'SIGAA')),
    curso_nome               TEXT NOT NULL,
    curso_chave              TEXT NOT NULL,
    campus                   TEXT NOT NULL CHECK (campus IN ('Darcy Ribeiro', 'Ceilândia', 'Gama', 'Planaltina')),
    unidade_origem           TEXT,
    ano_ingresso             SMALLINT NOT NULL CHECK (ano_ingresso BETWEEN 2000 AND 2100),
    forma_ingresso           TEXT NOT NULL,
    forma_ingresso_original  TEXT,
    cota                     TEXT NOT NULL,
    grupo_cota               TEXT NOT NULL,
    sexo                     TEXT NOT NULL,
    raca_cor                 TEXT NOT NULL,
    faixa_etaria             TEXT NOT NULL,
    assistencia_estudantil   BOOLEAN,            -- nulo no SIGRA, que não publica auxílios
    desfecho                 TEXT NOT NULL CHECK (desfecho IN ('formado', 'evasao', 'troca_de_curso', 'ativo', 'trancado', 'outro')),
    motivo_saida             TEXT,
    ano_saida                SMALLINT,
    periodo_saida            SMALLINT CHECK (periodo_saida IN (1, 2)),
    saida_aproximada         BOOLEAN NOT NULL,   -- SIGAA: semestre estimado pela data de registro do diploma
    semestres_cursados       SMALLINT CHECK (semestres_cursados BETWEEN 1 AND 40),
    coletado_em              TIMESTAMPTZ NOT NULL,
    ingerido_em              TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (lote, id_vinculo),
    CHECK (coletado_em <= ingerido_em),
    CHECK (desfecho = 'formado' OR semestres_cursados IS NULL OR fonte = 'SIGRA')
);
COMMENT ON TABLE trajetoria.vinculo IS
    'Vínculo aluno–curso por lote (insert-only). Sem identificação: id_vinculo é hash (sal público), sem nome, nascimento nem código da UnB';

CREATE INDEX IF NOT EXISTS idx_vinculo_curso ON trajetoria.vinculo (lote, curso_chave, campus, ano_ingresso);

DROP TRIGGER IF EXISTS vinculo_insert_only ON trajetoria.vinculo;
CREATE TRIGGER vinculo_insert_only BEFORE UPDATE OR DELETE ON trajetoria.vinculo
    FOR EACH ROW EXECUTE FUNCTION public.bloqueia_alteracao();
DROP TRIGGER IF EXISTS vinculo_sem_truncate ON trajetoria.vinculo;
CREATE TRIGGER vinculo_sem_truncate BEFORE TRUNCATE ON trajetoria.vinculo
    FOR EACH STATEMENT EXECUTE FUNCTION public.bloqueia_alteracao();

-- Lotes carregados, com o checksum conferido: linhagem de cada retrato.
CREATE TABLE IF NOT EXISTS trajetoria.lote (
    lote             TEXT PRIMARY KEY,
    sha256_vinculos  CHAR(64) NOT NULL,
    linhas           INTEGER NOT NULL,
    coletado_em      TIMESTAMPTZ NOT NULL,
    carregado_em     TIMESTAMPTZ NOT NULL DEFAULT now()
);
