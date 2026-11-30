-- V016: o schema analytics tem objetos que NÃO são camada de consumo:
--   - fct_vinculos: microdado pseudonimizado das trajetórias (um vínculo por linha);
--   - stg_*: views sobre o OLTP, que rodam com o privilégio do dono e, por isso,
--     deixavam o papel painel ler dados do OLTP indiretamente (achado da revisão de 30/11);
--   - snap_*, ml_stg_texto: insumos internos.
-- O ALTER DEFAULT PRIVILEGES da V007 dá SELECT a dashboard_reader em tudo que o dbt
-- cria em analytics. Esta função tira esse acesso depois de cada `dbt build`
-- (on-run-end, ao lado de aplicar_acesso_analytics). O consumo lê só dimensões,
-- marts e métricas agregadas. tests/acesso_checks.sql confere.

CREATE OR REPLACE FUNCTION operations.restringir_microdados()
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    obj RECORD;
BEGIN
    FOR obj IN
        SELECT c.relname
        FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'analytics'
          AND c.relkind IN ('r', 'v', 'm', 'p')
          AND (c.relname LIKE 'stg\_%' OR c.relname LIKE 'snap\_%'
               OR c.relname IN ('fct_vinculos', 'ml_stg_texto'))
    LOOP
        EXECUTE format('REVOKE ALL ON analytics.%I FROM dashboard_reader, etl_reverso, coordenador', obj.relname);
    END LOOP;
END;
$$;

COMMENT ON FUNCTION operations.restringir_microdados() IS
    'Tira do consumo (painel, ETL reverso, coordenadores) o microdado e as views internas de analytics';

SELECT operations.restringir_microdados();
