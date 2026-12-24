# Bia e Lume — O Caminho das Tintas
Protótipo 0.15 — Pequenos detalhes do bosque — 24/12/2026

Aventura original para SNES, construída para explorar sem pressa. Sem login, telemetria, anúncios, pontuação, cronômetro, perda de vidas ou música. A acessibilidade sensorial faz parte do projeto desde o início.

![Papai e Bia na cachoeira — prévia gerada pelos dados da ROM](docs/papai-cachoeira.png)

**Estado:** protótipo em desenvolvimento, destinado à exploração livre. A arte e a lógica são originais; não são utilizados assets ou ROMs de jogos comerciais.

**Modo calmo:** paleta suavizada e bichinhos sem animação. **Modo aventura:** pequenos movimentos ambientais sem pressão ou penalidades. Ambos mantêm as mesmas possibilidades de exploração.

## Novidades da v0.15
- Nova fala do papai: “Oi Bia, o que você descobriu até agora? Continua explorando o mundo minha filha.” A pausa opcional e a recuperação das sakuras permanecem.
- 14 pequenos detalhes estáticos no bosque: cogumelos, samambaias, folhas aquáticas e pétalas. Sem novas colisões, animações, sons ou tarefas.

## Novidade da v0.14
- Papai agora está em pé, com proporções mais altas, pernas alongadas e silhueta natural. Mantém os óculos, a roupa, o café e o livro. A interação de descanso e recuperação de sakuras continua igual.

## Bosque vivo (v0.13, preservado)
- Borboletas, passarinhos e coelhos decoram os seis setores do bosque. Duas crianças brincam na clareira, uma com uma pequena bola. Os bichinhos vivos são distintos das pelúcias colecionáveis.
- Os animais e crianças fazem movimentos suaves e curtos no modo aventura e permanecem estáticos no modo calmo. Não bloqueiam o caminho, não interagem com os itens, não causam dano e não acrescentam sons. As animações param durante os diálogos e a mochila.
- Papai fica em pé perto da cachoeira, com seu café e um livro. Aproxime-se e pressione A/Z para descansar com ele e Lume. Recupera as três sakuras, sem limite de tempo ou obrigação; A/Z ou B/X encerra a pausa e restaura sua posição anterior.
- A figura do papai é uma representação original estilizada em pixel art (cabelo escuro, óculos, camiseta escura e calça bege).
- Os seis cenários, a casa, a coleção, os itens e as transições foram preservados. Os sprites novos são nativos de SNES, compartilhando a paleta existente.

## Mochila e sakuras (v0.12, preservadas)
- Três sakuras fixas no canto superior direito, representando energia. Inicia com três; nesta versão não há dano, perda de vidas nem morte. O estado de energia tem suporte técnico a 0–3 flores.
- B/X abre a mochila e pausa a exploração, inclusive antes de acordar. Pressione B/X novamente para voltar exatamente à cena e posição anteriores.
- O menu mostra a mochila, girafinha, cada maçã e laranja recolhida e as seis pelúcias encontradas. Os desenhos só aparecem quando adquiridos; não há contador de metas.
- Start dentro da mochila abre confirmação de saída ao título (A/Z confirma, B/X cancela). Não há reinício acidental por simplesmente abrir o menu.
- Nas mensagens, B/X fecha a mensagem primeiro, como antes. Ainda não é possível consumir, usar ou selecionar itens; o menu é de consulta.
- O estado é local à partida; não há salvamento persistente.
 
## Pelúcias pelo bosque (v0.11, preservado)
- Seis bichinhos de pelúcia colecionáveis (um por região): ursinho nas macieiras, coelhinho junto ao riacho, raposinha nas cerejeiras, panda perto de casa, pinguim na clareira e dinossauro no pomar.
- Aproxime-se e pressione A/Z; a pelúcia é guardada na mochila e o jogo mostra uma pequena mensagem. A/Z ou B/X fecha a mensagem. Cada um só pode ser coletado uma vez durante a partida.
- As pelúcias descobertas decoram os cantos do quarto assim que Bia retorna para casa. Nenhum contador, obrigação de coletar, recompensa por completar, limite de tempo ou bloqueio.
- A coleção de pelúcias é independente das frutas; permanece entre telas e visitas à casa, mas inicia vazia numa nova partida.
- Sprites nativos de 16×16 pixels com seis paletas próprias, inclusive no modo calmo. Reutilizam a arte original do quarto.
 
## Quarto das pelúcias (v0.10, preservado)
- 15 pelúcias decorativas originais: ursinho, coelho, raposa, panda, gatinho, dinossauro, elefante, cachorro, pinguim, ouriço, sapo e baleia, incluindo versões maiores no canto direito.
- A cama e a estante receberam os bichinhos menores. O piso livre, o baú, a mesa, a girafinha colecionável, a saída e a posição de despertar foram preservados.
- Três pequenas colisões nos bichinhos grandes do piso evitam passar por cima deles sem bloquear o caminho central.
- A fonte da decoração está em assets/plush-atlas.png e src/room_plush.py. Tudo é compilado no fundo de vídeo nativo do SNES; as pelúcias originais do quarto são decorativas.
- Os demais recursos e assets visuais permanecem iguais à v0.9.

