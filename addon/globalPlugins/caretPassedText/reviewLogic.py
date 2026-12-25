# -*- coding: UTF-8 -*-
# caretPassedText: cálculo dos movimentos do cursor de revisão, independente do NVDA.
# Copyright (C) 2026 Bruno da Costa Pinheiro (Zaori), https://github.com/zaorion
# Este arquivo é distribuído sob a GNU General Public License versão 2 ou posterior.
# Consulte o arquivo COPYING.txt para mais detalhes.

"""Cada função recebe uma posição recolhida e devolve ``(destino, trecho)``.

``trecho`` é o que deve ser falado, ou None quando não há mais nada a atravessar.
Não importa nada do NVDA, para que possa ser testado fora dele.
"""

from . import textLogic

UNIT_CHARACTER = "character"
UNIT_LINE = "line"


def _compare(a, b) -> int:
	return a.compareEndPoints(b, "startToStart")


def _between(start, end):
	chunk = start.copy()
	chunk.setEndPoint(end, "endToStart")
	return chunk


def _lineBounds(pos):
	"""Início e fim da linha de ``pos``; o fim não inclui a quebra de linha."""
	line = pos.copy()
	line.expand(UNIT_LINE)
	start = line.copy()
	start.collapse()
	end = line.copy()
	end.collapse(end=True)
	# No máximo dois passos: há controles em que \r\n conta como dois caracteres.
	for _i in range(2):
		prev = end.copy()
		if _compare(end, start) <= 0 or not prev.move(UNIT_CHARACTER, -1):
			break
		if not textLogic.isLineBreakOnly(_between(prev, end).text or ""):
			break
		end = prev
	return start, end


def _characterAfter(pos):
	"""Fim do caractere que começa em ``pos``, ou None no fim do texto."""
	end = pos.copy()
	end.expand(UNIT_CHARACTER)
	end.collapse(end=True)
	return end if _compare(end, pos) > 0 else None


def previousLine(pos):
	"""No meio da linha, volta ao início dela; no início, volta uma linha inteira."""
	start, _end = _lineBounds(pos)
	if _compare(pos, start) > 0:
		return start, _between(start, pos)
	target = start.copy()
	if not target.move(UNIT_LINE, -1) or _compare(target, pos) >= 0:
		return pos, None
	start, end = _lineBounds(target)
	return start, _between(start, end)


def nextLine(pos):
	"""Avança até o fim da linha; se já estiver no fim, até o fim da próxima."""
	_start, end = _lineBounds(pos)
	if _compare(end, pos) > 0:
		return end, _between(pos, end)
	target = pos.copy()
	if not target.move(UNIT_LINE, 1):
		return pos, None
	start, end = _lineBounds(target)
	# Alguns controles aceitam mover uma vez além do fim do texto.
	if _compare(start, pos) <= 0:
		return pos, None
	return end, _between(start, end)


def previousWord(pos):
	target = textLogic.findWordStartBackward(pos)
	if _compare(target, pos) >= 0:
		return pos, None
	return target, _between(target, pos)


def nextWord(pos):
	target = textLogic.findWordEndForward(pos)
	# Há controles que não deixam mover para depois do último caractere.
	end = _characterAfter(target)
	if end is not None and textLogic.isWordChunk(_between(target, end).text or ""):
		target = end
	if _compare(target, pos) <= 0:
		return pos, None
	return target, _between(pos, target)


def previousCharacter(pos):
	start, _end = _lineBounds(pos)
	target = pos.copy()
	if _compare(pos, start) <= 0 or not target.move(UNIT_CHARACTER, -1):
		return pos, None
	return target, _between(target, pos)


def nextCharacter(pos):
	end = _characterAfter(pos)
	if end is None:
		return pos, None
	passed = _between(pos, end)
	if textLogic.isLineBreakOnly(passed.text or ""):
		return pos, None
	return end, passed


def endOfLine(pos):
	"""Vai para depois do último caractere da linha e devolve esse caractere."""
	start, end = _lineBounds(pos)
	last = end.copy()
	if _compare(end, start) <= 0 or not last.move(UNIT_CHARACTER, -1):
		return pos, None
	return end, _between(last, end)
