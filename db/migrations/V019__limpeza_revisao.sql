-- V019: limpezas apontadas na revisão de 30/11/2026.
--
-- 1. A V006 criou idx_e2_cdc_outbox_id sobre e2_cdc_outbox(id), idêntico à chave primária.
--    É o mesmo caso que a V011 corrigiu em reserva_vaga: índice duplicado só custa escrita.
DROP INDEX IF EXISTS idx_e2_cdc_outbox_id;

-- 2. A V009 previa a entidade 'curso_inep' na camada vetorial, resto da extensão Inep de
--    outubro, que nunca foi carregada. A comparação com o Inep de hoje (V018) é por curso
--    agregado e não usa vetores. Sai o índice e a categoria.
DROP INDEX IF EXISTS ml.embedding_curso_inep_hnsw;
ALTER TABLE ml.item_texto DROP CONSTRAINT IF EXISTS item_texto_entidade_check;
ALTER TABLE ml.item_texto ADD CONSTRAINT item_texto_entidade_check
    CHECK (entidade IN ('componente', 'curso_unb'));
