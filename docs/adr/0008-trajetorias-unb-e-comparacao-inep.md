# ADR-0008: Trajetórias de toda a UnB a partir dos Dados Abertos, minimizadas na coleta, com comparação externa pelo Inep

- **Status:** aceito
- **Data:** 2026-11-30
- **Decisores:** Squad G2 — Ana Joyce · Gustavo Alves · Gabriel Lima da Silva · Nathan Abreu · Guilherme Evangelista · Angélica Campos · Davi Araújo
- **Relação com outros ADRs:**
  - **Amplia** o escopo do ADR-0003: as reservas da FCTE continuam como estão.
  - **Reaproveita** do ADR-0004 o lote versionado com SHA-256.
  - **Reaproveita** do ADR-0006 a estrela em dbt.

## Contexto

O projeto nasceu como **Trajetórias Acadêmicas UnB**, com três objetivos:

- tempo de formação, conclusão e evasão de cada curso;
- os mesmos indicadores por cota e forma de ingresso;
- comparação com outras instituições.

Em 28/09 a coleta do SIGAA não trouxe dado de alunos. A pergunta virou "vagas reservadas para as engenharias da FCTE" (ADR-0003), e a extensão Inep da documentação nunca carregou dado real: os ZIPs davam HTTP 502. Ela foi removida do site em 17/11 sem um ADR que registrasse a saída. Este ADR registra a volta.

Dois fatos novos mudaram a situação:

1. **Os Dados Abertos da UnB publicam a trajetória de cada aluno de graduação.** No conjunto "Listagem de discentes... concluintes" (atualizado em 17/06/2025; os arquivos `SIGRA.csv` e `SIGAA.csv` são de **15/07/2024**, e a situação de cada aluno é a dessa data):
   - `SIGRA.csv` traz ingressos de 2010 a 2020, com forma de ingresso, cota, forma de saída e semestre de saída;
   - `SIGAA.csv` traz ingressos de 2011 a 2024, com cota, status atual e data do diploma.

   O código do aluno já vem pseudonimizado pela UnB.
2. **A professora pediu um dado de fora da UnB** para comparar.

A Squad decidiu manter as reservas da FCTE, que tratam de um problema real e já estão prontas, como uma seção do portal. O portal passa a cobrir toda a UnB.

**Carga** (medida em 30/11/2026):

| | Valor |
|---|---|
| Arquivos brutos | SIGRA 25,8 MB (85.121 linhas), SIGAA 20,4 MB (111.385 linhas), cadastro de cursos 45 kB (157 cursos) |
| Lote minimizado | 131.563 vínculos de graduação (59.392 SIGRA + 72.171 SIGAA), 3,6 MB em `vinculos.csv.gz` |
| Coleta + minimização | 3,4 s (`loader/coletar_trajetorias.py --sem-baixar`) |
| Escrita | um lote novo quando o portal da UnB atualizar os arquivos de alunos (os atuais são de 07/2024); nada entre lotes |
| Leitura | o portal lê os marts agregados e a dimensão de curso (3.128 linhas de recorte, 1.789 de coorte, 1.650 de tempo e a comparação com o Inep); JSON de 2,4 MB, 168 kB comprimido |

## Decisão 1: de onde vem a trajetória

| Alternativa | O que dá | Por que sim ou não |
|---|---|---|
| **Dados Abertos da UnB (SIGRA + SIGAA)** | vínculo a vínculo, com cota, forma de ingresso, desfecho e tempo | **Escolhida.** É a fonte oficial e é aberta (CC-BY). Permite qualquer recorte, inclusive por cota |
| Anuário Estatístico da UnB (DPO) | tabelas já agregadas por ano | Não traz coorte nem cota por curso; não permite medir o tempo até formar |
| Pedido pela LAI | o que a UnB quiser fornecer | Prazo de 20 a 30 dias; incompatível com a entrega de 02/12 |
| Raspar o SIGAA | — | Não há página pública com o histórico do aluno; o ADR-0004 já descartou raspagem a cada carga |

**Duas armadilhas da fonte, tratadas no código:**

