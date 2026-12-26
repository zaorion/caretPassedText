# Histórico de versões / Changelog

## 1.2.0

### Português

**Novo nome: Mercúrio.** Antes, o complemento se chamava Caret Passed Text (aka Careta). O nome interno continua `caretPassedText`, então a versão nova substitui a anterior sem precisar desinstalar nada.

**Mais simples, sem painel de configurações.** A proposta é uma só: funcionar no computador como o TalkBack funciona no celular. Tudo fica ligado: caracteres, palavras, terminais, texto apagado, revisão de texto e os avisos de "início" e "fim".

**Um único comando:** NVDA+Shift+F12, que ativa (bipe agudo) e desativa (bipe grave). Os outros comandos, que não tinham tecla definida, saíram de "Definir comandos".

**Se você tinha mudado alguma opção,** ela volta ao padrão. Se alguma fizer falta, conte em [Discussions](https://github.com/zaorion/caretPassedText/discussions).

### English

**New name: Mercúrio** (Portuguese for Mercury). The add-on was formerly called Caret Passed Text (aka Careta). The internal name is still `caretPassedText`, so the new version replaces the previous one without uninstalling.

**Simpler, with no settings panel.** The add-on has one goal: to work on the computer as TalkBack works on the phone. Everything is on: characters, words, terminals, deleted text, text review, and the "start" and "end" reports.

**A single command:** NVDA+Shift+F12, which turns the add-on on (high beep) and off (low beep). The other commands, which had no default gesture, were removed from Input gestures.

**If you had changed a setting,** it goes back to the default. If you miss one, tell us in [Discussions](https://github.com/zaorion/caretPassedText/discussions).

## 1.1.0

### Português

**O complemento agora também funciona na revisão de texto (cursor de revisão, teclado numérico).** As teclas 7 e 9 (linha), 4 e 6 (palavra) e 1 e 3 (caractere) falam o texto atravessado. Ao avançar, o cursor de revisão fica depois do que foi falado; ao voltar, fica antes. No meio de uma linha, 7 volta ao início dela e 9 vai até o fim dela. Os atalhos equivalentes do layout de laptop também funcionam.

**Copiar pega exatamente o que foi ouvido.** Marque o início com NVDA+F9, avance ou volte e pressione NVDA+F10 duas vezes. Por padrão, o NVDA inclui também o caractere na posição do cursor; com esta função ligada, ele não entra. Sem mover o cursor, continua sendo copiado o caractere atual.

**Shift+3 e Shift+9** (fim da linha e fim do texto) deixam o cursor depois do último caractere, para que ele entre na cópia.

**Nova opção:** "Aplicar à revisão de texto (cursor de revisão, teclado numérico)", ligada por padrão.

### English

**The add-on now also works in text review (review cursor, numeric keypad).** Keys 7 and 9 (line), 4 and 6 (word) and 1 and 3 (character) speak the passed text. Moving forward leaves the review cursor after the spoken text; moving back leaves it before. In the middle of a line, 7 goes back to its start and 9 goes to its end. The equivalent laptop layout gestures work too.

**Copying takes exactly what you heard.** Mark the start with NVDA+F9, move, and press NVDA+F10 twice. By default NVDA also includes the character at the cursor position; with this feature on, it is left out. If the cursor has not moved, the current character is still copied.

**Shift+3 and shift+9** (end of line and end of text) leave the cursor after the last character, so that it is included in the copy.

**New setting:** "Apply to text review (review cursor, numeric keypad)", on by default.

## 1.0.0

Primeira versão estável. / First stable version.

### Português

**Agora funciona nos terminais.** Antes, o complemento ignorava de propósito o Prompt de Comando, o PowerShell e o Windows Terminal, e por isso parecia não existir em programas de linha de comando, como o Claude Code. Agora as setas esquerda e direita falam o caractere atravessado também no terminal.

No terminal, Ctrl+setas usam sempre o modo "só anunciar": o NVDA não consegue posicionar o cursor dentro de um console, então a tecla vai para o terminal (que decide onde o cursor para) e o NVDA fala o trecho atravessado.

**Nova opção:** "Aplicar em terminais", ligada por padrão, para quem preferir o comportamento padrão do NVDA no terminal.

**Delete agora fala o que foi apagado, como o Backspace.** Antes, o Backspace falava a letra apagada, mas o Delete falava a letra que vinha para o lugar dela. Exemplo com "Bruno" e o cursor entre o R e o U: o Delete apagava o U, mas o NVDA falava "n", o que fazia parecer que a letra errada tinha sido apagada. Agora o NVDA fala "u". O mesmo vale para Ctrl+Delete, que fala a palavra apagada.

**Texto selecionado apagado também é anunciado.** Ao apagar uma seleção com Backspace ou Delete, o NVDA fala o texto e depois "apagado", por exemplo "Bruno apagado". Se a seleção tiver mais de 50 caracteres ou mais de uma linha, fala só "trecho apagado".

**Nova opção:** "Anunciar o texto apagado (Backspace e Delete)", ligada por padrão.

### English

**Now works in terminals.** Earlier versions skipped Command Prompt, PowerShell and Windows Terminal on purpose, so the add-on seemed missing in command line programs such as Claude Code. Left and right arrows now speak the passed character in terminals too.

In terminals, control+arrows always use "announce only": NVDA cannot place the caret in a console, so the key goes to the terminal (which decides where the caret lands) and NVDA speaks the passed text.

**New setting:** "Apply in terminals", on by default.

**Delete now speaks the deleted text, like backspace.** Backspace already spoke the deleted letter, but delete spoke the letter that moved into its place. With "Bruno" and the caret between R and U, delete removed the U but NVDA said "n", as if the wrong letter had been deleted. Now NVDA says "u". Control+delete speaks the deleted word.

**Deleted selections are announced too.** Deleting a selection with backspace or delete speaks the text followed by "deleted", for example "Bruno deleted". Selections longer than 50 characters or spanning lines just say "text deleted".

**New setting:** "Announce deleted text (backspace and delete)", on by default.

## 0.1.3

### Português

**Ctrl+setas agora param no lugar certo, como no TalkBack.**

Nas versões anteriores, o NVDA já falava a palavra atravessada, mas o cursor ficava onde o Windows o colocava: no início da palavra seguinte. Isso atrapalhava a edição.

Exemplo com a frase "o gato dorme" e o cursor antes do G:

- **Antes:** Ctrl+seta direita falava "gato", mas o cursor parava depois do espaço, antes do D de "dorme". Ao apertar Backspace, o NVDA apagava o espaço, e não o O de "gato".
- **Agora:** Ctrl+seta direita fala "gato" e o cursor para logo depois do O. Backspace apaga o O, exatamente como acontece ao deslizar para baixo no TalkBack.

Voltando, com o cursor no fim de "gato", Ctrl+seta esquerda fala "gato" e o cursor para antes do G, como ao deslizar para cima no TalkBack. Daí em diante, o teclado do computador permite as duas escolhas:

- **Backspace** apaga o que está antes do cursor: o espaço entre "o" e "gato".
- **Delete** apaga o que está depois do cursor: o G.

No TalkBack só existe a primeira opção. Como ele sempre apaga o que está antes do cursor, é preciso levar o cursor para depois do trecho que se quer apagar. Com o Careta, o NVDA no computador se comporta como no celular e ainda mantém o Delete como opção extra. Editar textos longos fica muito mais fácil.

O comportamento anterior continua disponível. Para usá-lo, vá em Configurações, Caret Passed Text (aka Careta), Modo de palavras, opção "Só anunciar o texto atravessado".

**Um bipe só ao ativar e desativar.** Antes, NVDA+Shift+F12 tocava dois bipes. Agora toca um bipe agudo ao ativar e um bipe grave ao desativar.

**Novo nome de exibição:** Caret Passed Text (aka Careta). O nome interno continua `caretPassedText`, então a versão nova substitui a anterior sem precisar desinstalar nada.

Testado no NVDA 2026.3.2, no Word e em outros campos de edição: navegação por caracteres e por palavras, ativação e desativação.

### English

**Control+arrows now stop in the right place, like TalkBack.**

Earlier versions already spoke the word the caret passed over, but the caret stayed where Windows put it: at the start of the next word.

Example with "o gato dorme" and the caret before the G:

- **Before:** control+right arrow said "gato", but the caret landed after the space, before the D of "dorme". Backspace deleted the space, not the O of "gato".
- **Now:** control+right arrow says "gato" and the caret lands right after the O. Backspace deletes the O, just like swiping down in TalkBack.

Moving back from the end of "gato", control+left arrow says "gato" and the caret lands before the G, like swiping up in TalkBack. From there, Backspace deletes the space before the word and Delete deletes the G. TalkBack only offers the first option, so NVDA now behaves like the phone and still keeps Delete as an extra choice.

The previous behaviour is still available in Settings, Caret Passed Text (aka Careta), Word mode, "Announce passed text only".

**A single beep when turning the add-on on and off.** NVDA+Shift+F12 now plays one high beep when turning on and one low beep when turning off. Before, it played two beeps.

**New display name:** Caret Passed Text (aka Careta). The internal name is still `caretPassedText`, so the new version replaces the previous one without uninstalling.

Tested with NVDA 2026.3.2 in Word and other edit fields: character and word navigation, turning the add-on on and off.

## 0.1.2

- Atalho dedicado NVDA+Shift+F12 para ativar e desativar, com feedback sonoro. / Dedicated NVDA+Shift+F12 shortcut to turn the add-on on and off, with sound feedback.
- Créditos de autoria para zaorion. / Authorship credits for zaorion.
