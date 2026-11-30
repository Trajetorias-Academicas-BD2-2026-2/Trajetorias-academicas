{#
  Indicadores de trajetória, definidos uma vez e usados em todos os marts.

  Denominador ("base"): ingressantes menos os vínculos que terminaram por
  motivo externo (falecimento, anulação, fim de intercâmbio/convênio), que
  não são nem conclusão nem evasão. É a convenção dos indicadores de
  trajetória do Inep, que excluem falecidos da coorte.

  Proteção de dados: grupo com base < var('traj_k_minimo') (10) tem TODOS os
  números suprimidos (nulos) e suprimido = true. Um grupo pequeno de, por
  exemplo, ingressantes indígenas de um curso numa coorte permitiria
  reidentificar pessoas.
#}

{% macro trajetoria_agregados() %}
    count(*)                                                                 as ingressantes_bruto,
    count(*) filter (where desfecho <> 'outro')                              as base_bruta,
    count(*) filter (where desfecho = 'formado')                             as formados_bruto,
    count(*) filter (where desfecho = 'evasao')                              as evadidos_bruto,
    count(*) filter (where desfecho = 'troca_de_curso')                      as trocas_bruto,
    count(*) filter (where desfecho = 'ativo')                               as ativos_bruto,
    count(*) filter (where desfecho = 'trancado')                            as trancados_bruto,
    count(*) filter (where desfecho = 'outro')                               as outros_bruto,
    count(*) filter (where desfecho = 'formado' and semestres_cursados <= 12) as formados_ate_6_anos_bruto,
    percentile_cont(0.5) within group (order by semestres_cursados)
        filter (where desfecho = 'formado')                                  as mediana_semestres_bruta,
    avg(semestres_cursados) filter (where desfecho = 'formado')              as media_semestres_bruta,
    count(semestres_cursados) filter (where desfecho = 'formado')            as formados_com_tempo_bruto
{% endmacro %}

{% macro trajetoria_publicar(alias='a') %}
    {%- set k = var('traj_k_minimo') -%}
    {%- set ok = alias ~ '.base_bruta >= ' ~ k -%}
    not ({{ ok }})                                                                       as suprimido,
    case when {{ ok }} then {{ alias }}.ingressantes_bruto end                           as ingressantes,
    case when {{ ok }} then {{ alias }}.base_bruta end                                   as base,
    case when {{ ok }} then {{ alias }}.formados_bruto end                               as formados,
    case when {{ ok }} then {{ alias }}.evadidos_bruto end                               as evadidos,
    case when {{ ok }} then {{ alias }}.trocas_bruto end                                 as trocas_de_curso,
    case when {{ ok }} then {{ alias }}.ativos_bruto end                                 as ativos,
    case when {{ ok }} then {{ alias }}.trancados_bruto end                              as trancados,
    case when {{ ok }} then {{ alias }}.outros_bruto end                                 as outros,
    case when {{ ok }} then round({{ alias }}.formados_bruto::numeric / {{ alias }}.base_bruta, 4) end as taxa_conclusao,
    case when {{ ok }} then round({{ alias }}.evadidos_bruto::numeric / {{ alias }}.base_bruta, 4) end as taxa_evasao,
    case when {{ ok }} then round({{ alias }}.trocas_bruto::numeric / {{ alias }}.base_bruta, 4) end   as taxa_troca_de_curso,
    case when {{ ok }} then round(({{ alias }}.ativos_bruto + {{ alias }}.trancados_bruto)::numeric / {{ alias }}.base_bruta, 4) end as taxa_ainda_matriculados,
    case when {{ ok }} then round({{ alias }}.formados_ate_6_anos_bruto::numeric / {{ alias }}.base_bruta, 4) end as taxa_conclusao_ate_6_anos,
    case when {{ ok }} and {{ alias }}.formados_com_tempo_bruto >= {{ k }}
         then {{ alias }}.mediana_semestres_bruta end                                    as mediana_semestres_ate_formar,
    case when {{ ok }} and {{ alias }}.formados_com_tempo_bruto >= {{ k }}
         then round({{ alias }}.media_semestres_bruta::numeric, 1) end                   as media_semestres_ate_formar
{% endmacro %}
