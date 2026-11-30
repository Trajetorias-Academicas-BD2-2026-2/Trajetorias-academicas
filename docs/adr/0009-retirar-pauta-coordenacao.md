# ADR-0009: Retirar o ETL reverso para a Pauta da coordenação

- **Status:** aceito. Substitui a Decisão 3 do [ADR-0007](0007-disponibilizacao-e4.md); as decisões 1 e 2 dele continuam valendo.
- **Data:** 2026-11-30
- **Decisores:** Squad G2 — Ana Joyce · Gustavo Alves · Gabriel Lima da Silva · Nathan Abreu · Guilherme Evangelista · Angélica Campos · Davi Araújo

## Contexto

Na E4 (ADR-0007, Decisão 3), o ETL reverso levava itens das métricas oficiais para a **Pauta da coordenação**: um serviço próprio, na porta 8090, com banco próprio, fila de envio (`operations.envio_pauta`) e `Idempotency-Key`. Ele cumpria o item "ETL reverso para um sistema onde alguém age". Eram 206 itens de três tipos:

- reserva de 50 lugares ou mais no último semestre;
- obrigatória que nunca guardou lugar;
- queda de 50% ou mais entre 2022 e 2025.

Na revisão de 30/11, a Squad releu a Pauta com uma pergunta simples: **que ação um coordenador consegue tomar a partir de cada item?**

## O problema

1. **Todo item é sobre o passado encerrado.** As reservas vêm de semestres já fechados, até 2026.1 (o loader recusa semestre aberto, ADR-0003). "Confirme a reserva de 2026.1" chega depois de 2026.1 ter terminado: não há o que confirmar nem o que mudar.
2. **Não existe um "previsto" para comparar.** Um item útil seria do tipo "em 2026.1 deveriam ter sido ofertadas X vagas e foram ofertadas Y", ou "para 2027.1 estão previstas X". Nenhuma fonte pública traz a oferta planejada nem a demanda esperada. Sem esse termo de comparação, o item não aponta um desvio; só repete um número que o painel já mostra.
3. **Nenhum consumidor real.** A Pauta nunca foi usada por uma coordenação. O "coordenador marcando item como revisado" era só a demonstração.
4. **Custo sem valor:**
   - um serviço a mais no Compose;
   - um papel de banco (`etl_reverso`);
   - uma fila;
   - um script de 242 linhas;
   - a demonstração no CI e 3 verificações de acesso.

   Tudo isso para manter uma tela que confundia quem abria o projeto.

## Alternativas

| Alternativa | O que muda | Por que não |
|---|---|---|
| Opção nula: manter a Pauta | nada | Continua sem ação possível (problemas 1 e 2) e confunde quem abre o projeto |
| Trocar por CSV por curso (a opção nula do ADR-0007) | sem serviço, mesmo conteúdo | O conteúdo é o problema, não o transporte: o CSV teria os mesmos itens sem ação |
| Reorientar para "previsto × ofertado" | itens com desvio de verdade | Precisa de uma fonte de oferta planejada que não é pública; fica como gatilho de revisão |
| **Retirar** | sai o serviço, a fila, o papel e o script | **Escolhida** |

## Decisão

**Retirar o ETL reverso e a Pauta da coordenação.**

- **Removidos do código:**
  - `coordenacao/`;
  - `analytics/etl_reverso.py`, `pauta.py` e `exportar_pauta_csv.py`;
  - `orchestration/demo_etl_reverso.sh`.
- **Migração V017:**
  - apaga `operations.envio_pauta`;
  - remove o papel `etl_reverso`;
  - redefine `aplicar_acesso_analytics()` e `restringir_microdados()` sem ele.

  As migrações V012 e V013 não são reescritas: o histórico da E4 fica como foi.
- **Painel da FCTE:**
  - a lista "Vale conferir" (matérias com 50 lugares ou mais no último semestre) passa a ler direto de `analytics.metricas_oficiais`;
  - o visual não muda;
  - `tests/metricas_consistentes.py` continua comparando essa lista com as métricas oficiais.
- **Testes e CI:**
  - sai a demonstração do ETL reverso;
  - saem as verificações do papel `etl_reverso`;
  - sai a checagem "itens entregues à Pauta";
  - entra a checagem de supressão das trajetórias em `analytics_checks.sql`.

## Consequências

- **Ganhamos:**
  - um serviço, um papel, uma fila e cerca de 500 linhas a menos;
  - o projeto mostra só o que serve ao usuário: o portal das trajetórias e a história das reservas.
- **Perdemos:**
  - **o item "ETL reverso" do checklist da E4 deixa de existir no projeto atual.** Ele foi entregue e demonstrado na tag `e4` (18/11/2026), com evidência em [`e4-etl-reverso.txt`](../evidencias/e4-etl-reverso.txt), e a retirada é posterior e deliberada;
  - a demonstração de entrega garantida (fila, idempotência, destino fora do ar) sai da defesa ao vivo e fica como registro histórico.

## Gatilhos de revisão

- **Uma fonte de oferta planejada** (vagas previstas por turma para o semestre seguinte, por exemplo via LAI ou pela própria coordenação): reabrir com itens "previsto × ofertado" antes da matrícula. Aí, sim, há uma ação possível.
- **Uma coordenação pedir para receber os números no sistema dela:** a implementação da E4 está na tag `e4` e pode voltar com o conteúdo novo.
