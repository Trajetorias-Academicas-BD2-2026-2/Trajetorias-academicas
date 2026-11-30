# Banco de perguntas da arguição

Resposta curta, de 30 a 60 segundos, e onde está a evidência. As perguntas de gestão vêm primeiro.

## Gestão

| # | Pergunta provável | Resposta | Evidência |
|---|---|---|---|
| G1 | O que a coordenação decide hoje que antes não decidia? | Com quem negociar e o quê. Ex.: Eletrônica tem 79% dos lugares de 2026 vindos de fora da FCTE e 43 de 55 obrigatórias sem nenhum lugar; o painel lista essas matérias com o departamento responsável | Painel (cenas 5–7) |
| G2 | Por que vaga reservada e não lotação? | A série de vagas ocupadas não está nas fontes públicas que testamos. Medir reserva com honestidade vale mais do que inferir lotação sem dado | ADR-0003, cena 1 do painel |
| G3 | Esse número de Software (7×) é real? | É o que o SIGAA publica. A partir de 2023/2 as reservas de 50 vagas ou mais ficaram comuns, o que parece mudança de registro. O painel avisa e lista as reservas de 50 lugares ou mais para conferir com o departamento | Cena 4 (marco 2023/2), lista "Vale conferir" |
| G4 | Quanto custa manter? | Zero de infraestrutura: o GitHub Actions roda o pipeline e os testes toda semana e o Pages hospeda. Esforço: um lote novo por semestre | ADR-0007, workflow `Publicar painel` |
| G5 | Por que tiraram a Pauta da coordenação? | Todo item era sobre um semestre já encerrado, e não há fonte pública com a oferta prevista para comparar. Nenhum item levava a uma ação. Ela foi entregue na E4 e retirada de forma registrada; volta se surgir uma fonte de oferta planejada | ADR-0009, `e4-etl-reverso.txt` (histórico) |
| G6 | O que o portal mostra sobre toda a UnB? | Para cada curso, campus e departamento: quantos se formam, saem ou trocam de curso e em quanto tempo, também por cota, forma de ingresso, sexo, raça/cor e idade. São 128.842 trajetórias reais, de 2010 a 2024 | ADR-0008, portal |
| G6b | De onde vêm os dados dos alunos? São reais? | Dos Dados Abertos da UnB (SIGRA e SIGAA, licença CC-BY), com a situação de cada aluno em 15/07/2024. São 128.842 trajetórias reais de quem entrou de 2010 a 2024 | ADR-0008, `trajetorias-carga.txt` |
| G6c | Como a UnB se compara às outras universidades? | Pelo Inep, coorte 2016, a UnB formou 47,8%, as federais 42,1% e o Brasil 38,4%. Mas no prazo previsto a UnB fica atrás: 23,9% contra 31,6% | `inep-comparacao.txt`, cena 7 |
| G6d | Por que as taxas usam só quem entrou até 2016? | Porque metade da turma de 2019 ainda estudava em 2024. A taxa dela não está pronta. As turmas recentes aparecem na série, como em andamento | Cena 4 do portal |
| G7 | Tem risco de LGPD? | Dois dados pessoais. O nome de docente não aparece em nenhuma tela e fica bloqueado por coluna. A trajetória de estudante chega pseudonimizada e é minimizada na coleta (hash com sal, faixa etária), e grupos com menos de 10 alunos nunca aparecem. O que não conseguimos apagar é o histórico do git, e isso está declarado | `docs/lgpd.md` §8 |
| G8 | Um coordenador pode ver os dados de outro curso? | Não. Recorte de linha: cada coordenador só vê o próprio curso | `e4-acesso.txt` |
| G9 | O que falta para ser usado de verdade? | Pedido via LAI para ter ocupação real, as versões curriculares antigas e a validação das premissas de uso com um coordenador | Retrospectiva, "Dívida técnica" |
| G10 | Por que confiar no painel? | Cada número tem uma definição só, testada contra todas as telas a cada execução. Uma divergência provocada foi pega | `e4-consistencia.txt` |

## Técnica

