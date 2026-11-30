-- Inep: taxas entre 0 e 1, cobertura mínima da UnB (cursos casados pelo código e-MEC) e,
-- no panorama, os três grupos presentes nas duas coortes.
select 'taxa fora de 0..1' as problema, grupo || ' ' || ano_ingresso as onde
from {{ ref('mart_comparacao_inep') }}
where taxa_conclusao not between 0 and 1 or taxa_desistencia not between 0 and 1
union all
select 'poucos cursos da UnB casados com o Inep', count(distinct curso_sk)::text
from {{ ref('mart_comparacao_inep') }} where grupo = 'UnB (Inep)'
having count(distinct curso_sk) < 60
union all
select 'panorama sem os três grupos', ano_ingresso::text
from {{ ref('mart_inep_panorama') }} where area = 'Todas as áreas'
group by ano_ingresso having count(distinct grupo) <> 3
