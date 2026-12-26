# Mercúrio

Criado por **Bruno da Costa Pinheiro (Zaori)** ([github.com/zaorion](https://github.com/zaorion)).

Antes, este complemento se chamava Caret Passed Text (aka Careta).

Complemento para o leitor de telas NVDA. No celular, o TalkBack (Android) e o VoiceOver (iPhone) falam o texto que o cursor atravessou ao andar por caractere ou por palavra. No computador, o NVDA fala o texto que fica na posição de chegada do cursor. Este complemento faz o NVDA se comportar como o leitor de telas do celular: ao usar as setas esquerda e direita (caractere) ou Ctrl+setas esquerda e direita (palavra) em campos de edição, ele fala exatamente o trecho que o cursor atravessou.

Também funciona na **revisão de texto** com o teclado numérico (cursor de revisão): 7 e 9 por linha, 4 e 6 por palavra, 1 e 3 por caractere. NVDA+F9 marca o início e NVDA+F10 duas vezes copia exatamente o trecho ouvido.

Atalho para ativar e desativar: **NVDA+Shift+F12 (Insert+Shift+F12 no teclado padrão)**. Ao ativar, toca um bipe agudo; ao desativar, um bipe grave.

# Mercúrio

Created by **Bruno da Costa Pinheiro (Zaori)** ([github.com/zaorion](https://github.com/zaorion)).

This add-on was formerly called Caret Passed Text (aka Careta).

An add-on for the NVDA screen reader. On mobile phones, TalkBack (Android) and VoiceOver (iPhone) speak the text the cursor passed over when moving by character or by word. On the computer, NVDA speaks the text at the position where the cursor lands. This add-on makes NVDA behave like the phone's screen reader: when you use the left and right arrows (character) or Ctrl+left and right arrows (word) in edit fields, it speaks exactly the text the cursor passed over.

It also works in **text review** with the numeric keypad (review cursor): 7 and 9 by line, 4 and 6 by word, 1 and 3 by character. NVDA+F9 marks the start and NVDA+F10 twice copies exactly the text you heard.

Shortcut to turn it on and off: **NVDA+Shift+F12 (Insert+Shift+F12 on the default keyboard layout)**. Turning it on plays a high beep; turning it off plays a low beep.

---

## Instalação / Installation

Baixe o arquivo `caretPassedText-1.2.0.nvda-addon` na página [Releases](https://github.com/zaorion/caretPassedText/releases/latest) e abra-o com o NVDA em execução.
Download `caretPassedText-1.2.0.nvda-addon` from the [Releases](https://github.com/zaorion/caretPassedText/releases/latest) page and open it while NVDA is running.

Para gerar o arquivo a partir do código / To build it from source: `powershell -File build.ps1` (o resultado fica em / output goes to `dist/`).

## Novidades / Changelog

Veja o que mudou em cada versão / See what changed in each version: [CHANGELOG.md](CHANGELOG.md).

## Problemas e sugestões / Issues and feedback

- Encontrou um problema? Abra um relato em [Issues](https://github.com/zaorion/caretPassedText/issues/new/choose).
  Found a bug? Open a report in [Issues](https://github.com/zaorion/caretPassedText/issues/new/choose).
- Ideias, dúvidas e opiniões: [Discussions](https://github.com/zaorion/caretPassedText/discussions).
  Ideas, questions and opinions: [Discussions](https://github.com/zaorion/caretPassedText/discussions).
- Sem conta no GitHub? Escreva para [contato@zahori.com.br](mailto:contato@zahori.com.br).
  No GitHub account? Write to [contato@zahori.com.br](mailto:contato@zahori.com.br).

## Licença / License

GNU General Public License versão 2 ou posterior / version 2 or later. Veja / see `addon/COPYING.txt`.

