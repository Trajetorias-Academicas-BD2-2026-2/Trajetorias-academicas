-- V017: retira o ETL reverso para a Pauta da coordenação (ADR-0009).
--
-- A Pauta recebia itens calculados sobre semestres já encerrados (até 2026.1), sem uma
-- oferta prevista com que comparar: nenhum item levava a uma ação possível. Saem a
-- fila de envio (V013), o papel etl_reverso (V012) e as referências a ele nas funções
-- de acesso. As migrações antigas não são reescritas: o histórico da E4 fica preservado.

DROP TABLE IF EXISTS operations.envio_pauta;

-- As duas funções reaplicadas pelo dbt (on-run-end) deixam de citar etl_reverso.
CREATE OR REPLACE FUNCTION operations.aplicar_acesso_analytics()
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
    tabela TEXT;
BEGIN
    FOREACH tabela IN ARRAY ARRAY[
        'fct_reservas', 'mart_observatorio', 'mart_disciplina_semestre',
        'mart_cobertura_curriculo', 'metricas_oficiais']
    LOOP
        IF to_regclass('analytics.' || tabela) IS NULL THEN
            CONTINUE;
        END IF;
        EXECUTE format('ALTER TABLE analytics.%I ENABLE ROW LEVEL SECURITY', tabela);
        EXECUTE format('DROP POLICY IF EXISTS leitura_total ON analytics.%I', tabela);
        EXECUTE format('CREATE POLICY leitura_total ON analytics.%I FOR SELECT TO dashboard_reader USING (true)', tabela);
        EXECUTE format('DROP POLICY IF EXISTS por_curso ON analytics.%I', tabela);
        EXECUTE format($p$CREATE POLICY por_curso ON analytics.%I FOR SELECT TO coordenador
                          USING (curso_codigo IN (SELECT a.curso_codigo FROM operations.acesso_curso a
                                                  WHERE a.usuario = current_user))$p$, tabela);
        EXECUTE format('GRANT SELECT ON analytics.%I TO dashboard_reader, coordenador', tabela);
    END LOOP;
    IF to_regclass('analytics.metricas_definicoes') IS NOT NULL THEN
        GRANT SELECT ON analytics.metricas_definicoes TO dashboard_reader, coordenador;
    END IF;
    IF to_regclass('analytics.metricas_freshness') IS NOT NULL THEN
        GRANT SELECT ON analytics.metricas_freshness TO dashboard_reader;
    END IF;
    IF to_regclass('analytics.dim_curso') IS NOT NULL THEN
        GRANT SELECT ON analytics.dim_curso, analytics.dim_semestre, analytics.dim_disciplina
            TO dashboard_reader, coordenador;
    END IF;
END;
$$;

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
        EXECUTE format('REVOKE ALL ON analytics.%I FROM dashboard_reader, coordenador', obj.relname);
    END LOOP;
END;
$$;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'etl_reverso') THEN
        -- tira todo privilégio concedido (schemas, tabelas, políticas) e remove o papel
        EXECUTE 'DROP OWNED BY etl_reverso';
        EXECUTE 'DROP ROLE etl_reverso';
    END IF;
END
$$;

SELECT operations.aplicar_acesso_analytics();
SELECT operations.restringir_microdados();
