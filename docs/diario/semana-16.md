# Semana 16 (24/11 a 30/11): defesa adiada, volta às trajetórias e comparação com o Inep

A defesa da E4, marcada para 24/11, foi adiada para **02/12** (registro em [semana-17](semana-17.md)).

**Presentes:** *(a Squad completa)*

## O que foi medido
- **Revisão de consistência código × documentação (30/11).** Achados, todos tratados nesta semana:
  - os clones locais estavam 7 commits atrás do GitHub;
  - páginas citavam `operations.alertas_reserva`, já removida;
  - o descarte LGPD quebrava a recarga do lote;
  - o papel `painel` lia o OLTP por views de staging;
  - havia índice duplicado na V006 e evidência antiga do retry.
- **Trajetórias de toda a UnB** (Dados Abertos da UnB, SIGRA + SIGAA, arquivos de 15/07/2024): 131.563 vínculos e 161 cursos depois da minimização. Coortes de 2010 a 2016: **53 de cada 100 colaram grau**, 36 deixaram a UnB e 9 trocaram de curso; mediana de 12 semestres até o diploma. Só 35% dos formados terminam em até 10 semestres ([`trajetorias-carga.txt`](../evidencias/trajetorias-carga.txt)).
- **Cotas:** entre os cotistas, 51 de cada 100 colaram grau; na ampla concorrência, 53.
- **Inep** (Indicadores de Trajetória, coortes 2015 e 2016): 57.387 cursos × coorte e 110 cursos da UnB comparados.
  - **Coorte 2016:** a UnB formou 47,8%, as outras federais 42,1% e o Brasil 38,4%. No prazo, porém, a UnB fica atrás: 23,9% contra 25,2% e 31,6%.
  - **A régua confere:** pelo Inep, 47,8%; pelos dados da UnB, 48,7% ([`inep-comparacao.txt`](../evidencias/inep-comparacao.txt)).
- **Proteção:** 1.197 grupos suprimidos por terem menos de 10 alunos; o painel recebe *permission denied* no microdado ([`trajetorias-supressao.txt`](../evidencias/trajetorias-supressao.txt)).
- **Retry com o banco derrubado, refeito com o código atual** ([`retry.txt`](../evidencias/retry.txt)).

## O que surpreendeu
- **Os Dados Abertos da UnB já tinham o que o projeto queria desde setembro:** forma de ingresso, cota, forma de saída e data do diploma de cada aluno, desde 2010.
- **O SIGRA só guarda quem saiu antes de 2020.** Taxas só com ele ignorariam quem demora mais; foi preciso juntar com o SIGAA.
- **O SIGAA repete o aluno uma vez por auxílio estudantil:** 19.202 linhas repetidas.
- **"Engenharia" no Gama mostrava 76% de evasão.** Era a escolha de habilitação, feita com matrícula nova.
- **O arquivo "de 2025" da UnB é, na verdade, de julho de 2024.** O conjunto foi atualizado em 2025, mas só com listas de ativos e concluintes, com nome e CPF e sem ligação com o resto.
- **A UnB forma mais que a média, mas forma menos no prazo previsto.**

## O que foi decidido
- **Voltar ao escopo original, Trajetórias Acadêmicas UnB**, mantendo as reservas da FCTE como história própria no portal ([ADR-0008](../adr/0008-trajetorias-unb-e-comparacao-inep.md)).
- **Inep como fonte externa** (pedido da professora). Os ZIPs são baixados pelo navegador e versionados como lote.
- **Proteção:** minimização na coleta, supressão k = 10 e um papel do painel sem acesso ao microdado (V016).
- **Projeto aberto:** o sal da pseudonimização é público e o lote vai para o repositório, para qualquer pessoa reproduzir.
- **Retirar o ETL reverso para a Pauta da coordenação** ([ADR-0009](../adr/0009-retirar-pauta-coordenacao.md)): os itens eram sobre semestres encerrados, sem oferta prevista para comparar.
- **Tirar "Engenharia" genérica da análise.**
- **Texto das cotas neutro:** comparar todos os cotistas com a ampla concorrência.
- **Resumo com turmas encerradas:** o resumo usa as coortes de 2010 a 2016, e as turmas recentes aparecem como "em andamento".
- **Portal reescrito como história em nove cenas,** na linguagem da história das reservas.

## Próxima semana
- [ ] Ensaiar a defesa de 02/12 com o [roteiro](../defesa/roteiro.md) e os [slides](../defesa/slides-defesa.pdf) (Squad).
- [ ] Conferir o portal publicado depois do merge (Squad).
- [ ] Preencher a [semana 17](semana-17.md) depois da defesa (Squad).
