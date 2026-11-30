-- Comparação de cada curso da UnB com o mesmo curso em outras instituições, pelo Inep.
-- "Mesmo curso" = mesmo rótulo CINE, grau e modalidade. Grupos:
--   UnB (Inep)  o próprio curso da UnB medido pelo Inep (mesma régua dos outros dois);
--   Federais    cursos iguais em instituições federais, menos a UnB;
--   Brasil      cursos iguais em todas as instituições, menos a UnB.
-- Taxas ponderadas pelos ingressantes (soma dos concluintes / soma dos ingressantes).
-- Atenção: para o Inep, "desistência" inclui quem trocou de curso na mesma instituição.
with mapa as (
    select d.curso_sk, trim(codigo)::int as co_curso
    from {{ ref('dim_curso_unb') }} d
    cross join lateral unnest(string_to_array(d.codigos_inep, ',')) as codigo
    where d.codigos_inep is not null and trim(codigo) ~ '^[0-9]+$'
),
unb as (
    select m.curso_sk, i.*
    from mapa m
    join {{ ref('stg_inep_curso_coorte') }} i on i.e_unb and i.co_curso = m.co_curso
),
-- a "identidade" do curso da UnB: o rótulo CINE, grau e modalidade com mais ingressantes
perfil as (
    select distinct on (curso_sk, ano_ingresso)
        curso_sk, ano_ingresso, co_cine_rotulo, no_cine_rotulo, tp_grau_academico, tp_modalidade_ensino
    from unb
    order by curso_sk, ano_ingresso, qt_ingressante desc
),
linhas as (
    select u.curso_sk, u.ano_ingresso, 'UnB (Inep)' as grupo, 1 as ordem,
           u.co_ies, u.qt_ingressante, u.qt_concluinte_acum, u.qt_desistencia_acum, u.qt_permanencia,
           u.tca_no_prazo, u.prazo_integralizacao
    from unb u
    union all
    select p.curso_sk, p.ano_ingresso, g.grupo, g.ordem,
           i.co_ies, i.qt_ingressante, i.qt_concluinte_acum, i.qt_desistencia_acum, i.qt_permanencia,
           i.tca_no_prazo, i.prazo_integralizacao
    from perfil p
    cross join (values ('Federais', 2, true), ('Brasil', 3, false)) as g(grupo, ordem, so_federais)
    join {{ ref('stg_inep_curso_coorte') }} i
      on i.ano_ingresso = p.ano_ingresso and i.co_cine_rotulo = p.co_cine_rotulo
     and i.tp_grau_academico = p.tp_grau_academico and i.tp_modalidade_ensino = p.tp_modalidade_ensino
     and not i.e_unb and (i.e_federal or not g.so_federais)
),
agregado as (
    select curso_sk, ano_ingresso, grupo, min(ordem) as ordem,
           count(*) as cursos, count(distinct co_ies) as instituicoes,
           sum(qt_ingressante) as ingressantes,
           sum(qt_concluinte_acum) as concluintes, sum(qt_desistencia_acum) as desistentes,
           sum(qt_permanencia) as permanecem,
           sum(tca_no_prazo * qt_ingressante) / nullif(sum(qt_ingressante) filter (where tca_no_prazo is not null), 0) as tca_no_prazo_pond,
           round(avg(prazo_integralizacao), 1) as prazo_medio_anos
    from linhas
    group by curso_sk, ano_ingresso, grupo
)
select
    a.curso_sk,
    a.ano_ingresso,
    a.grupo,
    a.ordem,
    p.no_cine_rotulo as curso_cine,
    p.tp_grau_academico,
    p.tp_modalidade_ensino,
    a.cursos,
    a.instituicoes,
    a.ingressantes,
    round(a.concluintes::numeric / a.ingressantes, 4) as taxa_conclusao,
    round(a.desistentes::numeric / a.ingressantes, 4) as taxa_desistencia,
    round(coalesce(a.permanecem, 0)::numeric / a.ingressantes, 4) as taxa_permanencia,
    round(a.tca_no_prazo_pond / 100, 4) as taxa_conclusao_no_prazo,
    a.prazo_medio_anos,
    -- grupo de referência com poucos cursos não é comparável
    a.grupo = 'UnB (Inep)' or a.cursos >= {{ var('inep_min_cursos_grupo') }} as comparavel
from agregado a
join perfil p on p.curso_sk = a.curso_sk and p.ano_ingresso = a.ano_ingresso
