-- Cursos fora da análise (var traj_cursos_excluidos) não podem aparecer na dimensão nem no fato.
select d.curso_chave || '|' || d.campus as curso, 'dim_curso_unb' as onde
from {{ ref('dim_curso_unb') }} d
where d.curso_chave || '|' || d.campus in (
    {%- for c in var('traj_cursos_excluidos') %}'{{ c }}'{% if not loop.last %}, {% endif %}{% endfor -%})
