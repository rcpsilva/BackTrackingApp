# Backtracking × Alunos

App desktop em Python/Tkinter que mostra, passo a passo, a busca por backtracking
em N rainhas e Torres de Hanói, e permite que um aluno tente resolver o mesmo
problema ao lado, contra o relógio.

## Executar

```
python main.py
```

Requer Python 3.9+ com Tkinter (já vem no instalador oficial do Windows e do macOS;
no Linux: `sudo apt install python3-tk`). Sem outras dependências.

## Uso

- **Problema / Algoritmo / tamanho**: escolhidos na barra superior. Mudar o tamanho reinicia tudo.
- **Velocidade**: de 1 a 1000 passos/s (escala logarítmica). É o handicap da corrida.
- **🏁 Corrida**: reinicia os dois tabuleiros e dispara o cronômetro; o algoritmo anima na velocidade escolhida e o aluno joga no tabuleiro da esquerda. Ganha quem terminar primeiro.
- **▶ Animar, ⏸ Pausar, ⏭ Passo, ⏩ Até o fim**: modo livre, para explicar o algoritmo.
- Ao terminar, o app roda o algoritmo de novo sem animação e mostra quanto tempo ele leva de fato (normalmente frações de milissegundo).

- **Posição inicial (N rainhas)**: antes de animar ou iniciar a corrida, clique numa casa do tabuleiro do algoritmo para fixar a primeira rainha (clique de novo para soltar). A mesma rainha aparece fixa no tabuleiro do aluno. Algumas posições não têm solução (por exemplo, os cantos para n = 4 e n = 6); nesse caso o algoritmo termina com "Não existe solução".

Controles do aluno: N rainhas, clique na casa para pôr/tirar a rainha. Hanói, clique na haste de origem e depois na de destino, ou teclas 1, 2, 3.

## Algoritmos

- **N rainhas**: backtracking clássico, uma rainha por linha, colunas da esquerda para a direita. A variante "mostra conflitos" exibe também cada casa rejeitada (bem mais passos, 982 para n = 8; a outra, 219).
- **Hanói, Backtracking (DFS em estados)**: busca em profundidade sem repetir estados, ordem fixa de movimentos, desfaz em becos sem saída. Encontra soluções longas (40 movimentos para 4 discos, contra 15 ótimos).
- **Hanói, Recursivo (ótimo)**: a solução clássica com 2^n − 1 movimentos. É divisão e conquista, não backtracking; está aí para comparação.

## Adicionar um problema

Crie um arquivo em `problems/` (por exemplo `problems/sudoku.py`) que defina
`PROBLEM = MeuProblema()`, onde `MeuProblema` herda de `problems.base.Problem`.
Ele aparece sozinho na lista. É preciso implementar:

| Método / atributo | Papel |
|---|---|
| `name`, `description`, `instructions`, `order` | Textos da interface e posição na lista |
| `params` | Lista de `Param(key, label, min, max, default)`, vira spinbox na interface |
| `solvers()` | `{nome: função(params) -> gerador de Step}` |
| `initial_view(params)` | `dict` com o estado inicial a desenhar |
| `new_game(params)` | Instância de `Game` (partida do aluno: `view`, `click`, `key`, `solved`, `moves`) |
| `draw(canvas, view, w, h)` | Desenha um `view` num `tk.Canvas` de tamanho w × h |
| `setup_hint`, `new_setup`, `setup_click` | Opcionais: configuração inicial por clique no tabuleiro do algoritmo; chega em `params["setup"]` |

Cores, fontes e `round_rect` (retângulo arredondado) ficam em `problems/base.py`, para que os problemas novos sigam o mesmo visual. Os widgets da interface estão em `widgets.py`.

Cada `Step(view, message, kind)` é um quadro da animação. `kind` em
`place | move | conflict | backtrack | done | fail` define cores e contadores
(`backtrack` conta como retrocesso; `done`/`fail` encerra). Use
`problems/nqueens.py` como modelo: o padrão é escrever a recursão normalmente e
trocar cada decisão/retrocesso por um `yield Step(...)`, usando `yield from` na
chamada recursiva.