1. **O SIGRA só guarda quem saiu antes da migração de 2020.** Quem ainda estudava foi para o SIGAA, com outro código. Por isso cada coorte junta as duas bases: taxas só do SIGRA ignorariam justamente quem demora mais. Os códigos não se cruzam (0 em comum), então as bases são disjuntas.
2. **Arquivos de 2025 sem ligação.** A UnB publicou em 2025 a lista de ativos de 2025.1 e os concluintes de 2024.1 a 2025.1, mas com nome e CPF parcial, sem cota e com outro identificador. Eles não atualizam a trajetória de ninguém, e por isso não foram usados (decisão da Squad em 30/11: manter as taxas nas turmas encerradas e deixar claro que a base vai até 2024).
3. **No SIGAA, uma linha por auxílio estudantil.** São 19.202 linhas repetidas, unificadas num vínculo com `assistencia_estudantil = sim/não`.

## Decisão 2: proteção de dados

O arquivo da UnB não traz nome, mas a combinação de data de nascimento, sexo, raça, curso e ano identifica pessoas.

| Alternativa | Risco | Custo |
|---|---|---|
| Opção nula: guardar o arquivo como a UnB publica | data de nascimento + perfil reidentifica; o código do aluno liga o lote ao arquivo original | zero |
| **Minimizar na coleta e suprimir no consumo** | resíduo baixo (ver abaixo) | um passo de 3,4 s e um teste por camada |
| Privacidade diferencial (ruído nos agregados) | menor | distorce grupos pequenos, que são justamente os que interessam (cotas por curso); desproporcional para dado já aberto pela UnB |

**Escolhida: minimizar na coleta e suprimir no consumo.**

1. **Na coleta** (`loader/coletar_trajetorias.py`), antes de qualquer coisa ir ao git ou ao banco:
   - o código do aluno vira um hash SHA-256 com um **sal público e fixo** (`SAL_PADRAO` no coletor). Primeiro o sal era secreto; em 30/11 a Squad decidiu publicá-lo, porque o projeto é aberto e qualquer pessoa precisa conseguir regenerar o mesmo lote. A ligação que o sal secreto impedia (lote → arquivo da UnB) não revela nada novo, já que o arquivo da UnB é público e mais detalhado;
   - a data de nascimento vira faixa etária no ingresso;
   - os auxílios viram sim/não;
   - os nomes de coordenadores do cadastro de cursos saem;
   - os brutos ficam em `data/brutos/`, fora do git.
2. **No banco:** o schema `trajetoria` não dá acesso a ninguém além do dono. O teste `sanity_checks.sql` falha se aparecer coluna de nome, nascimento, CPF ou código de aluno.
3. **Na camada analítica:**
   - grupo com menos de **k = 10** alunos tem **todos** os números nulos, inclusive a contagem (`suprimido = true`);
   - o teste `test_trajetoria_supressao` confere isso;
   - o CI confere de novo no JSON publicado.
4. **No consumo:**
   - o papel `painel` lê só marts e a dimensão de curso;
   - a V016 tira dele o fato `fct_vinculos` e as views `stg_*`;
   - isso corrige também o achado da revisão de 30/11, em que o `painel` lia `stg_reservas` por uma view;
   - `tests/acesso_checks.sql` confere.

## Decisão 3: modelo

**OLTP:**

- O `trajetoria.vinculo` é **insert-only, com chave `(lote, id_vinculo)`**. O status muda entre coletas (ativo → formado), então cada lote é um retrato novo e o anterior fica preservado, como as reservas.
- Um lote com o mesmo nome e outro conteúdo é recusado; isso foi testado.
- O `trajetoria.curso` recebe upsert, como o catálogo do ADR-0003.
- O schema é separado de `public`: são domínios e ritmos diferentes.

**Camada analítica:**

