# Alunos × Backtracking (competição com material físico)

Painel único com todos os jogos. Cada aluno (ou equipe) resolve o material físico
enquanto o algoritmo correspondente resolve na tela, com cronômetro próprio.

## Executar

```
python main.py
```

Python 3.9+ com Tkinter, sem outras dependências. A janela abre maximizada; F11 alterna tela cheia.

## Como conduzir uma rodada

1. **Configure cada jogo antes de iniciar** (clicando no tabuleiro do cartão):
   - N rainhas: clique numa casa para fixar a primeira rainha (opcional).
   - Quebra-cabeça 3×3: clique em duas casas para trocá-las até reproduzir o quebra-cabeça físico. Já começa com a configuração da foto (2 _ 5 / 3 4 1 / 6 7 8). Em ⚙ Opções há "Sortear configuração solúvel". O objetivo é 1 2 3 / 4 5 6 / 7 8 _.
   - Ciclo hamiltoniano: clique nas capitais para incluir ou tirar. Já vem com as 11 que identifiquei pelos pinos da foto: Manaus, Belém, Fortaleza, Palmas, Brasília, Recife, Cuiabá, Salvador, Campo Grande, Belo Horizonte e Porto Alegre. Confira com o mapa físico. O controle "Ligação até (×100 km)" define quais capitais estão ligadas (distância em linha reta até esse limite); as ligações aparecem em cinza no mapa.
   - Hanói: escolha o número de discos (o material tem 8).
2. **Ajuste a velocidade** de cada algoritmo (passos/s). É o handicap: o algoritmo de verdade resolve em milissegundos, e o cartão mostra esse tempo ao final.
3. **Inicie**: "Iniciar todos" (ou Espaço) dispara todos no mesmo instante; o ▶ de cada cartão inicia só aquele jogo.
4. **Quando um aluno terminar**, clique em "✋ Terminou" no cartão ou aperte a tecla do número do jogo (1 a 5). O tempo do aluno congela; o algoritmo continua até terminar, para comparar.
5. O **placar** mostra os tempos e quem venceu em cada jogo.

Pausar para todos os relógios do cartão (aluno e algoritmo); ⟲ reinicia o cartão mantendo a configuração.

## Algoritmos (escolha em ⚙ Opções)

| Jogo | Opções | Passos com a configuração padrão |
|---|---|---|
| N rainhas (8) | backtracking mostrando conflitos / só colocações | 982 / 219 |
| Hanói (8 discos) | backtracking DFS em estados / recursivo ótimo | 3550 (3280 movimentos) / 256 (255 movimentos) |
| 3×3 | IDA* (DFS com poda por Manhattan) / aprofundamento iterativo sem heurística | 11.922 (25 movimentos, ótimo) / milhões |
| Ciclo hamiltoniano (11 cidades, ligações até 1.500 km) | backtracking com poda (menos saídas primeiro) / backtracking simples (ordem alfabética) | 14 / 394 |

A solução ótima do 3×3 foi conferida por busca em largura. No ciclo hamiltoniano, qualquer ciclo serve (o comprimento não importa); com as 11 cidades da foto só existe ciclo a partir de 1.500 km, porque abaixo disso Porto Alegre fica com menos de duas ligações. As distâncias são em linha reta (haversine) entre as capitais, não as do mapa impresso.

## Adicionar ou completar um jogo

Cada jogo é um arquivo em `problems/` com `PROBLEM = MinhaClasse()`, herdando de `problems.base.Problem`.
O painel monta um cartão para cada arquivo, na ordem do atributo `order`. Ver `problems/base.py` para a interface
(`solvers`, `initial_view`, `draw` e, opcionalmente, `params`, `setup_hint`, `new_setup`, `setup_click`, `setup_actions`).
Um problema com `solvers()` vazio vira cartão só de cronômetro.
O layout tem os jogos em duas colunas (ganhando linhas conforme o número de jogos) e o placar ocupando toda a terceira coluna.
