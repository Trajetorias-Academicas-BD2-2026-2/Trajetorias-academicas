-- Uma linha por curso de graduação da UnB, identificado por nome e campus.
-- O mesmo nome pode existir em mais de um campus (Enfermagem, Farmácia, Saúde
-- Coletiva) e em mais de um turno; turnos viram uma lista, campi viram cursos.
-- Cursos que só aparecem no SIGRA (nomes antigos, habilitações extintas) entram
-- com em_cadastro = false.
with vinculos as (
    select
        curso_chave,
        campus,
        count(*) as vinculos,
        mode() within group (order by curso_nome) as nome_nos_vinculos,
        mode() within group (order by unidade_origem) filter (where fonte = 'SIGAA') as unidade_sigaa,
        mode() within group (order by unidade_origem) as unidade_qualquer,
        min(ano_ingresso) as primeiro_ingresso,
        max(ano_ingresso) as ultimo_ingresso
    from {{ ref('stg_vinculos') }}
    group by curso_chave, campus
),
cadastro as (
    select
        nome_chave,
        campus,
        min(nome) as nome,
        mode() within group (order by unidade_responsavel) as unidade,
        mode() within group (order by area_conhecimento) as area_conhecimento,
        string_agg(distinct grau_academico, ' / ' order by grau_academico) as grau_academico,
        string_agg(distinct turno, ', ' order by turno) as turnos,
        string_agg(distinct modalidade, ', ' order by modalidade) as modalidade,
        string_agg(distinct codigo_inep, ',' order by codigo_inep) as codigos_inep,
        bool_or(situacao = 'ATIVO') as ativo
    from {{ source('trajetoria', 'curso') }}
    group by nome_chave, campus
)
select
    md5(v.curso_chave || '|' || v.campus) as curso_sk,
    trim(both '-' from regexp_replace(lower(v.curso_chave || ' ' ||
        translate(v.campus, 'âÂ', 'aA')), '[^a-z0-9]+', '-', 'g')) as curso_slug,
    coalesce(c.nome, upper(v.nome_nos_vinculos)) as curso_nome,
    v.curso_chave,
    v.campus,
    upper(coalesce(c.unidade, v.unidade_sigaa, v.unidade_qualquer)) as unidade,
    c.area_conhecimento,
    c.grau_academico,
    c.turnos,
    c.modalidade,
    c.codigos_inep,
    c.nome is not null as em_cadastro,
    coalesce(c.ativo, false) as ativo,
    v.vinculos,
    v.primeiro_ingresso,
    v.ultimo_ingresso
from vinculos v
left join cadastro c on c.nome_chave = v.curso_chave and c.campus = v.campus