| Modelo | Granularidade | Linhas |
|---|---|---:|
| `fct_vinculos` | um vínculo aluno × curso (lote mais recente, sem a entrada genérica excluída) | 128.842 |
| `dim_curso_unb` | um curso = nome × campus (turnos viram lista) | 161 |
| `mart_trajetoria_coorte` | escopo (UnB, campus, curso) × ano de ingresso | 1.789 (323 suprimidas) |
| `mart_trajetoria_tempo` | escopo × semestres até formar (6 a 20), coortes encerradas; só escopos com 30 formados ou mais | 1.650 |
| `mart_trajetoria_recorte` | escopo × dimensão (cota, forma de ingresso, sexo, raça/cor, idade) × categoria, coortes encerradas | 3.898 (1.197 suprimidas; 3.128 vão ao portal, sem o detalhe de cota) |

Os indicadores são definidos **uma vez**, na macro `analytics/macros/trajetoria.sql`, e usados pelos dois marts.

**Regras de negócio (cada uma testada em `loader/tests/test_trajetorias.py`):**

- **Desfecho:**
  - formado;
  - evasão (abandono, desligamento, cancelamento, jubilamento, transferência para outra IES);
  - troca de curso (novo vestibular, mudança de curso);
  - ativo, trancado;
  - outro (falecimento, anulação, fim de intercâmbio ou convênio).
- **Base das taxas:** ingressantes menos "outro", como o Inep, que exclui falecidos.
- **Troca de curso detectada:** evasão seguida de vínculo em outro curso, no mesmo ano ou depois, vira troca de curso. Foram 2.750 casos no SIGAA e 959 no SIGRA. A pessoa continua na UnB.
- **Coorte encerrada:** ingresso até 2016, ou seja, 8 anos ou mais de acompanhamento até o retrato de 15/07/2024. É o recorte das taxas de resumo; coortes mais novas aparecem só na série, marcadas como "em andamento".
- **Entrada genérica fora da análise:** "Engenharia" no Gama tinha 76% de "evasão", que na verdade era a escolha de habilitação, feita com matrícula nova (só 51 de 1.527 vínculos se ligam). Primeiro marcamos o curso e o tiramos dos totais. Depois a Squad decidiu (30/11) **tirá-lo de toda a análise**, porque a página dele confundia mais do que informava. Os vínculos continuam no OLTP, que é insert-only; o staging os exclui (`var traj_cursos_excluidos`), e o teste `test_trajetoria_cursos_excluidos` garante que não voltam.
- **Tempo até formar:** semestres do ano de ingresso até a saída. O erro é de até 1 semestre, porque só o ano de ingresso é publicado. No SIGAA, o semestre vem da data de registro do diploma (`saida_aproximada`).

## Decisão 4: dado de fora da UnB

| Alternativa | O que compara | Situação |
|---|---|---|
| **Inep, Indicadores de Trajetória da Educação Superior** | conclusão, desistência e permanência por curso e IES, para todo o país, com o mesmo método | **Escolhida**: é a comparação "mesmo curso em outras universidades" pedida |
| Dados abertos de outra universidade (ex.: UFPE, com cota) | os mesmos indicadores, também por cota | Opcional: exige harmonizar outro vocabulário e cobre uma instituição só |
| Microdados do Censo da Educação Superior | contagens anuais por curso | Vários GB; não dá coorte; mais trabalho que o anterior |

**Como carregar o Inep sem depender do site, que deu HTTP 502 em outubro:**

- o arquivo é baixado uma vez, pelo navegador;
- fica versionado em `data/inep_trajetoria/` com SHA-256;
- entra pelo mesmo padrão de lote do ADR-0004.

A ligação UnB ↔ Inep usa o `codigo_inep` do cadastro oficial de cursos da UnB (`dim_curso_unb.codigos_inep`), sem cruzar por nome.

**Implementado em 30/11** (`loader/coletar_inep.py`, V018, `mart_comparacao_inep`, `mart_inep_panorama`):

| Item | Valor |
|---|---|
| Arquivos | coortes 2015 (acompanhada até 2024) e 2016 (até 2025); ZIPs de 78 e 81 MB, fora do git; MD5 do Inep conferido; SHA-256 no manifesto |
| Lote | `data/inep_indicadores_trajetoria/curso_coorte.csv.gz`, 2 MB: uma linha por curso e coorte (57.387), com as taxas no ano máximo de acompanhamento e a conclusão no ano previsto |
| Ligação com a UnB | 121 dos 134 códigos e-MEC do cadastro da UnB estão no Inep; 110 cursos da UnB comparados |
| "Mesmo curso" | mesmo rótulo CINE, grau e modalidade; grupos com 3 cursos ou mais |
| Régua conferida | conclusão da UnB, coorte 2016: 47,8% pelo Inep e 48,7% pelos dados da própria UnB |

