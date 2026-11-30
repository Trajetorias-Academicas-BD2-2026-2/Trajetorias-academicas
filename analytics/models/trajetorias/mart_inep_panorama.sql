-- Panorama: a UnB, as federais e o Brasil, por coorte e área geral (CINE), no Inep.
-- Só cursos presenciais de bacharelado e licenciatura, que é o perfil da UnB
-- (tecnólogos e EaD têm durações e públicos muito diferentes). Taxas ponderadas por ingressantes.
with base as (
    select * from {{ ref('stg_inep_curso_coorte') }}
    where tp_modalidade_ensino = 1 and tp_grau_academico in (1, 2)
),
grupos as (
    select 'UnB' as grupo, 1 as ordem, b.* from base b where e_unb
    union all
    select 'Federais (sem a UnB)', 2, b.* from base b where e_federal and not e_unb
    union all
    select 'Brasil (sem a UnB)', 3, b.* from base b where not e_unb
),
areas as (
    select g.*, 'Todas as áreas' as area from grupos g
    union all
    select g.*, g.no_cine_area_geral from grupos g
)
select
    ano_ingresso,
    area,
    grupo,
    min(ordem) as ordem,
    count(*) as cursos,
    count(distinct co_ies) as instituicoes,
    sum(qt_ingressante) as ingressantes,
    round(sum(qt_concluinte_acum)::numeric / sum(qt_ingressante), 4) as taxa_conclusao,
    round(sum(qt_desistencia_acum)::numeric / sum(qt_ingressante), 4) as taxa_desistencia,
    round(sum(coalesce(qt_permanencia, 0))::numeric / sum(qt_ingressante), 4) as taxa_permanencia,
    round(sum(tca_no_prazo * qt_ingressante) / nullif(sum(qt_ingressante) filter (where tca_no_prazo is not null), 0) / 100, 4) as taxa_conclusao_no_prazo
from areas
group by ano_ingresso, area, grupo
