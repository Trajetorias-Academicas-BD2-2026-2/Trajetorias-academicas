-- Distribuição do tempo até formar (coortes encerradas), para a UnB, cada campus e cada curso.
-- Uma linha por escopo × semestre (6 a 20): a parcela dos formados que concluiu naquele
-- semestre e a parcela acumulada até ele. 6 = "6 ou menos" e 20 = "20 ou mais".
-- Só sai o escopo com pelo menos var traj_min_formados_tempo formados com tempo conhecido;
-- abaixo disso a distribuição seria de poucas pessoas e não é publicada.
with formados as (
    select curso_sk, campus, semestres_cursados as s
    from {{ ref('fct_vinculos') }}
    where desfecho = 'formado' and coorte_madura and semestres_cursados is not null
),
escopos as (
    select 'unb' as escopo, 'unb' as escopo_id, s from formados
    union all
    select 'campus', campus, s from formados
    union all
    select 'curso', curso_sk, s from formados
),
totais as (
    select escopo, escopo_id, count(*) as formados_com_tempo
    from escopos
    group by escopo, escopo_id
    having count(*) >= {{ var('traj_min_formados_tempo') }}
),
grade as (select generate_series(6, 20) as semestres)
select
    t.escopo,
    t.escopo_id,
    g.semestres,
    t.formados_com_tempo,
    round(count(*) filter (where (g.semestres = 6 and e.s <= 6) or (g.semestres = 20 and e.s >= 20)
                                 or (g.semestres between 7 and 19 and e.s = g.semestres))::numeric
          / t.formados_com_tempo, 4) as parcela_no_semestre,
    round(count(*) filter (where e.s <= g.semestres or g.semestres = 20)::numeric / t.formados_com_tempo, 4) as parcela_ate
from totais t
cross join grade g
join escopos e on e.escopo = t.escopo and e.escopo_id = t.escopo_id
group by t.escopo, t.escopo_id, g.semestres, t.formados_com_tempo