**O que os dados mostram (presencial, bacharelado e licenciatura, coorte 2016):**

| Grupo | Concluíram | Concluíram no prazo | Desistiram |
|---|---:|---:|---:|
| UnB | 47,8% | 23,9% | 43,9% |
| Outras federais | 42,1% | 25,2% | 50,3% |
| Brasil, sem a UnB | 38,4% | 31,6% | 59,1% |

A UnB forma mais e perde menos alunos, mas forma menos dentro do prazo previsto.

**Limite declarado:** o Inep conta como "desistência" também a troca de curso. Na comparação, a UnB é mostrada com a mesma definição (evasão + troca).

## Decisão 5: consumo

- **Portal com busca e storytelling:** o `index.html` passa a ser o portal das trajetórias. A página inicial é uma história em oito cenas, na mesma linguagem da história da FCTE: uma turma de 100 calouros (ícones de aluno) vira capelos, livros, setas de troca e portas de saída, com contadores; um controle deslizante mostra o tempo até o diploma (o canudo); fileiras de capelos comparam as cotas; e um ranking de cursos. O portal também tem:
  - busca por curso, departamento ou campus;
  - página por curso, campus e unidade;
  - tabela de todos os cursos;
  - "Sobre os dados".
- **Reservas da FCTE:** viram `fcte.html`, sem mudar a história, com o mesmo header.
- **Publicação:** pela cópia por arquivo do ADR-0007. O CI publica `trajetorias.json` só se os testes passarem e se nenhum grupo com menos de 10 alunos estiver no JSON.

## Consequências

**Ganhamos:**

- a pergunta original do projeto, respondida com dado real de toda a UnB (162 cursos, 4 campi, coortes de 2010 a 2024);
- recortes por cota e forma de ingresso;
- uma análise de LGPD com dado de estudante de verdade, em que a minimização e a supressão fazem diferença.

**Perdemos:**

- **Sal público:** qualquer pessoa regenera o lote, e o mesmo arquivo da UnB gera os mesmos `id_vinculo`. Em troca, abrimos mão de impedir a ligação do lote com o arquivo público da UnB, que não acrescenta informação.
- **Payload maior:** o JSON publicado tem 2,4 MB (168 kB comprimido).
- **Fora do CDC:** as trajetórias não entram no CDC da E2. Um lote por ano não justifica 131 mil eventos na outbox, que é a opção nula do ADR-0005.
- **Detalhe que se perde:** a faixa etária e a supressão escondem detalhes que um pesquisador da UnB, com acesso ao dado completo, veria.

## Evidências

Geradas por `orchestration/evidencias_trajetorias.sh` sobre o banco carregado:

- [`trajetorias-carga.txt`](../evidencias/trajetorias-carga.txt): checksum, reprocessamento sem inserir nada, desfechos, insert-only e colunas do schema;
- [`trajetorias-supressao.txt`](../evidencias/trajetorias-supressao.txt): grupos publicados e suprimidos, um exemplo, o painel sem acesso ao microdado e os testes analíticos;
- [`inep-comparacao.txt`](../evidencias/inep-comparacao.txt): manifesto do lote, panorama, conferência da régua e exemplos por curso.

## Gatilhos de revisão

- **A UnB publicar o semestre de ingresso ou a data de saída no SIGAA:** recalcular o tempo até formar sem o erro de ±1 semestre.
- **Pedido de dado por grupo menor que 10:** só via acordo formal com a UnB, nunca baixando o k.
- **Mais de um lote por ano, ou consumidor querendo a mudança de status em menos de um dia:** levar `trajetoria.vinculo` para a outbox do CDC.
- **Inep mudar o layout do arquivo de trajetória:** o mapa de colunas do loader precisa ser revisto por edição.