| # | Pergunta provável | Resposta | Evidência |
|---|---|---|---|
| T1 | Qual a granularidade do fato e por quê? | Uma linha por turma × curso. É a menor unidade do dado (a reserva). A turma já determina disciplina e semestre. Medimos as três granularidades: 1.776 / 676 / 45 linhas | ADR-0006 |
| T2 | Por que estrela, e não Data Vault ou OBT? | Uma fonte e esquema estável. Data Vault triplicaria os objetos sem integração a fazer. Uma tabela única contaria a mesma turma até 5 vezes ao somar por disciplina | ADR-0006 |
| T3 | Como a métrica é calculada? | `lugares_guardados` = soma de "Vgs Reservadas" nas obrigatórias do currículo de referência de 2026.1, definida em `semantica.yml` (MetricFlow, versão 1) | `semantica.yml`, rodapé do painel |
| T4 | Por que MetricFlow e não views? | Centraliza a definição com versão e descrição e gera o dicionário. Com views, a regra do filtro se repetiria em cada uma | ADR-0007 |
| T5 | Como garantem que as telas não divergem? | `tests/metricas_consistentes.py`: MetricFlow, tabela oficial, mart e API do painel comparados no CI | `e4-consistencia.txt` |
| T6 | Como o dado de estudante é protegido no pipeline? | Na coleta: código vira hash (sal público, para o lote ser reprodutível), nascimento vira faixa etária. No banco: schema sem acesso para o consumo, insert-only. No dbt: supressão k = 10 testada. No consumo: o papel do painel não lê o fato (V016), e o CI confere o JSON | ADR-0008, `test_trajetoria_supressao.sql` |
| T6b | Por que juntar SIGRA e SIGAA? | O SIGRA só guarda quem saiu antes da migração de 2020; quem ainda estudava foi para o SIGAA. Só com o SIGRA, as taxas ignorariam quem demora mais | ADR-0008 |
| T6c | O que é troca de curso, e por que não conta como evasão? | Um aluno que cancela um curso e aparece depois em outro curso da UnB continua na universidade. Detectamos isso dentro de cada sistema (2.750 casos no SIGAA, 959 no SIGRA) | `loader/coletar_trajetorias.py`, `reclassificar_trocas` |
| T6d | Como ligam a UnB ao Inep? | Pelo código e-MEC do cadastro oficial de cursos da UnB, nunca pelo nome. 121 de 134 códigos casam, e 110 cursos são comparados. "Mesmo curso" = mesmo rótulo CINE, grau e modalidade, em grupos com 3 cursos ou mais | `mart_comparacao_inep` |
| T6e | Por que o sal da pseudonimização é público? | O projeto é aberto: qualquer pessoa regenera o mesmo lote. Ligar o lote ao arquivo da UnB não revela nada, porque o arquivo da UnB é público e mais detalhado. A proteção real é a minimização e a supressão k = 10 | ADR-0008, `docs/lgpd.md` §8 |
| T7 | Por que não Debezium na E2? | A recarga completa leva menos de 3 s e o dado muda uma vez por semestre. A outbox mostra a mudança sem JVM e Kafka. Gatilho para trocar: latência abaixo de 1 min ou mais de um consumidor | ADR-0005 |
| T8 | Como o RLS sobrevive ao dbt recriar as tabelas? | Função `aplicar_acesso_analytics()` no `on-run-end` do dbt, e um teste que confere as políticas depois do build | V012, `acesso_checks.sql` |
| T9 | O painel publicado lê o banco? | Não. Lê uma cópia em JSON gerada pelo Actions depois dos testes. Local: lê com o papel `painel`, sem acesso ao OLTP | ADR-0007, `painel.yml` |
| T10 | Como tratam dado atrasado? | Entra na partição do semestre do evento, por reprocessamento de janela, e não na data de ingestão. No fato, o incremental refaz os semestres que receberam linha nova | ADR-0005, ADR-0006 |
| T11 | E a SCD? | `dim_disciplina` por snapshot (tempo de processamento) e `dim_curriculo_componente` (tempo de negócio, versão curricular) | `scd.txt` |
| T12 | Que otimização o EXPLAIN mostrou? | Um CTE agregado sem estatística (estimou 5 linhas, eram 254) levava a 1.681 buscas por índice. A reescrita caiu de 5.721 para 188 buffers. O índice da V008 era idêntico à PK e foi removido | `explain-antes/depois.txt` |
| T13 | Algum gatilho de ADR disparou? | Dois na E1, revistos no mesmo dia. Um parcial na E3 (histórico de execuções → GitHub Actions) | `docs/adr/README.md` |
| T14 | Como seguir uma coluna até a fonte? | Painel → `metricas_oficiais` → MetricFlow → `fct_reservas` → `reserva_vaga` → CSV (SHA-256) → SIGAA "Vgs Reservadas" | `docs/catalogo-e-linhagem.md`, catálogo publicado |
| T15 | Reidentificação? | Reservas: o painel não mostra turma nem horário. Trajetórias: todo grupo publicado tem pelo menos 10 alunos, inclusive a contagem; o risco residual de subtração entre recortes está declarado | `docs/lgpd.md` §6 e §8 |

## Perguntas difíceis (ter a resposta pronta)

- **"Vocês corrigiram E1–E3 depois do prazo?"** Sim: na revisão de 17/11 encontramos lacunas reais (CDC de demonstração, EXPLAIN inválido, sem SCD). Corrigimos e registramos no diário. As tags marcam o estado corrigido.
- **"O teste de consistência não é circular?"** Não. Ele compara a tabela que os consumidores leem com o MetricFlow recalculando agora e com o mart da E3, que é um caminho SQL independente. A divergência provocada foi pega pelas duas comparações.
- **"Vocês tiraram um item do checklist da E4?"** Sim, de forma deliberada e registrada (ADR-0009). O ETL reverso foi entregue e demonstrado na tag `e4`. Na revisão, vimos que os itens eram sobre semestres encerrados e não levavam a nenhuma ação. Manter um sistema só para cumprir o checklist contradiz o próprio critério da E4, que é um sistema onde alguém age.
- **"Por que as taxas usam só quem entrou até 2016?"** Porque a turma de 2019, por exemplo, ainda tinha metade dos alunos estudando em julho de 2024. A taxa dela não está pronta. As turmas recentes aparecem na série, marcadas como em andamento.
