# -*- coding: UTF-8 -*-
# caretPassedText: lógica independente do NVDA.
# Copyright (C) 2026 Bruno da Costa Pinheiro (Zaori), https://github.com/zaorion
# Este arquivo é distribuído sob a GNU General Public License versão 2 ou posterior.
# Consulte o arquivo COPYING.txt para mais detalhes.

"""Funções puras usadas pelo complemento.

Este módulo não importa nada do NVDA, para que possa ser testado fora do Windows.
As funções que caminham pelo texto recebem objetos com a mesma interface mínima
de ``textInfos.TextInfo`` que o complemento usa: ``copy()``, ``move(unit, direction)``,
``expand(unit)``, ``text`` e ``compareEndPoints(other, which)``.
"""

import unicodedata

UNIT_CHARACTER = "character"

#: Caracteres que representam quebra de linha ou de parágrafo.
LINE_BREAK_CHARS = frozenset("\r\n\v\f\x85  ")

#: Apóstrofos que podem ficar dentro de uma palavra (ex.: d'água).
INNER_APOSTROPHES = frozenset("'’")

#: Limite de passos ao procurar o limite de uma palavra.
#: Evita travar o NVDA em textos enormes formados só por espaços ou pontuação.
MAX_WALK_STEPS = 400

ZERO_WIDTH_JOINER = "‍"


def isWordCodepoint(ch: str) -> bool:
	"""Indica se um único ponto de código faz parte de uma palavra.

	Letras e dígitos (de qualquer alfabeto), sublinhado, marcas combinantes
	(acentos decompostos, seletores de variação), símbolos como emojis e o
	"zero width joiner", que une sequências de emoji.
	"""
	if ch.isalnum() or ch == "_" or ch == ZERO_WIDTH_JOINER:
		return True
	category = unicodedata.category(ch)
	# Mn, Mc, Me: marcas combinantes. So: outros símbolos (a maioria dos emojis).
	# Sk: símbolos modificadores (inclui os modificadores de tom de pele).
	return category[0] == "M" or category in ("So", "Sk")


def isWordChunk(text: str) -> bool:
	"""Indica se um "caractere" retornado pelo controle faz parte de uma palavra.

	Um controle pode devolver mais de um ponto de código por caractere
	(par substituto, letra com acento combinante, emoji composto).
	Basta um ponto de código de palavra para considerar o trecho como palavra.
	"""
	return any(isWordCodepoint(ch) for ch in text)


def isLineBreakOnly(text: str) -> bool:
	"""Indica se o texto é composto apenas por quebras de linha."""
	return bool(text) and all(ch in LINE_BREAK_CHARS for ch in text)


def isWhitespaceOnly(text: str) -> bool:
	"""Indica se o texto é composto apenas por espaços (sem quebras de linha)."""
	return bool(text) and text.isspace() and not any(ch in LINE_BREAK_CHARS for ch in text)


def _charAt(info) -> str:
	"""Texto do caractere que começa na posição (recolhida) de ``info``."""
	c = info.copy()
	c.expand(UNIT_CHARACTER)
	return c.text or ""


def _charBefore(info):
	"""Retorna ``(posição, texto)`` do caractere imediatamente antes de ``info``.

	Retorna ``(None, "")`` no início do texto.
	"""
	prev = info.copy()
	if not prev.move(UNIT_CHARACTER, -1):
		return None, ""
	return prev, _charAt(prev)


class WalkLimitExceeded(Exception):
	"""O limite de passos foi atingido; o chamador deve usar o comportamento nativo."""


def findWordEndForward(start):
	"""A partir de ``start`` (recolhido), encontra o fim da próxima palavra.

	Pula espaços, pontuação e quebras de linha e então avança até o fim da palavra,
	como o TalkBack faz ao avançar por palavra.
	Retorna uma cópia recolhida na posição encontrada.
	Se não houver palavra adiante, retorna a posição final alcançada (fim do texto).
	"""
	pos = start.copy()
	steps = 0
	# Fase 1: pular o que não é palavra.
	while True:
		ch = _charAt(pos)
		if not ch or isWordChunk(ch):
			break
		if not pos.move(UNIT_CHARACTER, 1):
			return pos
		steps += 1
		if steps > MAX_WALK_STEPS:
			raise WalkLimitExceeded()
	# Fase 2: avançar enquanto for palavra.
	while True:
		ch = _charAt(pos)
		if not ch:
			break
		if not isWordChunk(ch):
			if ch in INNER_APOSTROPHES:
				nxt = pos.copy()
				if nxt.move(UNIT_CHARACTER, 1) and isWordChunk(_charAt(nxt)):
					pos = nxt
					steps += 1
					continue
			break
		if not pos.move(UNIT_CHARACTER, 1):
			break
		steps += 1
		if steps > MAX_WALK_STEPS:
			raise WalkLimitExceeded()
	return pos


def findWordStartBackward(start):
	"""A partir de ``start`` (recolhido), encontra o início da palavra anterior.

	Pula espaços, pontuação e quebras de linha para trás e então recua até o
	início da palavra, como o TalkBack faz ao voltar por palavra.
	Retorna uma cópia recolhida na posição encontrada.
	"""
	pos = start.copy()
	steps = 0
	# Fase 1: recuar sobre o que não é palavra.
	while True:
		prev, ch = _charBefore(pos)
		if prev is None:
			return pos
		if isWordChunk(ch):
			break
		pos = prev
		steps += 1
		if steps > MAX_WALK_STEPS:
			raise WalkLimitExceeded()
	# Fase 2: recuar enquanto for palavra.
	while True:
		prev, ch = _charBefore(pos)
		if prev is None:
			break
		if not isWordChunk(ch):
			if ch in INNER_APOSTROPHES:
				prev2, ch2 = _charBefore(prev)
				if prev2 is not None and isWordChunk(ch2):
					pos = prev2
					steps += 2
					continue
			break
		pos = prev
		steps += 1
		if steps > MAX_WALK_STEPS:
			raise WalkLimitExceeded()
	return pos


def describeKeyDirection(mainKeyName, modifierNames, wantControl: bool):
	"""Retorna 1 (seta direita), -1 (seta esquerda) ou 0 (gesto não tratado).

	Só considera as setas horizontais, sem modificadores (caracteres) ou
	apenas com Control (palavras). Home, End, Shift+setas e outros gestos
	retornam 0 e seguem o comportamento normal do NVDA.
	"""
	mods = {m.lower() for m in (modifierNames or ())}
	expected = {"control"} if wantControl else set()
	if mods != expected:
		return 0
	key = (mainKeyName or "").lower()
	if key == "rightarrow":
		return 1
	if key == "leftarrow":
		return -1
	return 0
