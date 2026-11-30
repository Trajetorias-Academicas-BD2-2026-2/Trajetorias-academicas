-- Indicadores das coortes encerradas (ingresso até var traj_ultima_coorte_madura),
-- para a UnB, cada campus e cada curso, no total e por cota, forma de ingresso,
-- sexo, raça/cor e faixa etária. dimensao = 'total' é o resumo do escopo.
with base as (
    select f.*, d.dimensao, d.categoria
    from {{ ref('fct_vinculos') }} f
    cross join lateral (values
        ('total', 'Todos'),
        ('grupo_cota', f.grupo_cota),
        ('cota', f.cota),
        ('forma_ingresso', f.forma_ingresso),
        ('sexo', f.sexo),
        ('raca_cor', f.raca_cor),
        ('faixa_etaria', f.faixa_etaria)
    ) as d(dimensao, categoria)
    where f.coorte_madura
),
escopos as (
    select 'unb' as escopo, 'unb' as escopo_id, b.* from base b
    union all
    select 'campus', b.campus, b.* from base b
    union all
    select 'curso', b.curso_sk, b.* from base b
),
agregado as (
    select escopo, escopo_id, dimensao, categoria,
           min(ano_ingresso) as primeira_coorte, max(ano_ingresso) as ultima_coorte,
           {{ trajetoria_agregados() }}
    from escopos
    group by escopo, escopo_id, dimensao, categoria
)
select a.escopo, a.escopo_id, a.dimensao, a.categoria, a.primeira_coorte, a.ultima_coorte,
       {{ trajetoria_publicar('a') }}
from agregado a
