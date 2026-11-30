-- Indicadores de Trajetória do Inep, lote mais recente: um curso por coorte, com as taxas
-- finais e as contagens acumuladas. É a régua de comparação com as outras instituições.
with ultimo as (
    select lote from {{ source('inep', 'lote') }} order by coletado_em desc, lote desc limit 1
)
select
    c.ano_ingresso,
    c.co_ies,
    c.no_ies,
    c.co_ies = {{ var('inep_co_ies_unb') }} as e_unb,
    c.tp_categoria_administrativa = 1 as e_federal,
    c.tp_categoria_administrativa,
    c.tp_organizacao_academica,
    c.co_curso,
    c.no_curso,
    c.co_uf,
    c.tp_grau_academico,
    c.tp_modalidade_ensino,
    c.co_cine_rotulo,
    c.no_cine_rotulo,
    c.co_cine_area_geral,
    c.no_cine_area_geral,
    c.prazo_integralizacao,
    c.qt_ingressante,
    c.qt_concluinte_acum,
    c.qt_desistencia_acum,
    c.qt_falecido_acum,
    c.qt_permanencia,
    c.tca_no_prazo
from {{ source('inep', 'curso_coorte') }} c
join ultimo using (lote)
where c.qt_ingressante > 0
