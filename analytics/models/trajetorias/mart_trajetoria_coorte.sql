-- Indicadores por coorte (ano de ingresso), para a UnB, cada campus e cada curso.
-- Coortes recentes ainda têm muitos alunos ativos: as taxas delas não são finais.
with escopos as (
    select 'unb' as escopo, 'unb' as escopo_id, f.* from {{ ref('fct_vinculos') }} f
    union all
    select 'campus', f.campus, f.* from {{ ref('fct_vinculos') }} f
    union all
    select 'curso', f.curso_sk, f.* from {{ ref('fct_vinculos') }} f
),
agregado as (
    select escopo, escopo_id, ano_ingresso, bool_and(coorte_madura) as coorte_madura,
           {{ trajetoria_agregados() }}
    from escopos
    group by escopo, escopo_id, ano_ingresso
)
select a.escopo, a.escopo_id, a.ano_ingresso, a.coorte_madura,
       {{ trajetoria_publicar('a') }}
from agregado a
