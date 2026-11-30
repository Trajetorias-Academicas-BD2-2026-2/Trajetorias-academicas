-- Os desfechos somam os ingressantes, a base exclui só os "outros" e toda taxa fica entre 0 e 1.
select 'coorte' as mart, escopo, escopo_id, ano_ingresso::text as grupo
from {{ ref('mart_trajetoria_coorte') }}
where not suprimido and (
      formados + evadidos + trocas_de_curso + ativos + trancados + outros <> ingressantes
   or base <> ingressantes - outros
   or abs(taxa_conclusao + taxa_evasao + taxa_troca_de_curso + taxa_ainda_matriculados - 1) > 0.001
   or taxa_conclusao_ate_6_anos > taxa_conclusao)
union all
select 'recorte', escopo, escopo_id, dimensao || ':' || categoria
from {{ ref('mart_trajetoria_recorte') }}
where not suprimido and (
      formados + evadidos + trocas_de_curso + ativos + trancados + outros <> ingressantes
   or base <> ingressantes - outros
   or abs(taxa_conclusao + taxa_evasao + taxa_troca_de_curso + taxa_ainda_matriculados - 1) > 0.001)
