-- LGPD: nenhum grupo com menos de k alunos pode ter número publicado, e todo
-- grupo publicado precisa ter pelo menos k alunos na base.
select 'coorte' as mart, escopo, escopo_id, ano_ingresso::text as grupo, base
from {{ ref('mart_trajetoria_coorte') }}
where (suprimido and (ingressantes is not null or formados is not null or taxa_conclusao is not null))
   or (not suprimido and base < {{ var('traj_k_minimo') }})
union all
select 'recorte', escopo, escopo_id, dimensao || ':' || categoria, base
from {{ ref('mart_trajetoria_recorte') }}
where (suprimido and (ingressantes is not null or formados is not null or taxa_conclusao is not null))
   or (not suprimido and base < {{ var('traj_k_minimo') }})
