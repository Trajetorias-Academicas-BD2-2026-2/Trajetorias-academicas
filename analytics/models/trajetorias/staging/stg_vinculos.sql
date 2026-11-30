-- Vínculos do lote mais recente. Cada lote é um retrato (insert-only); o mais
-- novo é o estado atual de cada vínculo.
with ultimo as (
    select lote from {{ source('trajetoria', 'lote') }}
    order by coletado_em desc, lote desc
    limit 1
)
select
    v.lote,
    v.id_vinculo,
    v.fonte,
    v.curso_chave,
    v.curso_nome,
    v.campus,
    -- departamento: SIGRA escreve "UnB - Faculdade do Gama", SIGAA "FACULDADE DO GAMA"
    upper(trim(regexp_replace(coalesce(v.unidade_origem, ''), '^UnB\s*-\s*', '', 'i'))) as unidade_origem,
    v.ano_ingresso,
    v.ano_ingresso <= {{ var('traj_ultima_coorte_madura') }} as coorte_madura,
    v.forma_ingresso,
    v.cota,
    v.grupo_cota,
    v.sexo,
    v.raca_cor,
    v.faixa_etaria,
    v.assistencia_estudantil,
    v.desfecho,
    v.motivo_saida,
    v.ano_saida,
    v.periodo_saida,
    v.saida_aproximada,
    v.semestres_cursados,
    v.coletado_em,
    v.ingerido_em
from {{ source('trajetoria', 'vinculo') }} v
join ultimo using (lote)
-- cursos fora da análise (var traj_cursos_excluidos, ADR-0008): ficam no OLTP, não seguem adiante
where v.curso_chave || '|' || v.campus not in (
    {%- for c in var('traj_cursos_excluidos') %}'{{ c }}'{% if not loop.last %}, {% endif %}{% endfor -%}
)
