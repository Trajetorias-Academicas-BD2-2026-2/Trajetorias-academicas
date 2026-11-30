-- Uma linha: de onde vêm os números das trajetórias e com que regras foram feitos.
-- O painel mostra isso no rodapé e na página "Sobre os dados".
select
    l.lote,
    l.coletado_em,
    date '{{ var("traj_retrato_em") }}' as retrato_em,
    l.carregado_em,
    (select count(*) from {{ ref('fct_vinculos') }}) as vinculos,
    (select count(*) from {{ ref('dim_curso_unb') }}) as cursos,
    (select min(ano_ingresso) from {{ ref('fct_vinculos') }}) as primeira_coorte,
    (select max(ano_ingresso) from {{ ref('fct_vinculos') }}) as ultima_coorte,
    {{ var('traj_ultima_coorte_madura') }} as ultima_coorte_madura,
    {{ var('traj_k_minimo') }} as k_minimo,
    now() as processado_em
from {{ source('trajetoria', 'lote') }} l
order by l.coletado_em desc, l.lote desc
limit 1