## Pequenas descobertas (v0.9, preservadas)
- Duas maçãs no bosque das macieiras e duas laranjas no pomar: aproxime-se da fruta no chão e pressione A/Z. Ela desaparece do cenário e fica registrada na mochila durante a partida. Cada uma só pode ser recolhida uma vez.
- Três pontos para admirar flores (jardim da casa, clareira e cerejeiras). As flores permanecem no lugar e a interação pode ser repetida.
- Banco no bosque das macieiras: Bia senta ao lado da Lume, sem limite de tempo. A/Z levanta, B/X encerra a pausa. O jogador retorna à posição onde estava antes da interação.
- Na ponte, Bia e Lume podem observar o riacho. Todas as interações são opcionais e não bloqueiam o progresso.
- Indicadores Z aparecem ao se aproximar. Os seis cenários, proporções, cores, transições de tela, colisões, roupa da Bia, modos calmo e aventura, e retorno à casa permanecem como na v0.8.
- A mochila mantém as frutas recolhidas ao mudar de área ou voltar para casa. O registro é local à sessão: ainda não existe uso das frutas ou salvamento persistente; a mochila de consulta foi adicionada na v0.12.
- A interação de cada ponto é definida em src/outdoor_layout.py para futuras expansões.

## Como testar
Compile seguindo os passos abaixo ou baixe o artefato de uma execução bem-sucedida na aba [Actions](https://github.com/rafaelrmayer/bia-e-lume-snes/actions). Abra o arquivo `build/Bia-e-Lume-v0.15.sfc` no EmulatorJS ou RetroArch.
- Direcional: caminhar.
- A/Z: acordar, confirmar, pegar itens, abrir portas e interagir/fechar mensagens.
- B/X: fechar interação, abrir/fechar mochila; nas configurações, voltar ao título.
- Start (Enter): confirmar modo no título ou abrir a confirmação de saída dentro da mochila.
O mapeamento de teclado depende do emulador; A e B são os botões do controle SNES.

Acorde, pegue a mochila e a girafinha, converse com a mãe e saia pela porta inferior da cozinha. Na primeira área, aproxime-se das flores à esquerda da casa. Caminhe pela clareira, visite o pomar à direita ou siga rumo ao riacho e ao bosque das macieiras. Interaja com as frutas, flores, banco, ponte e pelúcias. No riacho, procure o papai na margem esquerda, abaixo da cachoeira. Visite também as crianças na clareira. Volte para casa quando desejar; as pelúcias coletadas aparecem no quarto. Não é necessário completar nenhuma tarefa.

## Build e validação
ROM LoROM NTSC de 1 MiB, 256×224 por tela, código 65C816.
```sh
python3 -m pip install -r requirements.txt
python3 src/build.py
python3 -m unittest discover -s tests -v
python3 tests/render_preview.py
```
Dezenove testes no modelo parcial de CPU/MMIO verificam a estrutura da ROM, modos, direção, animação, quarto, cozinha, diálogo, colisões, exploração das seis telas, Lume seguindo a trilha, todas as dezesseis interações, coleta única, independência das frutas e pelúcias, retorno com os itens e exposição da coleção no quarto, restauração da tela, espera por uma nova pressão do botão, passagem livre pelo quarto decorado, recuperação da energia com papai, animações ambientais no modo aventura e imobilidade no modo calmo. As prévias são reconstruídas a partir de VRAM, OAM e CGRAM simuladas; não são capturas de emulador completo. A v0.15 ainda requer teste no emulador e SNES físico.

Nesta versão: sem uso de itens, inimigos, dano ou salvamento persistente, outros interiores, rede ou interação adicional com os bichinhos do quarto. Os objetos de fruta estão no chão, não são retirados diretamente da arte da árvore. A transição continua por troca de tela sem rolagem contínua.

## Organização do repositório
- `src/`: geração da ROM, lógica 65C816 e ferramentas de arte.
- `assets/`: imagens que efetivamente entram na compilação. Os fundos são guardados na resolução de entrada nativa; a amostragem nearest-neighbor é a mesma do protótipo.
- `tests/`: simulador parcial, testes de regressão e geração de prévias.
- `docs/`: imagens de prévia.
- `build/`: arquivos gerados localmente ou pela integração contínua; ignorados pelo Git.

## Próximas explorações
- Refinar as interações do bosque, respeitando a liberdade de escolha.
- Ampliar os pontos de descanso e as atividades opcionais.
- Avaliar controles e legibilidade em emuladores e, posteriormente, no console físico.

Publicado como projeto em desenvolvimento. A licença de distribuição e reutilização do código e das artes ainda será definida pelo autor.
