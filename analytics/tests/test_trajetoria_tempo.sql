-- Distribuição do tempo: parcelas somam 1, a acumulada nunca diminui e todo escopo publicado tem a base mínima.
with soma as (
    select escopo, escopo_id, sum(parcela_no_semestre) as total, min(formados_com_tempo) as n
    from {{ ref('mart_trajetoria_tempo') }} group by escopo, escopo_id
),
ordem as (
    select escopo, escopo_id, semestres, parcela_ate,
           lag(parcela_ate) over (partition by escopo, escopo_id order by semestres) as anterior
    from {{ ref('mart_trajetoria_tempo') }}
)
select escopo, escopo_id, 'parcelas não somam 1' as problema from soma where abs(total - 1) > 0.002
union all
select escopo, escopo_id, 'base abaixo do mínimo' from soma where n < {{ var('traj_min_formados_tempo') }}
union all
select escopo, escopo_id, 'acumulada diminui no semestre ' || semestres from ordem where parcela_ate < anterior - 0.0001
